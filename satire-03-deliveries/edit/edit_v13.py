# -*- coding: utf-8 -*-
"""Edit decision list, V13: caption QC pass on V12. Every caption gets a real reading time.

Rules used (measured from the moment the LAST word of a caption block is fully visible, not from the start of its
animation): a short caption (1-3 words) stays 2.0 s; a longer line 2.4-2.6 s; a full sentence of 7+ words 3.0 s;
nothing leaves the screen earlier. Consecutive narration lines of one exchange are STACKED in one caption block
(the newest line bright, the older ones dimmed), so the viewer can read at their own pace while the narrator goes
on, and two captions never compete. Words still appear on the narrator's word onsets (never before).

Where a shot has to last longer for the reading time, the footage plays on (or bounces over its last second) and
the comic beat stays, instead of a dead freeze. The thumbs-up take is used ONCE (the wry smile before the VIP
card comes from the end of the shock take). Same recording, no re-speed, no new narration.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v13_vo import LINES  # noqa: E402

FPS = 30
W, H = 1080, 1920
DRAFT_LABEL = ""
PY_CLIPS = True
FINAL_CRF = 13
FINAL_PRESET = "veryslow"
LOSSLESS_INTERMEDIATES = True
TP_CEILING = -2.5
TIGHT_VO = True
GRAPHICS_REV = 14
FINISH_VF = "eq=contrast=1.03:saturation=1.03,vignette=angle=0.45"
GRADE_JSON = "grade_v10.json"          # same shots, same sources: the V10 colour match is reused
# no LOGO: no corner logo

NARRATION_WAV = "source/audio/narration_v6.wav"
NARRATION_TRANSCRIPT = "edit/narration_v6_transcript.json"
NARRATION_WORDS = "edit/narration_v12_words.json"   # V8 words, three lines split (scripts/make_words_v12.py)

_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
_W = json.load(open(os.path.join(_ROOT, NARRATION_WORDS), encoding="utf-8"))["lines"]
D = [l[-1]["end"] - l[0]["start"] for l in _W]
_score = json.load(open(os.path.join(_ROOT, "assets", "music", "score_v8_map.json")))
_face = json.load(open(os.path.join(_ROOT, "edit", "ceo_face_track.json")))   # (src s, face cx, face cy)


def word_at(i, k):
    return _W[i][k]["start"] - _W[i][0]["start"]


V, Eo = {}, {}


def say(i, t):
    V[i], Eo[i] = round(t, 3), round(t + D[i], 3)
    return Eo[i]


# ------------------------------------------------------------------ timeline (film seconds)
# line numbers (V8 recording; old 6, 14 and 19 split in two; the geography line is not used):
#  0 slogan  3 where  4 eshkol  5 ah  6 "אז אתם במסלול"  7 "המיוחד שלנו."  8 premium  9 weekly  10 which day
# 11 no commitment  12 home  13 courage fee  15 "you do the delivery,"  16 "we charge for it."  19 but we are in Israel
# 21 "for us,"  22 "it is a bit more complicated."  23 China  24 oceans  25 "but from here to Eshkol?"
# 26 "let's not exaggerate"  27 slogan (end)  28 fine print
FADE = 0.11                                     # a caption word is fully visible this long after its onset
DWELL = dict(short=2.0, line=2.2, punch=2.4, sentence=3.0, hero_plate=3.0, ceo_title=2.2, ceo_plate1=1.8,
             ceo_punch=2.0, smirk=0.5, fine_print=2.0, tagline=3.2, sign=2.4, hook=2.0)


def lastfull(i):                                # when the last word of narration line i is fully visible
    return V[i] + word_at(i, len(_W[i]) - 1) + FADE


HOOK = 3.2                                      # sentence 2 lands at 0.8 s and stays 2 s
say(0, HOOK + 0.05)                            # "משלוחים לכל חלקי הארץ!"
cutOrder = V[0] + word_at(0, 2) - 0.03         # she orders, mid-slogan
cutAgent = Eo[0] + 0.04
say(3, cutAgent + 0.04)                        # "איפה אתם גרים?"
say(4, Eo[3] + 0.20)                           # a beat, then "אשכול?!" (a measured push, music dead)
cutSmile = Eo[4] + 0.10                        # the wry smile: the end of the same take
say(5, cutSmile + 0.06)                        # "אה..." (said over the worried look that turns into a smile)
B1_end = lastfull(5) + DWELL["short"]          # block 1: the three exchanges stay 2 s after "אה..." is complete
say(6, Eo[5] + 0.20)                           # "אז אתם במסלול"
say(7, Eo[6])                                  # "המיוחד שלנו." (continuous)
cutVIP = max(V[7] + 0.09, B1_end + 0.04)       # the card arrives once the block has been read; no captions on it
say(8, max(Eo[7] + 0.14, cutVIP + 0.25))       # "מסלול פרימיום לתושבי הפריפריה."
cutRibbon = Eo[8] + 0.18                       # silence, then the punch: "הזכות להמתין" (fanfare, push-in, sheen)
cutPitch = cutRibbon + 0.50                    # the card has been on the screen about 3.5 s
say(9, cutPitch + 0.04)                        # "משלוח פעם בשבוע!"
say(10, Eo[9] + 0.12)                          # "באיזה יום?"
say(11, Eo[10] + 0.32)                         # silence, then "אנחנו לא אוהבים להתחייב."
B2_end = lastfull(11) + DWELL["punch"]
cutHero = max(Eo[11] + 0.25, B2_end)           # the grimace and the wink play out while the caption is read
say(12, cutHero + 0.10)                        # "משלוח עד הבית,"   (the first plate is read for 2 s)
say(13, Eo[12] + 0.26)                         # then "בתוספת תשלום על האומץ של הנהג." (the second plate reveals under the first)
cutPick = max(Eo[13] + 0.32, V[13] + 0.35 + DWELL["hero_plate"])   # the plate is read in full, then the pickup
say(15, cutPick + 0.08)                        # "אתם עושים את המשלוח,"
say(16, Eo[15] + 0.50)                         # held pause, then "אנחנו גובים עליו." (the register rings after it)
B3_end = lastfull(16) + DWELL["sentence"]
cutFlag = max(Eo[16] + 0.70, B3_end)           # she is still carrying: the absurdity stays on the screen
say(19, cutFlag + 0.05)                        # "אבל אנחנו בישראל."   (the callback to the opening)
B4_end = lastfull(19) + DWELL["short"]
cutMap = max(Eo[19] + 0.12, B4_end)
say(21, cutMap + 0.05)                         # "מבחינתנו,"
say(22, Eo[21] + 0.40)                         # held pause, then "זה קצת יותר מורכב."
B5_end = lastfull(22) + DWELL["line"]
cutChina = max(Eo[22] + 0.25, B5_end)
say(23, cutChina + 0.03)                       # "החבילה שלכם יצאה מסין,"
cutPlane = V[23] + word_at(23, 2)
say(24, Eo[23] + 0.05)                         # "חצתה אוקיינוסים והגיעה לישראל!"
cutShip = V[24] - 0.03
cutGlobe = V[24] + word_at(24, 2) - 0.03
tHit = Eo[24] - 0.03                           # the end of "לישראל!" = the success hit, the freeze
B6_end = lastfull(24) + DWELL["short"]         # the success is held and read; then the colour drains, dead stop, error
cutCtrl = B6_end
tErr0 = cutCtrl - 0.10                         # the system-error tone starts on the frozen frame
say(25, cutCtrl + 0.06)                        # "אבל מכאן לאשכול?" (the sign is read: DWELL["sign"] from the cut)
say(26, max(Eo[25] + 0.22, cutCtrl + DWELL["sign"] + 0.55))     # "בואו לא נגזים." (after the sign has been read)
tError = Eo[26] + 0.08
cutCEO = Eo[26] + 0.35                         # a sharp cut to the CEO (no panel in between)
tTitleIn = cutCEO + 0.08
tTitleOut = tTitleIn + 0.30 + DWELL["ceo_title"]   # the identification title: read in full (after its slide-in), gone before the punchline
tCeo1 = tTitleOut + 0.20                       # "אנחנו מגיעים לכל מקום בארץ."
tCeo2 = tCeo1 + 0.28 + DWELL["ceo_plate1"]     # the comic pause (the first line is read), then the punch
cutEnd = tCeo2 + 0.28 + DWELL["ceo_punch"] + DWELL["smirk"]     # the punch is read, then half a second of smirk
say(27, cutEnd + 0.08)                         # slogan: on the screen from the first frame
say(28, Eo[27] + 0.22)                         # after a short pause: the fine print
tFine = V[28] + word_at(28, 2) + 0.28          # the fine print is complete
tTr = tFine + DWELL["fine_print"]              # then the light streak into the studio card
tLogo = tTr + 0.22
TOTAL = round(tTr + 1.0 + DWELL["tagline"], 3)                    # the studio card: the tagline is complete 1.0 s in, then DWELL["tagline"]

# the opening card (seconds from the start of the film)
HOOK_V12 = dict(size_key=280, size_rest=112, size_whisper=92, size_punch=92,
                y_key=760, y_rest=1010, y_rule=1190, y_whisper=1300, y_punch=1425,
                t_a=-0.06, t_b=0.80, gap_punch=0.20, bg_gain=0.55)

C = "source/clips/"
TIN_PICK = 0.30                                # where the pickup shot starts in its source clip
GOLD_ACC = [dict(h=(8, 40), s_min=90, v_min=110)]
_GJ = os.path.join(_ROOT, "edit", GRADE_JSON)
GRADES = json.load(open(_GJ)) if os.path.exists(_GJ) else {}
TRACKER = dict(kind="tracker", t_in=round(cutChina + 0.25, 3), t_go=round(cutPlane, 3), t_arrive=round(tHit, 3))

# colour match: which shots define the look, and how far each shot is pulled toward it
COLOR_REFERENCE = ["billboard", "order", "agent", "smile", "pitch", "pickup", "flag", "map", "box", "plane",
                   "ship", "globe"]
COLOR_DEFAULT = (0.55, 0.50, 0.60, 0.45)           # (lightness, contrast, chroma, temperature)
COLOR_STRENGTH = {
    "vip": (0.40, 0.30, 0.45, 0.30),               # keep the black-and-gold identity
    "hero": (1.0, 0.80, 0.80, 0.60), "ctrl": (0.75, 0.70, 0.70, 0.50), "ceo": (1.0, 0.80, 0.80, 0.60),
}

# the CEO take (S15 is 6.04 s): the film uses it from source 0.0 s (the pointing gesture runs under the title); the camera follows the face
_CEO_TIN = 0.0


def _face_x(src_t):
    pts = [(t, x) for t, x, y in _face]
    for (ta, xa), (tb, xb) in zip(pts, pts[1:]):
        if ta <= src_t <= tb:
            return xa + (xb - xa) * (src_t - ta) / (tb - ta)
    return pts[-1][1] if src_t > pts[-1][0] else pts[0][1]


def _ceo_keys(dur):
    ks, t = [], 0.0
    while t < dur - 0.01:
        # average over +-0.25 s so the move is smooth, +0.01: the face sits just right of the window centre
        xs = [_face_x(_CEO_TIN + t + d) for d in (-0.25, 0.0, 0.25)]
        ks.append((round(t, 2), 1.42, round(sum(xs) / 3 + 0.01, 3), 0.34))
        t += 0.5
    ks.append((round(dur, 2), 1.45, ks[-1][2], 0.34))
    return ks


_PLAN = [
    ("hook", 0.0, dict(kind="hook_v12")),
    ("billboard", HOOK, dict(src=C + "S01_courier_billboard.mp4", tin=0.25, zoom=1.0, zoom_to=1.05, ease="linear")),
    ("order", cutOrder, dict(src=C + "S02_curly_orders_laptop.mp4", tin=3.95, zoom=1.06, zoom_to=1.10,
                             ease="linear")),
    # shock: a measured push on "אשכול?!"
    ("agent", cutAgent, dict(src=C + "S03_agent_shock_eshkol.mp4", tin=1.61, zoom=1.0, cx=0.60, cy=0.50,
                             zoom_to=1.17, cx_to=0.56, cy_to=0.42,
                             zoom_t0=round(V[4] - cutAgent - 0.20, 3), zoom_t1=round(V[4] - cutAgent + 0.25, 3),
                             ease="inout")),
    # "אה..." / "אז אתם במסלול": the END of the same take (worried, then a wry smile). The thumbs-up take is saved
    # for the pitch, so it is shown only once.
    ("smile", cutSmile, dict(src=C + "S03_agent_shock_eshkol.mp4", tin=3.8, zoom=1.0, zoom_to=1.06, ease="linear",
                             tail_pingpong=0.6)),
    # the VIP card: ONE continuous shot of the original footage (first 1.85 s of S04, slowed 2.5x). No captions on it.
    # "הזכות להמתין" is the punch: silence, fanfare, a push-in toward the ribbon, a sheen.
    ("vip", cutVIP, dict(src="source/derived/S04_vip_card_slow2.5x_long.mp4", tin=0.0, ease="linear",
                         keys=[(0.0, 1.365, 0.505, 0.366), (round(cutRibbon - cutVIP - 0.05, 3), 1.372, 0.505, 0.368),
                               (round(cutRibbon - cutVIP + 0.50, 3), 1.44, 0.505, 0.376),
                               (round(cutPitch - cutVIP, 3), 1.47, 0.505, 0.378)],
                         patches=[dict(kind="logo_swap", rect=(288, 808, 422, 878), mask="dark", v_max=150,
                                       size=60, no_ring=True, color=(72, 40, 12), blur=0.5)],
                         overlays=[dict(kind="shade", center=(70, 300), radii=(520, 500), strength=0.45, blur=22, core=2.4,
                                        t_fade0=round(cutVIP + 2.3, 3), t_fade1=round(cutVIP + 3.1, 3)),
                                   dict(kind="shade", center=(70, 200), radii=(480, 300), strength=0.45, blur=22, core=3.0,
                                        t_in0=round(cutVIP + 1.2, 3), t_in1=round(cutVIP + 1.9, 3)),
                                   dict(kind="sheen", t0=round(cutRibbon - 0.10, 3), t1=round(cutRibbon + 0.85, 3),
                                        gain=0.26, width=60, y0=880, y1=1300)])),
    # the pitch: the whole thumbs-up take, once: smile -> unsure -> grimace (on "להתחייב") -> hand -> wink, which is
    # also what the viewer watches while the punch caption is read
    ("pitch", cutPitch, dict(src=C + "S05a_agent_thumbs_up.mp4", tin=round(0.40 - (V[9] - cutPitch), 3),
                             keys=[(0.0, 1.14, 0.50, 0.46), (round(V[11] - cutPitch - 0.6, 3), 1.16, 0.50, 0.45),
                                   (round(Eo[11] - cutPitch, 3), 1.34, 0.49, 0.38),
                                   (round(cutHero - cutPitch, 3), 1.40, 0.49, 0.36)],
                             tail_pingpong=0.5)),
    # the hero (kept). Both plates stay until the second one has been read in full.
    ("hero", cutHero, dict(src=C + "S06_hero_courier_departure.mp4", tin=0.40,
                           keys=[(0.0, 1.26, 0.58, 0.392), (round(cutPick - cutHero, 3), 1.44, 0.56, 0.36)],
                           patches=[dict(kind="reveal", rect=(20, 1090, 692, 1166), t=round(V[13] - cutHero, 3),
                                         wipe=0.35)],
                           lift=dict(rect=(0, 985, 704, 1185), accents=GOLD_ACC, keep_n=1, width=900, cx=500,
                                     y=1190),
                           tail_pingpong=0.5)),
    # the pickup point: the customer carries everything herself. A steady push-in on her, held after the punch.
    ("pickup", cutPick, dict(src=C + "S07_pickup_point_boxes.mp4", tin=TIN_PICK,
                             keys=[(0.0, 1.0, 0.50, 0.50), (round(cutFlag - cutPick, 3), 1.13, 0.50, 0.465)],
                             tail_pingpong=0.5)),
    ("flag", cutFlag, dict(src=C + "S09_curly_israel_flag.mp4", tin=1.85, zoom=1.0, zoom_to=1.04, ease="linear",
                           tail_pingpong=0.5)),
    # the map: the marked zone (western Negev, Eshkol), tracked to the marker in the footage
    ("map", cutMap, dict(src=C + "S10_agent_distribution_map.mp4", tin=0.53, zoom=1.12, cx=0.60, cy=0.48,
                         zoom_to=1.45, cx_to=0.66, cy_to=0.55,
                         zoom_t0=round(V[21] - cutMap - 0.10, 3), zoom_t1=round(V[21] - cutMap + 0.35, 3),
                         ease="inout", tail_pingpong=0.5,
                         overlays=[dict(kind="eshkol_marker", track="red_marker", roi=(420, 650, 545, 790),
                                        t_on=round(V[21] - 0.12, 3), label="אשכול", label_off=(34, -96),
                                        radius_src=40)])),
    ("box", cutChina, dict(src=C + "S11_package_world_journey.mp4", tin=0.00, zoom=1.0, zoom_to=1.08,
                           ease="linear", overlays=[TRACKER])),
    ("plane", cutPlane, dict(src=C + "S11_package_world_journey.mp4", tin=2.40, zoom=1.30, zoom_to=1.40, cx=0.22,
                             cy=0.20, ease="linear", overlays=[TRACKER])),
    ("ship", cutShip, dict(src=C + "S11_package_world_journey.mp4", tin=3.45, zoom=1.28, zoom_to=1.36, cx=0.45,
                           cy=0.32, ease="linear", overlays=[TRACKER])),
    # the success is held (frozen footage, a slow push on it) while the caption is read, then the colour drains
    ("globe", cutGlobe, dict(src=C + "S11_package_world_journey.mp4", tin=4.62, zoom=1.22, zoom_to=1.52, cx=0.70,
                             cy=0.14, ease="out", zoom_t0=0.0, zoom_t1=round(cutCtrl - cutGlobe, 3),
                             freeze_at=round(tHit - cutGlobe + 0.05, 3), drain_at=round(cutCtrl - cutGlobe - 0.55, 3),
                             drain=0.65, overlays=[TRACKER])),
    # control room: ONE shot, the error sign large and readable for DWELL["sign"], then the shrug; then a sharp cut
    ("ctrl", cutCtrl, dict(src=C + "S14_control_room.mp4", tin=round(6.04 - (cutCEO - cutCtrl), 3),
                           keys=[(0.00, 1.62, 0.70, 0.30), (round(V[26] - cutCtrl - 0.35, 3), 1.62, 0.70, 0.30),
                                 (round(V[26] - cutCtrl + 0.15, 3), 1.12, 0.57, 0.44),
                                 (round(cutCEO - cutCtrl, 3), 1.18, 0.59, 0.42)])),
    # the CEO: an official statement from management. A sharp cut, a big identification title (read in full, gone
    # before the punch), the first line, the comic pause, the punch, half a second of smirk.
    ("ceo", cutCEO, dict(src=C + "S15_ceo_office.mp4", tin=_CEO_TIN, keys=_ceo_keys(cutEnd - cutCEO),
                         tail_pingpong=1.2,
                         overlays=[dict(kind="ceo_title", title="מנכ״ל חברת המשלוחים", sub="מומחה בהבטחות לכל הארץ",
                                        tag="הצהרת הנהלה", size_title=78, size_sub=52, plate_w=920, plate_h=270,
                                        logo=0, line_gap=118,             # inside the social-media safe area (right edge 950)
                                        t_in=round(tTitleIn, 3), t_out=round(tTitleOut, 3), y=1235, cx=490),
                                   dict(kind="ceo_plate", line1="אנחנו מגיעים לכל מקום בארץ.",
                                        line2a="פשוט הגדרנו מחדש את המילה", line2b="כל.",
                                        t1=round(tCeo1, 3), t2=round(tCeo2, 3), y1=1150, y2=1262, cx=505)])),
    ("end", cutEnd, dict(kind="endslate_v9")),
]

SEGMENTS, _starts = [], {}
for k, (sid, t0, d) in enumerate(_PLAN):
    t1 = _PLAN[k + 1][1] if k + 1 < len(_PLAN) else TOTAL
    f0, f1 = round(t0 * FPS), round(t1 * FPS)
    seg = dict(id=sid, shot=k + 1, kind=d.pop("kind", "clip"), **d)
    dur = (f1 - f0) / FPS
    if seg["kind"] == "clip":
        seg["tout"] = round(seg["tin"] + dur, 4)
        if sid in GRADES:
            seg["grade"] = GRADES[sid]
    else:
        seg["dur"] = dur
    _starts[sid] = f0 / FPS
    SEGMENTS.append(seg)


def at(t):
    sid = max((s for s in _starts if _starts[s] <= t + 1e-6), key=lambda s: _starts[s])
    return sid, round(t - _starts[sid], 4)


VO = []
for i, (txt, hl, opt) in enumerate(LINES):
    opt = dict(opt)
    if opt.get("drop") or i not in V:
        opt["drop"] = True
        VO.append(("billboard", 0.0, txt, hl, opt))
    else:
        VO.append((*at(V[i]), txt, hl, opt))

# ------------------------------------------------------------------ score: one theme, developing
JB = 60 / 124 * 4
MUSIC = [
    # the opening card: a soft pad underneath (no dead air); the jingle comes in 0.22 s BEFORE the cut to the commercial
    (*at(0.0), "logo_pad", 0.0, at(HOOK - 0.04), -19.0, 0.8, 0.15),
    (*at(HOOK - 0.22), "jingle_commercial", 0.0, at(V[4]), 0.0, 0.10, 0.008),                 # the promise / dead on "אשכול"
    (*at(cutSmile - 0.22), "jingle_commercial", JB * 4, at(Eo[8]), -5.0, 0.20, 0.01),         # J-cut: "as if all is fine" returns under the cut
    (*at(cutRibbon - _score["fanfare_d_hit"]), "theme_fanfare_d", 0.0, at(cutPitch), -3.0, 0.0, 0.10),
    (*at(cutPitch - 0.20), "jingle_commercial", JB * 6, at(V[10]), -2.0, 0.15, 0.008),        # J-cut / dead on "באיזה יום?"
    (*at(cutHero - 0.35), "theme_anthem", 0.0, at(cutFlag), 0.0, 0.28, 0.06),                  # J-cut: the anthem swells into the hero
    (*at(cutMap - 0.15), "jingle_commercial", JB * 8, at(V[21]), -3.0, 0.12, 0.008),          # corporate again / dead on "מבחינתנו"
    (*at(Eo[22] + 0.10), "jingle_commercial", JB * 10, at(cutChina), -13.0, 0.6, 0.25, dict(lowpass=1400)),   # muffled muzak returns under the map hold
    (*at(tHit - _score["epic_hit"]), "theme_epic", 0.0, at(tErr0 + 0.01), 0.0, 0.0, 0.02),    # the journey, the hit on "לישראל"
    (*at(cutCtrl), "tension_control_room", 0.0, at(tError), -6.0, 0.05, 0.01),               # crisis
    (*at(cutCEO - 0.30), "jingle_commercial", JB * 2, at(cutEnd), -6.0, 0.30, 0.02, dict(lowpass=900)),  # J-cut: office muzak
    (*at(Eo[27] - _score["finale_hit"] - 0.03), "theme_finale", 0.0, at(V[28] - 0.02), -2.0, 0.0, 0.008),
    (*at(tTr + 0.05), "logo_pad", 0.0, None, -5.0, 0.05, 0.8),
]

CLIP7 = "@clip:" + C + "S07_pickup_point_boxes.mp4"
_H = HOOK_V12
SFX = [
    # opening card
    (*at(0.02), "hook_thud", -2, 0.0, None),
    (*at(_H["t_b"]), "click", -12, 0.0, None),
    (*at(_H["t_b"] + _H["gap_punch"]), "hook_thud", -13, 0.0, None),
    # the commercial and its collapse
    (*at(cutOrder + 0.30), "click", -12, 0.0, None),
    (*at(cutOrder + 0.55), "order_confirm", -15, 0.0, 0.30),
    (*at(V[4]), "room_office", 0, 0.0, round(cutVIP - V[4], 3), dict(fout=0.15)),
    (*at(V[10]), "clock_ticks", -14, 0.0, round(cutHero - V[10], 3)),
    (*at(V[10]), "room_office", 0, 0.0, round(cutHero - V[10], 3)),
    (*at(cutHero - 0.20), "applause", -19, 0.0, round(cutPick - cutHero + 0.10, 3), dict(duck=True, fin=0.25, fout=0.15)),
    (*at(V[13] + word_at(13, 1) - 0.13), "cash_register", -19, 0.0, 0.7),                    # the courage fee (soft)
    (*at(cutPick), CLIP7, -18, TIN_PICK, round(cutFlag - cutPick, 3), dict(duck=True, gate_db=-26)),
    (*at(cutPick - 0.25), "room_rural", -6, 0.0, round(cutFlag - cutPick + 0.25, 3), dict(fin=0.25)),
    (*at(cutPick + 0.02), "cardboard_creak", -14, 0.0, 1.1, dict(duck=True)),                  # the boxes strain
    (*at(Eo[16] + 0.04), "cash_register", -12, 0.0, 0.9),                                    # the biggest ring of the film, right AFTER "גובים עליו."
    (*at(cutFlag - 0.20), "room_rural", -2, 0.0, round(cutMap - cutFlag + 0.20, 3), dict(fin=0.20)),
    (*at(V[21]), "room_office", -2, 0.0, round(cutChina - V[21], 3)),
    (*at(cutPlane + 0.1), "plane_flyby", -22, 0.0, 2.2),
    (*at(cutShip + 0.15), "ship_horn", -22, 0.0, 1.6),
    (*at(tErr0), "computer_error", -6.5, 0.0, 0.6, dict(duck=True, fout=0.3)),               # the error, on the frozen frame
    (*at(V[25] - 0.30), "room_office", -6, 0.0, round(cutCtrl - V[25] + 0.30, 3)),
    (*at(cutCtrl), "alarm_beeps", -10.5, 0.0, 1.05, dict(duck=True)),
    (*at(cutCtrl + 0.15), "typing", -16, 0.0, round(V[26] - cutCtrl - 0.15, 3), dict(duck=True)),
    (*at(cutCtrl - 0.15), "room_office", -2, 0.0, round(cutCEO - cutCtrl + 0.15, 3), dict(fin=0.15)),
    (*at(tError), "computer_error", -11, 0.0, None),
    (*at(cutCEO - 0.05), "sting_official", -7, 0.0, None),                                   # the official sting on the sharp cut
    (*at(cutCEO), "room_office", -4, 0.0, round(cutEnd - cutCEO, 3)),
]

DUCK_EXTRA = []
DUCK_OVERRIDES = [(*at(cutChina), round(V[25] - cutChina, 3), 9.0), (*at(cutHero), round(cutFlag - cutHero, 3), 11.0)]

# every narration line that carries a caption, stacked per exchange (see the docstring)
CAPTION_BLOCKS = [
    dict(lines=[3, 4, 5], dwell=DWELL["short"]),            # "איפה אתם גרים?" / "אשכול?!" / "אה..."
    dict(lines=[9, 10, 11], dwell=DWELL["punch"]),          # "משלוח פעם בשבוע!" / "באיזה יום?" / the punch
    dict(lines=[15, 16], dwell=DWELL["sentence"]),          # "אתם עושים את המשלוח, אנחנו גובים עליו."
    dict(lines=[19], dwell=DWELL["short"]),                 # "אבל אנחנו בישראל."
    dict(lines=[21, 22], dwell=DWELL["line"]),              # "מבחינתנו, זה קצת יותר מורכב."
    dict(lines=[23, 24], dwell=DWELL["short"]),             # "החבילה שלכם יצאה מסין, חצתה אוקיינוסים והגיעה לישראל!"
]

CAPTIONS = dict(
    font="Heebo Black", size=96, punch_size=96, big_size=140,
    outline=5, shadow=2, outline_color="&H00180C06&", shadow_color="&H8A000000&",
    margin_l=70, margin_r=130, margin_v=500, blur=0.6,            # inside the social-media safe area (right 130, bottom 500)
    punch_color="yellow", fade_in=110, stop_at_cuts=True, stack_dim_colour="&H00C4C4C4&",
    lead=0.0,                                  # a caption word never appears before the narrator says it
    colors={"white": "&H00FFFFFF&", "yellow": "&H0028C4FF&", "red": "&H0028C4FF&", "orange": "&H0028C4FF&"},
)

_te = lambda x: round(x - cutEnd, 3)          # film time -> seconds from the start of the end sequence
ENDSLATE_V9 = dict(
    size1=192, size2=108, size3=70, size_ast=150, y1=905, y2=1080, y3=1307, logo_y=580, logo_size=450,
    t_logo=-0.20,                                           # the cube is already drawing on the first frame
    title_t=[-0.20, -0.17, -0.14, -0.11],                   # the slogan is on the screen from the first frame (no empty blue)
    slogan_grad=((255, 196, 108), (255, 116, 18)),          # company orange
    rule_rgb=(255, 150, 60), underline=True, t_under=_te(Eo[27] - 0.45),
    t_sheen=_te(Eo[27]), t_ast=_te(Eo[27] + 0.04), t_rule=_te(V[28] - 0.14),
    foot_t=[_te(V[28] + word_at(28, k)) for k in range(3)],     # the fine print is never before the narrator
    tag_delay=(0.35, 0.60),                                       # the studio sentence is complete 1.0 s in
    t_tr=_te(tTr), studio_logo_y=820, studio_logo_w=860, tag_size=66, tag_y=1085, tag_gap=92,
)

if __name__ == "__main__":
    for sid, t0, _d in _PLAN:
        print(f"{sid:>9} {t0:6.2f}")
    for i in sorted(V):
        print(f"VO {i:2d} {V[i]:6.2f}-{Eo[i]:6.2f} {LINES[i][0]}")
    print("hit", round(tHit, 2), "TOTAL", TOTAL)
