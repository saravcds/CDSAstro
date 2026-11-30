"""Jyotish Workbench - a Streamlit app for Vedic astrology calculations."""
import hmac
import json
import os
import time as _time
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

import astro_core as ac
from storage import Storage

st.set_page_config(page_title="Jyotish Workbench", page_icon="🪐", layout="wide")


def secret(name: str, default=None):
    """Read a value from Streamlit secrets, falling back to an environment variable."""
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:  # no secrets file configured
        pass
    return os.environ.get(name, default)


def require_password() -> None:
    """Block the app until the correct password is entered. Fails closed if none is set."""
    expected = secret("APP_PASSWORD")
    if not expected:
        st.error("This app is locked. Set APP_PASSWORD in the app's secrets (or environment) to enable sign-in.")
        st.stop()
    if st.session_state.get("authenticated"):
        return
    st.title("🪐 Jyotish Workbench")
    fails = st.session_state.get("login_fails", 0)
    wait_until = st.session_state.get("login_wait_until", 0.0)
    with st.form("login"):
        pw = st.text_input("Password", type="password")
        ok = st.form_submit_button("Sign in", type="primary")
    if ok:
        if _time.time() < wait_until:
            st.error(f"Too many attempts. Try again in {int(wait_until - _time.time()) + 1} seconds.")
        elif hmac.compare_digest(pw.encode(), str(expected).encode()):
            st.session_state.authenticated = True
            st.session_state.login_fails = 0
            st.rerun()
        else:
            fails += 1
            st.session_state.login_fails = fails
            if fails >= 5:
                st.session_state.login_wait_until = _time.time() + 30 * (fails - 4)
            st.error("Incorrect password.")
    st.stop()


require_password()

st.markdown("""
<style>
.sc {display:grid; grid-template-columns:repeat(4,1fr); grid-template-rows:repeat(4,minmax(78px,auto));
     gap:0; max-width:460px; border:1px solid rgba(128,128,128,.55); font-size:.92rem;}
.sc-cell {border:1px solid rgba(128,128,128,.45); padding:4px 6px; position:relative;}
.sc-asc {background:rgba(255,166,0,.13);}
.sc-sign {font-size:.7rem; opacity:.65;}
.sc-asctag {font-size:.68rem; font-weight:700; color:#d97706; margin-left:6px;}
.sc-pl {font-weight:600; margin-top:4px; line-height:1.35;}
.sc-center {grid-column:2 / span 2; grid-row:2 / span 2; display:flex; align-items:center;
     justify-content:center; text-align:center; font-weight:600; padding:8px; opacity:.85;
     border:1px solid rgba(128,128,128,.45);}
.small-note {font-size:.8rem; opacity:.7;}
.cards {display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:10px; margin:4px 0 16px;}
.card {border:1px solid rgba(128,128,128,.35); border-left:4px solid rgba(128,128,128,.5);
       border-radius:10px; padding:10px 12px;}
.card.good {border-left-color:#16a34a;} .card.bad {border-left-color:#dc2626;}
.card.mixed {border-left-color:#d97706;}
.card .lbl {font-size:.78rem; opacity:.7;}
.card .val {font-size:1.22rem; font-weight:650; line-height:1.3; word-break:break-word;}
.card .sub {font-size:.8rem; opacity:.75; margin-top:2px;}
</style>
""", unsafe_allow_html=True)

CITIES = {
    "Coimbatore, India": (11.0168, 76.9558, "Asia/Kolkata"),
    "Chennai, India": (13.0827, 80.2707, "Asia/Kolkata"),
    "Madurai, India": (9.9252, 78.1198, "Asia/Kolkata"),
    "Tiruchirappalli, India": (10.7905, 78.7047, "Asia/Kolkata"),
    "Bengaluru, India": (12.9716, 77.5946, "Asia/Kolkata"),
    "Hyderabad, India": (17.3850, 78.4867, "Asia/Kolkata"),
    "Secunderabad, India": (17.4399, 78.4983, "Asia/Kolkata"),
    "Visakhapatnam, India": (17.6868, 83.2185, "Asia/Kolkata"),
    "Vijayawada, India": (16.5062, 80.6480, "Asia/Kolkata"),
    "Kochi, India": (9.9312, 76.2673, "Asia/Kolkata"),
    "Thiruvananthapuram, India": (8.5241, 76.9366, "Asia/Kolkata"),
    "Mumbai, India": (19.0760, 72.8777, "Asia/Kolkata"),
    "Pune, India": (18.5204, 73.8567, "Asia/Kolkata"),
    "Nagpur, India": (21.1458, 79.0882, "Asia/Kolkata"),
    "Ahmedabad, India": (23.0225, 72.5714, "Asia/Kolkata"),
    "Delhi, India": (28.6139, 77.2090, "Asia/Kolkata"),
    "Jaipur, India": (26.9124, 75.7873, "Asia/Kolkata"),
    "Lucknow, India": (26.8467, 80.9462, "Asia/Kolkata"),
    "Chandigarh, India": (30.7333, 76.7794, "Asia/Kolkata"),
    "Dehradun, India": (30.3165, 78.0322, "Asia/Kolkata"),
    "Kolkata, India": (22.5726, 88.3639, "Asia/Kolkata"),
    "Guwahati, India": (26.1445, 91.7362, "Asia/Kolkata"),
    "Silchar, India": (24.8333, 92.7789, "Asia/Kolkata"),
    "Dubai, UAE": (25.2048, 55.2708, "Asia/Dubai"),
    "Abu Dhabi, UAE": (24.4539, 54.3773, "Asia/Dubai"),
    "Port of Spain, Trinidad": (10.6549, -61.5019, "America/Port_of_Spain"),
    "Kingston, Jamaica": (17.9712, -76.7936, "America/Jamaica"),
    "Willemstad, Curaçao": (12.1091, -68.9316, "America/Curacao"),
    "Oranjestad, Aruba": (12.5092, -70.0086, "America/Aruba"),
    "Paramaribo, Suriname": (5.8520, -55.2038, "America/Paramaribo"),
    "Singapore": (1.3521, 103.8198, "Asia/Singapore"),
    "London, UK": (51.5074, -0.1278, "Europe/London"),
    "New York, USA": (40.7128, -74.0060, "America/New_York"),
    "Washington DC, USA": (38.9072, -77.0369, "America/New_York"),
}
OTHER = "Other (enter coordinates)"
TZ_OPTIONS = sorted({v[2] for v in CITIES.values()} | {"UTC", "Asia/Kathmandu", "Asia/Colombo",
                                                         "Europe/Amsterdam", "America/Los_Angeles",
                                                         "America/Chicago", "Australia/Sydney"})
# ---------------------------------------------------------------------------
# Profiles and persistent storage
# ---------------------------------------------------------------------------
store = Storage(secret("GITHUB_TOKEN"), secret("GITHUB_DATA_REPO"),
                secret("GITHUB_DATA_PATH", "profiles.json"), secret("GITHUB_DATA_BRANCH"))
ON_CLOUD = bool(os.environ.get("STREAMLIT_SHARING_MODE") or os.path.isdir("/mount/src"))


def seed_profiles() -> dict:
    raw = secret("PROFILES_JSON")
    if not raw:
        return {}
    try:
        return json.loads(raw) if isinstance(raw, str) else {k: dict(v) for k, v in dict(raw).items()}
    except Exception:
        st.warning("PROFILES_JSON secret could not be read as JSON.")
        return {}


def load_profiles() -> dict:
    """Saved profiles win; the PROFILES_JSON secret only seeds storage the first time."""
    try:
        saved = store.load()
    except Exception as e:  # noqa: BLE001
        st.session_state.storage_error = f"Could not read saved people: {e}"
        saved = None
    return saved if saved is not None else seed_profiles()


def persist(message: str) -> bool:
    """Save all profiles. Returns True on success and records any error for the sidebar."""
    try:
        store.save(st.session_state.profiles, message)
        st.session_state.pop("storage_error", None)
        return True
    except Exception as e:  # noqa: BLE001
        st.session_state.storage_error = f"Save failed: {e}"
        return False


if "profiles" not in st.session_state:
    st.session_state.profiles = load_profiles()
profiles: dict = st.session_state.profiles


def fmt(jd: float, tz: str, with_time: bool = False) -> str:
    d = ac.jd_to_local(jd, tz)
    return d.strftime("%d %b %Y %H:%M") if with_time else d.strftime("%d %b %Y")


def hm(jd: float, tz: str) -> str:
    return ac.jd_to_local(jd, tz).strftime("%H:%M")


with st.sidebar:
    st.title("🪐 Jyotish Workbench")
    names = sorted(profiles)
    if "pending_sel" in st.session_state:
        st.session_state.person_sel = st.session_state.pop("pending_sel")
    if st.session_state.get("person_sel") not in names:
        st.session_state.pop("person_sel", None)
    sel = st.selectbox("Person", names, key="person_sel") if names else None
    if not store.is_github and ON_CLOUD:
        st.warning("New people are kept only until the app restarts. Set up GitHub storage "
                   "(GITHUB_TOKEN and GITHUB_DATA_REPO secrets) to save them permanently.")
    if st.session_state.get("storage_error"):
        st.error(st.session_state.storage_error)
    if st.session_state.get("flash"):
        st.success(st.session_state.pop("flash"))

    with st.expander("Add or edit a person", expanded=not names):
        base = profiles.get(sel, {}) if (sel and st.checkbox("Edit selected person", value=False)) else {}
        nm = st.text_input("Name", value=base.get("name", ""))
        _sex_opts = ["Not specified", "Male", "Female"]
        _sex_val = {"male": "Male", "female": "Female"}.get(base.get("sex", ""), "Not specified")
        sex_in = st.radio("Sex", _sex_opts, index=_sex_opts.index(_sex_val), horizontal=True,
                          help="Used to read the husband's or wife's significator and to set groom and bride in matching.")
        bd = st.date_input("Date of birth", value=date.fromisoformat(base["date"]) if base else date(1985, 1, 1),
                           min_value=date(1900, 1, 1), max_value=date(2100, 12, 31), format="DD/MM/YYYY")
        bt = st.time_input("Time of birth (24h)",
                           value=time.fromisoformat(base["time"]) if base else time(12, 0),
                           step=timedelta(minutes=1))
        city_opts = list(CITIES) + [OTHER]
        cidx = city_opts.index(base["place"]) if base.get("place") in CITIES else (len(city_opts) - 1 if base else 0)
        city = st.selectbox("Place of birth", city_opts, index=cidx)
        if city == OTHER:
            c1, c2 = st.columns(2)
            lat = c1.number_input("Latitude (N +)", value=float(base.get("lat", 0.0)), format="%.4f")
            lon = c2.number_input("Longitude (E +)", value=float(base.get("lon", 0.0)), format="%.4f")
            tz_default = base.get("tz", "Asia/Kolkata")
            tz = st.selectbox("Time zone", TZ_OPTIONS,
                              index=TZ_OPTIONS.index(tz_default) if tz_default in TZ_OPTIONS else 0)
            place = st.text_input("Place name", value=base.get("place_name", base.get("place", "")))
        else:
            lat, lon, tz = CITIES[city]
            place = city
            st.caption(f"{lat:.4f}, {lon:.4f} · {tz}")
        if st.button("Save person", type="primary", width="stretch", disabled=not nm.strip()):
            name = nm.strip()
            profiles[name] = dict(name=name, date=bd.isoformat(), time=bt.strftime("%H:%M"),
                                  lat=lat, lon=lon, tz=tz, place=place,
                                  sex={"Male": "male", "Female": "female"}.get(sex_in, ""))
            if persist(f"Save {name}"):
                st.session_state.flash = f"Saved {name} to {store.label}."
            st.session_state.pending_sel = name
            st.rerun()
        if sel and st.button(f"Delete {sel}", width="stretch"):
            profiles.pop(sel, None)
            if persist(f"Delete {sel}"):
                st.session_state.flash = f"Deleted {sel}."
            st.rerun()

    with st.expander("Import / export profiles"):
        up = st.file_uploader("Import profiles.json", type="json")
        if up is not None and st.button("Add these people", width="stretch"):
            try:
                data = json.load(up)
                profiles.update(data)
                if persist(f"Import {len(data)} profile(s)"):
                    st.session_state.flash = f"Imported and saved {len(data)} profile(s)."
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(f"Could not read file: {e}")
        st.download_button("Download profiles.json", json.dumps(profiles, indent=2),
                           file_name="profiles.json", mime="application/json",
                           width="stretch", disabled=not profiles)
        st.caption(f"Saving to: {store.label}")

    st.header("Settings")
    ayan = st.selectbox("Ayanamsa", list(ac.AYANAMSAS), index=0)
    node = st.radio("Rahu / Ketu", ["Mean", "True"], horizontal=True,
                    help="Mean node is the default in AstroSage and Jagannatha Hora. KP astrologers often use True.")
    year_len = st.selectbox("Dasha year length (days)", [365.25, 365.2425, 360.0], index=0)
    st.divider()
    if st.button("Sign out", width="stretch"):
        for k in ("authenticated", "pred_kind"):
            st.session_state.pop(k, None)
        st.rerun()


@st.cache_data(show_spinner=False)
def chart_for(name, d_iso, t_str, tz, lat, lon, place, ayan, node):
    dt = datetime.fromisoformat(f"{d_iso}T{t_str}")
    return ac.compute_chart(name, dt, tz, lat, lon, place, ayan, node)


@st.cache_data(show_spinner=False)
def dashas_for(key, _ch, yl):
    return ac.vimshottari(_ch, yl, depth=3)


@st.cache_data(show_spinner=False)
def yogini_for(key, _ch, yl):
    return ac.yogini_dasha(_ch, yl, cycles=3)


def get_chart(p: dict) -> ac.Chart:
    c = chart_for(p["name"], p["date"], p["time"], p["tz"], float(p["lat"]), float(p["lon"]),
                  p.get("place", ""), ayan, node)
    c.sex = p.get("sex", "") or ""
    return c


def chart_key(p: dict) -> tuple:
    return (p["name"], p["date"], p["time"], p["tz"], p["lat"], p["lon"], ayan, node, year_len, p.get("sex", ""))


SOUTH_LAYOUT = [[11, 0, 1, 2], [10, None, None, 3], [9, None, None, 4], [8, 7, 6, 5]]


def south_chart(placements: dict, retro: set, title: str) -> str:
    asc = placements["Asc"]
    cells = {i: [] for i in range(12)}
    for p in ac.PLANETS:
        lab = ac.ABBR[p] + ("<sup>R</sup>" if p in retro else "")
        cells[placements[p]].append(lab)
    html = ['<div class="sc">']
    for r, row in enumerate(SOUTH_LAYOUT):
        for c, s in enumerate(row):
            if s is None:
                if r == 1 and c == 1:
                    html.append(f'<div class="sc-center">{title}</div>')
                continue
            cls = "sc-cell sc-asc" if s == asc else "sc-cell"
            tag = '<span class="sc-asctag">Asc</span>' if s == asc else ""
            html.append(f'<div class="{cls}" style="grid-row:{r + 1};grid-column:{c + 1}">'
                        f'<span class="sc-sign">{ac.SIGN_SHORT[s]}</span>{tag}'
                        f'<div class="sc-pl">{" ".join(cells[s])}</div></div>')
    html.append("</div>")
    return "".join(html)


def cards(items: list) -> None:
    """items: (label, value, sub, tone) with tone in good/bad/mixed/''."""
    html = ['<div class="cards">']
    for it in items:
        lbl, val, sub, tone = (list(it) + ["", ""])[:4]
        html.append(f'<div class="card {tone}"><div class="lbl">{lbl}</div><div class="val">{val}</div>'
                    f'<div class="sub">{sub}</div></div>')
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def hm_d(jd: float, tz: str, d: date) -> str:
    x = ac.jd_to_local(jd, tz)
    return x.strftime("%H:%M") + (" (+1)" if x.date() > d else "")


def location_picker(key: str, default_place: str, default: tuple):
    key = f"{key}_{sel}"
    opts = list(CITIES) + [OTHER]
    idx = opts.index(default_place) if default_place in CITIES else len(opts) - 1
    city = st.selectbox("Location", opts, index=idx, key=f"{key}_city")
    if city == OTHER:
        c1, c2, c3 = st.columns(3)
        la = c1.number_input("Lat", value=float(default[0]), format="%.4f", key=f"{key}_lat")
        lo = c2.number_input("Lon", value=float(default[1]), format="%.4f", key=f"{key}_lon")
        tz = c3.selectbox("Time zone", TZ_OPTIONS,
                          index=TZ_OPTIONS.index(default[2]) if default[2] in TZ_OPTIONS else 0,
                          key=f"{key}_tz")
        return la, lo, tz
    return CITIES[city]


import life  # noqa: E402
import pastlife  # noqa: E402
import predict as pr  # noqa: E402
import simple_text as T  # noqa: E402
import shadbala  # noqa: E402
import lifeq  # noqa: E402
import alerts as AL  # noqa: E402
import wellbeing as WB  # noqa: E402
import depth  # noqa: E402
import prashna as PQ  # noqa: E402
import varsha  # noqa: E402
import lalkitab  # noqa: E402
import karmic  # noqa: E402

ICON = {"good": "🟢", "bad": "🔴", "mixed": "🟡", "care": "🟠", "": "⚪"}


def tech(key: str) -> bool:
    return st.toggle("Show technical details", key=f"tech_{key}",
                     help="Tables, degrees and terms used by astrologers.")


def plain_list(items) -> None:
    """items: (title, text, tone)."""
    for title, text, tone in items:
        st.markdown(f"{ICON.get(tone, '⚪')} **{title}:** {text}")


def boxes(items) -> None:
    html = ['<div class="cards">']
    for title, text, tone in items:
        html.append(f'<div class="card {tone}"><div class="val" style="font-size:1rem">{title}</div>'
                    f'<div class="sub" style="font-size:.92rem;opacity:.92;white-space:normal">{text}</div></div>')
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def lucky_box(items) -> None:
    st.markdown("\n".join(f"- **{k}:** {v}" for k, v in items))


def score_tone(s: int) -> str:
    return "good" if s >= 60 else "mixed" if s >= 45 else "bad"


@st.cache_data(show_spinner=False)
def report_for(key, _ch, _md, day_iso):
    return T.my_report(_ch, _md, ac.to_jd(datetime.fromisoformat(day_iso + "T12:00"), _ch.tz))


@st.cache_data(show_spinner=False)
def plain_events_for(key, _ch, _md, j0, days, pd_):
    return T.plain_events(_ch, _md, j0, j0 + days, include_pd=pd_)


SS_PLAIN = {"phase 1": "Sade Sati begins: pressure builds slowly; control expenses and stay patient.",
            "phase 2": "Sade Sati peak: the most testing part; protect health, avoid big risks, work steadily.",
            "phase 3": "Sade Sati ends: pressure eases; results of hard work start coming.",
            "Ashtama": "Saturn in the 8th from the Moon: sudden obstacles and health care needed; go slowly.",
            "Kantaka": "Saturn in the 4th from the Moon: pressure at home or work; keep peace in the family."}


def ss_plain(phase: str) -> str:
    return next((v for k, v in SS_PLAIN.items() if k in phase), phase)


def life_event_plain(e) -> str:
    if e["kind"] == "Dasha":
        return f"{e['ad']} phase of your {e['md']} period" if e.get("md") != e.get("ad") else f"{e['md']} period begins"
    if e["kind"] == "Eclipse":
        return f"Eclipse touching your chart ({e['areas'].lower()})"
    return e["event"]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if not sel:
    st.title("Jyotish Workbench")
    st.info("Add a person in the sidebar to begin, or import a profiles.json file.")
    st.stop()

prof = profiles[sel]
ch = get_chart(prof)
tz0 = ch.tz
md_list = dashas_for(chart_key(prof), ch, year_len)
now_jd = ac.to_jd(datetime.now(ZoneInfo(tz0)).replace(tzinfo=None), tz0)
chain = ac.current_chain(md_list, now_jd)

st.title(f"{ch.name}")
st.caption(f"Born {ch.dt_local.strftime('%d %b %Y, %H:%M')} · {ch.place or f'{ch.lat:.2f}, {ch.lon:.2f}'} · "
           f"{ch.tz} · {ayan} ayanamsa {ch.ayan_value:.4f}° · {node} node")

today_iso0 = datetime.now(ZoneInfo(tz0)).date().isoformat()

tabs = st.tabs(["Birth chart", "Dashas", "Yogas & Jaimini", "Transits & key dates", "Daily",
                "Muhurta finder", "Compatibility", "Predictions", "Life questions", "Next 90 days",
                "Ask a question", "Life reading", "Past life", "Health watch", "About"])

# ---- Birth chart ------------------------------------------------------------
with tabs[0]:
    P = ch.planets
    moon = P["Moon"]
    rep = report_for(chart_key(prof), ch, md_list, today_iso0)
    secs = dict(rep["sections"])
    cards([("Rising sign (Lagna)", ac.SIGNS[ch.asc_sign], "your body, nature and how others see you"),
           ("Moon sign (Rashi)", ac.SIGNS[moon["sign"]], "your mind and emotions"),
           ("Birth star (Nakshatra)", ac.NAKSHATRAS[moon["nak"]], f"quarter {moon['pada']}"),
           ("Running period", " – ".join(p.lord for p in chain[:2]) or "-",
            f"until {fmt(chain[1].end, tz0)}" if len(chain) > 1 else "")])
    st.markdown("#### About you")
    st.markdown(" ".join(secs.get("About you", [])))
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Your strengths")
        for x in secs.get("Your strengths", []):
            st.markdown(f"- {x}")
    with c2:
        st.markdown("#### Things to work on")
        for x in secs.get("Things to work on", []):
            st.markdown(f"- {x}")
    st.markdown("#### Your planets in simple words")
    plain_list(T.planet_lines(ch))
    st.markdown("#### How strong each planet is")
    _sbr = shadbala.cached(ch)["planets"]
    import altair as alt
    _df = pd.DataFrame([{"Planet": p_, "Strength": round(v["ratio"] * 100),
                         "Level": shadbala.strength_word(v["ratio"]).capitalize()} for p_, v in _sbr.items()])
    _c = (alt.Chart(_df).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3)
          .encode(y=alt.Y("Planet:N", sort="-x", title=None), x=alt.X("Strength:Q", title="% of the classical minimum"),
                  color=alt.Color("Level:N", scale=alt.Scale(domain=["Very strong", "Strong", "Average", "Weak"],
                                                              range=["#15803d", "#22c55e", "#d97706", "#dc2626"]),
                                  legend=alt.Legend(orient="top", title=None)),
                  tooltip=["Planet", "Strength", "Level"]).properties(height=230))
    st.altair_chart(_c + alt.Chart(pd.DataFrame({"x": [100]})).mark_rule(strokeDash=[4, 4]).encode(x="x:Q"),
                    width="stretch")
    st.caption("Classical six-fold strength (Shadbala). 100% is the minimum a planet needs to give its full results.")
    st.markdown("#### Lucky for you")
    lucky_box(rep["lucky"])
    st.caption("Gemstones are traditional; please consult an astrologer before wearing one.")

    col1, col2 = st.columns(2)
    retro = {p for p in ac.PLANETS if P[p]["retro"]}
    with col1:
        st.subheader("D1 Rasi chart")
        st.markdown(south_chart(ac.varga_chart(ch, 1), retro, "Rasi (D1)<br>South Indian"),
                    unsafe_allow_html=True)
    with col2:
        vsel = st.selectbox("Divisional chart", [k for k in ac.VARGAS if k != 1],
                            index=4, format_func=lambda k: ac.VARGAS[k])
        st.subheader(ac.VARGAS[vsel].split(" (")[0])
        st.markdown(south_chart(ac.varga_chart(ch, vsel), retro, ac.VARGAS[vsel].replace(" (", "<br>(")),
                    unsafe_allow_html=True)

    st.markdown("#### Your divisional charts")
    st.caption("Each divisional chart zooms into one part of life. They show whether the promise of the "
               "birth chart holds up in that area.")
    _vr = depth.varga_readings(ch)
    cards([(v_["area"].split(",")[0].split(" and ")[0], v_["verdict"], v_["name"], v_["tone"]) for v_ in _vr[:4]])
    cards([(v_["area"].split(",")[0].split(" and ")[0], v_["verdict"], v_["name"], v_["tone"]) for v_ in _vr[4:]])
    _vsel = st.selectbox("Read a divisional chart", range(len(_vr)), key="varga_read",
                         format_func=lambda i: f"{_vr[i]['name']}: {_vr[i]['area']}")
    _v = _vr[_vsel]
    st.markdown(f"**{_v['name']} ({_v['area'].lower()}): {_v['verdict']}.** Rising sign of this chart: {_v['asc']}.")
    c1_, c2_ = st.columns(2)
    with c1_:
        st.markdown("**Supports**")
        for x_ in _v["good"] or ["Nothing special; results depend on the birth chart."]:
            st.markdown(f"- {x_}")
    with c2_:
        st.markdown("**Weak points**")
        for x_ in _v["bad"] or ["Nothing major."]:
            st.markdown(f"- {x_}")
    _vs = depth.varga_strength(ch)
    st.markdown("**Planet strength across all divisional charts:** " + "; ".join(
        f"{r_['planet']} {r_['word'].lower()} ({r_['good']} of {r_['of']} good)" + (", vargottama" if r_["vargottama"] else "")
        for r_ in _vs) + ".")
    if tech("chart"):
        st.subheader("Planets")
        d9 = ac.varga_chart(ch, 9)
        rows = []
        for p in ac.PLANETS:
            d = P[p]
            rows.append({"Planet": p, "Sign": ac.SIGNS[d["sign"]], "Degree": ac.fmt_deg(d["lon"]),
                         "Nakshatra": f"{ac.NAKSHATRAS[d['nak']]} {d['pada']}", "House": d["house"],
                         "Dignity": d["dignity"], "Retro": "R" if d["retro"] else "",
                         "Combust": "C" if d["combust"] else "",
                         "Star lord": d["star_lord"], "Sub lord (KP)": d["sub_lord"],
                         "Sub-sub": d["subsub_lord"], "KP house": d["kp_house"],
                         "Vargottama": "Yes" if d9[p] == d["sign"] else "",
                         "Aspects houses": ", ".join(map(str, ac.aspected_houses(p, d["house"]))),
                         "Function": ac.functional_nature(ch, p)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

        with st.expander("Readings (rule-based)", expanded=True):
            st.markdown(f"**Ascendant {ac.SIGNS[ch.asc_sign]}:** {ac.LAGNA_TRAITS[ch.asc_sign]}")
            st.markdown(f"**Moon in {ac.SIGNS[moon['sign']]} (emotional nature):** {ac.LAGNA_TRAITS[moon['sign']]}")
            for p in ac.PLANETS:
                st.markdown("- " + ac.planet_reading(ch, p))

        with st.expander("House lords"):
            st.dataframe(pd.DataFrame([{"House": h, "Sign": ac.SIGNS[(ch.asc_sign + h - 1) % 12],
                                        "Lord": ch.lord_of_house(h),
                                        "Lord placed in house": P[ch.lord_of_house(h)]["house"],
                                        "Themes": ac.HOUSE_THEMES[h]} for h in range(1, 13)]),
                         hide_index=True, width="stretch")

        with st.expander("KP cusps (Placidus)"):
            cr = []
            for i, cl in enumerate(ch.cusps):
                sl, st_l, sub, ss = ac.kp_lords(cl)
                cr.append({"Cusp": i + 1, "Sign": ac.SIGNS[ac.sign_of(cl)], "Degree": ac.fmt_deg(cl),
                           "Nakshatra": ac.NAKSHATRAS[ac.nak_of(cl)], "Sign lord": sl, "Star lord": st_l,
                           "Sub lord": sub, "Sub-sub": ss})
            st.dataframe(pd.DataFrame(cr), hide_index=True, width="stretch")
            st.caption("For strict KP work, choose the KP (Krishnamurti) ayanamsa in Settings.")
        with st.expander("Shadbala (six-fold strength, virupas)"):
            _sb = shadbala.cached(ch)["planets"]
            _rows = []
            for _lab, _f in [("Sthana (position)", lambda v: v["sthana"]["total"]), ("Dig (direction)", lambda v: v["dig"]),
                             ("Kala (time)", lambda v: v["kala"]["total"]), ("Chesta (motion)", lambda v: v["chesta"]),
                             ("Naisargika (natural)", lambda v: v["naisargika"]), ("Drik (aspects)", lambda v: v["drik"]),
                             ("Total (virupas)", lambda v: v["total"]), ("Rupas", lambda v: v["rupas"]),
                             ("Required rupas", lambda v: v["required"]), ("Ratio", lambda v: v["ratio"]),
                             ("Rank", lambda v: v["rank"])]:
                _rows.append({"": _lab, **{p_: round(_f(v), 2) for p_, v in _sb.items()}})
            st.dataframe(pd.DataFrame(_rows), hide_index=True, width="stretch")
            st.caption("Parashara's Shadbala. Checked against AstroSage: totals agree within about 3%.")
        with st.expander("Ashtakavarga (points by sign)"):
            _av = ac.ashtakavarga(ch)
            _rows = [{"Planet": p_, **{ac.SIGN_SHORT[i]: _av["bav"][p_][i] for i in range(12)}} for p_ in _av["bav"]]
            _rows.append({"Planet": "Total (SAV)", **{ac.SIGN_SHORT[i]: _av["sav"][i] for i in range(12)}})
            st.dataframe(pd.DataFrame(_rows), hide_index=True, width="stretch")
            st.caption("Signs with 28 or more total points give easier results when planets pass through them.")

# ---- Dashas -----------------------------------------------------------------
with tabs[1]:
    st.markdown("A **dasha** is a planetary period. Each period brings that planet's themes to the front of "
                "your life: a strong, friendly planet gives an easier period, a weak one asks for more care.")
    _cf = depth.confidence(ch, md_list, now_jd)
    st.markdown("#### How sure is the reading right now?")
    _ctone = "good" if "favourable" in _cf["lean"].lower() else "bad" if "testing" in _cf["lean"].lower() else "mixed"
    cards([("Overall picture", _cf["lean"], f"{_cf['pos']} favourable · {_cf['neg']} testing · "
            f"{_cf['n'] - _cf['pos'] - _cf['neg']} neutral", _ctone),
           ("Confidence", _cf["level"], f"how clearly the {_cf['n']} methods point one way",
            _ctone if _cf["level"] != "Low" else "mixed")])
    st.markdown(_cf["msg"])
    plain_list([(n_, r_, "good" if v_ > 0 else "bad" if v_ < 0 else "mixed") for n_, v_, r_ in _cf["signals"]])
    _dd = depth.period_deep_dive(ch, md_list, now_jd)
    if _dd:
        st.markdown(f"#### Your current period in depth: {_dd['md'].lord} – {_dd['ad'].lord}")
        st.progress(_dd["progress"], text=f"{fmt(_dd['ad'].start, tz0)} → {fmt(_dd['ad'].end, tz0)} "
                                          f"({round(_dd['progress'] * 100)}% done)")
        _pc = st.columns(len(_dd["profiles"]))
        for col_, p_ in zip(_pc, _dd["profiles"]):
            with col_:
                st.markdown(f"{ICON[p_['tone']]} **{p_['role']}: {p_['planet']}**  \n"
                            f"*{p_['nature'].capitalize()} for you, {p_['strength']}*")
                st.markdown("\n".join(f"- {l_}" for l_ in p_["lines"]))
        st.markdown(f"{ICON[_dd['pair'][1]]} **How the two periods work together:** {_dd['pair'][0]}")
        st.markdown("**Life areas switched on now:** " + ", ".join(
            f"{'🟠' if t_ == 'care' else '🟢'} {a_.lower()}" for _, a_, t_ in _dd["activated"]))
        if _dd["rating"]:
            st.markdown(f"**What to do:** {_dd['rating']['guidance']}")
        st.markdown("**Phase by phase**")
        for ph_ in _dd["phases"]:
            st.markdown(f"{ICON[ph_['tone']]} {fmt(ph_['start'], tz0)} – {fmt(ph_['end'], tz0)} · "
                        f"**{ph_['lord']}**: {ph_['text']}{' ← now' if ph_['now'] else ''}")
        if _dd["next"]:
            st.markdown(f"**Next:** {_dd['next']['event']} from {fmt(_dd['next']['start'], tz0)} "
                        f"({_dd['next']['rating'].lower()}). {_dd['next']['guidance']}")
    st.markdown("#### Your life phases (next 15 years)")
    _dp = [r for r in life.dasha_periods(ch, md_list) if r["end"] > now_jd and r["start"] < now_jd + 365.25 * 15]
    _oi = {"Good": ("🟢", "good"), "Mixed": ("🟡", "mixed"), "Challenging": ("🔴", "needs care")}
    for r in _dp:
        _now = " ← you are here" if r["start"] <= now_jd < r["end"] else ""
        st.markdown(f"{_oi[r['rating']][0]} **{ac.jd_to_local(r['start'], tz0).strftime('%b %Y')} – "
                    f"{ac.jd_to_local(r['end'], tz0).strftime('%b %Y')} · {r['ad']} phase of {r['md']} period** "
                    f"({_oi[r['rating']][1]}){_now}  \n{r['guidance']}")
    if tech("dasha"):
        st.subheader("Vimshottari dasha")
        if chain:
            cards([(lvl, p.lord, f"{fmt(p.start, tz0)} → {fmt(p.end, tz0)}")
                   for lvl, p in zip(["Mahadasha", "Antardasha", "Pratyantar"], chain)])
            st.markdown(f"**Mahadasha {chain[0].lord}:** {ac.dasha_interpretation(ch, chain[0].lord)}")
            if len(chain) > 1:
                st.markdown(f"**Antardasha {chain[1].lord}:** {ac.dasha_interpretation(ch, chain[1].lord)}")

        md_rows = [{"": "▶" if chain and m is chain[0] else "", "Mahadasha": m.lord,
                    "Start": fmt(m.start, tz0), "End": fmt(m.end, tz0),
                    "Years": ac.DASHA_YEARS[m.lord]} for m in md_list]
        st.dataframe(pd.DataFrame(md_rows), hide_index=True, width="stretch")
        c1, c2 = st.columns(2)
        md_idx = c1.selectbox("Show antardashas of", range(len(md_list)),
                              index=md_list.index(chain[0]) if chain else 0,
                              format_func=lambda i: f"{md_list[i].lord} ({fmt(md_list[i].start, tz0)[-4:]}–{fmt(md_list[i].end, tz0)[-4:]})")
        md = md_list[md_idx]
        cur_ad = chain[1] if len(chain) > 1 and chain[0] is md else None
        ad_idx = c2.selectbox("Show pratyantars of", range(len(md.children)),
                              index=md.children.index(cur_ad) if cur_ad else 0,
                              format_func=lambda i: f"{md.lord}–{md.children[i].lord}")
        c1.dataframe(pd.DataFrame([{"": "▶" if a is cur_ad else "", "Antardasha": f"{md.lord}–{a.lord}",
                                    "Start": fmt(a.start, tz0), "End": fmt(a.end, tz0)} for a in md.children]),
                     hide_index=True, width="stretch")
        ad = md.children[ad_idx]
        cur_pd = chain[2] if len(chain) > 2 and chain[1] is ad else None
        c2.dataframe(pd.DataFrame([{"": "▶" if q is cur_pd else "", "Pratyantar": f"{md.lord}–{ad.lord}–{q.lord}",
                                    "Start": fmt(q.start, tz0), "End": fmt(q.end, tz0)} for q in ad.children]),
                     hide_index=True, width="stretch")

        st.subheader("Yogini dasha")
        yd = yogini_for(chart_key(prof), ch, year_len)
        ychain = ac.current_chain(yd, now_jd)
        if ychain:
            st.markdown(f"Current: **{ychain[0].lord}** ({ac.YOGINI_LORD[ychain[0].lord]}) "
                        f"{fmt(ychain[0].start, tz0)} → {fmt(ychain[0].end, tz0)}"
                        + (f" · sub-period **{ychain[1].lord}** ({ac.YOGINI_LORD[ychain[1].lord]}) until "
                           f"{fmt(ychain[1].end, tz0)}" if len(ychain) > 1 else ""))
        with st.expander("All Yogini periods"):
            st.dataframe(pd.DataFrame([{"": "▶" if ychain and y is ychain[0] else "", "Yogini": y.lord,
                                        "Planet": ac.YOGINI_LORD[y.lord], "Start": fmt(y.start, tz0),
                                        "End": fmt(y.end, tz0)} for y in yd]),
                         hide_index=True, width="stretch")

# ---- Yogas & doshas ----------------------------------------------------------
with tabs[2]:
    st.markdown("A **yoga** is a special combination of planets that gives a particular gift. "
                "A **dosha** is a condition that needs care or remedies.")
    st.markdown("#### Special combinations (yogas) in your chart")
    _ys = T.yoga_simple(ch)
    for x in _ys:
        st.success(x)
    if not _ys:
        st.info("No major classical yoga was found. Results come from the overall strength of the planets.")
    st.markdown("#### Doshas")
    for x in secs.get("Doshas (special conditions)", []):
        st.markdown(f"- {x}")
    _ml = next((x for x in secs.get("Love and marriage", []) if "Mars dosha" in x), None)
    if _ml:
        st.markdown(f"- {_ml}")
    st.markdown("#### Saturn's testing periods ahead")
    _ss = [s for s in ac.sade_sati(ch, 95) if s["end"] > now_jd][:6]
    for s_ in _ss:
        st.markdown(f"{'▶ ' if s_['start'] <= now_jd < s_['end'] else ''}**{fmt(s_['start'], tz0)} – "
                    f"{fmt(s_['end'], tz0)}**: {ss_plain(s_['phase'])}")
    if tech("yoga"):
        yogas = ac.detect_yogas(ch)
        st.subheader("Yogas found")
        for y in [y for y in yogas if y["present"]]:
            st.success(f"**{y['name']}** — {y['meaning']}  \n{y['detail']}")
        with st.expander("Yogas checked but not present"):
            for y in [y for y in yogas if not y["present"]]:
                st.markdown(f"- **{y['name']}**: {y['detail']}")
        st.caption("Automatic yoga detection covers common classical rules only.")

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Jaimini chara karakas")
            st.dataframe(pd.DataFrame([{"Karaka": k, "Planet": p, "Degree in sign": f"{d:.2f}°"}
                                       for k, p, d in ac.chara_karakas(ch)]),
                         hide_index=True, width="stretch")
        with c2:
            st.subheader("Functional nature")
            st.dataframe(pd.DataFrame([{"Planet": p, "Rules houses": ", ".join(map(str, ch.houses_owned(p))) or "-",
                                        "Nature": ac.functional_nature(ch, p)} for p in ac.PLANETS]),
                         hide_index=True, width="stretch")

        st.subheader("Saturn cycles: Sade Sati, Ashtama and Kantaka Shani")
        ss = ac.sade_sati(ch, 95)
        st.dataframe(pd.DataFrame([{"": "▶" if s["start"] <= now_jd < s["end"] else "", "Phase": s["phase"],
                                    "Saturn in": s["sign"], "From": fmt(s["start"], tz0),
                                    "To": fmt(s["end"], tz0)} for s in ss]),
                     hide_index=True, width="stretch", height=360)

# ---- Transits -----------------------------------------------------------------
with tabs[3]:
    c1, c2 = st.columns([1, 2])
    tdate = c1.date_input("Transit date", value=date.today(), format="DD/MM/YYYY", key="tr_date")
    tj = ac.to_jd(datetime(tdate.year, tdate.month, tdate.day, 12), tz0)
    st.markdown(f"#### The big planets for you on {tdate.strftime('%d %b %Y')}")
    st.caption("Slow planets shape the background of your life for months at a time.")
    plain_list(T.sky_now(ch, tj))
    st.markdown("#### What's coming up in the next 12 months")
    _pe = plain_events_for(chart_key(prof), ch, md_list, tj, 366, False)
    st.caption("🟢 helpful  🟠 needs some care")
    for d_, x_, t_ in _pe:
        st.markdown(f"{ICON.get(t_, '')} **{d_.strftime('%d %b %Y')}**: {x_}")
    if tech("transit"):
        st.subheader(f"Planets on {tdate.strftime('%d %b %Y')} (gochara)")
        gr = ac.gochara(ch, tj)
        st.dataframe(pd.DataFrame([{"Planet": r["planet"], "Sign": r["sign"], "Degree": r["degree"],
                                    "Nakshatra": r["nakshatra"], "R": "R" if r["retro"] else "",
                                    "House from Asc": r["house_from_asc"], "House from Moon": r["house_from_moon"],
                                    "Classical result": r["result"], "SAV points": r["sav"],
                                    "Own points (BAV)": "-" if r["bav"] is None else str(r["bav"])} for r in gr]),
                     hide_index=True, width="stretch")
        st.caption("Classical result uses the house from the natal Moon (gochara phala) with vedha (obstruction). "
                   "SAV = Sarva Ashtakavarga points of the sign (28+ is good); BAV = the planet's own points (4+ is good).")

        st.subheader("Key dates ahead")
        months = st.slider("Months ahead", 3, 60, 18)
        with st.spinner("Scanning transits, stations, eclipses and dasha changes..."):
            ev = ac.key_events(ch, tj, months, md_list)
        cats = sorted({e["category"] for e in ev})
        pick = st.multiselect("Show", cats, default=[c for c in cats if "sub-sub" not in c])
        st.dataframe(pd.DataFrame([{"Date": fmt(e["jd"], tz0), "Type": e["category"], "Event": e["event"]}
                                   for e in ev if e["category"] in pick]),
                     hide_index=True, width="stretch", height=520)

# ---- Daily --------------------------------------------------------------------
with tabs[4]:
    c1, c2 = st.columns([1, 2])
    dday = c1.date_input("Date", value=date.today(), format="DD/MM/YYYY", key="daily_date")
    with c2:
        la, lo, dtz = location_picker("daily", ch.place, (ch.lat, ch.lon, ch.tz))
    dr = T.day_reading(ch, md_list, dday, la, lo, dtz)
    cards([("This day", dr["verdict"], f"{dr['score']}/100", score_tone(dr["score"])),
           ("Best time", dr["best"].split(", ")[0], "start important work then" if "–" in dr["best"] else "", "good"),
           ("Avoid", dr["avoid"].split(" (")[0], "Rahu Kalam", "bad"),
           ("Lucky colour", dr["colour"].capitalize(), "for clothes or accessories")])
    st.markdown(f"#### {dday.strftime('%A %d %B')}: {dr['theme']}")
    boxes([(a, t_, "") for a, t_ in dr["areas"]])
    for n_ in dr["notes"]:
        st.warning(n_)
    st.markdown(f"**All good times:** {dr['best'] or 'no strong window; keep to routine work'}  \n"
                f"**Times to avoid:** {dr['avoid']}")
    if tech("daily"):
        fc = ac.daily_forecast(ch, dday, la, lo, dtz)
        pc = fc["panchang"]
        sc = fc["score"]
        cards([("Day rating", f"{sc}/100", "good day" if sc >= 65 else "mixed day" if sc >= 45 else "careful day",
                "good" if sc >= 65 else "mixed" if sc >= 45 else "bad"),
               ("Tara Bala (midday)", fc["tara"], ac.TARA_MEANING[fc["tara"]],
                {"good": "good", "bad": "bad", "mixed": "mixed"}[fc["tara_quality"]]),
               ("Moon", ac.SIGNS[fc["moon_sign"]],
                f"house {fc['house_from_asc']} from Asc · {fc['house_from_moon']} from Moon"),
               ("Weekday", pc["weekday"], f"lord {pc['vara_lord']}")])
        st.progress(fc["score"] / 100)
        for t in fc["text"]:
            st.markdown(f"- {t}")
        with st.expander("How the rating is built"):
            st.dataframe(pd.DataFrame([{"Factor": w, "Points": p} for w, p in fc["parts"]]),
                         hide_index=True, width="stretch")
            st.caption("Starts at 50. The rating is an indicator built from traditional rules, not a forecast.")

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Panchang")
            rows = [("Sunrise / sunset", f"{hm(pc['sunrise'], dtz)} / {hm(pc['sunset'], dtz)}")]
            for s, e, v in pc["tithi"]:
                rows.append(("Tithi", f"{ac.tithi_name(v)}  ({hm_d(s, dtz, dday)}–{hm_d(e, dtz, dday)})"))
            for s, e, (tn, tq) in fc["tara_segments"]:
                nk = ac.NAKSHATRAS[next(v for a, b, v in pc["nakshatra"] if a == s)]
                rows.append(("Nakshatra", f"{nk} – {tn} tara  ({hm_d(s, dtz, dday)}–{hm_d(e, dtz, dday)})"))
            for s, e, v in pc["moon_sign_segments"]:
                rows.append(("Moon sign", f"{ac.SIGNS[v]}  ({hm_d(s, dtz, dday)}–{hm_d(e, dtz, dday)})"))
            rows += [("Yoga (at sunrise)", pc["yoga"] + (" (inauspicious)" if pc["yoga"] in ac.BAD_YOGAS else "")),
                     ("Karana (at sunrise)", pc["karana"]),
                     ("Rahu Kalam", f"{hm(pc['rahu_kalam'][0], dtz)}–{hm(pc['rahu_kalam'][1], dtz)}"),
                     ("Yamagandam", f"{hm(pc['yamagandam'][0], dtz)}–{hm(pc['yamagandam'][1], dtz)}"),
                     ("Gulika", f"{hm(pc['gulika'][0], dtz)}–{hm(pc['gulika'][1], dtz)}"),
                     ("Abhijit muhurta", f"{hm(pc['abhijit'][0], dtz)}–{hm(pc['abhijit'][1], dtz)}")]
            st.dataframe(pd.DataFrame(rows, columns=["Item", "Value"]), hide_index=True, width="stretch",
                         height=36 * (len(rows) + 1) + 4)
            st.caption("Times marked (+1) fall after midnight, before the next sunrise.")
        with c2:
            st.subheader("Best windows today")
            if fc["good_windows"]:
                for s, e in fc["good_windows"]:
                    st.markdown(f"- **{hm(s, dtz)} – {hm(e, dtz)}**")
            else:
                st.markdown("No window combines a favourable star with no Rahu/Yama/Gulika period. "
                            "Keep the day for routine work.")
            st.caption("Daylight slots outside Rahu Kalam, Yamagandam and Gulika, while the star is favourable for this person.")

        st.subheader("Hour by hour (hora)")
        now_local = datetime.now(ZoneInfo(dtz))
        now_j = ac.to_jd(now_local.replace(tzinfo=None), dtz)
        st.dataframe(pd.DataFrame([{"": "▶" if h["start"] <= now_j < h["end"] else "",
                                    "Time": f"{hm(h['start'], dtz)}–{hm(h['end'], dtz)}",
                                    "Day/Night": "Day" if h["day"] else "Night", "Hora lord": h["lord"],
                                    "Good for": h["good_for"], "For this chart": h["for_you"]}
                                   for h in fc["horas"]]),
                     hide_index=True, width="stretch", height=600)

# ---- Muhurta ------------------------------------------------------------------
with tabs[5]:
    st.subheader("Find good dates and times")
    st.markdown("Choose what you want to do and a date range. The app finds days and times when the stars are friendly for you, and skips the bad periods of each day.")
    c1, c2 = st.columns(2)
    purpose = c1.selectbox("Purpose", list(ac.MUHURTA_PURPOSES))
    with c2:
        mla, mlo, mtz = location_picker("muh", ch.place, (ch.lat, ch.lon, ch.tz))
    c1, c2, c3 = st.columns(3)
    d0 = c1.date_input("From", value=date.today(), format="DD/MM/YYYY", key="m_from")
    d1 = c2.date_input("To", value=date.today() + timedelta(days=60), format="DD/MM/YYYY", key="m_to")
    hrs = c3.slider("Hours of day", 5, 21, (8, 18))
    c1, c2, c3, c4 = st.columns(4)
    shukla = c1.checkbox("Waxing moon only")
    ashtami = c2.checkbox("Avoid Ashtami", value=True)
    ecl = c3.number_input("Avoid days around eclipses", 0, 7, 3)
    others = ["(none)"] + [n for n in sorted(profiles) if n != sel]
    sec_name = c4.selectbox("Also good for", others)
    second = get_chart(profiles[sec_name]) if sec_name != "(none)" else None
    strict = st.toggle("Strict rising-sign rules (recommended)", value=True,
                       help="Checks the rising sign at the exact time: the right sign type for the purpose, no "
                            "malefic on the rising sign or in the 8th house, and the Moon not in the 6th, 8th or 12th.")
    if (d1 - d0).days > 400:
        st.warning("Please choose a range of up to about 13 months.")
    elif st.button("Find dates", type="primary"):
        with st.spinner("Searching..."):
            res = ac.find_muhurtas(ch, purpose, d0, d1, mla, mlo, mtz, shukla, ashtami, int(ecl),
                                   second, hrs, strict_lagna=strict)
            relaxed = False
            if not res and strict:
                res = ac.find_muhurtas(ch, purpose, d0, d1, mla, mlo, mtz, shukla, ashtami, int(ecl),
                                       second, hrs, strict_lagna=False)
                relaxed = bool(res)
        if not res:
            st.info("No window met every condition. Try a longer range or relax an option.")
        else:
            if relaxed:
                st.warning("No time passed the strict rising-sign rules in this range. These are the next best "
                           "times; consider a longer range for a stronger muhurta.")
            st.markdown(f"Rule for this purpose: {ac.LAGNA_RULE_TEXT[ac.MUHURTA_PURPOSES[purpose].get('lagna', 'any')]}.")
            def _ql(q):
                return ("🟢 Excellent" if q >= 80 else "🟢 Good" if q >= 60 else "🟡 Fair" if q >= 40
                        else "🟠 Acceptable")
            for r in sorted(res, key=lambda r: (-r["quality"], r["start"]))[:12]:
                why = ", ".join(r["lagna_notes"]) if r["lagna_notes"] else "rising sign is clean"
                st.markdown(f"{_ql(r['quality'])} **{r['date'].strftime('%a %d %b %Y')}, {hm(r['start'], mtz)}–"
                            f"{hm(r['end'], mtz)}**  \nRising sign {r['lagna']}; Moon in {r['nakshatra']}. {why[0].upper() + why[1:]}.")
            st.caption("Best times first. All times avoid Rahu Kalam, Yamagandam and Gulika.")
            if tech("muhurta"):
                st.dataframe(pd.DataFrame([{"Date": r["date"].strftime("%a %d %b %Y"),
                                            "Window": f"{hm(r['start'], mtz)}–{hm(r['end'], mtz)}",
                                            "Rising sign": r["lagna"], "Quality": r["quality"],
                                            "Nakshatra": r["nakshatra"], "Tara": r["tara"], "Tithi": r["tithi"],
                                            "Moon in house": r["moon_house"], "Notes": ", ".join(r["lagna_notes"])}
                                           for r in res]), hide_index=True, width="stretch")
    st.caption("Rules: purpose-specific stars, favourable Tara Bala, no Rikta tithi or Amavasya, Moon not in the "
               "8th/12th from the Ascendant or 8th from the Moon, outside Rahu Kalam/Yamagandam/Gulika, "
               "eclipse buffer, no Mercury retrograde for contracts and property, and checks on the rising sign "
               "at the chosen time (sign type, 8th house, malefics on the rising sign, benefics in good houses).")

# ---- Compatibility ------------------------------------------------------------
with tabs[6]:
    others = [n for n in sorted(profiles) if n != sel]
    if not others:
        st.info("Add a second person to compare charts.")
    else:
        c1, c2 = st.columns(2)
        other = c1.selectbox("Compare with", others)
        mode = c2.radio("Type", ["Professional / friendship", "Marriage (Ashtakoota)"], horizontal=True)
        ob = get_chart(profiles[other])
        if mode.startswith("Marriage"):
            _sa, _sb = ch.sex, ob.sex
            if {_sa, _sb} == {"male", "female"}:
                groom_is_a = _sa == "male"
                st.caption(f"Groom: {sel if groom_is_a else other} · Bride: {other if groom_is_a else sel} "
                           "(from the profiles).")
            else:
                if _sa and _sa == _sb:
                    st.info("Both profiles have the same sex. Ashtakoota is designed for a groom and a bride, "
                            "so treat the score as a general compatibility guide.")
                elif not (_sa and _sb):
                    st.caption("Tip: set Male or Female in each profile and the app picks groom and bride for you.")
                groom_is_a = st.radio("Groom", [sel, other], horizontal=True) == sel
            g, b = (ch, ob) if groom_is_a else (ob, ch)
            mr = T.matching_reading(g, b)
            cards([("Match score", f"{mr['total']:g} / 36", mr["verdict"],
                    "good" if mr["total"] >= 24 else "mixed" if mr["total"] >= 18 else "bad")])
            for x in mr["points"][1:]:
                st.markdown(f"- {x}")
            for cx in (g, b):
                mk = ac.manglik(cx)
                st.markdown(f"- **{cx.name}**: " + ac.manglik_text(cx).replace("Your chart has", "has")
                            .replace(" in your chart", "").replace("No Mars dosha", "no Mars dosha"))
        sy = ac.synastry(ch, ob, 5.0)
        st.markdown("#### Working together")
        _ta, _tb = sy["tara_a_to_b"], sy["tara_b_to_a"]
        def _rel(txt, what):
            if txt.startswith("6/8"):
                return f"Your {what} work differently; misunderstandings can happen, so agree things clearly and in writing.", "bad"
            if txt.startswith("2/12"):
                return f"Your {what} pull in slightly different directions; keep money and roles clearly defined.", "mixed"
            return f"Your {what} fit well together.", "good"
        _m, _mt = _rel(sy["moon_relation"], "emotions and moods")
        _a, _at = _rel(sy["asc_relation"], "personal styles")
        boxes([(f"{other} for {sel}", f"A '{ac.TARA_MEANING[_ta[0]]}' influence.", _ta[1]),
               (f"{sel} for {other}", f"A '{ac.TARA_MEANING[_tb[0]]}' influence.", _tb[1]),
               ("Mind and mood", _m, _mt), ("Personal style", _a, _at)])
        st.markdown("#### Karmic synastry (past-life connection)")
        st.caption("Traditional past-life signs between the two charts. This kind of reading is symbolic and "
                   "can't be proven, so treat it as a way to understand the pattern, not as fact.")
        kr = karmic.karmic_synastry(ch, ob)
        cards([("Past-life link", kr["verdict"], "", kr["tone"]),
               ("Ally signs", str(kr["scores"]["ally"]), "friendship and support", "good"),
               ("Duty signs", str(kr["scores"]["duty"]), "debts or duties to settle", "mixed"),
               ("Rivalry signs", str(kr["scores"]["rival"]), "friction carried over",
                "bad" if kr["scores"]["rival"] >= 2 else "")])
        st.markdown(kr["headline"])
        if kr["bond"]:
            st.markdown("**Signs of an old bond**")
            for x in kr["bond"]:
                st.markdown(f"- {x}")
        st.markdown("**What each is to the other**")
        for x in kr["roles"]:
            st.markdown(f"- {x}")
        _sd = kr["story_detail"]
        st.markdown("**The likely past-life story**")
        _rows = [("Who they were", _sd["roles"]), ("The bond", _sd["bond"]), ("Where", _sd["setting"])]
        _rows += [("Inner circle", x) for x in _sd["extra"]]
        if _sd["unfinished"]:
            _rows.append(("Left unfinished", _sd["unfinished"]))
        if _sd["friction"]:
            _rows.append(("Friction", _sd["friction"]))
        _rows.append(("This life", _sd["task"]))
        for _k, _v in _rows:
            st.markdown(f"- **{_k}:** {_v}")
        if kr["cautions"]:
            st.markdown("**For this life**")
            for x in kr["cautions"]:
                st.markdown(f"- {x}")
        if st.toggle("Show past-life contact details", key="tech_karmic",
                     help="The close planet contacts the past-life reading is built from."):
            st.dataframe(pd.DataFrame([{"From": c["frm"], "Planet": c["planet"], "Contact": c["kind"],
                                        "To": c["to"], "Point": c["point"], "Orb (°)": round(c["orb"], 1)}
                                       for c in kr["contacts"]] or [{"From": "-", "Planet": "-", "Contact": "-",
                                                                     "To": "-", "Point": "-", "Orb (°)": 0.0}]),
                         hide_index=True, width="stretch")
            st.caption("Close contacts (within 6°) from Jupiter, Saturn, Rahu and Ketu to the other chart's key points.")
        if tech("compat"):
            if mode.startswith("Marriage"):
                pass
                g, b = (ch, ob) if groom_is_a else (ob, ch)
                rows = ac.ashtakoota(g, b)
                total = sum(r["score"] for r in rows)
                verdict = ("Excellent" if total >= 28 else "Good" if total >= 24 else
                           "Acceptable" if total >= 18 else "Below the usual threshold of 18")
                cards([("Ashtakoota score", f"{total:g} / 36", verdict,
                        "good" if total >= 24 else "mixed" if total >= 18 else "bad")])
                st.dataframe(pd.DataFrame([{"Koota": r["koota"], "Score": f"{r['score']:g} / {r['max']}",
                                            f"{g.name} / {b.name}": r["detail"]} for r in rows]),
                             hide_index=True, width="stretch")
                mg = st.columns(2)
                for col, cx in zip(mg, (g, b)):
                    mk = ac.manglik(cx)
                    col.markdown(f"**{cx.name} – Mars dosha:** from Ascendant "
                                 f"{'yes' if mk['from_asc'] else 'no'}, from Moon {'yes' if mk['from_moon'] else 'no'}, "
                                 f"from Venus {'yes' if mk['from_venus'] else 'no'} (houses {mk['houses']})")
                st.caption("Ashtakoota uses the common North/South Indian tables; some schools differ slightly in "
                           "Vashya and Gana scoring and in dosha cancellations.")
            orb = st.slider("Orb for planet contacts (°)", 1.0, 8.0, 5.0, 0.5)
            sy = ac.synastry(ch, ob, orb)
            st.subheader("Working relationship")
            def tone_rel(txt):
                return "bad" if txt.startswith(("6/8", "2/12")) else "good"
            ta, tb = sy["tara_a_to_b"], sy["tara_b_to_a"]
            cards([(f"{other} is, for {sel}", ta[0], ac.TARA_MEANING[ta[0]], ta[1]),
                   (f"{sel} is, for {other}", tb[0], ac.TARA_MEANING[tb[0]], tb[1]),
                   ("Ascendants", sy["asc_relation"].split(" - ")[0], sy["asc_relation"].split(" - ")[-1],
                    tone_rel(sy["asc_relation"])),
                   ("Moon signs", sy["moon_relation"].split(" - ")[0], sy["moon_relation"].split(" - ")[-1],
                    tone_rel(sy["moon_relation"]))])
            la_, lb_, r1, r2 = sy["lagna_lords"]
            if la_ == lb_:
                st.markdown(f"Ascendant lords: both charts are ruled by **{la_}**.")
            else:
                st.markdown(f"Ascendant lords: {sel}'s **{la_}** treats {other}'s **{lb_}** as *{r1}*; "
                            f"{lb_} treats {la_} as *{r2}*.")
            st.markdown("**House overlays:** " + " · ".join(f"{k} {v}" for k, v in sy["overlays"].items()))
            st.dataframe(pd.DataFrame(sy["contacts"]).rename(columns={"contact": "Contact", "orb": "Orb (°)",
                                                                      "reading": "Reading"}),
                         hide_index=True, width="stretch")

    # ---- Predictions --------------------------------------------------------------------
    import predict as pr  # noqa: E402


    def _tone(score):
        return "good" if score >= 60 else "mixed" if score >= 45 else "bad"


    def _verdict(score):
        return "favourable" if score >= 60 else "mixed" if score >= 45 else "needs care"


    def _fmt_day(d):
        return d.strftime("%a %d %b")


    def area_boxes(items):
        html = ['<div class="cards">']
        for title, text, tone in items:
            html.append(f'<div class="card {tone}"><div class="val" style="font-size:1rem">{title}</div>'
                        f'<div class="sub" style="font-size:.9rem;opacity:.9">{text}</div></div>')
        html.append("</div>")
        st.markdown("".join(html), unsafe_allow_html=True)


    def bar(df, x, y, height=230):
        import altair as alt
        df = df.copy()
        df["Band"] = ["Favourable" if v >= 60 else "Mixed" if v >= 45 else "Needs care" for v in df[y]]
        c = (alt.Chart(df).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
             .encode(x=alt.X(f"{x}:N", sort=None, title=None, axis=alt.Axis(labelAngle=-45)),
                     y=alt.Y(f"{y}:Q", scale=alt.Scale(domain=[0, 100]), title=y),
                     color=alt.Color("Band:N", scale=alt.Scale(domain=["Favourable", "Mixed", "Needs care"],
                                                               range=["#16a34a", "#d97706", "#dc2626"]),
                                     legend=alt.Legend(orient="top", title=None)),
                     tooltip=[x, y, "Band"]).properties(height=height))
        rule = alt.Chart(pd.DataFrame({"n": [50]})).mark_rule(strokeDash=[4, 4], opacity=.5).encode(y="n:Q")
        st.altair_chart(c + rule, width="stretch")


    AREA_TONE = {"Supportive": "good", "Mixed / steady": "mixed", "Challenging": "bad"}


    def show_day(d, la, lo, tz):
        r = pr.predict_day(ch, md_list, d, la, lo, tz)
        fc = r["forecast"]
        cards([("Day rating", f"{fc['score']}/100", _verdict(fc["score"]), _tone(fc["score"])),
               ("Star of the day", fc["tara"], ac.TARA_MEANING[fc["tara"]], fc["tara_quality"]),
               ("Moon", f"House {fc['house_from_asc']}", ac.HOUSE_THEMES[fc["house_from_asc"]]),
               ("Running dasha", " – ".join(p.lord for p in r["chain"]), "Mahadasha – Antar – Pratyantar")])
        st.markdown(f"#### {_fmt_day(d)}: {r['headline']}")
        area_boxes([(k, v, "") for k, v in r["areas"].items()])
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Do**")
            for x in r["do"] or ["Keep to routine work."]:
                st.markdown(f"- {x}")
        with c2:
            st.markdown("**Avoid**")
            for x in r["avoid"]:
                st.markdown(f"- {x}")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Best windows**")
            for s, e in fc["good_windows"] or []:
                st.markdown(f"- {hm(s, tz)} – {hm(e, tz)}")
            if not fc["good_windows"]:
                st.markdown("- No strong window today; keep to routine work.")
        with c2:
            st.markdown("**Helpful hours (hora)**")
            for h in r["good_horas"]:
                st.markdown(f"- {hm(h['start'], tz)}–{hm(h['end'], tz)} {h['lord']}: {h['good_for']}")
        st.caption("Full panchang and all 24 horas are in the Daily tab.")


    def show_range(d, ndays, tz):
        r = pr.predict_range(ch, md_list, d, ndays, tz)
        rt = r["rating"]
        best = ", ".join(_fmt_day(x["date"]) for x in r["best"][:3])
        worst = ", ".join(_fmt_day(x["date"]) for x in r["worst"][:3])
        cards([("Overall rating", f"{rt['rating']}/100", _verdict(rt["rating"]), _tone(rt["rating"])),
               ("Best days", best, "strongest daily scores", "good"),
               ("Days to be careful", worst, "lowest daily scores", "bad"),
               ("Running dasha", " – ".join(p.lord for p in rt["chain"]),
                "; ".join(rt["notes"]) or "no Saturn pressure on the Moon")])
        df = pd.DataFrame({"Day": [x["date"].strftime("%d %b") for x in r["days"]],
                           "Score": [x["score"] for x in r["days"]]})
        bar(df, "Day", "Score")
        table = pd.DataFrame([{"Date": _fmt_day(x["date"]), "Score": x["score"],
                               "Star": f"{x['nakshatra']} ({x['tara']})",
                               "Moon": f"house {x['house_from_asc']}: {x['theme']}",
                               "Notes": ", ".join(x["flags"]), "Good for": ", ".join(x["good_for"])}
                              for x in r["days"]])
        if ndays <= 7:
            st.dataframe(table, hide_index=True, width="stretch")
        else:
            with st.expander("Day-by-day table", expanded=False):
                st.dataframe(table, hide_index=True, width="stretch", height=560)
        st.markdown("**Outlook by area**")
        area_boxes([(a["area"] + f" – {a['verdict']}", a["why"], AREA_TONE[a["verdict"]]) for a in r["areas"]])
        st.markdown("**Planets in this period**")
        for t in r["transits"]:
            st.markdown(f"- {t['text']} ({_fmt_day(ac.jd_to_local(t['start'], tz).date())} → "
                        f"{_fmt_day(ac.jd_to_local(t['end'], tz).date())}; classical result from Moon: {t['classical']})")
        if r["events"]:
            st.markdown("**Key dates**")
            st.dataframe(pd.DataFrame([{"Date": fmt(e["jd"], tz), "Event": e["event"]} for e in r["events"]]),
                         hide_index=True, width="stretch")
        st.caption("Overall rating: 60% average daily score, plus slow-planet transits (judged from both the Moon and "
                   "the Ascendant), Saturn cycles and the running dasha. 50 is neutral.")


    def show_year(d, tz):
        r = pr.predict_year(ch, md_list, d, tz)
        notes = sorted({n for m in r["months"] for n in m["notes"]})
        cards([("Year rating", f"{r['rating']}/100", _verdict(r["rating"]), _tone(r["rating"])),
               ("Best months", ", ".join(m["month"].strftime("%b %Y") for m in r["best"]), "highest ratings", "good"),
               ("Months needing care", ", ".join(m["month"].strftime("%b %Y") for m in r["worst"]),
                "lowest ratings", "bad"),
               ("Saturn cycle", "; ".join(notes) or "None active", "Sade Sati / Ashtama / Kantaka")])
        df = pd.DataFrame({"Month": [m["month"].strftime("%b %y") for m in r["months"]],
                           "Rating": [m["rating"] for m in r["months"]]})
        bar(df, "Month", "Rating", 240)
        st.dataframe(pd.DataFrame([{"Month": m["month"].strftime("%b %Y"), "Rating": m["rating"],
                                    "Good days": m["good_days"], "Hard days": m["hard_days"],
                                    "Dasha": m["dasha"], "Top dates": ", ".join(x.strftime("%d %b") for x in m["best_days"]),
                                    "Notes": "; ".join(m["notes"])} for m in r["months"]]),
                     hide_index=True, width="stretch")
        st.markdown("**Outlook by area**")
        area_boxes([(a["area"] + f" – {a['verdict']}", a["why"], AREA_TONE[a["verdict"]]) for a in r["areas"]])
        st.markdown("**Dasha periods this year**")
        for x in r["dashas"]:
            st.markdown(f"- **{x['period']}** ({fmt(x['start'], tz)} → {fmt(x['end'], tz)}): {x['meaning']}")
        st.markdown("**Major transits**")
        for t in r["transits"]:
            st.markdown(f"- {t['text']} ({fmt(t['start'], tz)} → {fmt(t['end'], tz)}; classical result from Moon: "
                        f"{t['classical']})")
        st.markdown("**Key dates**")
        st.dataframe(pd.DataFrame([{"Date": fmt(e["jd"], tz), "Type": e["category"], "Event": e["event"]}
                                   for e in r["events"]]), hide_index=True, width="stretch", height=420)
        st.caption("Monthly rating: 60% average daily score, plus slow-planet transits (from both the Moon and the "
                   "Ascendant), Saturn cycles and the running dasha. 50 is neutral.")

# ---- Predictions --------------------------------------------------------------


def _tone(score):
    return "good" if score >= 60 else "mixed" if score >= 45 else "bad"


def _verdict(score):
    return "favourable" if score >= 60 else "mixed" if score >= 45 else "needs care"


def _fmt_day(d):
    return d.strftime("%a %d %b")


def area_boxes(items):
    html = ['<div class="cards">']
    for title, text, tone in items:
        html.append(f'<div class="card {tone}"><div class="val" style="font-size:1rem">{title}</div>'
                    f'<div class="sub" style="font-size:.9rem;opacity:.9">{text}</div></div>')
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def bar(df, x, y, height=230):
    import altair as alt
    df = df.copy()
    df["Band"] = ["Favourable" if v >= 60 else "Mixed" if v >= 45 else "Needs care" for v in df[y]]
    c = (alt.Chart(df).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
         .encode(x=alt.X(f"{x}:N", sort=None, title=None, axis=alt.Axis(labelAngle=-45)),
                 y=alt.Y(f"{y}:Q", scale=alt.Scale(domain=[0, 100]), title=y),
                 color=alt.Color("Band:N", scale=alt.Scale(domain=["Favourable", "Mixed", "Needs care"],
                                                           range=["#16a34a", "#d97706", "#dc2626"]),
                                 legend=alt.Legend(orient="top", title=None)),
                 tooltip=[x, y, "Band"]).properties(height=height))
    rule = alt.Chart(pd.DataFrame({"n": [50]})).mark_rule(strokeDash=[4, 4], opacity=.5).encode(y="n:Q")
    st.altair_chart(c + rule, width="stretch")


AREA_TONE = {"Supportive": "good", "Mixed / steady": "mixed", "Challenging": "bad"}


def show_day(d, la, lo, tz):
    r = pr.predict_day(ch, md_list, d, la, lo, tz)
    fc = r["forecast"]
    cards([("Day rating", f"{fc['score']}/100", _verdict(fc["score"]), _tone(fc["score"])),
           ("Star of the day", fc["tara"], ac.TARA_MEANING[fc["tara"]], fc["tara_quality"]),
           ("Moon", f"House {fc['house_from_asc']}", ac.HOUSE_THEMES[fc["house_from_asc"]]),
           ("Running dasha", " – ".join(p.lord for p in r["chain"]), "Mahadasha – Antar – Pratyantar")])
    st.markdown(f"#### {_fmt_day(d)}: {r['headline']}")
    area_boxes([(k, v, "") for k, v in r["areas"].items()])
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Do**")
        for x in r["do"] or ["Keep to routine work."]:
            st.markdown(f"- {x}")
    with c2:
        st.markdown("**Avoid**")
        for x in r["avoid"]:
            st.markdown(f"- {x}")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Best windows**")
        for s, e in fc["good_windows"] or []:
            st.markdown(f"- {hm(s, tz)} – {hm(e, tz)}")
        if not fc["good_windows"]:
            st.markdown("- No strong window today; keep to routine work.")
    with c2:
        st.markdown("**Helpful hours (hora)**")
        for h in r["good_horas"]:
            st.markdown(f"- {hm(h['start'], tz)}–{hm(h['end'], tz)} {h['lord']}: {h['good_for']}")
    st.caption("Full panchang and all 24 horas are in the Daily tab.")


def show_range(d, ndays, tz):
    r = pr.predict_range(ch, md_list, d, ndays, tz)
    rt = r["rating"]
    best = ", ".join(_fmt_day(x["date"]) for x in r["best"][:3])
    worst = ", ".join(_fmt_day(x["date"]) for x in r["worst"][:3])
    cards([("Overall rating", f"{rt['rating']}/100", _verdict(rt["rating"]), _tone(rt["rating"])),
           ("Best days", best, "strongest daily scores", "good"),
           ("Days to be careful", worst, "lowest daily scores", "bad"),
           ("Running dasha", " – ".join(p.lord for p in rt["chain"]),
            "; ".join(rt["notes"]) or "no Saturn pressure on the Moon")])
    df = pd.DataFrame({"Day": [x["date"].strftime("%d %b") for x in r["days"]],
                       "Score": [x["score"] for x in r["days"]]})
    bar(df, "Day", "Score")
    table = pd.DataFrame([{"Date": _fmt_day(x["date"]), "Score": x["score"],
                           "Star": f"{x['nakshatra']} ({x['tara']})",
                           "Moon": f"house {x['house_from_asc']}: {x['theme']}",
                           "Notes": ", ".join(x["flags"]), "Good for": ", ".join(x["good_for"])}
                          for x in r["days"]])
    if ndays <= 7:
        st.dataframe(table, hide_index=True, width="stretch")
    else:
        with st.expander("Day-by-day table", expanded=False):
            st.dataframe(table, hide_index=True, width="stretch", height=560)
    st.markdown("**Outlook by area**")
    area_boxes([(a["area"] + f" – {a['verdict']}", a["why"], AREA_TONE[a["verdict"]]) for a in r["areas"]])
    st.markdown("**Planets in this period**")
    for t in r["transits"]:
        st.markdown(f"- {t['text']} ({_fmt_day(ac.jd_to_local(t['start'], tz).date())} → "
                    f"{_fmt_day(ac.jd_to_local(t['end'], tz).date())}; classical result from Moon: {t['classical']})")
    if r["events"]:
        st.markdown("**Key dates**")
        st.dataframe(pd.DataFrame([{"Date": fmt(e["jd"], tz), "Event": e["event"]} for e in r["events"]]),
                     hide_index=True, width="stretch")
    st.caption("Overall rating: 60% average daily score, plus slow-planet transits (judged from both the Moon and "
               "the Ascendant), Saturn cycles and the running dasha. 50 is neutral.")


def show_year(d, tz):
    r = pr.predict_year(ch, md_list, d, tz)
    notes = sorted({n for m in r["months"] for n in m["notes"]})
    cards([("Year rating", f"{r['rating']}/100", _verdict(r["rating"]), _tone(r["rating"])),
           ("Best months", ", ".join(m["month"].strftime("%b %Y") for m in r["best"]), "highest ratings", "good"),
           ("Months needing care", ", ".join(m["month"].strftime("%b %Y") for m in r["worst"]),
            "lowest ratings", "bad"),
           ("Saturn cycle", "; ".join(notes) or "None active", "Sade Sati / Ashtama / Kantaka")])
    df = pd.DataFrame({"Month": [m["month"].strftime("%b %y") for m in r["months"]],
                       "Rating": [m["rating"] for m in r["months"]]})
    bar(df, "Month", "Rating", 240)
    st.dataframe(pd.DataFrame([{"Month": m["month"].strftime("%b %Y"), "Rating": m["rating"],
                                "Good days": m["good_days"], "Hard days": m["hard_days"],
                                "Dasha": m["dasha"], "Top dates": ", ".join(x.strftime("%d %b") for x in m["best_days"]),
                                "Notes": "; ".join(m["notes"])} for m in r["months"]]),
                 hide_index=True, width="stretch")
    st.markdown("**Outlook by area**")
    area_boxes([(a["area"] + f" – {a['verdict']}", a["why"], AREA_TONE[a["verdict"]]) for a in r["areas"]])
    st.markdown("**Dasha periods this year**")
    for x in r["dashas"]:
        st.markdown(f"- **{x['period']}** ({fmt(x['start'], tz)} → {fmt(x['end'], tz)}): {x['meaning']}")
    st.markdown("**Major transits**")
    for t in r["transits"]:
        st.markdown(f"- {t['text']} ({fmt(t['start'], tz)} → {fmt(t['end'], tz)}; classical result from Moon: "
                    f"{t['classical']})")
    st.markdown("**Key dates**")
    st.dataframe(pd.DataFrame([{"Date": fmt(e["jd"], tz), "Type": e["category"], "Event": e["event"]}
                               for e in r["events"]]), hide_index=True, width="stretch", height=420)
    st.caption("Monthly rating: 60% average daily score, plus slow-planet transits (from both the Moon and the "
               "Ascendant), Saturn cycles and the running dasha. 50 is neutral.")


def simple_day(d, la, lo, tz):
    dr = T.day_reading(ch, md_list, d, la, lo, tz)
    cards([("This day", dr["verdict"], f"{dr['score']}/100", score_tone(dr["score"])),
           ("Best time", dr["best"].split(", ")[0], "", "good"),
           ("Avoid", dr["avoid"].split(" (")[0], "", "bad"),
           ("Lucky colour", dr["colour"].capitalize(), "")])
    st.markdown(f"#### {d.strftime('%A %d %B %Y')}: {dr['theme']}")
    boxes([(a, t_, "") for a, t_ in dr["areas"]])
    for n_ in dr["notes"]:
        st.warning(n_)
    st.markdown(f"**Good times:** {dr['best'] or 'keep to routine work'}  \n**Avoid:** {dr['avoid']}")


def simple_range(d, ndays, tz):
    rr = T.range_reading(ch, md_list, d, ndays, tz)
    st.markdown(f"#### {rr['intro']}")
    bar(pd.DataFrame({"Day": [x["date"] for x in rr["daily"]], "Score": [x["score"] for x in rr["daily"]]}),
        "Day", "Score")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Best days**")
        for x in rr["best"]:
            st.markdown(f"- 🟢 {x}")
    with c2:
        st.markdown("**Days to take it easy**")
        for x in rr["careful"]:
            st.markdown(f"- 🔴 {x}")
    st.markdown("**By area of life**")
    boxes([(a, t_, "") for a, t_ in rr["areas"]])
    if rr["events"]:
        st.markdown("**Important dates**")
        for d_, x_, t_ in rr["events"]:
            st.markdown(f"- {ICON.get(t_, '')} **{d_.strftime('%a %d %b')}**: {x_}")
    if ndays <= 7:
        st.markdown("**Day by day**")
        for x in rr["daily"]:
            st.markdown(f"- {ICON[score_tone(x['score'])]} **{x['date']}**: {x['theme']}"
                        + (f" ({x['note']})" if x["note"] else ""))


def simple_year(d, tz):
    yr = T.year_reading(ch, md_list, d, tz)
    st.markdown(f"#### {yr['intro']}")
    bar(pd.DataFrame({"Month": [m["month"][:3] + " " + m["month"][-2:] for m in yr["months"]],
                      "Rating": [m["rating"] for m in yr["months"]]}), "Month", "Rating", 240)
    tone_icon = {"Favourable": "🟢 Favourable", "Steady": "🟡 Steady", "Needs care": "🔴 Needs care"}
    for m in yr["months"]:
        st.markdown(f"{tone_icon[m['tone']].split(' ')[0]} **{m['month']}** ({m['tone'].lower()}): "
                    f"{m['text'][0].upper() + m['text'][1:]}")
    st.markdown("**By area of life**")
    boxes([(a, t_, "") for a, t_ in yr["areas"]])
    st.markdown("**Important dates this year**")
    for d_, x_, t_ in yr["events"]:
        st.markdown(f"{ICON.get(t_, '')} **{d_.strftime('%d %b %Y')}**: {x_}")
    show_varsha(d, tz)


@st.cache_data(show_spinner=False)
def varsha_for(key, _ch, year):
    return varsha.varshaphal(_ch, year)


def show_varsha(d, tz):
    jd_d = ac.to_jd(datetime(d.year, d.month, d.day, 12), tz)
    y = d.year if varsha.solar_return(ch, d.year) <= jd_d else d.year - 1
    v = varsha_for(chart_key(prof), ch, y)
    pr_ = varsha.plain_reading(v)
    st.markdown(f"#### Your birthday year (Varshaphal) {ac.jd_to_local(v['start'], tz).strftime('%b %Y')} – "
                f"{ac.jd_to_local(v['end'], tz).strftime('%b %Y')}")
    st.caption("A chart drawn for the moment the Sun returns to its birth position each year. It shows the theme "
               "of the year from one birthday to the next.")
    cards([("Year rating", f"{pr_['score']}/100", "from the year chart", score_tone(pr_["score"])),
           ("Year focus", f"House {v['muntha_house']}", "Muntha", "good" if v["muntha_house"] in (1, 2, 3, 5, 9, 10, 11) else "bad"),
           ("Ruling planet", v["year_lord"], shadbala.strength_word(v["shadbala"][v["year_lord"]]["ratio"])),
           ("Year rising sign", ac.SIGNS[v["chart"].asc_sign], "mood of the year")])
    for x in pr_["summary"]:
        st.markdown(f"- {x}")
    st.markdown("**The year in phases (Mudda dasha)**")
    for m in pr_["periods"]:
        st.markdown(f"{ICON.get(m['tone'], '')} **{ac.jd_to_local(m['start'], tz).strftime('%d %b %Y')} – "
                    f"{ac.jd_to_local(m['end'], tz).strftime('%d %b %Y')} · {m['lord']} phase**: {m['text']}")
    if tech(f"varsha_{y}"):
        a = v["chart"]
        st.dataframe(pd.DataFrame([{"Planet": p_, "Sign": ac.SIGNS[a.planets[p_]["sign"]],
                                    "Degree": ac.fmt_deg(a.planets[p_]["lon"]), "House": a.planets[p_]["house"],
                                    "Dignity": a.planets[p_]["dignity"]} for p_ in ac.PLANETS]
                                  + [{"Planet": "Ascendant", "Sign": ac.SIGNS[a.asc_sign], "Degree": ac.fmt_deg(a.asc),
                                      "House": 1, "Dignity": "-"}]), hide_index=True, width="stretch")
        st.markdown("**Panchadhikari (five office-bearers):** " + "; ".join(f"{k}: {p_}" for k, p_ in v["office"].items())
                    + f". Year lord chosen: **{v['year_lord']}** (strongest one aspecting the year's rising sign).")
        st.markdown(f"Muntha in {ac.SIGNS[v['muntha_sign']]}, house {v['muntha_house']} of the year chart "
                    f"(house {v['muntha_natal_house']} of the birth chart). Years completed: {v['years_completed']}.")


with tabs[7]:
    c1, c2 = st.columns([1, 2])
    pstart = c1.date_input("Starting from", value=date.today(), format="DD/MM/YYYY", key="pred_date")
    with c2:
        pla, plo, ptz = location_picker("pred", ch.place, (ch.lat, ch.lon, ch.tz))
    kind = st.session_state.get("pred_kind")
    bc = st.columns(4)
    for i, lab in enumerate(["Day", "Week", "Month", "Year"]):
        if bc[i].button(f"Predict {lab}", key=f"pred_btn_{lab}", width="stretch",
                        type="primary" if kind == lab else "secondary"):
            st.session_state.pred_kind = lab
            st.rerun()
    if not kind:
        st.info("Choose Day, Week, Month or Year.")
    else:
        with st.spinner(f"Working out the {kind.lower()}..."):
            if kind == "Day":
                simple_day(pstart, pla, plo, ptz)
            elif kind == "Week":
                simple_range(pstart, 7, ptz)
            elif kind == "Month":
                simple_range(pstart, 30, ptz)
            else:
                simple_year(pstart, ptz)
        if tech("pred"):
            with st.spinner("Adding the technical view..."):
                if kind == "Day":
                    show_day(pstart, pla, plo, ptz)
                elif kind == "Week":
                    show_range(pstart, 7, ptz)
                elif kind == "Month":
                    show_range(pstart, 30, ptz)
                else:
                    show_year(pstart, ptz)
        st.caption("Predictions are built from traditional rules applied to this chart. They show tendencies "
                   "and timing, not certainties.")

# ---- Life reading -------------------------------------------------------------------

# ---- Life questions --------------------------------------------------------------------

LEVEL_ICON = {"Strong": "🟢 Strong", "Good": "🟢 Good", "Possible": "🟡 Possible"}
CARE_ICON = {"Strong": "🔴 Higher care", "Good": "🟠 Care", "Possible": "🟡 Mild care"}


@st.cache_data(show_spinner="Studying your chart for the next ten years...")
def lifeq_for(key, _ch, _md, day_iso):
    njd = ac.to_jd(datetime.fromisoformat(day_iso + "T12:00"), _ch.tz)
    return {k: lifeq.answer(_ch, _md, k, njd) for k in lifeq.TOPICS}


def _span(w, tz):
    a = ac.jd_to_local(w["start"], tz).strftime("%b %Y")
    b = ac.jd_to_local(w["end"], tz).strftime("%b %Y")
    return a if a == b else f"{a} – {b}"


with tabs[8]:
    st.subheader(f"Life questions: {ch.name}")
    st.caption("When is something likely to happen? Each answer checks three things together: whether your "
               "birth chart promises it, whether your running period switches it on, and whether Jupiter and "
               "Saturn support it by transit at the same time.")
    LQ = lifeq_for(chart_key(prof), ch, md_list, today_iso0)
    _ov = []
    for k_, a_ in LQ.items():
        n_ = a_["next"]
        icon_ = CARE_ICON if a_["kind"] == "care" else LEVEL_ICON
        _ov.append({"Question": a_["title"], "In your chart": f"{a_['promise']['label']} ({a_['promise']['score']}/100)",
                    "Next window": (f"{icon_[n_['level']]}: {_span(n_, tz0)}" if n_ else "None in the next 10 years")})
    st.dataframe(pd.DataFrame(_ov), hide_index=True, width="stretch",
                 column_config={"Question": st.column_config.TextColumn(width="large")})
    _keys = list(LQ)
    _q = st.selectbox("Ask about", _keys, format_func=lambda k_: LQ[k_]["title"], key="lq_topic")
    A = LQ[_q]
    pr_ = A["promise"]
    _tone = "good" if pr_["score"] >= 65 else "mixed" if pr_["score"] >= 45 else "bad"
    cards([("In your birth chart", pr_["label"], f"{pr_['score']} / 100", _tone),
           ("Next window", _span(A["next"], tz0) if A["next"] else "-",
            (A["next"]["level"] if A["next"] else "none found") + (" (care)" if A["kind"] == "care" else ""),
            ("bad" if A["kind"] == "care" else "good") if A["next"] else ""),
           ("Key planets", pr_["karakas"].split(",")[0], "natural significator", "")])
    c1_, c2_ = st.columns(2)
    with c1_:
        st.markdown("**What supports it**")
        for x_ in pr_["helps"] or ["No strong support; results come through steady effort."]:
            st.markdown(f"- {x_}")
    with c2_:
        st.markdown("**What holds it back**")
        for x_ in pr_["hinders"] or ["Nothing major."]:
            st.markdown(f"- {x_}")
    st.markdown("#### " + ("Periods to take extra care" if A["kind"] == "care" else "Best windows in the next 10 years"))
    if not A["windows"]:
        st.info("No clear window in the next ten years. This does not mean it cannot happen; it means effort "
                "matters more than timing here.")
    for w in A["windows"]:
        icon_ = (CARE_ICON if A["kind"] == "care" else LEVEL_ICON)[w["level"]]
        peak_ = ac.jd_to_local(w["peak"], tz0).strftime("%b %Y")
        st.markdown(f"{icon_.split(' ')[0]} **{_span(w, tz0)}**: {' '.join(icon_.split(' ')[1:])} "
                    f"(peak around {peak_}; {w['chain'][0]} – {w['chain'][1]} period)  \n"
                    + "; ".join(w["why"]) + ".")
    boxes([("What to do in these windows", A["do"], "good"), ("What to avoid", A["avoid"], "bad")])
    if A["happened"]:
        st.caption(A["happened"])
    st.caption("Windows show when the stars support a matter most. Your own effort, choices and circumstances "
               "decide the outcome; use these as a guide, not a certainty.")
    if tech("lifeq"):
        prim_, sup_ = lifeq.significators(ch, _q)
        st.markdown(f"**Houses:** {', '.join(map(str, lifeq.TOPICS[_q]['houses']))} · "
                    f"**support houses:** {', '.join(map(str, lifeq.TOPICS[_q]['support'])) or '-'} · "
                    f"**divisional chart:** {('D' + str(lifeq.TOPICS[_q]['varga'])) if lifeq.TOPICS[_q]['varga'] else '-'}")
        st.markdown(f"**Primary significators:** {', '.join(sorted(prim_))} · **supporting:** {', '.join(sorted(sup_)) or '-'}")
        st.markdown(f"**Karakas:** {pr_['karakas']}")
        st.caption("Strong = sub-period lord linked to the matter + Jupiter and Saturn both on the house itself "
                   "(double transit). Good = linked period + double transit on the house or its lord, or strong "
                   "Jupiter support. Ashtakavarga: transit signs with 5+ points add strength, 3 or fewer reduce it.")


# ---- Next 90 days ----------------------------------------------------------------------

@st.cache_data(show_spinner="Scanning the next 90 days...")
def alerts_for(key, _ch, _md, d_iso, la, lo, tz, days):
    return AL.alerts(_ch, _md, date.fromisoformat(d_iso), la, lo, tz, days)


with tabs[9]:
    st.subheader(f"Next 90 days: {ch.name}")
    c1, c2 = st.columns([1, 2])
    a_start = c1.date_input("Starting from", value=date.today(), format="DD/MM/YYYY", key="al_date")
    with c2:
        ala, alo, atz = location_picker("al", ch.place, (ch.lat, ch.lon, ch.tz))
    items = alerts_for(chart_key(prof), ch, md_list, a_start.isoformat(), ala, alo, atz, 90)
    sm = AL.summary(items)
    nxt_c = next((i for i in sm["chandrashtama"]), None)
    cards([("Strong days", str(sm["n_good"]), "score 75 or more", "good"),
           ("Care alerts", str(sm["n_care"]), "go slow on these", "bad"),
           ("Next strong day", sm["best"][0]["day"].strftime("%a %d %b") if sm["best"] else "-",
            sm["best"][0]["title"].split("(")[-1].rstrip(")") if sm["best"] else "", "good"),
           ("Next Chandrashtama", nxt_c["day"].strftime("%a %d %b") if nxt_c else "-", "low-energy days", "mixed")])
    kinds = ["Best day", "Chandrashtama", "Weak star", "Period change", "Short phase", "Sky event", "Eclipse",
             "Saturn phase"]
    present = [k_ for k_ in kinds if any(i["kind"] == k_ for i in items)]
    show_k = st.multiselect("Show", present, default=[k_ for k_ in present if k_ != "Short phase"], key="al_kinds")
    TONE_IC = {"good": "🟢", "care": "🟠", "info": "🔵"}
    cur_m = None
    for it in items:
        if it["kind"] not in show_k:
            continue
        m_ = it["day"].strftime("%B %Y")
        if m_ != cur_m:
            st.markdown(f"#### {m_}")
            cur_m = m_
        st.markdown(f"{TONE_IC[it['tone']]} **{it['day'].strftime('%a %d %b')}: {it['title']}**  \n"
                    f"{it['text']}" + (f" *{it['do']}*" if it["do"] else ""))
    st.download_button("Add to my calendar (.ics)", AL.to_ics([i for i in items if i["kind"] in show_k], ch.name, atz),
                       file_name=f"{ch.name}_next_90_days.ics", mime="text/calendar", type="primary")
    st.caption("The calendar file works with Google Calendar, Outlook and Apple Calendar. Events are marked "
               "'free' so they don't block your schedule.")
    if tech("alerts"):
        st.dataframe(pd.DataFrame([{"Date": i["day"].isoformat(), "Kind": i["kind"], "Tone": i["tone"],
                                    "Title": i["title"], "Detail": i["text"]} for i in items]),
                     hide_index=True, width="stretch")
        st.caption("Strong day = daily score 75+ (Tara Bala, Chandra Bala, Moon's house, tithi, yoga, "
                   "Ashtakavarga). Weak star = Naidhana always; Vipat or Pratyak only when the day scores under 45. "
                   "Chhidra = the last short phase of a sub-period.")



# ---- Ask a question (Prashna) -----------------------------------------------------------

with tabs[10]:
    st.subheader("Ask a question (Prashna)")
    st.caption("Prashna is the traditional way to answer one specific question from a chart cast for the moment "
               "it is asked. It works best for a sincere question, asked once, when you truly want to know. "
               "It does not use the birth chart, so anyone can ask.")
    c1, c2 = st.columns([2, 1])
    q_key = c1.selectbox("Your question", list(PQ.QUESTIONS), key="pq_q",
                         format_func=lambda k_: PQ.QUESTIONS[k_][0])
    with c2:
        qla, qlo, qtz = location_picker("pq", "Hyderabad, India", (17.385, 78.4867, "Asia/Kolkata"))
    q_now = st.toggle("Use the current moment", value=True, key="pq_now")
    if q_now:
        q_dt = datetime.now(ZoneInfo(qtz)).replace(tzinfo=None, second=0, microsecond=0)
    else:
        cc1, cc2 = st.columns(2)
        q_d = cc1.date_input("Date asked", value=date.today(), format="DD/MM/YYYY", key="pq_d")
        q_t = cc2.time_input("Time asked", value=time(12, 0), key="pq_t")
        q_dt = datetime.combine(q_d, q_t)
    if st.button("Answer my question", type="primary", key="pq_go"):
        st.session_state.pq_res = PQ.judge(q_key, q_dt, qtz, qla, qlo, "", ayan, node)
    R = st.session_state.get("pq_res")
    if R:
        st.markdown(f"**{R['question']}** · asked {R['chart'].dt_local.strftime('%a %d %b %Y, %I:%M %p')}")
        cards([("Answer", R["verdict"], f"score {R['score']}", R["tone"]),
               ("Timing", R["timing"].split(":")[0].capitalize(), R["timing"].split(": ", 1)[-1], ""),
               ("Rising sign now", R["asc"], f"you: {R['l1']} · matter: {R['lh']}", "")])
        c1_, c2_ = st.columns(2)
        with c1_:
            st.markdown("**In favour**")
            for x_ in R["pro"] or ["-"]:
                st.markdown(f"- {x_}")
        with c2_:
            st.markdown("**Against**")
            for x_ in R["con"] or ["Nothing major."]:
                st.markdown(f"- {x_}")
        boxes([("What to do", R["advice"], R["tone"])])
        if tech("prashna"):
            pc_ = R["chart"]
            st.markdown(south_chart({p_: pc_.planets[p_]["sign"] for p_ in ac.PLANETS} | {"Asc": pc_.asc_sign},
                                    {p_ for p_ in ac.PLANETS if pc_.planets[p_]["retro"]}, "Prashna chart"),
                        unsafe_allow_html=True)
            st.caption(f"Question house: {R['house']} · rising lord {R['l1']} · house lord {R['lh']} · "
                       f"score ≥ 4 likely, 1 to 4 possible, below 1 unlikely.")


import life  # noqa: E402


@st.cache_data(show_spinner=False)
def life_for(key, _ch, _md, day_iso):
    return life.life_reading(_ch, _md, ac.to_jd(datetime.fromisoformat(day_iso + "T12:00"), _ch.tz))


@st.cache_data(show_spinner="Preparing the PDF report...")
def pdf_for(key, day_iso):
    import report_pdf
    lr_ = life_for(key, ch, md_list, day_iso)
    rp = report_for(key, ch, md_list, day_iso)
    njd = ac.to_jd(datetime.fromisoformat(day_iso + "T12:00"), tz0)
    moon_ = ch.planets["Moon"]
    cards_ = [("Rising sign (Lagna)", ac.SIGNS[ch.asc_sign], "nature and body", ""),
              ("Moon sign (Rashi)", ac.SIGNS[moon_["sign"]], "mind and emotions", ""),
              ("Birth star", ac.NAKSHATRAS[moon_["nak"]], f"quarter {moon_['pada']}", ""),
              ("Running period", " - ".join(p_.lord for p_ in lr_["chain"][:2]) or "-", "main and sub period", "")]
    areas_ = [(n_, a_["stars"], a_["verdict"]) for n_, a_ in lr_["areas"].items()]
    sbr = shadbala.cached(ch)["planets"]
    strength_ = sorted([(p_, round(v_["ratio"] * 100), shadbala.strength_word(v_["ratio"]).capitalize())
                        for p_, v_ in sbr.items()], key=lambda r: -r[1])
    tone_ = {"Good": "good", "Mixed": "mixed", "Challenging": "bad"}
    per_ = []
    for e in lr_["events"]:
        if e["end"] < njd or e["start"] > njd + 365.25 * 10:
            continue
        a_, b_ = ac.jd_to_local(e["start"], tz0).strftime("%b %Y"), ac.jd_to_local(e["end"], tz0).strftime("%b %Y")
        per_.append((a_ if a_ == b_ else f"{a_} - {b_}", life_event_plain(e), e["guidance"], tone_[e["rating"]]))
    year_ = None
    try:
        y_ = datetime.fromisoformat(day_iso).year
        if varsha.solar_return(ch, y_) > njd:
            y_ -= 1
        v_ = varsha.varshaphal(ch, y_)
        pr_ = varsha.plain_reading(v_)
        year_ = dict(title=f"Your birthday year {ac.jd_to_local(v_['start'], tz0).strftime('%b %Y')} - "
                           f"{ac.jd_to_local(v_['end'], tz0).strftime('%b %Y')}",
                     summary=pr_["summary"],
                     phases=[(f"{ac.jd_to_local(m['start'], tz0).strftime('%d %b')} - "
                              f"{ac.jd_to_local(m['end'], tz0).strftime('%d %b %Y')}", f"{m['lord']} phase",
                              m["text"], m["tone"]) for m in pr_["periods"]])
    except Exception:
        pass
    born = (f"Born {ch.dt_local.strftime('%d %b %Y, %I:%M %p')}, {ch.place or ''}")
    lk_ = [(f"{r['planet']} in your {r['house']} house ({r['status']})",
            f"Gives: {r['gift']} Watch: {r['watch']} Remedies: {' '.join(r['remedies'])}",
            {"helpful": "good", "mixed": "mixed", "troubled": "bad"}[r["status"]]) for r in lalkitab.reading(ch)]
    top_ = lalkitab.top_remedies(ch, lr_["chain"])
    return report_pdf.build(ch.name, born, cards_, areas_, rp["sections"], T.planet_lines(ch), strength_,
                            rp["lucky"], per_, year_, lalkitab=(top_, lk_))


RATING_ICON = {"Good": "🟢 Good", "Mixed": "🟡 Mixed", "Challenging": "🔴 Challenging"}
STAR_TONE = {5: "good", 4: "good", 3: "mixed", 2: "bad", 1: "bad"}


with tabs[11]:
    today_iso = datetime.now(ZoneInfo(tz0)).date().isoformat()
    with st.spinner("Building the life reading..."):
        lr = life_for(chart_key(prof), ch, md_list, today_iso)
    st.subheader(f"Life report: {ch.name}")
    _c1, _c2 = st.columns(2)
    with _c1:
        try:
            _pdf = pdf_for(chart_key(prof), today_iso)
            st.download_button("Download life report (PDF)", _pdf, file_name=f"{ch.name}_life_report.pdf",
                               mime="application/pdf", type="primary", width="stretch")
        except Exception as _e:  # keep the page working if PDF building fails
            st.caption(f"PDF report unavailable: {_e}")
    with _c2:
        st.download_button("Download as web page (HTML)", T.report_html(ch, rep).encode("utf-8"),
                           file_name=f"{ch.name}_life_report.html", mime="text/html", width="stretch")
    cards([(name, "★" * a["stars"] + "☆" * (5 - a["stars"]), a["verdict"], STAR_TONE[a["stars"]])
           for name, a in lr["areas"].items()])
    for title, body_ in rep["sections"]:
        if title in ("Doshas (special conditions)",):
            continue
        st.markdown(f"#### {title}")
        st.markdown(" ".join(body_))
    st.markdown("#### Lucky for you")
    lucky_box(rep["lucky"])
    _hg = WB.happiness_guide(ch, md_list, now_jd)
    st.markdown("#### Your happiness guide")
    st.markdown("\n".join(f"- {j_}" for j_ in _hg["joys"]))
    boxes([("Your best day", _hg["best_day"]["day"], "good"),
           ("Your best hour", f"The hour of {_hg['best_day']['planet']} (see Daily tab)", "good"),
           ("Ishta Devata", _hg["ishta"], "")])
    st.markdown(f"**{_hg['lesson']}**")
    st.markdown("**Remedies ladder**: start at step 1; most people never need step 4.")
    for t_, xs_ in _hg["ladder"]:
        st.markdown(f"*{t_}*  \n" + "  \n".join(f"• {x_}" for x_ in xs_))
    _others = [(n_, get_chart(p_)) for n_, p_ in profiles.items() if n_ != sel]
    _ag = WB.avoid_guide(ch, md_list, now_jd, _others)
    st.markdown("#### What to avoid")
    if _ag["saturn"] or _ag["periods"]:
        for r_ in _ag["saturn"] + _ag["periods"]:
            st.markdown(f"🟠 **{r_['when']}: {r_['what']}**  \n{r_['care']}")
    st.markdown("**Habits to watch**")
    st.markdown("\n".join(f"- {h_}" for h_ in _ag["habits"]))
    st.markdown("**Simple decision rules for you**")
    st.markdown("\n".join(f"- {r_}" for r_ in _ag["rules"]))
    if _ag["relations"]:
        st.markdown("**Relationships that need extra patience** (from your saved profiles)")
        st.markdown("\n".join(f"- {r_}" for r_ in _ag["relations"]))
    st.markdown("#### Lal Kitab remedies")
    st.caption("Lal Kitab is a separate, remedy-focused system. It does not change the ratings above. "
               "Remedies are simple and optional; follow the ones that feel right to you.")
    _top = lalkitab.top_remedies(ch, chain)
    if _top:
        boxes([(f"{p_} remedy", r_, "") for p_, r_ in _top])
    for r_ in lalkitab.reading(ch):
        _ic = {"helpful": "🟢", "mixed": "🟡", "troubled": "🔴"}[r_["status"]]
        st.markdown(f"{_ic} **{r_['planet']} in your {r_['house']}{'st' if r_['house'] == 1 else 'nd' if r_['house'] == 2 else 'rd' if r_['house'] == 3 else 'th'} house** "
                    f"({r_['status']}: {r_['why']})  \n"
                    f"**Gives:** {r_['gift']} **Watch:** {r_['watch']}  \n"
                    f"**Remedies:** " + " ".join(r_["remedies"]))
    if tech("lalkitab"):
        st.dataframe(pd.DataFrame([{"Planet": r_["planet"], "Lal Kitab house": r_["house"],
                                    "Lal Kitab sign": ac.SIGNS[r_["house"] - 1], "Status": r_["status"],
                                    "Reason": r_["why"], "Related people": r_["relation"]}
                                   for r_ in lalkitab.reading(ch)]), hide_index=True, width="stretch")
        st.caption("Lal Kitab keeps each planet in its birth-chart house and treats the 1st house as Aries.")
    st.markdown("#### Important periods in your life ahead")
    _rows = []
    for e in lr["events"]:
        if e["end"] < now_jd:
            continue
        sd = ac.jd_to_local(e["start"], tz0)
        age = sd.year - ch.dt_local.year - ((sd.month, sd.day) < (ch.dt_local.month, ch.dt_local.day))
        _rows.append({"Now": "▶" if e["start"] <= now_jd < e["end"] else "", "From": sd.strftime("%b %Y"),
                      "To": ac.jd_to_local(e["end"], tz0).strftime("%b %Y"), "Age": age,
                      "What happens": life_event_plain(e),
                      "Outlook": {"Good": "🟢 Good", "Mixed": "🟡 Mixed", "Challenging": "🔴 Needs care"}[e["rating"]],
                      "What to do": e["guidance"], "_start": e["start"]})
    _show = st.radio("Show", ["Next 10 years", "All ahead"], horizontal=True, key="life_span")
    _lim = now_jd + 365.25 * 10
    for r_ in _rows:
        if _show == "Next 10 years" and r_["_start"] > _lim:
            continue
        _when = r_["From"] if r_["From"] == r_["To"] else f"{r_['From']} – {r_['To']}"
        st.markdown(f"{r_['Outlook'].split(' ')[0]} **{_when} (age {r_['Age']}): {r_['What happens']}**"
                    f"{' ← now' if r_['Now'] else ''}  \n{r_['What to do']}")
    if tech("life"):
        st.subheader(f"Life reading: {ch.name}")
        chain_txt = " – ".join(p.lord for p in lr["chain"][:2]) if lr["chain"] else "-"
        cards([("Ascendant", ac.SIGNS[ch.asc_sign], ac.NAKSHATRAS[ac.nak_of(ch.asc)]),
               ("Moon / birth star", f"{ac.SIGNS[ch.moon_sign]} · {ac.NAKSHATRAS[ch.moon_nak]}", "emotional nature"),
               ("Strongest planet", lr["strengths"][0][1], ch.planets[lr["strengths"][0][1]]["dignity"].lower()),
               ("Running period", chain_txt, "Mahadasha – Antardasha")])
        st.markdown("#### Summary")
        for s_ in lr["summary"]:
            st.markdown(f"- {s_}")

        st.markdown("#### Life areas")
        cards([(name, "★" * a["stars"] + "☆" * (5 - a["stars"]), a["verdict"], STAR_TONE[a["stars"]])
               for name, a in lr["areas"].items()])
        for name, a in lr["areas"].items():
            with st.expander(f"{name}: {'★' * a['stars']}{'☆' * (5 - a['stars'])} {a['verdict']}", expanded=name == "Life"):
                for d_ in a["details"]:
                    st.markdown(f"- {d_}")
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Strengths**")
                    for x in a["strengths"] or ["No strong supporting factor."]:
                        st.markdown(f"- {x}")
                with c2:
                    st.markdown("**Watch points**")
                    for x in a["cautions"] or ["No major weakness."]:
                        st.markdown(f"- {x}")
                rows = ([{"Period": p["event"], "From": fmt(p["start"], tz0), "To": fmt(p["end"], tz0),
                          "Outlook": RATING_ICON[p["rating"]]} for p in a["good_periods"]]
                        + [{"Period": p["event"], "From": fmt(p["start"], tz0), "To": fmt(p["end"], tz0),
                            "Outlook": RATING_ICON[p["rating"]]} for p in a["hard_periods"]])
                if rows:
                    st.markdown("**Key periods ahead for this area**")
                    st.dataframe(pd.DataFrame(rows).sort_values("From", key=lambda c: pd.to_datetime(c, format="%d %b %Y")),
                                 hide_index=True, width="stretch")
                if name == "Health":
                    st.caption("Astrological indications only, not medical advice.")

        st.markdown("#### Life-changing periods and dates")
        c1, c2, c3 = st.columns([1, 2, 2])
        upcoming = c1.toggle("Upcoming only", value=True)
        kinds = c2.multiselect("Show", ["Dasha", "Transit", "Eclipse"], default=["Dasha", "Transit", "Eclipse"])
        ratings = c3.multiselect("Outlook", ["Good", "Mixed", "Challenging"], default=["Good", "Mixed", "Challenging"])
        now_j = ac.to_jd(datetime.now(ZoneInfo(tz0)).replace(tzinfo=None), tz0)
        birth_year = ch.dt_local.year
        ev_rows = []
        for e in lr["events"]:
            if upcoming and e["end"] < now_j:
                continue
            if e["kind"] not in kinds or e["rating"] not in ratings:
                continue
            sd = ac.jd_to_local(e["start"], tz0)
            age = sd.year - birth_year - ((sd.month, sd.day) < (ch.dt_local.month, ch.dt_local.day))
            ev_rows.append({"From": sd.strftime("%d %b %Y"), "To": fmt(e["end"], tz0), "Age": age,
                            "Event": e["event"], "Outlook": RATING_ICON[e["rating"]], "Areas": e["areas"],
                            "Guidance": e["guidance"],
                            "Now": "▶" if e["start"] <= now_j < e["end"] else ""})
        df_ev = pd.DataFrame(ev_rows)
        if df_ev.empty:
            st.info("No periods match the filters.")
        else:
            st.dataframe(df_ev[["Now", "From", "To", "Age", "Event", "Outlook", "Guidance", "Areas"]],
                         hide_index=True, width="stretch", height=560,
                         column_config={"Guidance": st.column_config.TextColumn(width="large"),
                                        "Event": st.column_config.TextColumn(width="large")})
            st.download_button("Download table (CSV)", df_ev.to_csv(index=False).encode("utf-8"),
                               file_name=f"{ch.name}_life_periods.csv", mime="text/csv")
        st.caption("Dasha periods are rated from the functional nature and strength of the period lords and their "
                   "placement from each other. Transit milestones and eclipses on key natal points are added. "
                   "Ratings show tendencies, not certainties.")

    # ---- Past life ----------------------------------------------------------------------
    import pastlife  # noqa: E402

# ---- Past life ----------------------------------------------------------------

with tabs[12]:
    pl = pastlife.past_life_report(ch)
    st.subheader(f"Past life report: {ch.name}")
    K, R = ch.planets["Ketu"], ch.planets["Rahu"]
    cards([("Past life (Ketu)", f"House {K['house']} · {ac.SIGNS[K['sign']]}", ac.NAKSHATRAS[K["nak"]]),
           ("This life (Rahu)", f"House {R['house']} · {ac.SIGNS[R['sign']]}", ac.NAKSHATRAS[R["nak"]]),
           ("Soul planet", pl["ak"], f"Karakamsa {pl['karakamsa']}"),
           ("Past merit", "★" * pl["punya_stars"] + "☆" * (5 - pl["punya_stars"]), "5th and 9th houses",
            "good" if pl["punya_stars"] >= 4 else "mixed" if pl["punya_stars"] == 3 else "bad"),
           ("Ishta Devata", pl["ishta"][1], f"from {pl['ishta'][0]}")])
    st.markdown("#### Summary")
    for x in pl["summary"]:
        st.markdown(f"- {x}")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Who you were (Ketu)")
        st.markdown(pl["ketu"])
    with c2:
        st.markdown("#### What you came to learn (Rahu)")
        st.markdown(pl["rahu"])
    st.info(pl["axis"])
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### The soul's lesson (Atmakaraka)")
        st.markdown(f"**{pl['ak']}**: {pl['ak_text']}.")
        st.markdown(f"**Karakamsa {pl['karakamsa']}**: {pl['karakamsa_text']}.")
    with c2:
        st.markdown("#### Merit carried forward (Purva Punya)")
        st.markdown(pl["punya_text"])
    st.markdown("#### Karmic work in this life")
    st.markdown(f"- {pl['saturn']}")
    for p_, t_ in pl["retro"]:
        st.markdown(f"- {p_} retrograde: {t_}.")
    st.markdown("#### Karmic debts (Rinas)")
    if pl["debts"]:
        st.dataframe(pd.DataFrame([{"Debt": d["debt"], "Indicated by": d["why"], "Remedy": d["remedy"]}
                                   for d in pl["debts"]]), hide_index=True, width="stretch")
    else:
        st.markdown("No classical karmic-debt pattern is strongly indicated.")
    st.markdown("#### Liberation and spiritual path (12th house)")
    st.markdown(pl["moksha"]["text"] + (f" Planets in the 12th: {', '.join(pl['moksha']['in12'])}."
                                        if pl["moksha"]["in12"] else ""))
    st.markdown(f"**Suggested practice:** regular worship of **{pl['ishta'][1]}**; Ganesha for Ketu's themes, "
                f"Durga for Rahu's, and service or charity for Saturn's.")
    st.caption("Past-life readings are symbolic and traditional. They cannot be verified and are best used "
               "for reflection on patterns and lessons, not as fact.")

# ---- About --------------------------------------------------------------------
import healthwatch as HW  # noqa: E402

with tabs[13]:
    st.subheader(f"Health watch: {ch.name}")
    st.caption("Three separate layers. 1 is based on medical evidence. 2 is an astrological reminder only. "
               "3 records real events so you can see whether layer 2 helps. Not a diagnosis: your doctor's advice comes first.")
    _h = dict(prof.get("health", {}))
    _sex = prof.get("sex", "") or ""
    _today = datetime.now(ZoneInfo(tz0)).date()
    _age = HW.age_on(ch, _today)

    with st.expander("Health profile", expanded=not _h):
        _cond = st.multiselect("Known conditions and risk factors", list(HW.CONDITIONS),
                               default=_h.get("conditions", []), format_func=lambda k: HW.CONDITIONS[k])
        st.caption("Latest readings (leave 0 if not known)")
        _c = st.columns(3)
        _sbp = _c[0].number_input("BP systolic (top)", 0, 300, int(_h.get("sbp") or 0))
        _dbp = _c[1].number_input("BP diastolic (bottom)", 0, 200, int(_h.get("dbp") or 0))
        _chol = _c[2].number_input("Total cholesterol (mg/dL)", 0, 600, int(_h.get("chol_mgdl") or 0))
        _c = st.columns(3)
        _a1c = _c[0].number_input("HbA1c (%)", 0.0, 20.0, float(_h.get("hba1c") or 0.0), step=0.1)
        _egfr = _c[1].number_input("eGFR (kidney)", 0, 150, int(_h.get("egfr") or 0))
        _bmi = _c[2].number_input("BMI", 0.0, 70.0, float(_h.get("bmi") or 0.0), step=0.1)
        _has_last = st.checkbox("I know the date of the last full checkup", value=bool(_h.get("last_checkup")))
        _last = st.date_input("Last full checkup", value=date.fromisoformat(_h["last_checkup"]) if _h.get("last_checkup")
                              else _today, format="DD/MM/YYYY", disabled=not _has_last)
        if st.button("Save health profile", type="primary"):
            prof["health"] = dict(conditions=_cond, sbp=_sbp, dbp=_dbp, chol_mgdl=_chol, hba1c=_a1c, egfr=_egfr,
                                  bmi=_bmi, last_checkup=_last.isoformat() if _has_last else "",
                                  updated=_today.isoformat())
            if persist(f"Health profile for {ch.name}"):
                st.session_state.flash = f"Saved health profile for {ch.name}."
            st.rerun()

    _dead = next((e_ for e_ in prof.get("health_events", []) if e_["type"] == "Death"), None)
    if _dead:
        st.info(f"{ch.name} died on {date.fromisoformat(_dead['date']):%d %b %Y}. The checkup plan and watch periods are "
                f"hidden; the event log below still counts toward the scorecard.")
    # ---- Layer 1: medical risk -------------------------------------------
    if _dead:
        pass
    elif not _h:
        st.markdown("#### 1. Medical risk and checkup plan")
        st.info("Fill in the health profile above to get a risk level and checkup plan.")
    else:
        st.markdown("#### 1. Medical risk and checkup plan")
        _tier, _why = HW.risk_level(_h, _age, _sex)
        _months, _tone, _advice = HW.TIER_INFO[_tier]
        _due, _overdue = HW.next_due(_h, _tier)
        cards([("Risk level", _tier, "from standard risk factors", _tone),
               ("Doctor review", {3: "Every 3 months", 6: "Every 6 months", 12: "Every year",
                                  24: "Every 1-2 years"}[_months], "", ""),
               ("Next checkup due", _due, "overdue: book now" if _overdue else "", "bad" if _overdue else "good")])
        st.markdown(f"**Why:** {', '.join(_why)}. {_advice}")
        st.dataframe(pd.DataFrame(HW.checkup_plan(_h, _age, _sex, _tier),
                                  columns=["Check", "How often", "Why"]), hide_index=True, width="stretch")
        st.caption("Risk level uses common guideline categories (known heart or kidney disease, diabetes, blood pressure, "
                   "cholesterol, tobacco, family history, BMI, age). It is not a calculated risk score.")
    if not _dead:
        st.error("**Go to emergency or call 108 / 112 straight away for:**  \n" +
                 "  \n".join(f"• {x_}" for x_ in HW.RED_FLAGS))

    # ---- Layer 2: astrological watch periods -----------------------------
    _wp = [] if _dead else HW.watch_periods(ch, md_list, now_jd, now_jd + 3 * HW.Y)
    if not _dead:
        st.markdown("#### 2. Astrological watch periods (next 3 years)")
        st.caption("Reminder only, not a prediction. In our 30-chart backtest (Nov 2026) classical death-timing rules "
                   "did no better than chance. Use these periods as fixed times to make sure checkups happen.")
    if _wp:
        _act = ("book a doctor review in the first month" if _h and HW.risk_level(_h, _age, _sex)[0] in ("Very high", "High")
                else "make sure the routine checkup is done")
        for w_ in _wp:
            st.markdown(f"🟠 **{fmt(max(w_['start'], now_jd), tz0)} – {fmt(w_['end'], tz0)}: {w_['what']}**  \n"
                        f"{w_['why'].capitalize()}. Action: {_act}.")
        st.caption(f"These periods cover {HW.coverage(_wp, now_jd, now_jd + 3 * HW.Y):.0%} of the next 3 years.")
    elif not _dead:
        st.markdown("No watch periods in the next 3 years. Keep to the checkup plan above.")

    # ---- Layer 3: event log ---------------------------------------------
    st.markdown("#### 3. Health event log")
    st.caption("Record real events (with dates from documents where possible). The app checks whether they fell "
               "inside watch periods and compares that with the share of time the periods cover.")
    _ev = list(prof.get("health_events", []))
    with st.expander("Add an event"):
        _c = st.columns([1, 1, 2])
        _ed = _c[0].date_input("Date", value=_today, min_value=date(1900, 1, 1), max_value=_today, format="DD/MM/YYYY")
        _et = _c[1].selectbox("Type", HW.EVENT_TYPES)
        _en = _c[2].text_input("Note (e.g. heart attack, dialysis started)")
        if st.button("Save event"):
            _ev.append(dict(date=_ed.isoformat(), type=_et, note=_en.strip()))
            prof["health_events"] = sorted(_ev, key=lambda e: e["date"])
            if persist(f"Health event for {ch.name}"):
                st.session_state.flash = f"Saved event for {ch.name}."
            st.rerun()
    if _ev:
        _res = HW.check_events(ch, md_list, _ev, now_jd)
        st.dataframe(pd.DataFrame(_res["rows"]).rename(columns={
            "date": "Date", "type": "Type", "note": "Note", "inside": "In a watch period?", "periods": "Which",
            "adult": "Age 18+"}), hide_index=True, width="stretch")
        _del = st.selectbox("Delete an event", ["-"] + [f"{e['date']} {e['type']}" for e in _ev])
        if _del != "-" and st.button("Delete"):
            prof["health_events"] = [e for e in _ev if f"{e['date']} {e['type']}" != _del]
            persist(f"Delete health event for {ch.name}")
            st.rerun()
        st.markdown(f"Watch periods cover **{_res['share']:.0%}** of {ch.name}'s adult life, so about that share of "
                    f"events would fall inside them by chance.")

    # Across everyone saved
    _all_hits, _all_exp, _all_n = 0, 0.0, 0
    for n_, p_ in profiles.items():
        evs = [e for e in p_.get("health_events", [])]
        if not evs:
            continue
        c_ = get_chart(p_)
        r_ = HW.check_events(c_, dashas_for(chart_key(p_), c_, year_len), evs, now_jd)
        adult = [x for x in r_["rows"] if x["adult"]]
        _all_n += len(adult)
        _all_hits += sum(x["inside"] == "Yes" for x in adult)
        _all_exp += r_["share"] * len(adult)
    if _all_n:
        st.markdown("**Scorecard across all saved people (events from age 18)**")
        cards([("Events logged", str(_all_n), "", ""),
               ("Inside watch periods", str(_all_hits), "observed", ""),
               ("Expected by chance", f"{_all_exp:.1f}", "from time covered", ""),
               ("Lift", f"{_all_hits / _all_exp:.2f}" if _all_exp else "-", "1.0 = no better than chance",
                "good" if _all_exp and _all_hits / _all_exp >= 1.5 and _all_n >= 20 else "")])
        st.caption("Judge only after about 20 or more events. A lift near 1.0 means the periods add nothing.")

    if tech("health"):
        st.markdown("**Health significators used for watch periods**")
        st.markdown("\n".join(f"- {p_}: {w_}" for p_, w_ in HW._health_lords(ch).items()))
        st.markdown("Watch periods = antardashas of these planets, plus Sade Sati peak and Ashtama Shani.")

with tabs[14]:
    st.markdown("""
### How to read this app
Every tab starts with a plain-language reading. Turn on **Show technical details** at the bottom of a tab to see
the degrees, tables and classical terms that the reading is built from.

### What this app calculates
- **Positions:** Swiss Ephemeris (built-in Moshier ephemeris), sidereal, with your chosen ayanamsa and node.
  These are the same calculations used by Jagannatha Hora, Parashara's Light and AstroSage; small differences
  come from settings (ayanamsa, true or mean node, dasha year length).
- **Parashari:** whole-sign houses, dignities, combustion, aspects, divisional charts (D2, D3, D4, D7, D9, D10, D12),
  Vimshottari dasha to pratyantar level, functional nature, common yogas, gochara.
- **KP:** Placidus cusps with sign, star, sub and sub-sub lords for planets and cusps.
- **Jaimini:** seven chara karakas.
- **Other timing:** Yogini dasha, Saturn cycles, key dates (sign changes, stations, eclipses on natal points,
  dasha changes).
- **Daily:** panchang, Tara Bala, Chandra Bala, Rahu Kalam, Yamagandam, Gulika, Abhijit, 24 horas.
- **Muhurta:** search for windows by purpose.
- **Compatibility:** Ashtakoota (36 points), Mars dosha, and a professional synastry view.

### Life reading
A rule-based profile by life area (Life, Health, Career, Wealth, Children, Marriage). Each area combines the
strength of its houses (lord placement and dignity, planets in and aspecting the house), its natural
significators and the relevant divisional chart (D7, D9, D10). The lifetime table rates every antardasha and
adds Sade Sati, Ashtama Shani, Saturn, Jupiter and Rahu returns, and eclipses on key natal points.

### Past life
Uses Ketu (past-life skills), Rahu (this life's direction), the Jaimini Atmakaraka and Karakamsa, the Ishta
Devata (12th from Karakamsa), the 5th and 9th houses (past merit), Saturn and retrograde planets (karmic work),
classical karmic-debt patterns (Rinas) and the 12th house. Symbolic and traditional; not verifiable.

### Health watch
Three separate layers. (1) A medical risk level and checkup plan from standard risk factors, using common
guideline categories (not a calculated score, not a diagnosis). (2) Astrological watch periods: antardashas of the
6th and 8th lords, planets in the 6th or 8th, nodes acting for them, Sade Sati peak and Ashtama Shani. These are
reminders only: in a 30-chart backtest (Nov 2026) classical death-timing rules did no better than chance.
(3) An event log that checks real health events against the watch periods and compares the hits with chance.
Health details are saved with the person's profile in the same private storage.

### Limits
- No software can give perfect predictions. Interpretations here are rule-based summaries of traditional
  principles. They are a starting point for judgement, not certainties.
- Birth time accuracy matters: a few minutes can change the Ascendant degree, KP cusps and divisional charts.
- Shadbala and many rarer yogas are not included yet. Ashtakavarga (Parashara) is included and checked against
  AstroSage; transits use vedha (obstruction) and Ashtakavarga points.
- Not financial, legal, medical or relationship advice.

### Predictions
Day, Week, Month and Year predictions are rule-based. They combine Tara Bala, Chandra Bala, tithi, the Moon's
house, slow-planet transits judged from both the Moon and the Ascendant, Saturn cycles and the running dasha.
Ratings use a 0-100 scale where 50 is neutral. No external AI service is used.

### Privacy and access
- The app requires a password (APP_PASSWORD secret).
- Birth details are personal data. Keep them in the PROFILES_JSON secret or import them per session.
  Never commit a profiles.json with real people's data to the repository.
- All calculations run inside the app; no chart data is sent to outside services.
""")

st.caption("Traditional astrology for reflection and planning. Not a substitute for professional advice.")
