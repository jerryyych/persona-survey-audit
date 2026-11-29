# Brief 03 work log

## 2026-11-29, America/Toronto

- Read Brief 03, the common rules, PLAN, and the previous energy audit before changing files. Read Brief 02, its scripts and tests, the completed Brief 01 loaders and provenance, and the upstream simulator. The read-only upstream commit is `d0926093`.
- USDA FoodData Central lists five standalone FNDDS survey-food releases. Reused the existing 2015–2016 archive and downloaded the other four into separate folders. Windows curl returned Schannel error 35 for all four URLs. Python requests downloaded all four successfully. The audit reads the archives in isolated Python and installs zero packages.
- Reproduced the four PLAN macro MAEs to 0.1 kcal before the reference audit. Selected the release with the most normalized exact names, checked the cached rounding intervals for all five releases, and used that coverage ranking for fallback precedence. Used an older exact density for `Milk, human` because the best release omits its nutrients. The coverage report documents the resulting uncertainty.
- Scored the same respondents under the historical reference, exact fallback reference, and fuzzy sensitivity. Kept signed component grams and the original row multiplicity in all three main scoring runs. Held the CDC and NNLS validation to the time-matched 2015–2016 reference.
- Hand-reviewed the seed-0 sample of 40 fuzzy matches with energy-relevant qualifiers as the acceptance criterion. The labeled CSV records all 40 individual name-level decisions and reasons.
- Brief 03 updates PLAN H6's 2015–2016 scoring choice for this round. The earlier count of 2,454 historical exact matches refers to recorded spellings. The normalized count is 2,434. Brief 01 separately documents the evaluator's denominator and the 0.2167 percentage-point Table 2 versus ACL Table 8 SubPOP discrepancy, which slightly exceeds PLAN's stated 0.2 pp tolerance.
- PLAN's energy examples are release-dependent. FNDDS 2021–2023 gives 61 kcal/100 g for raw apple, versus 52 in 2015–2016 and 160 in the cache. Unroasted almonds match the 2021–2023 value of 626 kcal/100 g. The 579 value is from 2015–2016.

### Commands

Initial reads and upstream check

```powershell
Get-Content -LiteralPath 'codex_briefs/03_fix_reference_coverage.md','codex_briefs/00_common.md','PLAN.md','checks/02_energy_audit.md'
git status --short
rg --files -g AGENTS.md -g '!data/**'
rg --files scripts tests external
Get-Content -Encoding UTF8 -LiteralPath 'codex_briefs/02_energy_audit.md'
Get-Content -Encoding UTF8 scripts/nhanes_common.py
git -c 'safe.directory=<workspace>/survey-simulations' -C '../survey-simulations' rev-parse --short=8 HEAD
rg -n 'items.json|fndds' '..\survey-simulations\datasets\nhanes' -g '*.py' -g '*.md'
$p='..\survey-simulations\datasets\nhanes\simulate.py'; (Get-Content -Encoding UTF8 -LiteralPath $p)[142..185]
```

`git status` reported that the reconciliation workspace has no Git repository. The USDA download index was checked in the browser and with the following read-only query.

```powershell
$env:PYTHONUTF8='1'; .venv/Scripts/python -I -c "import requests, re; t=requests.get('https://fdc.nal.usda.gov/download-datasets/', timeout=25).text; print(*sorted(set(re.findall(r'[^\x22\x27<>\s]+survey[^\x22\x27<>\s]+\.zip',t))),sep=chr(10))"
```

For each of the four pairs below, the directory and curl command ran first. The curl exit code was 35 each time. The isolated Python command then ran successfully.

| Release | Archive suffix in URL | Local suffix |
| --- | --- | --- |
| 2013-2014 | `csv_%202019-04-02` | `csv_2019-04-02` |
| 2017-2018 | `csv_2020-10-30` | `csv_2020-10-30` |
| 2019-2020 | `csv_2022-10-28` | `csv_2022-10-28` |
| 2021-2023 | `json_2024-10-31` | `json_2024-10-31` |

```powershell
$dir = 'external/fndds/<release>'
New-Item -ItemType Directory -Force -Path $dir | Out-Null
curl.exe --fail --location --retry 2 --silent --show-error "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_<archive suffix>.zip" --output "$dir/FoodData_Central_survey_food_<local suffix>.zip"
$env:PYTHONUTF8='1'; .venv/Scripts/python -I -c "from pathlib import Path; from zipfile import ZipFile; import requests; r=requests.get('https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_<archive suffix>.zip', timeout=60); r.raise_for_status(); p=Path('external/fndds/<release>/FoodData_Central_survey_food_<local suffix>.zip'); p.write_bytes(r.content); print(p, p.stat().st_size, ZipFile(p).namelist()[:15])"
.venv/Scripts/python -IB -c "from pathlib import Path; import hashlib; [print(p, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(Path('external/fndds').rglob('*.zip'))]"
```

Python archive probes read `surveyDownload.json`, `food_nutrient.csv` and `nutrient.csv` under `-I`. The initial 2019–2020 probe exposed the nutrient-number schema. An initial PowerShell `Get-FileHash` invocation was unavailable, so the hash command used Python.

Seeded sample generation before adding the manual labels

```powershell
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
@'
import sys
sys.path.insert(0, 'scripts')
from energy_common import FNDDS_DOWNLOADS, load_reference, CHECKS
from energy_reference import *
for release in FNDDS_DOWNLOADS:
    r=load_reference(release)
    print(release, len(r), r[['energy','protein','fat','carb','sugar','fiber']].isna().sum().to_dict(), flush=True)
d=pd.read_csv(CHECKS/'02_density_table.csv').rename(columns={'pred_energy_kcal':'energy'})
refs={r:load_reference(r) for r in FNDDS_DOWNLOADS}
results=reference_coverage(d, refs, d['energy_per100_profile'], d['energy_per100_profile'])
print({r:x['exact'] for r,x in results['releases'].items()},flush=True)
best=results['order'][0]
names, _=exact_reference(refs,results['order'])
matches=fuzzy_reference(set(d['key'])-set(names.index),refs[best])
print('Fuzzy',len(matches),flush=True)
matches.set_index('key').loc[fuzzy_sample(matches),['description','fuzzy_score']].to_csv(CHECKS/'03_fuzzy_review.csv',encoding='utf-8')
'@ | .venv/Scripts/python -IB -
```

Added the `accepted` and `reason` columns with a CSV writer under `.venv/Scripts/python -IB -`. Sample row indices 4, 23, 24, 25, 29, 33 and 34 were rejected. The other 33 were accepted. An initial note-count assertion caught one missing reason before the CSV was written. Added the reason and reran.

Audit entry point and test suite

```powershell
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
$env:OPENBLAS_NUM_THREADS='1'
.venv/Scripts/python -IB scripts/energy_audit.py
$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTEST_ADDOPTS='-p no:cacheprovider'
.venv/Scripts/python -m pytest -q tests
```

An initial in-process smoke run called the same `build_results()` via `.venv/Scripts/python -IB -`, writing the JSON and CSVs before the Markdown renderer was connected. The entry point regenerates those artifacts and both reports.

### Archive checksums

| Release | Bytes | SHA-256 |
| --- | ---: | --- |
| 2013–2014 | 5,024,813 | `201fbd008a88879e3128bf554658e58e9cd7544ecd896f9f22b9ef51fd24c073` |
| 2015–2016 | 5,237,138 | `9be942b9d181acb62f37ee2f4c259dae642b586b2e4fe29039cfa1847f4d5dd0` |
| 2017–2018 | 4,906,529 | `f1392ee1706010da236cd5283b7dc2bdad9140dd7baf0bc6c360051fac606c17` |
| 2019–2020 | 4,427,502 | `e9a10d13a975bf45087f70306fc6ce1077fe538599843f028329a8b11c37b958` |
| 2021–2023 | 3,835,292 | `dfb06ae7ddc397ccd570b91c14b75438ab2ba39f64f22d321f61d4a52a77f3eb` |

### Output verification

The full audit entry point exited successfully after scoring all three scenarios across 14 cells and 2,243,710 rows. Rendered the in-process smoke-run outputs while the full run was underway, then reran the renderer on the full-run outputs to pick up the final report wording.

```powershell
$env:PYTHONUTF8='1'
@'
import json
import sys
import pandas as pd
from pathlib import Path
sys.path.insert(0,'scripts')
from energy_report import render_report, render_coverage_report
p=Path('checks')
r=json.loads((p/'02_results.json').read_text(encoding='utf-8'))
rows=pd.read_csv(p/'02_extreme_rows.csv')
(p/'02_energy_audit.md').write_text(render_report(r,rows),encoding='utf-8')
(p/'03_reference_coverage.md').write_text(render_coverage_report(r),encoding='utf-8')
print('Rendered both reports.')
'@ | .venv/Scripts/python -IB -
```

Verified the reports against the JSON and CSVs and checked the historical MAEs, all three mismatch rankings, the name-class partitions, the 84 decomposition calculations, and the 140 extreme-day rollups from 6,641 food rows.

```powershell
$env:PYTHONUTF8='1'
@'
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,'scripts')
from energy_report import render_report, render_coverage_report
p=Path('checks')
r=json.loads((p/'02_results.json').read_text(encoding='utf-8'))
d=pd.read_csv(p/'02_density_table.csv')
days=pd.read_csv(p/'02_extremes.csv')
rows=pd.read_csv(p/'02_extreme_rows.csv')
assert len(r['cells'])==14 and len(days)==140 and days.groupby('cell').size().eq(10).all()
assert len(d)==10365 and d.rows.sum()==2243710 and d.key.nunique()==10267
assert d.density_mismatch.sum()==r['density']['flagged_descriptions']
assert np.allclose(d.filter(like='pred_energy_share_').sum(),1)
rollup=rows.groupby(['cell','id','rank'])[['energy','corrected_kcal']].sum()
expected=days.set_index(['cell','id','rank']).loc[rollup.index,['cache','corrected']]
assert np.allclose(rollup,expected,rtol=1e-12,atol=1e-9)
for scenario in (r,*r['comparisons'].values()):
    assert len(scenario['top30_mismatches_by_abs_energy_impact'])==30
    for cell in scenario['cells'].values():
        for s in ('original','corrected'):
            terms=cell[f'{s}_decomposition']['factors']
            assert np.isclose(sum(t['contribution_kcal'] for t in terms.values()),cell[s]['signed_error'],atol=1e-9)
c=r['coverage']
assert c['order'][0]=='2021-2023'
assert d.groupby('name_class')['rows'].sum().to_dict()=={k:v['rows'] for k,v in c['classes'].items()}
assert sum(v['descriptions'] for v in c['classes'].values())==c['totals']['descriptions']
for cell in c['cells'].values():
    for metric,v in cell['totals'].items():
        assert np.isclose(sum(row[metric] for row in cell['classes'].values()),v)
assert c['fuzzy']['review_correct']==33 and c['fuzzy']['review_n']==40
expected_methods=(1783.2,1738.7,796.6,3355.1)
observed=[v['corrected']['mae'] for v in r['comparisons']['historical']['macro'].values()]
assert np.allclose(expected_methods,observed,rtol=0,atol=0.05)
for file, rendered in [('02_energy_audit.md',render_report(r,rows)),('03_reference_coverage.md',render_coverage_report(r))]:
    assert (p/file).read_text(encoding='utf-8')==rendered
assert [line[0] for line in (p/'02_energy_audit.md').read_text(encoding='utf-8').splitlines()[2:7]]==list('12345')
print(f'Verified 14 cells, 84 decompositions, three mismatch rankings and 140 extreme-day totals from {len(rows):,} rows.')
'@ | .venv/Scripts/python -IB -
```

The full test suite passed with 15 tests.
