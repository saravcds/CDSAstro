"""
Prashna (horary): judge a sincere question from a chart cast for the moment it is asked.

Classical checks used (Parashari horary, with Prashna Marga's rising-sign rules):
- the rising sign and its lord stand for the person asking; the house of the matter and its lord
  stand for the thing asked about;
- a link between the two lords (same sign, mutual aspect, exchange, one in the other's house,
  or the Moon connecting both) shows the matter can come together;
- benefics in the rising sign, the house of the matter or the angles help; malefics there hinder;
- the Moon (the mind and the flow of events) should be waxing and away from the 6th, 8th and 12th;
- signs that rise head-first (Gemini, Leo, Virgo, Libra, Scorpio, Aquarius) favour success,
  back-rising signs (Aries, Taurus, Cancer, Sagittarius, Capricorn) bring delay; Pisces is mixed;
- movable, dual and fixed rising signs suggest quick, medium and slow timing.
"""
from __future__ import annotations

from datetime import datetime

import astro_core as ac

QUESTIONS = {
    "career": ("Will I get this job / promotion?", 10),
    "business": ("Will this deal or client come through?", 7),
    "money": ("Will I receive this money (payment, loan back, gain)?", 11),
    "marriage": ("Will this marriage or relationship happen?", 7),
    "property": ("Will I get this house, land or vehicle?", 4),
    "children": ("Will I be blessed with a child / good news about children?", 5),
    "travel": ("Will this trip or move abroad happen?", 9),
    "exam": ("Will I pass this exam / get this admission?", 4),
    "health": ("Will this health problem get better?", 1),
    "dispute": ("Will I win this dispute or case?", 6),
    "lost": ("Will I find what I lost?", 2),
    "general": ("Will this matter go well? (general)", 1),
}
SHIRSHODAYA = {2, 4, 5, 6, 7, 10}
PRISHTHODAYA = {0, 1, 3, 8, 9}
BENEFIC = {"Jupiter", "Venus", "Mercury"}
MALEFIC = {"Saturn", "Mars", "Rahu", "Ketu", "Sun"}


def _ord(n):
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _aspects_sign(ch, p, sign) -> bool:
    return ch.house_of_sign(sign) in ac.aspected_houses(p, ch.planets[p]["house"])


def _linked(ch, a, b) -> str | None:
    P = ch.planets
    if a == b:
        return "the same planet rules both, so the matter is in your own hands"
    if P[a]["sign"] == P[b]["sign"]:
        return f"{a} and {b} sit together"
    if _aspects_sign(ch, a, P[b]["sign"]) and _aspects_sign(ch, b, P[a]["sign"]):
        return f"{a} and {b} look at each other"
    if ac.SIGN_LORD[P[a]["sign"]] == b and ac.SIGN_LORD[P[b]["sign"]] == a:
        return f"{a} and {b} exchange signs"
    if ac.SIGN_LORD[P[a]["sign"]] == b or ac.SIGN_LORD[P[b]["sign"]] == a:
        return f"one of {a} and {b} sits in the other's sign"
    if _aspects_sign(ch, a, P[b]["sign"]) or _aspects_sign(ch, b, P[a]["sign"]):
        return f"{a} and {b} are connected by a one-way look"
    return None


def _moon_links(ch, a, b) -> bool:
    m = ch.planets["Moon"]["sign"]
    def touch(p):
        return ch.planets[p]["sign"] == m or _aspects_sign(ch, "Moon", ch.planets[p]["sign"])
    return touch(a) and touch(b)


def judge(key: str, when: datetime, tz: str, lat: float, lon: float, place: str = "",
          ayanamsa: str = "Lahiri (Chitrapaksha)", node: str = "Mean") -> dict:
    q, h = QUESTIONS[key]
    ch = ac.compute_chart("Prashna", when, tz, lat, lon, place, ayanamsa, node)
    P = ch.planets
    asc = ch.asc_sign
    L1, Lh = ch.lord_of_house(1), ch.lord_of_house(h)
    pro, con, score = [], [], 0.0

    def place_pts(p):
        d, hh = P[p]["dignity"], P[p]["house"]
        s = 2 if d in ("Exalted", "Own sign") else 1 if d == "Friendly sign" else -2 if d == "Debilitated" \
            else -1 if d == "Enemy sign" else 0
        s += 1 if hh in (1, 4, 5, 7, 9, 10, 11) else -1.5 if hh in (6, 8, 12) else 0
        s -= 1 if P[p]["combust"] else 0
        return s

    s1 = place_pts(L1)
    score += s1
    (pro if s1 > 0 else con if s1 < 0 else pro).append(
        f"You (rising lord {L1}) are {'in a strong position' if s1 > 0 else 'in a weak position' if s1 < 0 else 'in a fair position'}"
        f" ({_ord(P[L1]['house'])} house, {P[L1]['dignity'].lower()}).")
    if h != 1:
        sh = place_pts(Lh)
        score += sh
        (pro if sh > 0 else con if sh < 0 else pro).append(
            f"The matter (lord of the {_ord(h)}, {Lh}) is {'strong' if sh > 0 else 'weak' if sh < 0 else 'fairly placed'}"
            f" ({_ord(P[Lh]['house'])} house, {P[Lh]['dignity'].lower()}).")
        link = _linked(ch, L1, Lh)
        if link:
            score += 2.5
            pro.append(f"You and the matter are connected: {link}.")
        elif _moon_links(ch, L1, Lh):
            score += 1.5
            pro.append("The Moon connects you with the matter, so it can come together through someone's help.")
        else:
            score -= 1.5
            con.append("There is no clear link between you and the matter yet; it needs a push from your side.")
    hs = (asc + h - 1) % 12
    in_h = [p for p in ac.PLANETS if P[p]["sign"] == hs]
    ben_h = [p for p in in_h if p in BENEFIC] + [p for p in ("Jupiter", "Venus") if p not in in_h and _aspects_sign(ch, p, hs)]
    mal_h = [p for p in in_h if p in MALEFIC and P[p]["dignity"] not in ("Exalted", "Own sign")]
    if ben_h:
        score += 1.5
        pro.append(f"{', '.join(dict.fromkeys(ben_h))} protect{'s' if len(set(ben_h)) == 1 else ''} the {_ord(h)} house.")
    if mal_h and h in (3, 6, 10, 11):   # malefics thrive in the houses of effort and growth
        score += 1
        pro.append(f"{', '.join(mal_h)} in the {_ord(h)} house {'give' if len(mal_h) > 1 else 'gives'} "
                   + ("strength to defeat opposition." if h == 6 else "drive and push to make it happen."))
    elif mal_h:
        score -= 1.5
        con.append(f"{', '.join(mal_h)} in the {_ord(h)} house {'brings' if len(mal_h) == 1 else 'bring'} obstacles or delay.")
    ben_1 = [p for p in BENEFIC if P[p]["house"] in (1, 4, 7, 10)]
    mal_1 = [p for p in ("Saturn", "Mars", "Rahu", "Ketu") if P[p]["house"] in (1, 8)]
    if ben_1:
        score += 1
        pro.append(f"{', '.join(sorted(ben_1))} in the angles of the chart {'give' if len(ben_1) > 1 else 'gives'} general support.")
    if mal_1:
        score -= 1
        con.append(f"{', '.join(sorted(mal_1))} in the 1st or 8th house {'signal' if len(mal_1) > 1 else 'signals'} stress or hidden problems.")
    mh = P["Moon"]["house"]
    elong = (P["Moon"]["lon"] - P["Sun"]["lon"]) % 360
    waxing = elong < 180
    if mh in (6, 8, 12):
        score -= 1.5
        con.append(f"The Moon is in the {_ord(mh)} house: the mind is uneasy and events may not flow smoothly.")
    else:
        score += 0.5
        pro.append(f"The Moon is in the {_ord(mh)} house, a workable position.")
    if waxing:
        score += 0.5
        pro.append("The Moon is waxing: things are growing.")
    else:
        score -= 0.5
        con.append("The Moon is waning: energy is reducing; results may be partial.")
    if asc in SHIRSHODAYA:
        score += 1
        pro.append(f"{ac.SIGNS[asc]} rises head-first, which favours success.")
    elif asc in PRISHTHODAYA:
        score -= 1
        con.append(f"{ac.SIGNS[asc]} rises back-first, which brings delays.")
    kind = ac.SIGN_TYPE[asc]
    timing = {"movable": "soon: days to a few weeks, and things may change quickly",
              "dual": "in a few weeks to a few months; may happen in two stages or partly",
              "fixed": "slowly: a few months or more, but the result is lasting"}[kind]
    if score >= 4:
        verdict, tone = "Likely yes", "good"
    elif score >= 1:
        verdict, tone = "Possible, with effort", "mixed"
    else:
        verdict, tone = "Unlikely for now", "bad"
    if key == "health":
        verdict = {"Likely yes": "Good chance of recovery", "Possible, with effort": "Recovery with care and time",
                   "Unlikely for now": "Slow recovery: follow medical advice closely"}[verdict]
    advice = {"good": "Go ahead and follow up actively; use a good day from the Daily tab for the key step.",
              "mixed": "It can work. Strengthen the weak points listed, involve a helper, and keep trying.",
              "bad": "Wait, prepare better, or look for an alternative. You can ask again after the situation changes."}[tone]
    return dict(question=q, house=h, chart=ch, verdict=verdict, tone=tone, score=round(score, 1), pro=pro,
                con=con, timing=timing, advice=advice, asc=ac.SIGNS[asc], l1=L1, lh=Lh)
