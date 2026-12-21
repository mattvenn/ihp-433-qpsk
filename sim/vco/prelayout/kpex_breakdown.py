# Sum kpex 2.5D report caps by (kind, layers, nets) for ring node a2 and a3
import klayout.rdb as rdb, sys, re, collections
db = rdb.ReportDatabase(''); db.load(sys.argv[1])
acc = collections.defaultdict(float)
def walk(c, path):
    p = path + [c.name()]
    m = re.search(r'([-0-9.eE]+) fF', c.name())
    if m and c.num_sub_categories() == 0 if hasattr(c,'num_sub_categories') else m:
        acc[' | '.join(x for x in p[:-1])] += float(m.group(1))
    for s in c.each_sub_category(): walk(s, p)
for c in db.each_category(): walk(c, [])
net = sys.argv[2]
for k, v in sorted(acc.items()):
    if re.search(r'\b%s\b' % net, k): print(f'{v:7.3f}  {k}')
