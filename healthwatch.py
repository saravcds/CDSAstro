"""
Health watch: three separate layers, kept apart on purpose.

1. Medical risk (main layer). A simple risk level and checkup plan from standard risk factors
   (age, blood pressure, sugar, cholesterol, kidney function, smoking, known heart disease).
   It uses common guideline thresholds, not a calculated risk score, and is not a diagnosis.
2. Astrological watch periods (reminder layer). 6th/8th lord sub-periods, nodes acting for them,
   Sade Sati peak and Ashtama Shani. Used only as reminders to book a checkup. In our 30-chart backtest
   (Nov 2026) classical death-timing rules did no better than chance, so these are labelled unvalidated.
3. Event log (test layer). Real health events are checked against the watch periods and compared with
   the share of time the periods cover, so the reminder layer can be judged on real outcomes.
"""
from __future__ import annotations

from datetime import date, datetime

import astro_core as ac

Y = 365.25

CONDITIONS = {
    "heart": "Heart disease, past heart attack, angioplasty/bypass, or stroke",
    "dialysis": "Kidney failure on dialysis, or kidney transplant",
    "ckd": "Chronic kidney disease (not on dialysis)",
    "diabetes": "Diabetes",
    "bp": "High blood pressure (on treatment or diagnosed)",
    "chol": "High cholesterol (on treatment or diagnosed)",
    "smoker": "Smokes or chews tobacco",
    "family": "Parent or sibling had heart disease before 55 (men) or 65 (women)",
    "lung": "Asthma or COPD",
    "cancer": "Cancer now or in the past",
}
EVENT_TYPES = ["Hospital admission", "New diagnosis", "Surgery", "Major illness", "Accident or injury", "Death"]

TIER_INFO = {
    "Very high": (3, "bad", "See your doctor every 3 months and keep specialist follow-ups on schedule."),
    "High": (6, "bad", "See your doctor every 6 months."),
    "Moderate": (12, "mixed", "Have a full checkup every year."),
    "Low": (24, "good", "Have a full checkup every 1-2 years."),
}

RED_FLAGS = [
    "Chest pain, pressure or tightness, especially with sweating, breathlessness or pain spreading to the arm, jaw or back",
    "Face drooping, arm or leg weakness, or slurred speech (possible stroke)",
    "Sudden severe breathlessness, fainting, or a very fast or irregular heartbeat",
    "For people on dialysis: missed dialysis with swelling, breathlessness or muscle weakness",
]


# --------------------------------------------------------------------------- layer 1: medical risk
def age_on(ch: ac.Chart, d: date) -> float:
    b = ch.dt_local.date()
    return (d - b).days / Y


def risk_level(h: dict, age: float, sex: str) -> tuple[str, list[str]]:
    """Risk tier from common guideline categories. Returns (tier, reasons)."""
    c = set(h.get("conditions", []))
    sbp, dbp = h.get("sbp") or 0, h.get("dbp") or 0
    chol, a1c, egfr, bmi = h.get("chol_mgdl") or 0, h.get("hba1c") or 0, h.get("egfr") or 0, h.get("bmi") or 0
    very, high, factors = [], [], []
    if "heart" in c: very.append("known heart disease or stroke")
    if "dialysis" in c: very.append("kidney failure on dialysis or transplant")
    if egfr and egfr < 30: very.append(f"kidney function very low (eGFR {egfr:g})")
    if "diabetes" in c and ({"ckd", "dialysis"} & c or (egfr and egfr < 60)):
        very.append("diabetes with kidney damage")
    if "ckd" in c or (egfr and 30 <= egfr < 60): high.append("chronic kidney disease")
    if "diabetes" in c or a1c >= 6.5: high.append("diabetes" + (f" (HbA1c {a1c:g}%)" if a1c else ""))
    if sbp >= 180 or dbp >= 110: high.append(f"very high blood pressure ({sbp:g}/{dbp:g})")
    if chol >= 310: high.append(f"very high cholesterol ({chol:g} mg/dL)")
    if "bp" in c or sbp >= 140 or dbp >= 90: factors.append("high blood pressure")
    if "chol" in c or 240 <= chol < 310: factors.append("high cholesterol")
    if "smoker" in c: factors.append("tobacco use")
    if "family" in c: factors.append("early heart disease in the family")
    if bmi >= 25: factors.append(f"BMI {bmi:g} (above the Asian cut-off of 25)")
    if 5.7 <= a1c < 6.5: factors.append(f"prediabetes (HbA1c {a1c:g}%)")
    older = age >= (60 if sex == "female" else 50)
    if older: factors.append(f"age {int(age)}")
    if very:
        return "Very high", very + high + factors
    if high or len(factors) >= 3:
        return "High", high + factors
    if factors:
        return "Moderate", factors
    return "Low", ["no major risk factors entered"]


def checkup_plan(h: dict, age: float, sex: str, tier: str) -> list[tuple[str, str, str]]:
    """(test, how often, why). Typical intervals; the doctor's plan always comes first."""
    c = set(h.get("conditions", []))
    months = TIER_INFO[tier][0]
    every = {3: "every 3 months", 6: "every 6 months", 12: "every year", 24: "every 1-2 years"}[months]
    rows = [("Blood pressure", "every visit; at home weekly if high", "the most common treatable heart risk"),
            ("Fasting sugar or HbA1c", every if "diabetes" not in c else "every 3-6 months", "diabetes control"),
            ("Lipid profile (cholesterol)", every, "heart and stroke risk"),
            ("Kidney function (creatinine, eGFR) and urine albumin", every, "kidney damage is silent early on"),
            ("Complete blood count", every, "anaemia, infection")]
    if "heart" in c or "dialysis" in c or tier == "Very high":
        rows.append(("Cardiology review with ECG; echo as advised", "every 3-6 months",
                     "heart problems are the leading cause of death in people with kidney failure or past heart disease"))
    if "dialysis" in c:
        rows.append(("Potassium, haemoglobin, phosphate (with dialysis team)", "as the dialysis team advises, usually monthly",
                     "high potassium can trigger dangerous heart rhythms"))
    if "diabetes" in c:
        rows += [("Eye check (retina)", "every year", "diabetic eye damage"),
                 ("Foot check", "every visit", "nerve and circulation damage")]
    if "lung" in c:
        rows.append(("Lung function review; flu and pneumonia vaccines", "every year", "prevents flare-ups and infections"))
    if age >= 45:
        rows.append(("Ask about bowel cancer screening", "from about 45-50, as advised", "age-based screening"))
    if sex == "female" and age >= 30:
        rows.append(("Ask about breast and cervical screening", "as advised", "age-based screening"))
    if "smoker" in c:
        rows.append(("Help to quit tobacco", "now", "the single biggest change that lowers heart and cancer risk"))
    return rows


def next_due(h: dict, tier: str) -> tuple[str, bool]:
    last = h.get("last_checkup")
    if not last:
        return "No checkup date entered", True
    d = date.fromisoformat(last)
    months = TIER_INFO[tier][0]
    due = date(d.year + (d.month - 1 + months) // 12, (d.month - 1 + months) % 12 + 1, min(d.day, 28))
    return due.strftime("%d %b %Y"), due <= date.today()


# --------------------------------------------------------------------------- layer 2: watch periods
def _health_lords(ch: ac.Chart) -> dict[str, str]:
    """planet -> reason it is a health significator (6th lord, 8th lord, placed in 6/8, nodes acting for them)."""
    out = {}
    l6, l8 = ch.lord_of_house(6), ch.lord_of_house(8)
    out[l6] = "rules your 6th house (illness)"
    out.setdefault(l8, "rules your 8th house (sudden events, longevity)")
    if l8 == l6:
        out[l6] = "rules your 6th and 8th houses"
    for p in ac.PLANETS:
        hh = ch.planets[p]["house"]
        if hh in (6, 8) and p not in out:
            out[p] = f"sits in your {hh}th house"
    for n in ("Rahu", "Ketu"):
        disp = ac.SIGN_LORD[ch.planets[n]["sign"]]
        if n not in out and disp in (l6, l8):
            out[n] = f"sits in a sign ruled by {disp}, your {'6th' if disp == l6 else '8th'} lord"
    return out


def watch_periods(ch: ac.Chart, md_list: list, j0: float, j1: float) -> list[dict]:
    hl = _health_lords(ch)
    rows = []
    for md in md_list:
        for ad in md.children:
            if ad.end <= j0 or ad.start >= j1:
                continue
            if ad.lord in hl:
                rows.append(dict(start=ad.start, end=ad.end, kind="Dasha",
                                 what=f"{md.lord} – {ad.lord} sub-period", why=f"{ad.lord} {hl[ad.lord]}"))
    sat = []   # join Saturn pieces split by retrograde loops (less than a year apart)
    for x in ac.sade_sati(ch, years_ahead=int((j1 - ch.jd) / Y) + 3):
        if not ("peak" in x["phase"] or "Ashtama" in x["phase"]):
            continue
        what = ("Sade Sati peak (Saturn over your Moon)" if "peak" in x["phase"]
                else "Ashtama Shani (Saturn 8th from your Moon)")
        if sat and sat[-1]["what"] == what and x["start"] - sat[-1]["end"] < 365:
            sat[-1]["end"] = max(sat[-1]["end"], x["end"])
        else:
            sat.append(dict(start=x["start"], end=x["end"], kind="Saturn", what=what,
                            why="traditionally a period of strain on health and energy"))
    rows += [s for s in sat if s["end"] > j0 and s["start"] < j1]
    rows.sort(key=lambda r: r["start"])
    return rows


def coverage(periods: list[dict], j0: float, j1: float) -> float:
    """Share of [j0, j1] covered by the union of the periods."""
    iv = sorted((max(p["start"], j0), min(p["end"], j1)) for p in periods if p["end"] > j0 and p["start"] < j1)
    tot, cur_s, cur_e = 0.0, None, None
    for s, e in iv:
        if cur_e is None or s > cur_e:
            if cur_e is not None:
                tot += cur_e - cur_s
            cur_s, cur_e = s, e
        else:
            cur_e = max(cur_e, e)
    if cur_e is not None:
        tot += cur_e - cur_s
    return tot / (j1 - j0) if j1 > j0 else 0.0


# --------------------------------------------------------------------------- layer 3: event check
def check_events(ch: ac.Chart, md_list: list, events: list[dict], today_jd: float) -> dict:
    """For each logged event: was it inside a watch period? Compare with the share of adult life covered."""
    j0 = ch.jd + 18 * Y
    death = [e for e in events if e["type"] == "Death"]
    j1 = min([ac.to_jd(datetime.fromisoformat(e["date"] + "T12:00"), ch.tz) for e in death]
             + [today_jd])
    periods = watch_periods(ch, md_list, ch.jd, j1 + 1)
    share = coverage(periods, j0, j1)
    rows = []
    for e in events:
        jd = ac.to_jd(datetime.fromisoformat(e["date"] + "T12:00"), ch.tz)
        hit = [p for p in periods if p["start"] <= jd < p["end"]]
        rows.append(dict(date=e["date"], type=e["type"], note=e.get("note", ""), adult=jd >= j0,
                         inside="Yes" if hit else "No", periods="; ".join(p["what"] for p in hit)))
    return dict(rows=rows, share=share)
