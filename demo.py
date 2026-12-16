from guard import validate_bulk
res = validate_bulk(open("data/bulk.csv").read(), {"cafebrava.com", "squareup.com"})
for r in res:
    print(f"line {r['line']}  {r['code_id']:9} {r['action']:16} {'; '.join(r['reasons']) or 'looks fine'}")
print(f"\n{sum(r['action'] == 'allow' for r in res)} applied, {sum(r['action'] != 'allow' for r in res)} held or rejected before any printed code changed")
