from pathlib import Path
import json,csv,statistics
from openpyxl import load_workbook
base=Path(__file__).resolve().parent
def records(name):
    with (base/name).open() as f: return list(csv.DictReader(f))
rows=records('production.csv')
assert len(set((r['well'],r['month']) for r in rows))==len(rows)==311
assert len(set(r['well'] for r in rows))==6
book=load_workbook(base/'Volve-Economics.xlsx',data_only=True).active
for i,r in enumerate(records('annual.csv'),13):
    for j,k in enumerate(['oil','gas','water'],3):
        assert abs(float(r[k])-book.cell(i,j).value)<.01
        assert abs(sum(float(x[k]) for x in rows if x['month'].startswith(r['month']))-float(r[k]))<.01
tests=[r for r in records('backtest.csv') if r['series']=='Volve']
assert len(tests)==80
for key in ['flat','forest','decline']:
    print(key,statistics.mean(abs(float(x['actual'])-float(x[key])) for x in tests))
for path in (base/'PowerBI').rglob('*'):
    if path.is_file(): json.loads(path.read_text())
s=(base/'PetroView-Volve.html').read_text(encoding='utf8')
assert '__DATA__' not in s and 'SYNTHETIC' not in s

# Validate the baseline against independent calendar rates and check exports.
import calendar
import math
from xml.etree import ElementTree

monthly = {}
for r in rows:
    ym = r['month']
    days = calendar.monthrange(*map(int, ym.split('-')))[1]
    monthly[ym] = monthly.get(ym, 0) + float(r['oil']) * 6.28981077 / days
assert len(monthly) == 104
dates = sorted(monthly)
for i, r in enumerate(tests, 24):
    assert r['month'] == dates[i]
    assert math.isclose(float(r['actual']), monthly[dates[i]], abs_tol=1e-6)
    assert math.isclose(float(r['flat']), monthly[dates[i-1]], abs_tol=1e-6)
    assert all(0 <= float(r[k]) < math.inf for k in ['flat', 'forest', 'decline'])
embedded = json.loads(s.split('const data=')[1].split(', $=')[0])
assert len(embedded) == 7
for name, item in embedded.items():
    expected = [[r['month'], *[float(r[k]) for k in ('actual','forest','flat','decline')]]
                for r in records('backtest.csv') if r['series'] == name]
    assert expected == item['test'], name
ElementTree.parse(base/'docs'/'field.svg')
print('Rates, persistence baseline, dashboard predictions and figure verified.')
