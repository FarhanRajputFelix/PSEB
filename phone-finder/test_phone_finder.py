"""pytest checks for the phone finder engine. Run: pytest -q"""

import pandas as pd
import pytest

import phone_finder as pf


@pytest.fixture(scope="module")
def raw():
    return pf.load_raw()


@pytest.fixture(scope="module")
def df(raw):
    return pf.clean_phones(raw, pf.load_brands())


def test_raw_data_has_the_two_known_quality_bugs(raw):
    assert raw["rating"].isna().sum() == 1  # Infinix Zero 30
    assert (raw["brand"] != raw["brand"].str.strip()).sum() == 1  # " Samsung "


def test_cleaning_strips_brand_and_adds_usd(df):
    assert (df["brand"] == df["brand"].str.strip()).all()
    assert "Samsung" in set(df["brand"])
    s24 = df[df["model"] == "Samsung Galaxy S24"].iloc[0]
    assert s24["price_usd"] == round(249999 / 280)


def test_brand_merge_keeps_every_phone_and_adds_warranty(raw, df):
    assert len(df) == len(raw)
    assert set(df["official_pta_warranty"]) <= {"Yes", "No", "Unknown"}
    pixel = df[df["model"] == "Google Pixel 8"].iloc[0]
    assert pixel["official_pta_warranty"] == "No"


def test_similar_excludes_target_and_is_sorted(df):
    out = pf.find_similar_phones(df, "Samsung Galaxy S24")
    assert "Samsung Galaxy S24" not in set(out["model"])
    assert len(out) == len(df) - 1
    assert out["match_pct"].is_monotonic_decreasing
    assert out["match_pct"].between(0, 100).all()


def test_lookup_is_case_insensitive_and_unknown_raises(df):
    assert not pf.find_similar_phones(df, "  iphone 15  ").empty
    with pytest.raises(ValueError):
        pf.find_similar_phones(df, "Nokia 3310")


def test_budget_filter_from_the_lab(df):
    similar = pf.find_similar_phones(df, "Samsung Galaxy S24")
    out = pf.apply_filters(similar, max_budget_pkr=190000)
    assert not out.empty
    assert (out["price_pkr"] <= 190000).all()
    assert len(pf.apply_filters(similar, max_budget_pkr=0)) == len(similar)  # 0 = any


def test_brand_and_ram_filters(df):
    similar = pf.find_similar_phones(df, "Samsung Galaxy S24")
    out = pf.apply_filters(similar, brands=["Apple"], min_ram_gb=6)
    assert set(out["brand"]) == {"Apple"}
    assert (out["ram_gb"] >= 6).all()


def test_missing_required_columns_is_reported():
    bad = pd.DataFrame({"model": ["x"], "brand": ["y"]})
    assert "price_pkr" in pf.missing_required_columns(bad)
