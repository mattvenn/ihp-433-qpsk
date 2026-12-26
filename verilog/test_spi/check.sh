#!/bin/bash
# Run one cocotb configuration and report the tests and failures (make's exit code is not trusted; with Verilator a
# failing run removes results.xml, so the summary line in the log is read instead).
#   tools/osic-mac bash verilog/test_spi/check.sh [SIM=verilator] [MUTANT=NTF]
cd "$(dirname "$0")" && make clean >/dev/null 2>&1 && make "$@" >make.log 2>&1
s=$(grep -o "TESTS=[0-9]* PASS=[0-9]* FAIL=[0-9]*" make.log | tail -1)
if [ -z "$s" ]; then echo "NO RESULTS ($*): see verilog/test_spi/make.log"; exit 2; fi
echo "${*:-icarus} : $s"; [[ "$s" == *"FAIL=0" ]]
