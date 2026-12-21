import klayout.rdb as rdb, sys
db = rdb.ReportDatabase(''); db.load(sys.argv[1])
def walk(c, path):
    p = path + [c.name()]
    full = ' | '.join(p)
    if all(s in full for s in sys.argv[2:]) and c.num_items() > 0:
        for it in db.each_item_per_category(c.rdb_id()):
            vals = [str(v) for v in it.each_value()]
            print(full[-90:], '::', '; '.join(v[:160] for v in vals))
    for s in c.each_sub_category(): walk(s, p)
for c in db.each_category(): walk(c, [])
