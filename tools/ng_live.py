#!/usr/bin/env python3
"""Run an ngspice deck through the ngspice shared library and write a live raw file as it runs.
    python3 ng_live.py deck.cir [--live live.raw] [--dt 5e-9] [--log deck.log] [--flush 30]
From the gf-433-fsk-radio session (Claude, 2026-12-27, tools/ng_live.py there), copied as sent; the only change here is
that the .spiceinit 'osdi' lines are sent too, as this project loads the IHP PSP103 models through OSDI.
ngspice passes every accepted timepoint to a Python callback, which resamples it onto the tran line's tstep (or --dt)
and appends it to live.raw every --flush seconds; read it with tools/rawlive.py while the run goes. The deck's .control
block (wrdata, meas, d_cosim) behaves as under ngspice -b. Exit code is always 0: judge runs by their files and logs.
"""
import argparse
import ctypes as C
import os
import re
import time

LIB = os.environ.get('NGSPICE_LIB', '/foss/tools/ngspice/lib/libngspice.so')


class VecValues(C.Structure):
    _fields_ = [('name', C.c_char_p), ('creal', C.c_double), ('cimag', C.c_double),
                ('is_scale', C.c_bool), ('is_complex', C.c_bool)]


class VecValuesAll(C.Structure):
    _fields_ = [('veccount', C.c_int), ('vecindex', C.c_int), ('vecsa', C.POINTER(C.POINTER(VecValues)))]


class VecInfo(C.Structure):
    _fields_ = [('number', C.c_int), ('vecname', C.c_char_p), ('is_real', C.c_bool),
                ('pdvec', C.c_void_p), ('pdvecscale', C.c_void_p)]


class VecInfoAll(C.Structure):
    _fields_ = [('name', C.c_char_p), ('title', C.c_char_p), ('date', C.c_char_p), ('type', C.c_char_p),
                ('veccount', C.c_int), ('vecs', C.POINTER(C.POINTER(VecInfo)))]


SendChar = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
SendStat = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
ControlledExit = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
SendData = C.CFUNCTYPE(C.c_int, C.POINTER(VecValuesAll), C.c_int, C.c_int, C.c_void_p)
SendInitData = C.CFUNCTYPE(C.c_int, C.POINTER(VecInfoAll), C.c_int, C.c_void_p)
BGThreadRunning = C.CFUNCTYPE(C.c_int, C.c_bool, C.c_int, C.c_void_p)


def vname(n):
    n = n.lower()
    if n == 'time' or '(' in n:
        return n
    if n.endswith('#branch'):
        return f'i({n[:-7]})'
    return f'v({n})'


class Live:
    def __init__(self, path, dt, flush):
        self.path, self.dt, self.flush_s = path, dt, flush
        self.f = None
        self.tran = False
        self.prev = None
        self.tnext = 0.0
        self.buf = []
        self.tflush = time.time()
        self.npts = 0

    def init_plot(self, info):
        self.tran = info.name.decode().lower().startswith('tran')
        if not self.tran:
            return
        vs = [info.vecs[i].contents.vecname.decode() for i in range(info.veccount)]
        if self.f:
            self.f.close()
        names = [vname(v) for v in vs]
        ti = next(i for i, v in enumerate(names) if v == 'time')
        self.order = [ti] + [i for i in range(len(vs)) if i != ti]
        self.f = open(self.path, 'wb')
        hdr = ['Title: ng_live', f'Date: {time.ctime()}', 'Plotname: Transient Analysis', 'Flags: real',
               f'No. Variables: {len(vs)}', 'No. Points: 0', 'Variables:']
        hdr += [f'\t{k}\t{names[j]}\t{"time" if j == ti else "voltage"}' for k, j in enumerate(self.order)]
        self.f.write(('\n'.join(hdr) + '\nBinary:\n').encode())
        self.prev, self.tnext, self.buf, self.npts = None, 0.0, [], 0

    def point(self, vals):
        if not self.tran or self.f is None:
            return
        row = [vals.contents.vecsa[i].contents.creal for i in range(vals.contents.veccount)]
        row = [row[j] for j in self.order]
        t = row[0]
        if self.dt is None:
            self.buf.append(row)
        else:
            p = self.prev
            while self.tnext <= t:
                if p is None or t == p[0]:
                    self.buf.append([self.tnext] + row[1:])
                else:
                    a = (self.tnext - p[0]) / (t - p[0])
                    self.buf.append([self.tnext] + [x + a * (y - x) for x, y in zip(p[1:], row[1:])])
                self.tnext += self.dt
            self.prev = row
        if time.time() - self.tflush > self.flush_s:
            self.flush()

    def flush(self):
        if self.f and self.buf:
            self.f.write(b''.join(C.string_at((C.c_double * len(r))(*r), 8 * len(r)) for r in self.buf))
            self.f.flush()
            self.npts += len(self.buf)
            self.buf = []
        self.tflush = time.time()


def tran_tstep(deck):
    m = re.search(r'(?mi)^\s*\.?tran\s+(\S+)', deck)
    if not m:
        return None
    s = m.group(1).lower()
    mult = {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3}
    return float(s[:-1]) * mult[s[-1]] if s[-1] in mult else float(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('deck')
    ap.add_argument('--live', default='live.raw')
    ap.add_argument('--dt', type=float, help='live-file time grid (default: tran tstep; 0 = every point)')
    ap.add_argument('--log', default='deck.log')
    ap.add_argument('--flush', type=float, default=30)
    a = ap.parse_args()
    os.chdir(os.path.dirname(os.path.abspath(a.deck)))
    deck = open(a.deck).read()
    dt = a.dt if a.dt is not None else tran_tstep(deck)
    dt = None if not dt else dt
    log = open(a.log, 'w', buffering=1)
    live = Live(a.live, dt, a.flush)

    @SendChar
    def send_char(s, _id, _u):
        txt = s.decode(errors='replace')
        log.write((txt[7:] if txt.startswith(('stdout ', 'stderr ')) else txt) + '\n')
        return 0

    @SendStat
    def send_stat(s, _id, _u):
        return 0

    @ControlledExit
    def controlled_exit(status, unload, quit_, _id, _u):
        return 0

    @SendData
    def send_data(vals, n, _id, _u):
        live.point(vals)
        return 0

    @SendInitData
    def send_init(info, _id, _u):
        live.init_plot(info.contents)
        return 0

    @BGThreadRunning
    def bg(running, _id, _u):
        return 0

    ng = C.CDLL(LIB)
    ng.ngSpice_Init(send_char, send_stat, controlled_exit, send_data, send_init, bg, None)
    if os.path.exists('.spiceinit'):
        for ln in open('.spiceinit').read().splitlines():
            if ln.strip().startswith(('set ', 'setcs ', 'osdi ')):   # this project: PSP103 through OSDI
                ng.ngSpice_Command(ln.strip().encode())
    t0 = time.time()
    ng.ngSpice_Command(f'source {os.path.basename(a.deck)}'.encode())   # runs the .control block, as ngspice -b
    live.flush()
    log.write(f'ng_live: {live.npts} live points, wall {time.time() - t0:.1f} s\n')
    log.close()
    os._exit(0)


if __name__ == '__main__':
    main()
