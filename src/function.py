"""Build the `derived` facts block for one company record. All arithmetic lives here, not in the LLM."""
import json
from collections import Counter
from datetime import date

RECORD_DATE = date(2025, 12, 31)   # README: records are as of 31 Dec 2025


def _pct(a, b):
    """Percent change a -> b; None if a is missing or not positive (change is then meaningless)."""
    return round((b - a) / a * 100, 1) if a not in (None, 0) and a > 0 and b is not None else None


def _pattern(flagged_years, all_years):
    """'none' | 'latest_year_only' | 'every_year' | 'some_years' - so the model never compares lists itself."""
    if not all_years or not flagged_years:
        return "none"
    if set(flagged_years) == set(all_years):
        return "every_year"
    if flagged_years == [all_years[-1]]:
        return "latest_year_only"
    return "some_years"


def build_derived(c):
    d = {"record_date": RECORD_DATE.isoformat(), "status": c["profile"]["status"]}

    # ---- financials ----
    ys = sorted(c["financials"]["years"], key=lambda y: y["financialYear"])
    if not ys:
        d["financials"] = "none provided"
    else:
        yrs = [y["financialYear"] for y in ys]
        first, last = ys[0], ys[-1]
        lc = lambda y: y["ratiosAndMetrics"]["liquidityAndCashFlow"]
        cs = lambda y: y["ratiosAndMetrics"]["capitalStructure"]
        flag = lambda fn: [y["financialYear"] for y in ys if fn(y)]
        neg = lambda v: v is not None and v < 0

        d["years_available"] = yrs
        d["years_missing_within_range"] = [y for y in range(yrs[0], yrs[-1] + 1) if y not in yrs]
        d["latest_financial_year_end"] = last["financialYearEnd"]
        d["latest_fye_months_before_record_date"] = round(
            (RECORD_DATE - date.fromisoformat(last["financialYearEnd"])).days / 30.4)
        if len(ys) > 1:
            d["trend_period"] = f"FY{yrs[0]} to FY{yrs[-1]}"
            d["revenue_change_pct"] = _pct(first["statements"]["revenue"], last["statements"]["revenue"])
            d["profit_after_tax_change_pct"] = _pct(first["statements"]["profitAfterTax"],
                                                    last["statements"]["profitAfterTax"])
        loss_years = flag(lambda y: neg(y["statements"]["profitAfterTax"]))
        fcf_years = flag(lambda y: neg(lc(y)["freeCashFlow"]))
        dscr_years = flag(lambda y: cs(y)["debtServiceCoverageRatio"] is not None
                          and cs(y)["debtServiceCoverageRatio"] < 1)
        d["loss_making"] = {"pattern": _pattern(loss_years, yrs), "years": loss_years}
        d["free_cash_flow_negative"] = {"pattern": _pattern(fcf_years, yrs), "years": fcf_years}
        d["debt_service_coverage_below_1"] = {"pattern": _pattern(dscr_years, yrs), "years": dscr_years}
        d["audit_opinions"] = {y["financialYear"]: y["audit"]["opinion"] for y in ys}
        d["non_clean_audit_opinions"] = [
            {"year": y["financialYear"], "opinion": y["audit"]["opinion"]}
            for y in ys if y["audit"]["opinion"] != "Unqualified"]

    # ---- ownership ----
    r = c["relationships"]
    hold = {s["name"]: s["percentage"] for s in r["shareholders"]}
    recent = [x for x in r["directors"]
              if (RECORD_DATE - date.fromisoformat(x["appointedOn"])).days <= 90]
    d["ownership"] = {
        "directors": len(r["directors"]),
        "directors_who_are_shareholders": sum(x["name"] in hold for x in r["directors"]),
        "largest_shareholder_pct": max(hold.values()),
        "corporate_shareholders": sum(s["type"] != "individual" for s in r["shareholders"]),
        "directors_appointed_within_90_days": [
            {"name": x["name"], "appointed": x["appointedOn"], "shareholding_pct": hold.get(x["name"], 0)}
            for x in recent],
        "their_combined_shareholding_pct": round(sum(hold.get(x["name"], 0) for x in recent), 2),
    }

    # ---- name changes ----
    d["name_changes"] = [
        {"former_name": f["name"], "changed_on": f["changedOn"],
         "months_before_record_date": round((RECORD_DATE - date.fromisoformat(f["changedOn"])).days / 30.4)}
        for f in c["profile"]["formerNames"]]

    # ---- litigation ----
    cases = c["litigation"]["cases"]
    pend_def = [k for k in cases if k["status"] == "Pending" and k["role"] == "defendant"]
    wu = [k for k in cases if k["caseType"] == "Winding-up petition"]
    d["litigation"] = {"total_cases": len(cases)}
    if cases:
        d["litigation"].update({
            "as_defendant": sum(k["role"] == "defendant" for k in cases),
            "as_plaintiff": sum(k["role"] == "plaintiff" for k in cases),
            "by_status": dict(Counter(k["status"] for k in cases)),
            "by_type": dict(Counter(k["caseType"] for k in cases)),
            "pending_as_defendant": {"count": len(pend_def),
                                     "total_claim_rm": sum(k["claimAmount"] or 0 for k in pend_def)},
            "winding_up_petitions": [{"role": k["role"], "status": k["status"], "filed": k["filedOn"],
                                      "claim_rm": k["claimAmount"]} for k in wu],
            "largest_claim_rm": max(k["claimAmount"] or 0 for k in cases),
        })
    return d


if __name__ == "__main__":
    data = [json.loads(l) for l in open("data/companies.jsonl")]
    out = {c["registrationNumber"]: build_derived(c) for c in data}
    print("built for", len(out), "companies")
    for cid in ["SYN-000029", "SYN-000545", "SYN-000302", "SYN-000217"]:
        print("\n==", cid); print(json.dumps(out[cid], indent=1)[:2600])