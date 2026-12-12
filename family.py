"""What this family scrapes: Jal Jeevan Mission (JJM) public reports on ejalshakti.gov.in.

FAMILY must equal the repo name (s1d-labs/<FAMILY>). Two projects, one queue item per state in each:
- jal-jeevan-villages: every village, with households and household tap connections (task `villages`).
- jal-jeevan-districts: house connections by district, with the implementing agencies of each state (task `districts`).
  The site's agency filter has no effect (each agency gives the state total), so there are no per-agency figures.
The site answers only from India: both projects run through the hub's Indian proxies (proxy="IN").
"""
import json
from pathlib import Path

FAMILY = json.loads((Path(__file__).parent / "scrape.json").read_text())["family"]
TARGET = "ejalshakti.gov.in"
PROBE = f"{FAMILY}:{TARGET}"

# (name, census state code, encrypted state id used in the village report URLs); from JJM/Login.aspx/getStateCode
VILLAGE_STATES = [
    ("Jammu & Kashmir", "01", "oQrNgNEG0QU%3d"),
    ("Himachal Pradesh", "02", "q53ik1Uvpq8%3d"),
    ("Punjab", "03", "zGCCzKJCPyI%3d"),
    ("Uttarakhand", "05", "AKVAH%2bOE2b0%3d"),
    ("Haryana", "06", "qUJ5ydpkqfI%3d"),
    ("Rajasthan", "08", "ZIjku0I2xAg%3d"),
    ("Uttar Pradesh", "09", "au87hMiZiEw%3d"),
    ("Bihar", "10", "54D4FPQZZ7w%3d"),
    ("Sikkim", "11", "aw8zDYBw%2b4k%3d"),
    ("Arunachal Pradesh", "12", "7SNb4K4dTvw%3d"),
    ("Nagaland", "13", "z3FqoRZoQnU%3d"),
    ("Manipur", "14", "7L5cHyAJKPE%3d"),
    ("Mizoram", "15", "6YNPHFhjQs8%3d"),
    ("Tripura", "16", "Y4bIVOVK%2bac%3d"),
    ("Meghalaya", "17", "WK2PifJm4Yg%3d"),
    ("Assam", "18", "6gBYqmXz6xg%3d"),
    ("West Bengal", "19", "glGrUvqHf0I%3d"),
    ("Jharkhand", "20", "GTPCySH1gRo%3d"),
    ("Odisha", "21", "9or6Umv%2bgig%3d"),
    ("Chhattisgarh", "22", "bxzWgbqs56I%3d"),
    ("Madhya Pradesh", "23", "TShh%2fRgOLjs%3d"),
    ("Gujarat", "24", "iWFP35jWW1Y%3d"),
    ("Maharashtra", "27", "fm9ZNcb2C1M%3d"),
    ("Karnataka", "29", "LmYh8%2bZGmQs%3d"),
    ("Goa", "30", "p3%2fWxox47tE%3d"),
    ("Lakshadweep", "31", "59AjHLQoTaI%3d"),
    ("Kerala", "32", "cjfByIE3tXc%3d"),
    ("Tamil Nadu", "33", "TQ1puDzIU4M%3d"),
    ("Puducherry", "34", "GVPz9%2fJaibE%3d"),
    ("A & N Islands", "35", "3SF6adRVTpM%3d"),
    ("Telangana", "36", "AsaOHf13E7g%3d"),
    ("Andhra Pradesh", "37", "cMpX3xtH%2bqA%3d"),
    ("Ladakh", "38", "X33C3Dvo3%2fo%3d"),
    ("D&NH and D&D", "39", "QwXBoOEMUVo%3d"),
]

# (value of the agency report's state dropdown, name); the agency report numbers states its own way
AGENCY_STATES = [
    ("1", "Andaman & Nicobar Islands"),
    ("2", "Andhra Pradesh"),
    ("3", "Arunachal Pradesh"),
    ("4", "Assam"),
    ("5", "Bihar"),
    ("33", "Chhattisgarh"),
    ("7", "Dadra & Nagar Haveli And Daman & Diu"),
    ("10", "Goa"),
    ("11", "Gujarat"),
    ("12", "Haryana"),
    ("13", "Himachal Pradesh"),
    ("14", "Jammu & Kashmir"),
    ("34", "Jharkhand"),
    ("15", "Karnataka"),
    ("16", "Kerala"),
    ("37", "Ladakh"),
    ("19", "Lakshadweep"),
    ("17", "Madhya Pradesh"),
    ("18", "Maharashtra"),
    ("20", "Manipur"),
    ("21", "Meghalaya"),
    ("22", "Mizoram"),
    ("23", "Nagaland"),
    ("24", "Odisha"),
    ("25", "Puducherry"),
    ("26", "Punjab"),
    ("27", "Rajasthan"),
    ("28", "Sikkim"),
    ("29", "Tamil Nadu"),
    ("36", "Telangana"),
    ("30", "Tripura"),
    ("31", "Uttar Pradesh"),
    ("35", "Uttarakhand"),
    ("32", "West Bengal"),
]

PROJECTS = [
    {
        "name": f"{FAMILY}-villages",
        "title": "JJM villages: households and tap connections",
        "task": "villages",
        "target": TARGET,
        "proxy": "IN",
        "threads": 1, "delay_ms": 1000,
        "unit_label": "state", "record_label": "village",
        "expected_records": 590000,
        "items": [{"key": f"state-{code}", "payload": {"st": st, "state": name, "code": code}} for name, code, st in VILLAGE_STATES],
    },
    {
        "name": f"{FAMILY}-districts",
        "title": "JJM house connections by district, with agencies",
        "task": "districts",
        "target": TARGET,
        "proxy": "IN",
        "threads": 1, "delay_ms": 2000,
        "unit_label": "state", "record_label": "district",
        "expected_records": 780,
        "items": [{"key": f"state-{v}", "payload": {"ddstate": v, "state": name}} for v, name in AGENCY_STATES],
    },
]

# health check the hub runs every minute (through an Indian proxy, since it is a .gov.in site); work holds while it fails
PROBES = [{"name": PROBE, "url": "https://ejalshakti.gov.in/JJM/JJMReports/Physical/Rpt_JJM_VillageWisePWSReport.aspx",
           "expect": "State wise PWS and FHTC Coverage", "proxy": "IN"}]
