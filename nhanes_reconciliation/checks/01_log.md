# Brief 01 log | 2026-11-29 (America/Toronto)

- Read `PLAN.md`, `codex_briefs/00_common.md` and `codex_briefs/01_spec_search.md` first. Confirmed upstream checkout `d0926093b57b373760679c4b6d7ef01d4447c387`.
- Asserted the four released-cache macro MAEs before proceeding with the grid. Verified Day 1 against the `recall_n` column and checked that its two files are byte-identical. All Day-1 grid targets use the Day-2 test cohort.
- Implemented cache loading, fingerprinting and a deterministic factorial search. Used one model subset and one convention per search row, with the available methods in each model. Counted GPT-only runs as prompting evaluations. Used a cell's paired human mean and the full-cohort mean as separate fingerprint denominators. Tested 13 predefined row and respondent-set variants per PLAN-flagged cell.
- Downloaded the two arXiv versions, the abstract history and the ACL entry and PDF by unauthenticated GET. Extracted the downloaded PDFs with isolated pypdf. The ACL file layout extraction omitted most text, so used pypdf's plain mode. Checked table layout with Windows PDF rendering after the available `pdftoppm` failed because its MiKTeX installation was unconfigured. Removed the temporary page renders.
- Compared the cache fingerprint against the saved upstream evaluator output. Recorded publication carryover and the limits of what the public record establishes in `01_provenance.md`.
- Evaluated 758,016 specifications. Streamed the result back to verify every row's residuals, sample counts, and match totals. Scanned the same rows to add reversal counts by target and summation, then regenerated the Markdown report from the verified results. The search script writes those counts on a fresh run.
- The first pytest runs displayed all passing test markers and stalled before printing their summaries. Reran the full suite with pytest's cache provider disabled and got a clean exit with 12 passing tests.

## Exact analysis and test commands

Commands were run from the reconciliation workspace in PowerShell. `Remove-Item Env:VIRTUAL_ENV` is PowerShell's equivalent of `unset VIRTUAL_ENV`.

```powershell
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
& .venv/Scripts/python -I -B scripts/spec_search.py
& .venv/Scripts/python -m pytest -q tests/test_01_nhanes_common.py tests/test_01_spec_search.py
& .venv/Scripts/python -m pytest -q tests
$env:PYTEST_ADDOPTS='-p no:cacheprovider'
& .venv/Scripts/python -m pytest -q tests
```

The upstream source and history checks used a command-local Git ownership override:

```powershell
Get-Content -LiteralPath 'codex_briefs/01_spec_search.md' -Raw -Encoding utf8
Get-Content -LiteralPath 'codex_briefs/00_common.md' -Raw -Encoding utf8
Get-Content -LiteralPath 'PLAN.md' -Raw -Encoding utf8
$up = '..\survey-simulations'
git -c 'safe.directory=<workspace>/survey-simulations' -C $up rev-parse HEAD
git -c 'safe.directory=<workspace>/survey-simulations' -C $up log --all --oneline -12
git -c 'safe.directory=<workspace>/survey-simulations' -C $up log --all --oneline -- datasets/nhanes/outputs/results/results.json datasets/nhanes/outputs/simulated_data
rg -n -i 'mean.absolute.error|\bmae\b|1257\.2|1417\.5' $up -g '*.py' -g '*.md' -g '!**/data/**' -g '!**/outputs/**'
```

## Exact initial baseline and recall checks

```powershell
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
@'
from pathlib import Path
import numpy as np
import pandas as pd
root = Path('../survey-simulations/datasets/nhanes')
h = pd.read_csv(root/'data/human_test.csv').dropna(subset=['id']).groupby('id').energy.sum()
for m, expected in zip(('silicon_sampling','concept_guided','ft','subpop'), (1847.9,1734.4,804.9,3539.0)):
    per_model = []
    for file in sorted((root/'outputs/simulated_data').glob(f'*/{m}.csv')):
        if file.parent.name not in ('gpt4o-mini','llama','mistral','qwen'):
            continue
        p = pd.read_csv(file).assign(energy=lambda x: pd.to_numeric(x.energy, errors='coerce')).groupby('id').energy.sum()
        joined = pd.concat([h.rename('h'),p.rename('p')], axis=1, join='inner')
        ae = (joined.h-joined.p).abs().mean()
        per_model.append(ae)
        print(m,file.parent.name,len(joined),round(ae,4))
    actual = np.mean(per_model)
    assert abs(actual-expected) <= .1, (m, actual, expected)
    print('macro',actual)
'@ | & .venv/Scripts/python -I -
@'
from pathlib import Path
import pandas as pd
root=Path('../survey-simulations/datasets/nhanes')
paths=['data/human_test.csv','data/human_train.csv','outputs/simulated_data/baseline/prev_day.csv']
frames=[pd.read_csv(root/p,usecols=['id','recall_n','energy']) for p in paths]
for path,f in zip(paths,frames):
    print(path,len(f),f.id.nunique(),f.recall_n.value_counts(dropna=False).to_dict(), f.energy.isna().sum(),f.energy.eq(0).sum(),len(set(f.id)&set(frames[0].id)),f.energy.mean())
print('byte equality', (root/paths[1]).read_bytes()==(root/paths[2]).read_bytes())
print('rows equal',frames[1].equals(frames[2]))
p=pd.read_csv(root/'outputs/simulated_data/mistral/subpop.csv')
blocks=p[['id','food_idx']].ne(p[['id','food_idx']].shift()).any(axis=1)
runs=p.loc[blocks,['id','food_idx']]
print('rows',len(p),'ids',p.id.nunique(),'exact extras',p.duplicated().sum(),'key extras',p.duplicated(['id','food_idx','matched_desc']).sum(),'id blocks',p.id.ne(p.id.shift()).sum(),'food blocks',len(runs),'repeat food block ids',runs.loc[runs.duplicated(),'id'].nunique())
starts=p[p.id.ne(p.id.shift())]
print('distribution of id block counts',starts.groupby('id').size().value_counts().sort_index().to_dict())
print('block boundaries',starts.index[starts.id.eq(p.id.iloc[0])].tolist())
print('food index backtracks', (p.id.eq(p.id.shift()) & p.food_idx.lt(p.food_idx.shift())).sum())
print('rows per id', p.groupby('id').size().describe().to_dict())
'@ | & .venv/Scripts/python -I -
```

## Exact public downloads and text extraction

```powershell
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
@'
from hashlib import sha256
from pathlib import Path
import requests
from pypdf import PdfReader
items = [('arxiv_2510.11408_history', 'abstract.html', 'https://arxiv.org/abs/2510.11408'),
         ('arxiv_v1', '2510.11408v1.pdf', 'https://arxiv.org/pdf/2510.11408v1'),
         ('arxiv_v2', '2510.11408v2.pdf', 'https://arxiv.org/pdf/2510.11408v2'),
         ('acl_2026_acl_long_498', 'entry.html', 'https://aclanthology.org/2026.acl-long.498/')]
for folder, name, url in items:
    directory = Path('external') / folder
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    if name.endswith('.pdf'):
        assert response.content.startswith(b'%PDF-')
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_bytes(response.content)
    print(response.url, len(response.content), sha256(response.content).hexdigest())
pdfs = [Path('external') / folder / name for folder, name, _ in items if name.endswith('.pdf')]
pdfs.append(Path('../2026.acl-long.498.pdf'))
for pdf in pdfs:
    reader = PdfReader(pdf)
    out = (Path('external/acl_2026_acl_long_498') if pdf.parent == Path('..') else pdf.parent) / 'layout.txt'
    out.write_text(''.join(f'\n===== PDF page {i} =====\n{p.extract_text(extraction_mode="layout")}\n' for i, p in enumerate(reader.pages, 1)), encoding='utf-8')
    print(pdf, len(reader.pages), sha256(pdf.read_bytes()).hexdigest())
'@ | & .venv/Scripts/python -I -
@'
from hashlib import sha256
from pathlib import Path
import requests
from pypdf import PdfReader
folder = Path('external/acl_2026_acl_long_498_pdf')
url = 'https://aclanthology.org/2026.acl-long.498.pdf'
response = requests.get(url, timeout=30)
response.raise_for_status()
assert response.content.startswith(b'%PDF-')
folder.mkdir(parents=True, exist_ok=True)
pdf = folder/'2026.acl-long.498.pdf'
pdf.write_bytes(response.content)
for source, out in [(pdf, folder/'layout.txt'),(Path('../2026.acl-long.498.pdf'),Path('external/acl_2026_acl_long_498/plain.txt'))]:
    reader = PdfReader(source)
    mode = 'layout' if source == pdf else 'plain'
    out.write_text(''.join(f'\n===== PDF page {i} =====\n{p.extract_text(extraction_mode=mode)}\n' for i, p in enumerate(reader.pages, 1)), encoding='utf-8')
    print(source, len(reader.pages), sha256(source.read_bytes()).hexdigest(), out.stat().st_size)
'@ | & .venv/Scripts/python -I -
Remove-Item -LiteralPath 'external/acl_2026_acl_long_498/layout.txt','external/acl_2026_acl_long_498_pdf/layout.txt'
Move-Item -LiteralPath 'external/acl_2026_acl_long_498/plain.txt' -Destination 'external/acl_2026_acl_long_498_pdf/plain.txt'
```

## Exact reversal tally and report refresh

```powershell
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
$env:PYTHONUTF8='1'
@'
from collections import Counter
import json
from pathlib import Path
import runpy
import pandas as pd
checks = Path('checks')
spec = runpy.run_path('scripts/spec_search.py')
with (checks/'01_results.json').open('r+b') as f:
    prefix = []
    while (line := f.readline()).rstrip() != b'"specifications":[':
        assert line
        prefix.append(line)
    inputs = json.loads(b''.join(prefix).rstrip().removesuffix(b',') + b'}')['inputs']
    macro = inputs['aggregation'].index(['macro', ['gpt4o-mini','llama','mistral','qwen']])
    by_sum, by_target = Counter(), Counter()
    while (line := f.readline()).rstrip() != b'],':
        assert line
        row = json.loads(line.rstrip().removesuffix(b','))
        if row[1] == macro and row[6] == 0 and row[7][1] > row[7][0]:
            by_sum[inputs['summation'][row[4]]] += 1
            by_target[inputs['target'][row[2]]] += 1
    offset = f.tell()
    summary = json.loads(b'{' + f.read())['summary']
    ranking = summary['all_model_macro_ranking']
    assert sum(by_sum.values()) == sum(by_target.values()) == sum(ranking['persona_gt_demo_count_by_outlier_rule'].values())
    updated = {}
    for key, value in ranking.items():
        if key == 'no_outlier_reversals':
            updated['persona_gt_demo_count_by_summation'] = dict(by_sum)
            updated['persona_gt_demo_count_by_target'] = dict(by_target)
        updated[key] = value
    summary['all_model_macro_ranking'] = updated
    f.seek(offset)
    rendered = '"summary":' + json.dumps(summary, indent=2, allow_nan=False) + '\n}\n'
    f.write(rendered.replace('\n','\r\n').encode('utf-8'))
    f.truncate()
table = pd.read_csv(checks/'01_fingerprint.csv')
records = {(r['model'],r['method']): r for r in table.to_dict('records')}
spec['write_report'](checks/'01_spec_search.md',inputs,summary,records)
print(dict(by_sum), dict(by_target))
'@ | & .venv/Scripts/python -I -B -
```
