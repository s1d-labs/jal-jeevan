# jal-jeevan

Scraper family for the public reports of the Jal Jeevan Mission (JJM) on ejalshakti.gov.in. It runs on the s1d-labs scrape pool.

## Projects

| Project | Task | Queue item | Record |
|---|---|---|---|
| `jal-jeevan-villages` | `villages.py` | one state (34) | one village: district, block, panchayat, village id, households, households with a tap connection |
| `jal-jeevan-districts` | `districts.py` | one state (34) | one district: panchayats, villages, habitations, households, house connections, and the implementing agencies of the state |

## Sources

- Villages: report "State wise PWS and FHTC Coverage" (`JJM/JJMReports/Physical/Rpt_JJM_VillageWisePWSReport.aspx`).
  The task opens the district page of the state, then the list of all villages of each district.
- Districts: report "Agency wise House Connection Details" (`JJM/JJMReports/BasicInformation/rpt_Agencywisehouseconnectiondetails.aspx`).
  The task selects the state, reads the names of its agencies, and reads the district rows for all agencies.

## Limits

- The site answers only from India. The projects use the Indian proxies of the hub (`proxy="IN"`).
- The agency filter of the report has no effect. Each agency gives the total of the state (checked on Tamil Nadu, 2026-12-12).
  The data has no figures for each agency.
- The agency report gives a server error below the district level.
- The public reports do not give a list of schemes. The scheme drill-down does not work, and the scheme profiles need a login.
- The agency report is slow. One request can take 1 to 3 minutes.

## Run

- Install: `pip install -r requirements.txt "scrape-hub-client @ git+https://github.com/s1d-labs/runner@sdk-stable#subdirectory=sdk"`.
- Test the parsers: `python -m pytest tests`.
- Run one state without the hub: `python villages.py --local 3SF6adRVTpM%3d` or `python districts.py --local 1`.
- Check against a local stand-in hub: `scrape-check --items 2`.
