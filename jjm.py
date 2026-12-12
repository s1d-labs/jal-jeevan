"""Shared code for the jal-jeevan family: ASP.NET WebForms helpers and pure parsers for ejalshakti.gov.in JJM reports.

The public JJM reports (https://ejalshakti.gov.in/JJM/JJMReports/...) are WebForms pages. A drill-down is a postback: POST the
page's hidden fields (__VIEWSTATE, __EVENTVALIDATION, ...) plus the current <select> values with __EVENTTARGET set to the link's
control name. The server answers with the next page (often after a redirect to a URL with encrypted ids).
"""
import html
import re

BASE = "https://ejalshakti.gov.in"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36 (s1d-labs scraper)"

VILLAGE_D = BASE + "/JJM/JJMReports/Physical/Rpt_JJM_VillageWisePWSReport_D.aspx"
AGENCY = BASE + "/JJM/JJMReports/BasicInformation/rpt_Agencywisehouseconnectiondetails.aspx"
CATEGORY_ALL = "3SF6adRVTpM%3d"        # "All Districts" in the village report's category filter (encrypted id)


# ---------- WebForms ----------

def form_fields(page):
    """Hidden inputs and the selected value of every <select>: what the browser posts back."""
    d = {}
    for m in re.finditer(r'<input\b[^>]*>', page):
        tag = m.group(0)
        if 'type="hidden"' not in tag:
            continue
        n = re.search(r'name="([^"]+)"', tag)
        v = re.search(r'value="([^"]*)"', tag)
        if n:
            d[html.unescape(n.group(1))] = html.unescape(v.group(1)) if v else ""
    for m in re.finditer(r'<select[^>]*name="([^"]+)"[^>]*>(.*?)</select>', page, re.S):
        sel = re.search(r'<option[^>]*selected="selected"[^>]*value="([^"]*)"', m.group(2)) \
            or re.search(r'<option[^>]*value="([^"]*)"', m.group(2))
        d[html.unescape(m.group(1))] = html.unescape(sel.group(1)) if sel else ""
    return d


def postback(page, target="", **values):
    """Form data for a postback from `page` to control `target`, with some fields changed."""
    d = form_fields(page)
    d["__EVENTTARGET"] = target
    d["__EVENTARGUMENT"] = ""
    d.update(values)
    return d


def options(page, select_suffix):
    """[(value, text)] of the <select> whose name ends with `select_suffix`."""
    m = re.search(r'<select[^>]*name="[^"]*' + re.escape(select_suffix) + r'"[^>]*>(.*?)</select>', page, re.S)
    if not m:
        return []
    return [(html.unescape(v), clean(t)) for v, t in re.findall(r'<option[^>]*value="([^"]*)"[^>]*>([^<]*)', m.group(1))]


def links(page, suffix):
    """Postback targets (control names) of the report table's links ending with `suffix`, in page order."""
    out = []
    for t in re.findall(r"__doPostBack\(&#39;([^&]+)&#39;", page):
        if t.endswith("$" + suffix) and t not in out:
            out.append(t)
    return out


def is_error_page(url):
    return "aspxerrorpath" in (url or "") or "/login.aspx" in (url or "").lower()


# ---------- parsing ----------

def clean(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def raw_rows(page):
    """Raw <tr> html of the report table: the first <table> after the content placeholder."""
    i = page.find("<table", page.find("CPHPage"))
    if i < 0:
        return []
    return re.findall(r"<tr.*?</tr>", page[i:page.find("</table>", i)], re.S)


def cells(tr):
    return [clean(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", tr, re.S)]


def table_rows(page):
    """Rows (lists of cell texts) of the report table."""
    return [cells(tr) for tr in raw_rows(page)]


def row_target(tr, suffix):
    """The postback target in this row whose control name ends with `suffix`, or None."""
    m = re.search(r"__doPostBack\(&#39;([^&]*\$" + re.escape(suffix) + r")&#39;", tr)
    return m.group(1) if m else None


def num(s):
    s = (s or "").replace(",", "").strip()
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return s or None


def parse_districts(page):
    """District rows of the village report's district page (Rpt_JJM_VillageWisePWSReport_D.aspx).

    [(district_name, postback_target_or_None, {stats})]; the target opens the district's list of all villages."""
    out = []
    for tr in raw_rows(page):
        r = cells(tr)
        if len(r) >= 11 and r[0].isdigit():
            out.append((r[1], row_target(tr, "lnkCountVillage"), {
                "villages": num(r[2]),
                "villages_without_pws": num(r[3]),
                "households_without_pws_no_tap": num(r[4]),
                "households_without_pws_private": num(r[5]),
                "villages_with_pws": num(r[6]),
                "households": num(r[7]),
                "households_with_tap": num(r[8]),
                "villages_100pct_fhtc": num(r[9]),
                "villages_below_100pct_fhtc": num(r[10]),
            }))
    return out


def page_count(page):
    """Number of pages in a village list (the ddPagrno dropdown); 1 when there is no pager."""
    return max(1, len([v for v, _ in options(page, "ddPagrno") if v != "0"]))


VILLAGE_COLS = {"District Name": "district", "Block Name": "block", "Panchayat Name": "panchayat", "Village Id": "village_id",
                "Village Name": "village", "Total No. of households": "households",
                "No. of Households with Household tap Connection": "households_with_tap"}


def parse_villages(page):
    """[(village_id, data)] from a village list page (rpt_JJM_VillageWisePWSReport_List.aspx)."""
    rows = table_rows(page)
    head = next((r for r in rows if "Village Id" in r), None)
    if not head:
        return []
    idx = {VILLAGE_COLS[h]: i for i, h in enumerate(head) if h in VILLAGE_COLS}
    out = []
    for r in rows:
        if len(r) != len(head) or not r[0].isdigit():
            continue
        d = {k: r[i] for k, i in idx.items()}
        for k in ("households", "households_with_tap"):
            d[k] = num(d.get(k))
        if d.get("village_id"):
            out.append((d["village_id"], d))
    return out


AGENCY_COLS = ["panchayats", "villages", "habitations", "households", "connections_start_of_fy", "connections_this_fy",
               "connections_to_date", "pending_connections"]


def parse_agency(page):
    """[(district_name, {stats})] from the agency report after Show (one state, one agency)."""
    out = []
    for r in table_rows(page):
        if len(r) == 10 and r[0].isdigit() and not r[1].isdigit():
            out.append((r[1], dict(zip(AGENCY_COLS, (num(x) for x in r[2:])))))
    return out


def as_on(page):
    """The report's 'as on' date for the start-of-year column, e.g. '01/04/2026'."""
    m = re.search(r"as on\s*([0-9]{1,2})\s*/\s*([0-9]{1,2})\s*/\s*([0-9]{4})", page)
    return "/".join(m.groups()) if m else None


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
