"""Parsing tests on saved pages (python -m pytest tests). Pages: tests/pages/, saved from ejalshakti.gov.in in 2026-12."""
from pathlib import Path

import jjm

PAGES = Path(__file__).parent / "pages"


def page(name):
    return (PAGES / name).read_text(encoding="utf-8")


def test_districts():
    d = jjm.parse_districts(page("village_districts_an.html"))
    assert [x[0] for x in d] == ["Nicobars", "North And Middle Andaman", "South Andamans"]
    name, target, stats = d[1]
    assert target == "ctl00$CPHPage$rpt$ctl02$lnkCountVillage"
    assert stats["villages"] == 114 and stats["households"] == 24400 and stats["households_with_tap"] == 24400


def test_village_list():
    p = page("village_list_page1.html")
    assert jjm.page_count(p) == 3
    rows = jjm.parse_villages(p)
    assert len(rows) == 50
    vid, d = rows[0]
    assert vid == "608475"
    assert d == {"district": "North And Middle Andaman", "block": "Diglipur", "panchayat": "Diglipur", "village_id": "608475",
                 "village": "Diglipur (rv)", "households": 1071, "households_with_tap": 1071}
    assert len({v for v, _ in rows}) == 50


def test_postback_fields():
    f = jjm.postback(page("village_list_page1.html"), "ctl00$CPHPage$ddPagrno", **{"ctl00$CPHPage$ddPagrno": "0"})
    assert f["__VIEWSTATE"] and "__EVENTVALIDATION" in f
    assert f["__EVENTTARGET"] == "ctl00$CPHPage$ddPagrno" and f["ctl00$CPHPage$ddPagrno"] == "0"


def test_agency():
    p = page("agency_tn_twad.html")
    rows = jjm.parse_agency(p)
    assert len(rows) >= 30
    name, stats = rows[0]
    assert name == "Ariyalur"
    assert stats["panchayats"] == 201 and stats["villages"] == 179 and stats["habitations"] == 710 and stats["households"] == 207503
    assert set(stats) == set(jjm.AGENCY_COLS)
    assert jjm.as_on(p) == "01/04/2026"
    assert ("28", "Tamil Nadu Water Supply and Drainage Board (TWAD Board)") in jjm.options(p, "ddAgency")


def test_error_page():
    assert jjm.is_error_page("https://ejalshakti.gov.in/jjm/Login.aspx?aspxerrorpath=/JJM/x_V.aspx")
    assert not jjm.is_error_page("https://ejalshakti.gov.in/JJM/JJMReports/Physical/rpt_JJM_VillageWisePWSReport_List.aspx?st=1")
