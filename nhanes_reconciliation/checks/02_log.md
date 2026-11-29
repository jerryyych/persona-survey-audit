# Brief 02 work log

## 2026-11-29, America/Toronto

- Read the three briefs, inspected the upstream evaluator and simulator, and verified upstream commit `d0926093`. Reproduced the four PLAN baseline MAEs to 0.1 kcal before the audit.
- Used the USDA FoodData Central FNDDS 2015–2016 Survey Foods CSV archive as the scoring reference and CDC's Day 2 individual-foods file to recover observed food-line counts and validate grams. The supplied description strings use rounded ingredient grams. One zero-gram human-milk placeholder appears on each of the 43 blank-energy days.
- The USDA browser fetch recognized the ZIP type. The first shell download with curl returned Windows Schannel error 35. The unauthenticated Python requests succeeded. No packages were installed.
- Used an exact normalized description join and kept missing-reference cache energy. Estimated NNLS densities for an independent cross-check using held-out people. Switched the sparse NNLS solver from trust-region bounded least squares to L-BFGS-B after the former reached its iteration limit.
- Used the original respondent intersections for cell scoring and paired intersections for Persona − Demo. Counted exact duplicate rows and exact repeated food lines in a separate sensitivity. The main density correction preserves the original cache multiplicity.
- The final audit completed all 14 cells and 2,243,710 rows. The output check verified all 14 energy-share totals, the 140 extreme-day rollups from 6,641 component rows, and the 28 decomposition identities. The full test suite passed with 12 tests.

### Commands

```powershell
Get-Content -LiteralPath 'PLAN.md'
Get-Content -LiteralPath 'codex_briefs/00_common.md'
Get-Content -LiteralPath 'codex_briefs/02_energy_audit.md'
$nh = '..\survey-simulations\datasets\nhanes'
Get-Content -Encoding UTF8 -LiteralPath "$nh\simulate.py"
Get-Content -Encoding UTF8 -LiteralPath "$nh\evaluate.py"
git -c 'safe.directory=<workspace>/survey-simulations' -C '..\survey-simulations' rev-parse --short=8 HEAD
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
$dest = 'external\fndds\fdc_2015_2016_csv'
New-Item -ItemType Directory -Force -Path $dest | Out-Null
curl.exe --fail --location --silent --show-error --output "$dest\FoodData_Central_survey_food_csv_2020-03-31.zip" 'https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2020-03-31.zip'

@'
from pathlib import Path
import hashlib
import requests
from zipfile import ZipFile
url='https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2020-03-31.zip'
p=Path('external/fndds/fdc_2015_2016_csv')/url.rsplit('/',1)[-1]
r=requests.get(url,timeout=45)
r.raise_for_status()
p.write_bytes(r.content)
print(p,len(r.content),hashlib.sha256(r.content).hexdigest())
with ZipFile(p) as z:
    for name in z.namelist():
        print(name)
        if name.rsplit('/',1)[-1] in ('food.csv','survey_fndds_food.csv','food_nutrient.csv','nutrient.csv'):
            with z.open(name) as f:
                for _ in range(3):
                    print(f.readline().decode('utf-8-sig').rstrip())
'@ | .venv/Scripts/python -IB -

@'
from pathlib import Path
import hashlib
import requests
import pandas as pd
url='https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DR2IFF_I.xpt'
p=Path('external/nhanes_2015_2016_day2_foods/DR2IFF_I.xpt')
p.parent.mkdir(parents=True,exist_ok=True)
with requests.get(url,timeout=45,stream=True) as r:
    r.raise_for_status()
    digest=hashlib.sha256()
    with p.open('wb') as f:
        for chunk in r.iter_content(chunk_size=1024*1024):
            f.write(chunk)
            digest.update(chunk)
print(p,p.stat().st_size,digest.hexdigest())
data=pd.read_sas(p,format='xport')
print(data.shape,data[['SEQN','DR2ILINE','DR2IGRMS','DR2IKCAL']].isna().sum().to_dict())
'@ | .venv/Scripts/python -IB -

.venv/Scripts/python -IB scripts/energy_audit.py
.venv/Scripts/python -B -m pytest -q tests/test_02_energy_audit.py
$env:OPENBLAS_NUM_THREADS='1'
.venv/Scripts/python scripts/energy_audit.py
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_ADDOPTS='-p no:cacheprovider'
.venv/Scripts/python -m pytest -q tests
```

Final output verification and report render

```powershell
@'
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
sys.path.insert(0,'scripts')
from energy_report import render_report
p=Path('checks')
r=json.loads((p/'02_results.json').read_text(encoding='utf-8'))
d=pd.read_csv(p/'02_density_table.csv')
days=pd.read_csv(p/'02_extremes.csv')
rows=pd.read_csv(p/'02_extreme_rows.csv')
assert len(r['cells'])==14 and len(days)==140 and days.groupby('cell').size().eq(10).all()
assert len(d)==r['density']['raw_descriptions'] and d['rows'].sum()==r['density']['rows']
assert d['density_mismatch'].sum()==r['density']['flagged_descriptions']
assert np.allclose(d.filter(like='pred_energy_share_').sum(),1)
rollup=rows.groupby(['cell','id','rank'])[['energy','corrected_kcal']].sum()
expected=days.set_index(['cell','id','rank']).loc[rollup.index,['cache','corrected']]
assert np.allclose(rollup,expected,rtol=1e-12,atol=1e-9)
for c in r['cells'].values():
    for s in ('original','corrected'):
        factors=c[f'{s}_decomposition']['factors']
        assert np.isclose(sum(x['contribution_kcal'] for x in factors.values()),c[s]['signed_error'],rtol=1e-12,atol=1e-9)
assert len(r['top30_mismatches_by_abs_energy_impact'])==30
report=render_report(r,rows)
assert [line[0] for line in report.splitlines()[2:7]]==list('12345')
(p/'02_energy_audit.md').write_text(report,encoding='utf-8')
print(f"Verified 14 cells, density shares, 140 extreme-day rollups ({len(rows):,} rows), and 28 decompositions.")
'@ | .venv/Scripts/python -IB -
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_ADDOPTS='-p no:cacheprovider'
$env:OPENBLAS_NUM_THREADS='1'
.venv/Scripts/python -m pytest -q tests
```

Read-only inline probes invoked with the same `.venv/Scripts/python -IB -` entry point checked baseline MAEs, cache schemas, human ingredient parsing, reference fields, Day 2 gram agreement, extreme food rows, blank-day placeholders, and NNLS numerical tolerance. The audit command runs its data loading in isolated Python.

The initial baseline command was

```powershell
@'
from pathlib import Path
import pandas as pd
nh = Path('../survey-simulations/datasets/nhanes')
methods = ['silicon_sampling','concept_guided','ft','subpop']
expected=[1847.9,1734.4,804.9,3539.0]
human=pd.read_csv(nh/'data/human_test.csv',usecols=['id','energy']).dropna(subset=['id']).groupby('id').energy.sum()
for m, target in zip(methods,expected):
    maes=[]
    for p in sorted((nh/'outputs/simulated_data').glob(f'*/{m}.csv')):
        pred=pd.read_csv(p,usecols=['id','energy']).groupby('id').energy.sum()
        df=pd.concat([human,pred],axis=1,join='inner')
        maes.append((df.iloc[:,0]-df.iloc[:,1]).abs().mean())
    value=sum(maes)/len(maes)
    print(m, [round(x,1) for x in maes], round(value,1))
    assert abs(value-target)<0.1
print('theta',human.mean(),'n',len(human))
'@ | .venv/Scripts/python -IB -
```

| Download | Bytes | SHA-256 |
| --- | ---: | --- |
| FNDDS Survey Foods CSV ZIP | 5,237,138 | `9be942b9d181acb62f37ee2f4c259dae642b586b2e4fe29039cfa1847f4d5dd0` |
| CDC DR2IFF_I XPT | 67,669,440 | `00c11f34fb2ef383d8c974d71c98edfdb9855aafc5aee7fc33ee3cea55b26ef1` |
