# -*- coding: utf-8 -*-
"""
Local, rule based metadata generator (Windows port of MetaGen.kt).

No network, no external service. Draws from `pools` with a fresh random each
call so Regenerate differs. Before anything else, the user's keywords are run
through `synonymize_keywords`, so the literal keyword tokens never appear in the
output - every keyword is replaced by a similar word.

Output rules enforced here:
  - Title and description prose are clean text (letters digits spaces only).
  - The standalone token "ai" is never emitted; long form also drops "lyrics".
  - Description never opens with the word "this".
  - The playlist URL is always the final line of the description, intact.
  - Long form descriptions carry colon formatted chapter timestamps scaled to
    the user supplied hours and minutes.
"""

import random
import re
import time
from dataclasses import dataclass

import pools
from synonyms import synonymize_keywords

PLAYLIST_URL = (
    "https://youtube.com/playlist?list=PLjKTu-YcMThdMZ0LggSVPPUTVpFj7GziF&si=mIQiA2rwPQRDD7-B"
)


@dataclass
class MetaInput:
    keywords: str
    song_title: str
    lyrics: str
    hours: int
    minutes: int
    is_shorts: bool


@dataclass
class MetaResult:
    title: str
    description: str
    tags: str
    keywords_used: str = ""  # the synonymized keyword string actually used


class _SB:
    """Mirror of Kotlin StringBuilder append / appendLine semantics."""

    def __init__(self):
        self._parts = []

    def line(self, text=""):
        self._parts.append(text)
        self._parts.append("\n")

    def add(self, text):
        self._parts.append(text)

    def __str__(self):
        return "".join(self._parts)


# ---------------------------------------------------------------------------
#  Public entry point
# ---------------------------------------------------------------------------

def generate(inp):
    rnd = random.Random(time.perf_counter_ns())
    syn = synonymize_keywords(inp.keywords, rnd)
    inp2 = MetaInput(syn, inp.song_title, inp.lyrics, inp.hours, inp.minutes, inp.is_shorts)
    res = _shorts(inp2, rnd) if inp.is_shorts else _long_form(inp2, rnd)
    res.keywords_used = syn
    return res


# ---------------------------------------------------------------------------
#  Shorts
# ---------------------------------------------------------------------------

def _shorts(inp, rnd):
    title_core = _clamp_words(_front_phrase(inp, rnd) + " " + _title_hook(rnd), 42)
    hashtags = " ".join("#" + t for t in rnd.sample(pools.TREND_TAGS, 4))
    title = _collapse_spaces(title_core + " " + hashtags)

    mood = _pick(pools.MOODS, rnd)
    genre = _pick(pools.GENRES, rnd)
    func = _pick(pools.FUNCTIONS, rnd)

    sb = _SB()
    sb.line(_pick(pools.HOOK_LINES, rnd))
    sb.line(_hook_two(mood, genre, func, rnd))
    sb.line()
    sb.line(_clean(
        "Perfect for %s and %s when you want %s %s energy in seconds %s"
        % (_three_activities(rnd), func, mood, genre, _user_seed(inp, rnd))
    ))
    lyr = _clean_lyrics(inp.lyrics, forbid_lyrics=False)
    if lyr.strip():
        sb.line()
        sb.line(lyr)
    sb.line()
    sb.line(_clean(_pick(pools.CLOSING_LINES, rnd) + " moods move from %s to %s" % (mood, _pick(pools.MOODS, rnd))))
    sb.line()
    sb.add(PLAYLIST_URL)

    return MetaResult(title, str(sb), _tag_line(inp, rnd))


# ---------------------------------------------------------------------------
#  Long form
# ---------------------------------------------------------------------------

def _long_form(inp, rnd):
    title = _collapse_spaces(_clamp_words(_front_phrase(inp, rnd) + " " + _title_hook(rnd), 60))

    mood = _pick(pools.MOODS, rnd)
    mood2 = _pick(pools.MOODS, rnd)
    genre = _pick(pools.GENRES, rnd)
    genre2 = _pick(pools.GENRES, rnd)
    func = _pick(pools.FUNCTIONS, rnd)
    func2 = _pick(pools.FUNCTIONS, rnd)

    sb = _SB()
    sb.line(_pick(pools.HOOK_LINES, rnd))
    sb.line(_hook_two(mood, genre, func, rnd))
    sb.line()
    sb.line(_clean(
        "Made for %s and %s these sounds keep your %s flowing from the first beat to the final fade %s"
        % (_three_activities(rnd), _one_activity(rnd), func, _user_seed(inp, rnd))
    ))
    sb.line(_clean(
        "Blending %s and %s with %s %s energy for %s fans of %s moments"
        % (genre, genre2, mood, mood2, func2, " ".join(rnd.sample(pools.TREND_TAGS, 3)))
    ))
    sb.line()
    sb.add(_build_timestamps(inp.hours, inp.minutes))
    sb.line()
    lyr = _clean_lyrics(inp.lyrics, forbid_lyrics=True)
    if lyr.strip():
        sb.line()
        sb.line(lyr)
        sb.line()
    sb.line(_clean(
        _pick(pools.CLOSING_LINES, rnd)
        + " genres span %s %s moods move from %s to %s great for %s %s and %s"
        % (genre, genre2, mood, mood2, _one_activity(rnd), _one_activity(rnd), func)
    ))
    sb.line()
    sb.line(_desc_hashtags(inp, rnd))
    sb.add(PLAYLIST_URL)

    return MetaResult(title, str(sb), _tag_line(inp, rnd))


# ---------------------------------------------------------------------------
#  Title helpers
# ---------------------------------------------------------------------------

def _front_phrase(inp, rnd):
    song = _clean_inline(inp.song_title)
    if song.strip():
        words = _banned_filtered(song, forbid_lyrics=False)
        front = " ".join(words[:6])
        return front.upper() if len(front) <= 16 else front
    from_lyric = _lyric_snippet(inp.lyrics, rnd)
    if from_lyric.strip():
        return from_lyric
    kw = _banned_filtered(_clean_inline(inp.keywords), forbid_lyrics=False)
    if kw:
        return " ".join(kw[:5])
    return _pick(pools.GENRES, rnd) + " " + _pick(pools.FLAVOR_WORDS, rnd)


def _lyric_snippet(lyrics, rnd):
    lines = [l.strip() for l in lyrics.split("\n") if l.strip()]
    if not lines:
        return ""
    line = _pick(lines, rnd)
    words = _banned_filtered(_clean_inline(line), forbid_lyrics=False)
    return _clamp_words(" ".join(words), 24)


def _title_hook(rnd):
    if rnd.random() < 0.5:
        return _pick(pools.SCENARIOS, rnd)
    return "%s %s %s" % (_pick(pools.MOODS, rnd), _pick(pools.GENRES, rnd), _pick(pools.FLAVOR_WORDS, rnd))


# ---------------------------------------------------------------------------
#  Description helpers
# ---------------------------------------------------------------------------

def _hook_two(mood, genre, func, rnd):
    return _clean(
        "A %s %s %s built for %s and %s"
        % (mood, genre, _pick(pools.FLAVOR_WORDS, rnd), func, _pick(pools.SEASONS, rnd))
    )


def _three_activities(rnd):
    return " ".join(rnd.sample(pools.ACTIVITIES, 3))


def _one_activity(rnd):
    return _pick(pools.ACTIVITIES, rnd)


def _user_seed(inp, rnd):
    kw = _banned_filtered(_clean_inline(inp.keywords), forbid_lyrics=False)
    if not kw:
        return ""
    return "inspired by " + " ".join(kw[:5])


# ---------------------------------------------------------------------------
#  Timestamps (colon format, scaled to total duration)
# ---------------------------------------------------------------------------

def _build_timestamps(hours, minutes):
    total = hours * 3600 + minutes * 60
    if total <= 0:
        total = 210  # sensible default ~3:30 when not provided
    with_hours = total >= 3600
    n = len(pools.SECTION_MARKERS)
    lines = []
    prev = -1
    for i in range(n):
        sec = int(pools.SECTION_FRACTIONS[i] * total)
        if sec <= prev:
            sec = prev + 1
        if sec >= total and i < n - 1:
            sec = total - 1
        prev = sec
        lines.append(_format_time(sec, with_hours) + " " + pools.SECTION_MARKERS[i])
    return "\n".join(lines)


def _format_time(sec, with_hours):
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    if with_hours:
        return "%d:%02d:%02d" % (h, m, s)
    return "%02d:%02d" % (m, s)


# ---------------------------------------------------------------------------
#  Tags and hashtags
# ---------------------------------------------------------------------------

def _tag_line(inp, rnd):
    out = []

    def add(tok):
        if tok and tok not in out:
            out.append(tok)

    kwf = _banned_filtered(_clean_inline(inp.keywords), forbid_lyrics=True)
    if kwf:
        c = _compact(kwf[0])
        if c:
            add(c)
    for g in rnd.sample(pools.GENRES, 2):
        add(_compact(g))
    for f in rnd.sample(pools.FUNCTIONS, 2):
        add(_compact(f))
    add(_compact(_pick(pools.MOODS, rnd)))
    for t in rnd.sample(pools.TREND_TAGS, 2):
        add(_compact(t))
    for a in rnd.sample(pools.AUX_TAGS, len(pools.AUX_TAGS)):
        if len(out) < 12:
            add(_compact(a))
    nine = [x for x in out if x][:9]
    return ",".join(nine)


def _desc_hashtags(inp, rnd):
    out = []

    def add(tok):
        if tok and tok not in out:
            out.append(tok)

    brand_src = inp.song_title.strip() or inp.keywords.strip() or _pick(pools.GENRES, rnd)
    brand = _compact(brand_src)
    if brand:
        add(brand)
    for g in rnd.sample(pools.GENRES, 2):
        add(_compact(g))
    for m in rnd.sample(pools.MOODS, 2):
        add(_compact(m))
    for t in rnd.sample(pools.TREND_TAGS, len(pools.TREND_TAGS)):
        if len(out) < 9:
            add(_compact(t))
    nine = [x for x in out if x][:9]
    return " ".join("#" + x for x in nine)


# ---------------------------------------------------------------------------
#  Text utilities
# ---------------------------------------------------------------------------

def _clean_inline(s):
    return _collapse_spaces(re.sub(r"[^A-Za-z0-9 ]", " ", s.replace("\n", " ")))


def _clean(s):
    t = _collapse_spaces(re.sub(r"[^A-Za-z0-9 ]", " ", s.replace("\n", " ")))
    t = " ".join(w for w in t.split(" ") if w.lower() != "ai")
    if t.lower().startswith("this "):
        t = t[5:]
    return t.strip()


def _collapse_spaces(s):
    return re.sub(r" +", " ", s).strip()


def _banned_filtered(s, forbid_lyrics):
    res = []
    for w in re.split(r"\s+", s):
        lw = w.lower()
        if w and lw != "ai" and (not forbid_lyrics or (lw != "lyrics" and lw != "lyric")):
            res.append(w)
    return res


def _clean_lyrics(raw, forbid_lyrics):
    if not raw.strip():
        return ""
    out_lines = []
    for line in raw.split("\n"):
        cleaned = re.sub(r"[^A-Za-z0-9 ]", " ", line)
        joined = " ".join(_banned_filtered(cleaned, forbid_lyrics))
        if joined.strip():
            out_lines.append(joined)
    return "\n".join(out_lines)


def _compact(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _clamp_words(s, max_chars):
    words = [w for w in re.split(r"\s+", s.strip()) if w]
    sb = ""
    for w in words:
        add = w if sb == "" else " " + w
        if len(sb) + len(add) > max_chars:
            break
        sb += add
    if sb == "":
        return words[0][:max_chars] if words else ""
    return sb


def _pick(seq, rnd):
    return seq[rnd.randrange(len(seq))]
