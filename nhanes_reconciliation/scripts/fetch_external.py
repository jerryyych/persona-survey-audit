"""Download the public third-party inputs into external/ and verify their SHA-256.

These files are not committed: USDA FNDDS survey-food archives (five releases),
the CDC NHANES 2015-2016 Day 2 individual-foods file, and, with --papers, the
arXiv v1/v2 and ACL PDFs used for the version-provenance check. The checksums
are the ones recorded when the analysis ran (checks/01_log.md, 02_log.md,
03_log.md). Standard library only.

    python scripts/fetch_external.py            # data needed by energy_audit.py
    python scripts/fetch_external.py --papers   # also the paper PDFs
"""

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FDC = "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_{}.zip"

DATA = [
    ("fndds/fdc_2015_2016_csv/FoodData_Central_survey_food_csv_2020-03-31.zip",
     FDC.format("csv_2020-03-31"),
     "9be942b9d181acb62f37ee2f4c259dae642b586b2e4fe29039cfa1847f4d5dd0"),
    ("fndds/2013-2014/FoodData_Central_survey_food_csv_2019-04-02.zip",
     FDC.format("csv_%202019-04-02"),
     "201fbd008a88879e3128bf554658e58e9cd7544ecd896f9f22b9ef51fd24c073"),
    ("fndds/2017-2018/FoodData_Central_survey_food_csv_2020-10-30.zip",
     FDC.format("csv_2020-10-30"),
     "f1392ee1706010da236cd5283b7dc2bdad9140dd7baf0bc6c360051fac606c17"),
    ("fndds/2019-2020/FoodData_Central_survey_food_csv_2022-10-28.zip",
     FDC.format("csv_2022-10-28"),
     "e9a10d13a975bf45087f70306fc6ce1077fe538599843f028329a8b11c37b958"),
    ("fndds/2021-2023/FoodData_Central_survey_food_json_2024-10-31.zip",
     FDC.format("json_2024-10-31"),
     "dfb06ae7ddc397ccd570b91c14b75438ab2ba39f64f22d321f61d4a52a77f3eb"),
    ("nhanes_2015_2016_day2_foods/DR2IFF_I.xpt",
     "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DR2IFF_I.xpt",
     "00c11f34fb2ef383d8c974d71c98edfdb9855aafc5aee7fc33ee3cea55b26ef1"),
]

PAPERS = [
    ("arxiv_v1/2510.11408v1.pdf", "https://arxiv.org/pdf/2510.11408v1",
     "e42580bbbc27849a5af1b40e427e170130a15f172dc81d3c200713fd064a56b2"),
    ("arxiv_v2/2510.11408v2.pdf", "https://arxiv.org/pdf/2510.11408v2",
     "e4e403de3f496a1c7da929e04925caa58705c996a0c24cb81229d91ca1e256e8"),
    ("acl_2026_acl_long_498_pdf/2026.acl-long.498.pdf",
     "https://aclanthology.org/2026.acl-long.498.pdf",
     "4db2eff09adaf6076b7e91b7932c53aa6ee9e9fe617061f2f7e71d82570e7144"),
]


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch(relative, url, expected):
    path = ROOT / "external" / relative
    if path.exists() and sha256(path) == expected:
        print(f"ok       {relative}")
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "survey-audit-fetch/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        path.write_bytes(response.read())
    actual = sha256(path)
    if actual != expected:
        print(f"MISMATCH {relative}\n  expected {expected}\n  got      {actual}", file=sys.stderr)
        return False
    print(f"fetched  {relative}")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--papers", action="store_true", help="also fetch the arXiv and ACL PDFs")
    args = parser.parse_args()
    items = DATA + (PAPERS if args.papers else [])
    results = [fetch(*item) for item in items]
    if not all(results):
        raise SystemExit("Some downloads do not match the recorded checksums; see above.")


if __name__ == "__main__":
    main()
