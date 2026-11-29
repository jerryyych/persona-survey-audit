"""Load the released NHANES caches, participant days, and USDA references."""

import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from nhanes_common import load_prediction_rows

ROOT = Path(__file__).resolve().parents[1]
NHANES = ROOT.parent / "survey-simulations/datasets/nhanes"
CHECKS = ROOT / "checks"
FNDDS_URL = (
    "https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2020-03-31.zip"
)
CDC_URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DR2IFF_I.xpt"
FNDDS = ROOT / "external/fndds/fdc_2015_2016_csv" / FNDDS_URL.rsplit("/", 1)[-1]
FNDDS_DOWNLOADS = {
    "2013-2014": "csv_%202019-04-02",
    "2015-2016": "csv_2020-03-31",
    "2017-2018": "csv_2020-10-30",
    "2019-2020": "csv_2022-10-28",
    "2021-2023": "json_2024-10-31",
}
CDC = ROOT / "external/nhanes_2015_2016_day2_foods" / CDC_URL.rsplit("/", 1)[-1]
MODELS = ("gpt4o-mini", "llama", "mistral", "qwen")
METHODS = {
    "silicon_sampling": "Demo-only",
    "concept_guided": "Persona-guided",
    "ft": "Domain-FT",
    "subpop": "SubPOP-FT",
}
CELLS = [(m, s) for m in MODELS for s in METHODS if m != MODELS[0] or s in list(METHODS)[:2]]
PLAN_MAE = dict(zip(METHODS, (1847.9, 1734.4, 804.9, 3539.0), strict=True))
PAPER = dict(zip(METHODS, (1257.2, 1417.5, 815.0, 920.1), strict=True))
NUTRIENT_IDS = {1008: "energy", 1003: "protein", 1004: "fat", 1005: "carb", 2000: "sugar", 1079: "fiber"}
NUTRIENTS = list(NUTRIENT_IDS.values())


def normalize(descriptions):
    return descriptions.str.casefold().str.split().str.join(" ")


def load_cache(model, method):
    rows = load_prediction_rows(model, method)
    rows["energy"] = pd.to_numeric(rows["energy"], errors="coerce")
    return rows


def load_human(split):
    columns = ["id", "recall_n", "energy", "ingr_descr_eng", "ingr_amount_proc"]
    rows = pd.read_csv(NHANES / "data" / f"human_{split}.csv", usecols=columns)
    rows = rows.dropna(subset=["id"])
    rows["id"] = rows["id"].astype(int)
    assert rows["recall_n"].eq(1 if split == "train" else 2).all()
    assert rows["id"].is_unique, "Expected one record per respondent-day"
    return rows.set_index("id")


def parse_ingredients(human):
    lines = human["ingr_descr_eng"].fillna("").map(str.splitlines).explode().dropna()
    lines = lines[lines.str.strip().ne("")]
    parsed = lines.str.extract(r"^(.+?)\s+([0-9]+(?:\.[0-9]+)?)g\s*$")
    assert parsed.notna().all().all(), "Unexpected released ingredient-line format"
    return pd.DataFrame({"key": normalize(parsed[0]), "grams": parsed[1].astype(float)})


def reference_url(release):
    return FNDDS_URL.rsplit("/", 1)[0] + f"/FoodData_Central_survey_food_{FNDDS_DOWNLOADS[release]}.zip"


def read_reference_csv(archive):
    members = {Path(name).name: name for name in archive.namelist()}
    with archive.open(members["food.csv"]) as source:
        foods = pd.read_csv(source, usecols=["fdc_id", "description", "data_type"])
    with archive.open(members["survey_fndds_food.csv"]) as source:
        codes = pd.read_csv(source, usecols=["fdc_id", "food_code", "start_date", "end_date"])
    with archive.open(members["food_nutrient.csv"]) as source:
        amounts = pd.read_csv(source, usecols=["fdc_id", "nutrient_id", "amount"])
    assert foods["data_type"].eq("survey_fndds_food").all()
    if 1008 not in amounts["nutrient_id"].values:
        # The 2019–2020 CSV uses USDA nutrient numbers in its nutrient_id column.
        with archive.open(members["nutrient.csv"]) as source:
            lookup = pd.read_csv(source, usecols=["id", "nutrient_nbr"]).set_index("id")
        lookup = lookup.loc[list(NUTRIENT_IDS), "nutrient_nbr"]
        amounts["nutrient_id"] = amounts["nutrient_id"].map({nbr: i for i, nbr in lookup.items()})
    amounts = amounts[amounts["nutrient_id"].isin(NUTRIENT_IDS)]
    wide = amounts.pivot(index="fdc_id", columns="nutrient_id", values="amount").rename(columns=NUTRIENT_IDS)
    return foods.merge(codes, on="fdc_id", validate="one_to_one").join(wide, on="fdc_id")


def read_reference_json(archive):
    with archive.open("surveyDownload.json") as source:
        foods = json.load(source)["SurveyFoods"]
    records = []
    for food in foods:
        assert food["dataType"] == "Survey (FNDDS)"
        nutrients = {n["nutrient"]["id"]: n["amount"] for n in food["foodNutrients"]
                     if n["nutrient"]["id"] in NUTRIENT_IDS}
        records.append({
            "fdc_id": food["fdcId"], "food_code": int(food["foodCode"]),
            "description": food["description"], "start_date": food["startDate"], "end_date": food["endDate"],
            **{name: nutrients.get(i, np.nan) for i, name in NUTRIENT_IDS.items()},
        })
    return pd.DataFrame(records)


def load_reference(release="2015-2016"):
    filename = reference_url(release).rsplit("/", 1)[-1].replace("%20", "")
    path = FNDDS if release == "2015-2016" else ROOT / "external/fndds" / release / filename
    with ZipFile(path) as archive:
        reference = read_reference_json(archive) if release == "2021-2023" else read_reference_csv(archive)
    start, end = release.split("-")
    assert pd.to_datetime(reference["start_date"]).eq(f"{start}-01-01").all()
    assert pd.to_datetime(reference["end_date"]).eq(f"{end}-12-31").all()
    reference["key"] = normalize(reference["description"])
    assert reference["key"].is_unique and reference["food_code"].is_unique
    return reference.assign(release=release).sort_values("food_code").reset_index(drop=True)


def load_cdc():
    lines = pd.read_sas(CDC, format="xport")[["SEQN", "DR2ILINE", "DR2IFDCD", "DR2IGRMS", "DR2IKCAL"]]
    lines.columns = ["id", "food_line", "food_code", "grams", "energy"]
    lines["id"] = lines["id"].astype(int)
    assert not lines.duplicated(["id", "food_line"]).any()
    assert np.array_equal(lines["grams"].isna(), lines["energy"].isna())
    return lines
