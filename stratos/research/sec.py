import requests
from datetime import datetime, timezone
from stratos.config import settings

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"

def sec_company_facts(company_name: str) -> dict:
    headers = {"User-Agent": settings.sec_user_agent, "Accept-Encoding": "gzip, deflate"}
    result = {"status": "not_found", "company": company_name, "facts": [], "source": None}
    try:
        tickers = requests.get(TICKERS_URL, headers=headers, timeout=20).json()
        match = None
        target = company_name.lower().strip()
        for row in tickers.values():
            title = row.get("title", "").lower()
            if target == title or target in title or title in target:
                match = row
                break
        if not match:
            result["note"] = "No clear SEC issuer match. This is common for private or foreign companies."
            return result

        cik = str(match["cik_str"]).zfill(10)
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        payload = requests.get(url, headers=headers, timeout=25).json()
        usgaap = payload.get("facts", {}).get("us-gaap", {})
        wanted = [
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "Revenues",
            "SalesRevenueNet",
            "GrossProfit",
            "OperatingIncomeLoss",
            "NetIncomeLoss",
            "NetCashProvidedByUsedInOperatingActivities",
            "Assets",
            "LongTermDebtCurrent",
        ]
        facts = []
        for tag in wanted:
            node = usgaap.get(tag)
            if not node:
                continue
            units = node.get("units", {})
            candidates = []
            for unit, entries in units.items():
                for entry in entries:
                    if entry.get("form") in ("10-K", "10-Q", "20-F", "40-F"):
                        candidates.append({
                            "metric": node.get("label", tag),
                            "tag": tag,
                            "value": entry.get("val"),
                            "unit": unit,
                            "period_end": entry.get("end"),
                            "filed": entry.get("filed"),
                            "form": entry.get("form"),
                            "fy": entry.get("fy"),
                        })
            candidates.sort(key=lambda x: (x.get("filed") or "", x.get("period_end") or ""), reverse=True)
            if candidates:
                facts.extend(candidates[:3])
        result.update({
            "status": "matched",
            "issuer": match.get("title"),
            "cik": cik,
            "facts": facts[:25],
            "source": url,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
            "note": "SEC XBRL facts are reported issuer data. Check form, period, units and duplicate duration facts before comparing.",
        })
    except Exception as exc:
        result["status"] = "unavailable"
        result["note"] = f"SEC lookup failed: {type(exc).__name__}: {exc}"
    return result
