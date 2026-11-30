"""
Health & key periods: a read-only view calculated from the birth details alone. No data entry.

- Now: running dasha chain, Saturn cycle and Jupiter transit, in plain language.
- Take care: sub-periods of health significators (6th/8th lords, planets in 6/8, nodes acting for them),
  Sade Sati peak, Ashtama Shani and Kantaka Shani.
- Supportive: sub-periods of the 1st/5th/9th lords and Jupiter transits over houses 1, 5, 9 and 11.

Traditional timing only. In a 30-chart backtest (Nov 2026) classical health-timing rules did no better
than chance, so the view frames care periods as reminders, not predictions.
"""
from __future__ import annotations

import astro_core as ac

Y = 365.25

PLANET_PLAIN = {
    "Sun": "confidence, authority and father; watch heart, eyes and energy",
    "Moon": "mind, emotions and home; watch sleep, stress and fluids",
    "Mars": "drive and courage; watch accidents, cuts, BP and anger",
    "Mercury": "work, learning and communication; watch nerves, skin and anxiety",
    "Jupiter": "growth, guidance, children and luck; watch weight and liver",
    "Venus": "comfort, relationships and money; watch sugar, kidneys and hormones",
    "Saturn": "hard work and responsibility; watch joints, fatigue and chronic issues",
    "Rahu": "ambition and sudden change; watch confusion, anxiety and unusual problems",
    "Ketu": "detachment and inner change; watch hidden or hard-to-diagnose issues",
}

SATURN_PLAIN = {
    "Sade Sati - phase 1 (rising)": ("mixed", "Sade Sati starting: rising pressure and expenses"),
    "Sade Sati - phase 2 (peak)": ("bad", "Sade Sati peak: stress, fatigue and slow results"),
    "Sade Sati - phase 3 (setting)": ("mixed", "Sade Sati ending: pressure easing"),
    "Ashtama Shani (8th from Moon)": ("bad", "Ashtama Shani: health, sudden setbacks, drive carefully"),
    "Kantaka Shani (4th from Moon)": ("mixed", "Kantaka Shani: stress at home, mother's health, vehicles"),
}
CARE_SATURN = ("Sade Sati - phase 2 (peak)", "Ashtama Shani (8th from Moon)", "Kantaka Shani (4th from Moon)")

JUP_HOUSE = {1: "health, confidence and fresh starts", 5: "children, studies and good decisions",
             9: "luck, elders' blessings and protection", 11: "gains, friends and wishes fulfilled"}
SUPPORT_LORD = {1: "your Ascendant lord (self, health)", 5: "your 5th lord (children, merit)",
                9: "your 9th lord (luck, protection)"}

CARE_TIPS = ["Get a routine checkup early in the period instead of waiting for symptoms.",
             "Keep sleep, food and exercise regular; avoid overwork.",
             "Avoid risky travel, driving when tired, and big financial or legal risks.",
             "Remedy if you follow tradition: Hanuman Chalisa on Saturdays, Mahamrityunjaya mantra daily."]


def _health_lords(ch: ac.Chart) -> dict[str, str]:
    """planet -> why it is a health significator."""
    out = {}
    l6, l8 = ch.lord_of_house(6), ch.lord_of_house(8)
    out[l6] = "rules your 6th house (illness)"
    out.setdefault(l8, "rules your 8th house (sudden events)")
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


def _support_lords(ch: ac.Chart) -> dict[str, str]:
    hl = _health_lords(ch)
    out = {}
    for h in (1, 5, 9):
        p = ch.lord_of_house(h)
        if p not in hl:
            out[p] = SUPPORT_LORD[h] if p not in out else out[p] + " and " + SUPPORT_LORD[h]
    return out


def _sub_periods(md_list: list, j0: float, j1: float):
    for md in md_list:
        for ad in md.children:
            if ad.end > j0 and ad.start < j1:
                yield md, ad


def _saturn(ch: ac.Chart, j0: float, j1: float) -> list[dict]:
    """Saturn cycle pieces in range, with retrograde back-and-forth joined."""
    out = []
    for x in ac.sade_sati(ch, years_ahead=int((j1 - ch.jd) / Y) + 3):
        if x["end"] <= j0 or x["start"] >= j1:
            continue
        if out and out[-1]["phase"] == x["phase"] and x["start"] - out[-1]["end"] < 365:
            out[-1]["end"] = max(out[-1]["end"], x["end"])
        else:
            out.append(dict(x))
    return out


def now_summary(ch: ac.Chart, md_list: list, jd: float) -> dict:
    chain = ac.current_chain(md_list, jd)
    sat = next((s for s in _saturn(ch, jd, jd + 1) if s["start"] <= jd < s["end"]), None)
    jsg = ac.sign_of(ac.sidereal_lon(jd, "Jupiter", ch.ayanamsa, ch.node)[0])
    jh = ch.house_of_sign(jsg)
    return dict(chain=chain, saturn=sat, jup_house=jh, jup_sign=ac.SIGNS[jsg],
                jup_good=jh in JUP_HOUSE)


def care_periods(ch: ac.Chart, md_list: list, j0: float, j1: float) -> list[dict]:
    hl = _health_lords(ch)
    rows = [dict(start=ad.start, end=ad.end, what=f"{md.lord} – {ad.lord} sub-period",
                 why=f"{ad.lord} {hl[ad.lord]}. {PLANET_PLAIN[ad.lord].split('; ')[1].capitalize()}.")
            for md, ad in _sub_periods(md_list, j0, j1) if ad.lord in hl]
    for s in _saturn(ch, j0, j1):
        if s["phase"] in CARE_SATURN:
            rows.append(dict(start=s["start"], end=s["end"], what=SATURN_PLAIN[s["phase"]][1].split(":")[0],
                             why=SATURN_PLAIN[s["phase"]][1].split(": ")[1].capitalize() + "."))
    return sorted(rows, key=lambda r: r["start"])


def support_periods(ch: ac.Chart, md_list: list, j0: float, j1: float) -> list[dict]:
    sl = _support_lords(ch)
    rows = [dict(start=ad.start, end=ad.end, what=f"{md.lord} – {ad.lord} sub-period",
                 why=f"{ad.lord} is {sl[ad.lord]}. Good for {PLANET_PLAIN[ad.lord].split('; ')[0]}.")
            for md, ad in _sub_periods(md_list, j0, j1) if ad.lord in sl]
    for s, e, sg in ac._scan_segments("Jupiter", ch, j0, j1, step=2):
        h = ch.house_of_sign(sg)
        if h in JUP_HOUSE and e - s > 20:
            rows.append(dict(start=s, end=e, what=f"Jupiter in your {h}{'st' if h == 1 else 'th'} house",
                             why=f"Protection and support for {JUP_HOUSE[h]}."))
    return sorted(rows, key=lambda r: r["start"])
