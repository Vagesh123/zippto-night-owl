"""Rebuild the aggregate-only Google Data Studio upload from the public snapshot."""
import base64
from collections import Counter
import csv
import gzip
from itertools import product
import json
from pathlib import Path
import struct

data = json.loads(gzip.decompress(base64.b64decode(Path('results/dashboard.b64').read_bytes())))
groups = {}
for row in data['rows']:
    city, store, week, band, arm, count = row[:6]
    buyers = struct.unpack(f'<{count}H', base64.b64decode(row[-1]))
    # A combined segment needs its own buyer count. Summing store repeat rates
    # would miss customers with one delivery each at two different stores.
    periods = [f'W{week:02}', 'All weeks', 'Launch' if week >= 9 else 'Pre-launch']
    hours = [band, 'All hours'] + (['Day'] if band != '00-04' else [])
    for key in product([city, 'All cities'], periods, hours, [arm, 'Both groups']):
        bucket = groups.setdefault(key, [Counter(), 0, 0, 0, 0])
        bucket[0].update(buyers)
        for i, value in enumerate([count, row[6], row[14], row[15]], 1):
            bucket[i] += value

assert len(groups) == 1860
with open('NightOwl.csv', 'w', newline='', encoding='utf-8') as handle:
    writer = csv.writer(handle)
    writer.writerow(['City','Period','Hours','Assignment','Orders','GMV','AOV',
                     'CM_per_order','Repeat_rate','On_time','Contribution','Buyers'])
    for key, (buyers, n, gmv, cm, on_time) in sorted(groups.items()):
        repeat = sum(v >= 2 for v in buyers.values()) / len(buyers)
        if key == ('All cities','Launch','00-04','Both groups'):
            assert (n, len(buyers), round(cm, 2)) == (29343, 8968, -714893.05)
        writer.writerow([*key, n, round(gmv,2), round(gmv/n,4), round(cm/n,4),
                         round(repeat,7), round(on_time/n,7), round(cm,2), len(buyers)])
