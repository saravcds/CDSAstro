"""
Phase 2: depth.

1. period_deep_dive  - the running main, sub and short period explained: what each planet rules,
                       where it sits, whose star it is in, how it fares in the Navamsa, how the
                       two lords get on, which life areas are switched on, and a phase-by-phase tone.
2. varga_readings    - plain readings of the divisional charts (D2 wealth ... D12 parents), plus
                       each planet's strength across the charts (a simple Vimshopaka-style count).
3. confidence        - how many independent methods agree about the present time
                       (Vimshottari, Yogini, Jupiter and Saturn transits, the birthday-year chart,
                       Ashtakavarga, Saturn phases).
"""
from __future__ import annotations

import astro_core as ac
import life
import shadbala

GOOD_DIG = ("Exalted", "Own sign", "Friendly sign")
BAD_DIG = ("Debilitated", "Enemy sign")
NAT_BENEFIC = {"Jupiter", "Venus", "Mercury", "Moon"}
NAT_MALEFIC = {"Saturn", "Mars", "Sun", "Rahu", "Ketu"}
KENDRA = (1, 4, 7, 10)


def _ord(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def _area(h: int) -> str:
    return life.HOUSE_AREA[h].lower()


def _nature_word(ch, p) -> tuple[str, str]:
    n = life._nature(ch, p)
    if n >= 4:
        return "helpful", "good"
    if n <= -1.5:
        return "testing", "bad"
    return "mixed", "mixed"


def _strength_word(ch, p) -> str:
    if p in ("Rahu", "Ketu"):
        s = life.planet_strength(ch, p)
        return "strong" if s >= 2 else "weak" if s <= -1 else "average"
    return shadbala.strength_word(shadbala.cached(ch)["planets"][p]["ratio"])


def planet_profile(ch: ac.Chart, p: str) -> dict:
    """Everything a period lord brings, in plain words."""
    P = ch.planets[p]
    d9 = ac.varga_chart(ch, 9)
    nat, tone = _nature_word(ch, p)
    owns = [] if p in ("Rahu", "Ketu") else ch.houses_owned(p)
    lines = []
    if owns:
        lines.append(f"Rules your {' and '.join(_ord(h) + ' house (' + _area(h) + ')' for h in owns)}.")
    else:
        disp = ac.SIGN_LORD[P["sign"]]
        lines.append(f"{p} has no house of its own; it acts through {disp}, the lord of the sign it sits in.")
    lines.append(f"Sits in your {_ord(P['house'])} house ({_area(P['house'])}), in {ac.SIGNS[P['sign']]}"
                 + ("" if P["dignity"] in ("Neutral sign", "Neutral", "-", "") else f" ({P['dignity'].lower()})") + ".")
    star = P["star_lord"]
    sh = ch.planets[star]["house"]
    lines.append(f"It is in the star of {star}, so it also delivers results of your {_ord(sh)} house "
                 f"({_area(sh)}).")
    if p not in ("Rahu", "Ketu"):
        nd = ac.dignity(p, d9[p])
        if d9[p] == P["sign"]:
            lines.append("Same sign in the Navamsa (vargottama): its promise is reliable.")
        elif nd in GOOD_DIG[:2]:
            lines.append(f"{nd} in the Navamsa: results grow stronger as the period matures.")
        elif nd == "Debilitated":
            lines.append("Debilitated in the Navamsa: early promise may not fully hold; build on solid ground.")
    asp = [q for q in ac.PLANETS if q != p and P["house"] in ac.aspected_houses(q, ch.planets[q]["house"])]
    good_a = [q for q in asp if q in ("Jupiter", "Venus")]
    bad_a = [q for q in asp if q in ("Saturn", "Mars", "Rahu")]
    if good_a:
        lines.append(f"Protected by the look of {', '.join(good_a)}.")
    if bad_a:
        lines.append(f"Pressured by the look of {', '.join(bad_a)}: expect some friction or delay.")
    if P["combust"]:
        lines.append("Too close to the Sun (combust): its results can be overshadowed by others or by ego.")
    if P.get("retro"):
        lines.append("Retrograde: results come after revisiting or redoing something.")
    areas = sorted(set(owns) | {P["house"], sh})
    return dict(planet=p, nature=nat, tone=tone, strength=_strength_word(ch, p), lines=lines, areas=areas)


def _pair(ch, md, ad) -> tuple[str, str]:
    if md == ad:
        return "The main and sub period are the same planet, so its themes are at full volume.", "mixed"
    rel = (ch.planets[ad]["house"] - ch.planets[md]["house"]) % 12 + 1
    nat = ac.relationship(ad, md) if md not in ("Rahu", "Ketu") and ad not in ("Rahu", "Ketu") else "Neutral"
    if rel in (6, 8):
        txt, tone = (f"{ad} sits {_ord(rel)} from {md}: the two pull in different directions. "
                     f"Expect friction between plans and results; keep things simple."), "bad"
    elif rel == 12:
        txt, tone = (f"{ad} sits 12th from {md}: spending, travel or letting go is part of this phase."), "mixed"
    elif rel in (1, 5, 9):
        txt, tone = f"{ad} sits {_ord(rel)} from {md}: the two work in harmony.", "good"
    elif rel in (4, 7, 10):
        txt, tone = f"{ad} sits {_ord(rel)} from {md}: an active, eventful combination.", "good"
    else:
        txt, tone = f"{ad} sits {_ord(rel)} from {md}: a steady, workable combination.", "mixed"
    if "Friend" in nat:
        txt += f" {ad} and {md} are natural friends."
    elif "Enem" in nat:
        txt += f" {ad} and {md} are natural rivals, which adds some tension."
    return txt, tone


def _phase_tone(ch, md, ad, pd) -> tuple[str, str]:
    s = 0.3 * life._nature(ch, md) + 0.3 * life._nature(ch, ad) + 0.6 * life._nature(ch, pd) \
        + 0.6 * life.planet_strength(ch, pd)
    rel = (ch.planets[pd]["house"] - ch.planets[ad]["house"]) % 12 + 1
    if pd != ad:
        s += -1.2 if rel in (6, 8, 12) else 0.4 if rel in (1, 4, 5, 7, 9, 10, 11) else 0
    h = ch.planets[pd]["house"]
    if s >= 2.5:
        return f"Supportive; good for {life.HOUSE_USE[h] if h not in life.DUSTHANA else 'steady progress'}.", "good"
    if s <= -0.5:
        return f"Go slowly; watch {life.PLANET_CAUTION[pd]}.", "bad"
    if h in life.DUSTHANA:
        return "Mixed; keep a steady routine and avoid shortcuts.", "mixed"
    return f"Mixed; progress with effort in {_area(h)}.", "mixed"


def period_deep_dive(ch: ac.Chart, md_list: list, now_jd: float) -> dict:
    chain = ac.current_chain(md_list, now_jd)
    if len(chain) < 2:
        return {}
    md, ad = chain[0], chain[1]
    pd = chain[2] if len(chain) > 2 else None
    roles: dict[str, list[str]] = {}
    for x, role in ((md, "Main period"), (ad, "Sub-period"), (pd, "Short phase")):
        if x:
            roles.setdefault(x.lord, []).append(role)
    prof = [dict(planet_profile(ch, L), role=" and ".join(r).capitalize()) for L, r in roles.items()]
    pair_txt, pair_tone = _pair(ch, md.lord, ad.lord)
    act = []
    for h in sorted(set().union(*(set(p["areas"]) for p in prof[:2]))):
        act.append((h, life.HOUSE_AREA[h], "care" if h in life.DUSTHANA else "good"))
    phases = []
    for x in ad.children:
        txt, tone = _phase_tone(ch, md.lord, ad.lord, x.lord)
        phases.append(dict(lord=x.lord, start=x.start, end=x.end, text=txt, tone=tone,
                           now=x.start <= now_jd < x.end))
    rows = [r for r in life.dasha_periods(ch, [md]) if r["ad"] == ad.lord and abs(r["start"] - ad.start) < 2]
    rating = rows[0] if rows else None
    nxt = None
    for r in life.dasha_periods(ch, md_list):
        if r["start"] >= ad.end - 1:
            nxt = r
            break
    progress = (now_jd - ad.start) / (ad.end - ad.start)
    return dict(md=md, ad=ad, pd=pd, profiles=prof, pair=(pair_txt, pair_tone), activated=act,
                phases=phases, rating=rating, next=nxt, progress=max(0.0, min(1.0, progress)))


# ---------------------------------------------------------------------------
# Divisional charts
# ---------------------------------------------------------------------------

VARGA_INFO = {
    2: dict(name="D2 Hora", area="Wealth and how you earn", houses=[2, 11], karakas=["Jupiter"]),
    3: dict(name="D3 Drekkana", area="Siblings, courage and initiative", houses=[3], karakas=["Mars"]),
    4: dict(name="D4 Chaturthamsa", area="Home, property and fixed assets", houses=[4], karakas=["Mars", "Venus"]),
    7: dict(name="D7 Saptamsa", area="Children and creative legacy", houses=[5], karakas=["Jupiter"]),
    9: dict(name="D9 Navamsa", area="Marriage, inner strength and later life", houses=[7, 1], karakas=["Venus"]),
    10: dict(name="D10 Dasamsa", area="Career, status and achievements", houses=[10], karakas=["Sun", "Saturn"]),
    12: dict(name="D12 Dwadasamsa", area="Parents and family roots", houses=[4, 9], karakas=["Sun", "Moon"]),
}


def _dig_pts(p: str, sign: int) -> int:
    if p in ("Rahu", "Ketu"):
        return 0
    d = ac.dignity(p, sign)
    return 2 if d in ("Exalted", "Own sign") else 1 if d == "Friendly sign" else -2 if d == "Debilitated" \
        else -1 if d == "Enemy sign" else 0


def varga_reading(ch: ac.Chart, d: int) -> dict:
    info = dict(VARGA_INFO[d])
    if d == 9 and ch.sex == "female":
        info["karakas"] = ["Jupiter", "Venus"]
    v = ac.varga_chart(ch, d)
    asc = v["Asc"]
    hv = {p: (v[p] - asc) % 12 + 1 for p in ac.PLANETS}
    score, good, bad = 0, [], []
    if d == 2:
        sun_h = [p for p in ac.PLANETS[:7] if v[p] == 4]
        moon_h = [p for p in ac.PLANETS[:7] if v[p] == 3]
        ben_moon = [p for p in moon_h if p in NAT_BENEFIC]
        mal_sun = [p for p in sun_h if p in NAT_MALEFIC]
        score = len(ben_moon) + len(mal_sun) - 0.5 * (len(moon_h) - len(ben_moon)) - 0.5 * (len(sun_h) - len(mal_sun))
        style = ("through your own effort, authority and enterprise" if len(sun_h) > len(moon_h) else
                 "through people, steady saving and trusted relationships" if len(moon_h) > len(sun_h) else
                 "through a mix of personal effort and good relationships")
        good.append(f"You build wealth {style}.")
        if ben_moon:
            good.append(f"{', '.join(ben_moon)} in the Moon's half {'support' if len(ben_moon) > 1 else 'supports'} steady accumulation.")
        if mal_sun:
            good.append(f"{', '.join(mal_sun)} in the Sun's half {'give' if len(mal_sun) > 1 else 'gives'} drive to earn.")
    else:
        L = ac.SIGN_LORD[asc]
        pts = _dig_pts(L, v[L]) + (1 if hv[L] in KENDRA + (5, 9) else -1 if hv[L] in (6, 8, 12) else 0)
        score += pts
        (good if pts > 0 else bad if pts < 0 else good).append(
            f"The chart's rising lord {L} is {'well' if pts > 0 else 'poorly' if pts < 0 else 'fairly'} placed "
            f"({ac.dignity(L, v[L]).lower()}, {_ord(hv[L])} house).")
        for h in info["houses"]:
            hl = ac.SIGN_LORD[(asc + h - 1) % 12]
            if hl == L and h != 1:
                continue
            p2 = _dig_pts(hl, v[hl]) + (1 if hv[hl] in KENDRA + (5, 9, 11) else -1 if hv[hl] in (6, 8, 12) else 0)
            score += p2
            if h != 1 and (p2 != 0 or _dig_pts(hl, v[hl]) > 0):
                (good if p2 > 0 or (p2 == 0 and _dig_pts(hl, v[hl]) > 0) else bad).append(
                    f"The {_ord(h)} lord {hl} here is {ac.dignity(hl, v[hl]).lower()} in the "
                    f"{_ord(hv[hl])} house.")
        ben_k = [p for p in ("Jupiter", "Venus", "Mercury") if hv[p] in KENDRA + (5, 9)]
        mal_1 = [p for p in ("Saturn", "Mars", "Rahu", "Ketu") if hv[p] in (1, 7) and _dig_pts(p, v[p]) < 1]
        if ben_k:
            score += 0.5 * len(ben_k)
            good.append(f"{', '.join(ben_k)} in strong houses of this chart {'add' if len(ben_k) > 1 else 'adds'} support.")
        if mal_1:
            score -= 0.5 * len(mal_1)
            bad.append(f"{', '.join(mal_1)} on the main axis {'bring' if len(mal_1) > 1 else 'brings'} some pressure.")
    for k in info["karakas"]:
        kp = _dig_pts(k, v[k])
        score += kp
        if kp > 0:
            good.append(f"{k}, the natural significator, is {ac.dignity(k, v[k]).lower()} here.")
        elif kp < 0:
            bad.append(f"{k}, the natural significator, is {ac.dignity(k, v[k]).lower()} here.")
    if d == 9:
        varg = [p for p in ac.PLANETS[:7] if v[p] == ch.planets[p]["sign"]]
        if varg:
            score += 0.5 * len(varg)
            good.append(f"Vargottama (same sign in birth chart and Navamsa): {', '.join(varg)}. "
                        f"These planets keep their promise.")
    verdict = "Strong" if score >= 3 else "Good" if score >= 1 else "Average" if score >= -1 else "Needs effort"
    tone = {"Strong": "good", "Good": "good", "Average": "mixed", "Needs effort": "bad"}[verdict]
    return dict(d=d, name=info["name"], area=info["area"], asc=ac.SIGNS[asc], verdict=verdict, tone=tone,
                score=round(score, 1), good=good, bad=bad, chart=v)


def varga_readings(ch: ac.Chart) -> list[dict]:
    return [varga_reading(ch, d) for d in VARGA_INFO]


def varga_strength(ch: ac.Chart) -> list[dict]:
    """Each planet's dignity across D1, D2, D3, D4, D7, D9, D10, D12 (a simple Vimshopaka-style count)."""
    ds = [1, 2, 3, 4, 7, 9, 10, 12]
    charts = {d: ac.varga_chart(ch, d) for d in ds}
    out = []
    for p in ac.PLANETS[:7]:
        good = sum(1 for d in ds if _dig_pts(p, charts[d][p]) > 0)
        bad = sum(1 for d in ds if _dig_pts(p, charts[d][p]) < 0)
        word = ("Consistently strong" if good >= 5 else "Mostly strong" if good >= 4 and bad <= 1 else
                "Weak across charts" if bad >= 4 else "Mixed")
        out.append(dict(planet=p, good=good, bad=bad, of=len(ds), word=word,
                        vargottama=charts[9][p] == ch.planets[p]["sign"],
                        signs={f"D{d}": ac.SIGN_SHORT[charts[d][p]] for d in ds}))
    return sorted(out, key=lambda r: (-(r["good"] - r["bad"]), r["planet"]))


# ---------------------------------------------------------------------------
# Confidence meter
# ---------------------------------------------------------------------------

def confidence(ch: ac.Chart, md_list: list, now_jd: float) -> dict:
    """Each signal: (name, verdict +1/0/-1, plain reason)."""
    import varsha
    sig = []
    chain = ac.current_chain(md_list, now_jd)
    rows = [r for r in life.dasha_periods(ch, [chain[0]]) if r["start"] <= now_jd < r["end"]]
    if rows:
        r = rows[0]
        v = {"Good": 1, "Mixed": 0, "Challenging": -1}[r["rating"]]
        sig.append(("Main timing system (Vimshottari)", v,
                    f"{r['md']} – {r['ad']} period is rated {r['rating'].lower()}."))
    yd = ac.yogini_dasha(ch)
    yc = ac.current_chain(yd, now_jd)
    if yc:
        yl = ac.YOGINI_LORD[yc[0].lord]
        sub = ac.YOGINI_LORD[yc[1].lord] if len(yc) > 1 else yl
        n = 0.5 * life._nature(ch, yl) + 0.5 * life._nature(ch, sub)
        v = 1 if n >= 2 else -1 if n <= -1 else 0
        sig.append(("Second timing system (Yogini)", v,
                    f"{yc[0].lord} ({yl}) with {yc[1].lord if len(yc) > 1 else '-'} ({sub}) is "
                    f"{'favourable' if v > 0 else 'testing' if v < 0 else 'mixed'}."))
    av = ac.ashtakavarga(ch)
    for pl in ("Jupiter", "Saturn"):
        s = ac.sign_of(ac.sidereal_lon(now_jd, pl, ch.ayanamsa)[0])
        hm = (s - ch.moon_sign) % 12 + 1
        good_h = ac.GOOD_FROM_MOON[pl]
        b = av["bav"][pl][s]
        v = 1 if (hm in good_h and b >= 4) else -1 if (hm not in good_h and b <= 3) else 0
        sig.append((f"{pl} transit", v,
                    f"{pl} is {_ord(hm)} from your Moon ({'a good' if hm in good_h else 'a difficult'} position) "
                    f"with {b} of 8 support points."))
    sav = av["sav"]
    js = ac.sign_of(ac.sidereal_lon(now_jd, "Jupiter", ch.ayanamsa)[0])
    ms = ac.sign_of(ac.sidereal_lon(now_jd, "Saturn", ch.ayanamsa)[0])
    tot = sav[js] + sav[ms]
    v = 1 if tot >= 60 else -1 if tot < 50 else 0
    sig.append(("Ashtakavarga (overall support)", v,
                f"The signs Jupiter and Saturn occupy carry {tot} points together (56 is average)."))
    try:
        y = ac.jd_to_local(now_jd, ch.tz).year
        if varsha.solar_return(ch, y) > now_jd:
            y -= 1
        pr = varsha.plain_reading(varsha.varshaphal(ch, y))
        v = 1 if pr["score"] >= 60 else -1 if pr["score"] <= 40 else 0
        sig.append(("Birthday-year chart (Varshaphal)", v, f"This year's chart scores {pr['score']}/100."))
    except Exception:
        pass
    ss = [x for x in ac.sade_sati(ch, years_ahead=int((now_jd - ch.jd) / 365.25) + 2)
          if x["start"] <= now_jd <= x["end"]]
    if ss:
        sig.append(("Saturn phase", -1, f"{ss[0]['phase']} is running: extra patience needed."))
    else:
        sig.append(("Saturn phase", 1, "No Sade Sati or Ashtama Shani running."))
    pos = sum(1 for s in sig if s[1] > 0)
    neg = sum(1 for s in sig if s[1] < 0)
    n = len(sig)
    net = (pos - neg) / n if n else 0
    lean = ("Favourable" if net >= 0.4 else "Mildly favourable" if net >= 0.15 else
            "Testing" if net <= -0.4 else "Mildly testing" if net <= -0.15 else "Mixed")
    against = neg if net > 0 else pos if net < 0 else 0
    level = "High" if abs(net) >= 0.5 and against <= 1 else "Medium" if abs(net) >= 0.25 else "Low"
    side = max(pos, neg)
    if net > 0:
        msg = (f"{pos} of {n} methods lean favourable and {neg} lean testing. "
               + ("They agree well, so you can act with confidence." if level == "High" else
                  "On balance it is a good time; act, but keep a plan B." if level == "Medium" else
                  "Only a slight edge; move step by step."))
    elif net < 0:
        msg = (f"{neg} of {n} methods lean testing and {pos} lean favourable. "
               + ("They agree well: consolidate and avoid big risks." if level == "High" else
                  "On balance, be selective about new commitments." if level == "Medium" else
                  "Only a slight pull downward; normal work goes on, keep big risks small."))
    else:
        msg = f"Methods are balanced ({pos} favourable, {neg} testing): judge each matter on its own."
    pct = round(100 * side / n) if n else 0
    return dict(signals=sig, pos=pos, neg=neg, n=n, lean=lean, level=level, pct=pct, msg=msg)
