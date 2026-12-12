"""Recount the in-tree active_ongoing extract. No network or packages needed."""

import csv
import gzip
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / '2026-12-11-low-registration-fork'


def rows(name):
    with gzip.open(DATA / (name + '.csv.gz'), 'rt') as f:
        yield from csv.DictReader(f)


assert json.loads((DATA / 'meta.json').read_text())['slot'] == 15_844_256
with (HERE / 'runtime.csv').open() as f:
    pins = {r['id']: r for r in csv.DictReader(f)}
entities = {r['entity_id']: r['key'] for r in rows('entities')}
classes = {r['entity_id']: r for r in rows('code_classes')}
samples = {pins[name + '0']['address'][2:]: name for name in
           ('Vault', 'Pod', 'SW', 'Mini', 'Mega', 'Kiln', 'LC', 'Mantle', 'ES', 'Stader')}
families = {pins[name + '0']['runtime_sha256'][:8]: name for name in ('Pod', 'Mini', 'Mega', 'Stader')}
totals = Counter()


def add(group, prefix, eth):
    totals[group, 'count'] += 1
    totals[group, 'eth'] += eth
    totals[group, 'n' + prefix] += 1
    totals[group, 'eth' + prefix] += eth


for v in rows('validators'):
    if v['exiting'] == '1':
        continue
    i = v['entity_id']
    prefix, eth = v['prefix'], int(v['effective_balance_eth'])
    add('all', prefix, eth)
    add(classes[i]['class'], prefix, eth)
    if entities[i] in samples:
        name = samples[entities[i]]
        assert pins[name + '0']['runtime_sha256'][:8] == classes[i]['family']
        add(name, prefix, eth)
    if classes[i]['family'] in families:
        add(families[classes[i]['family']] + '-like', prefix, eth)

print('group count ETH n0 eth0 n1 eth1 n2 eth2')
for group in sorted({g for g, field in totals}):
    print(group, *(totals[group, field] for field in 'count eth n0 eth0 n1 eth1 n2 eth2'.split()))
for group in ('all', 'Vault'):
    switches = totals[group, 'n1']
    registrations = switches + totals[group, 'n2']
    print(group, 'switch days (max, target):', round(switches / 14400, 2),
          round(switches / 7200, 2), 'registration payload floor:', (registrations + 1023) // 1024)
