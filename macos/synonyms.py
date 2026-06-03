# -*- coding: utf-8 -*-
"""
Offline synonym layer.

Requirement: the keywords the user types must NOT appear verbatim in the
output. Every keyword token is replaced with a similar word (synonym / related
term) drawn from a curated, fully offline dictionary (no network, no LLM),
consistent with the app's local rule-engine philosophy.

- Known music / mood / activity / SEO terms map to genuine synonyms.
- Multi-word phrases (e.g. "deep house", "night drive") are matched first.
- Unknown words fall back to a thematic descriptor so they are still changed.

Guarantee: a chosen synonym never shares a word-token with the original (so a
genre root like "phonk" can never come back as "drift phonk"). `_pick` enforces
this; the dictionary below is also hand-curated to stay root-free so the
substitutions read naturally instead of collapsing to generic fallbacks.

`_pick` takes the same seeded Random used by generation, so each Regenerate
produces a different (but still on-theme) substitution.
"""

import re

# Known two-word phrases (matched greedily before single tokens).
PHRASES = {
    "deep house": ["subterranean groove", "underground groove", "soulful club", "late night groove"],
    "tech house": ["club groove", "rolling groove", "peak time groove", "minimal groove"],
    "hard techno": ["warehouse pulse", "industrial rave", "peak time pulse", "rave machine"],
    "future bass": ["melodic wobbles", "kawaii synth", "lush low end", "synth drop"],
    "hip hop": ["boom bap", "urban beats", "rap groove", "street sound"],
    "lofi beats": ["chillhop", "mellow loops", "study loops", "dusty loops"],
    "lo fi": ["chillhop", "mellow downtempo", "dusty crackle", "hazy loops"],
    "night drive": ["midnight cruise", "after dark ride", "nocturnal road trip", "evening cruise"],
    "study music": ["focus sound", "concentration loops", "deep work audio", "revision soundtrack"],
    "work out": ["training", "gym session", "fitness drive", "conditioning"],
    "drum and bass": ["liquid rollers", "jungle breaks", "breakbeat", "rolling dnb"],
    "r and b": ["neo soul", "slow jams", "smooth groove", "contemporary soul"],
    "road trip": ["highway cruise", "open horizon journey", "cross country cruise", "long haul ride"],
    "main character": ["protagonist energy", "lead role", "hero moment", "spotlight"],
    "pop music": ["radio anthems", "chart toppers", "mainstream hits", "modern radio"],
}

# Single-token synonyms (kept root-free: no option contains its own key word).
WORDS = {
    # music nouns
    "music": ["sound", "audio", "tunes", "sonics"],
    "song": ["track", "tune", "anthem", "single"],
    "track": ["tune", "cut", "record", "groove"],
    "beat": ["rhythm", "groove", "pulse", "bounce"],
    "beats": ["rhythms", "grooves", "loops", "bounces"],
    "mix": ["blend", "set", "compilation", "fusion"],
    "playlist": ["collection", "rotation", "lineup", "selection"],
    "remix": ["rework", "flip", "edit", "rendition"],
    "instrumental": ["backing", "underscore", "score", "beat bed"],
    "vocals": ["voice", "topline", "singing", "vox"],
    "cover": ["rendition", "version", "take", "interpretation"],
    "sound": ["sonic texture", "audio", "tone", "vibe"],
    "tune": ["track", "melody", "number", "cut"],
    # genres
    "phonk": ["drift beats", "memphis bounce", "dark cowbell", "aggressive trap"],
    "house": ["club groove", "four on the floor", "dance groove", "warehouse groove"],
    "techno": ["warehouse pulse", "industrial beat", "rave pulse", "machine groove"],
    "trap": ["drill", "bass knock", "808 bounce", "dark drill"],
    "lofi": ["chillhop", "mellow beats", "downtempo haze", "dusty loops"],
    "hiphop": ["rap", "boom bap", "urban", "street beats"],
    "rap": ["bars", "emcee flow", "street rhymes", "boom bap"],
    "rock": ["alt guitar", "indie guitar", "guitar driven", "garage sound"],
    "pop": ["mainstream hits", "radio anthems", "chart toppers", "top forty"],
    "edm": ["electronic", "dance music", "club electronica", "festival rave"],
    "dubstep": ["bass music", "riddim", "wobble", "heavy dub"],
    "jazz": ["smooth swing", "nu groove", "brass groove", "lounge swing"],
    "synthwave": ["retrowave", "outrun", "darksynth", "neon synth"],
    "ambient": ["atmospheric", "soundscape", "drone", "ethereal pads"],
    "classical": ["orchestral", "cinematic", "symphonic", "baroque"],
    "country": ["americana", "folk", "roots", "backroads"],
    "metal": ["heavy riffs", "metalcore", "hard rock", "riff driven"],
    "punk": ["pop rebellion", "garage rock", "post hardcore", "raw energy"],
    "reggae": ["dub", "roots riddim", "island groove", "skank"],
    "funk": ["groovy bounce", "disco groove", "boogie", "soul groove"],
    "soul": ["motown", "gospel groove", "smooth groove", "deep feeling"],
    "rnb": ["neo soul", "slow jams", "smooth groove", "quiet storm"],
    "disco": ["nu groove", "boogie", "dancefloor funk", "italo groove"],
    "blues": ["delta groove", "soul shuffle", "bluesy groove", "slow shuffle"],
    "afrobeat": ["afro house", "afro pop", "afro groove", "amapiano"],
    "drift": ["slide groove", "tokyo bounce", "neon slide", "cowbell groove"],
    # moods / adjectives
    "chill": ["mellow", "laid back", "relaxed", "easy going"],
    "relax": ["unwind", "decompress", "soothe", "ease"],
    "relaxing": ["soothing", "calming", "mellow", "tranquil"],
    "calm": ["serene", "tranquil", "peaceful", "soothing"],
    "calming": ["soothing", "serene", "peaceful", "gentle"],
    "sad": ["melancholic", "wistful", "sorrowful", "blue"],
    "happy": ["upbeat", "joyful", "bright", "cheerful"],
    "dark": ["shadowy", "moody", "ominous", "noir"],
    "deep": ["profound", "immersive", "low end", "subterranean"],
    "hard": ["heavy", "intense", "driving", "pounding"],
    "soft": ["gentle", "tender", "mellow", "delicate"],
    "smooth": ["silky", "sleek", "velvety", "seamless"],
    "epic": ["grand", "monumental", "cinematic", "sweeping"],
    "emotional": ["heartfelt", "moving", "stirring", "poignant"],
    "energetic": ["high energy", "dynamic", "electric", "pumping"],
    "energy": ["drive", "power", "momentum", "vibe"],
    "intense": ["fierce", "fiery", "relentless", "powerful"],
    "dreamy": ["ethereal", "hazy", "celestial", "floaty"],
    "romantic": ["loving", "tender", "intimate", "amorous"],
    "aggressive": ["ferocious", "savage", "hard hitting", "brutal"],
    "uplifting": ["inspiring", "elevating", "soaring", "feel good"],
    "melodic": ["tuneful", "harmonic", "lyrical", "melodious"],
    "groovy": ["funky", "bouncy", "rhythmic", "swinging"],
    "nostalgic": ["wistful", "retro", "throwback", "sentimental"],
    "cinematic": ["filmic", "epic", "widescreen", "score like"],
    "aesthetic": ["stylish", "vibey", "moodboard", "artful"],
    "moody": ["brooding", "atmospheric", "shadowy", "introspective"],
    "fast": ["high tempo", "uptempo", "rapid", "driving"],
    "slow": ["downtempo", "laid back", "unhurried", "mellow"],
    "heavy": ["hard hitting", "weighty", "thunderous", "massive"],
    "bright": ["radiant", "shimmering", "luminous", "sunny"],
    # activities / contexts
    "workout": ["training", "gym session", "exercise", "fitness"],
    "gym": ["fitness", "training", "iron", "sweat session"],
    "training": ["workout", "conditioning", "drilling", "practice"],
    "study": ["studying", "revision", "homework", "learning"],
    "studying": ["revising", "cramming", "learning", "focus work"],
    "focus": ["concentration", "deep work", "flow state", "clarity"],
    "work": ["working", "productivity", "office grind", "deep work"],
    "sleep": ["slumber", "bedtime", "rest", "deep rest"],
    "sleeping": ["slumber", "resting", "dozing", "bedtime"],
    "drive": ["cruising", "road trip", "night ride", "joyride"],
    "driving": ["cruising", "road tripping", "riding", "motoring"],
    "gaming": ["gameplay", "esports", "stream session", "play through"],
    "party": ["celebration", "rave", "night out", "bash"],
    "run": ["running", "jogging", "cardio", "sprint"],
    "running": ["jogging", "cardio", "sprinting", "roadwork"],
    "dance": ["dancing", "choreo", "movement", "groove"],
    "dancing": ["choreo", "movement", "grooving", "footwork"],
    "coding": ["programming", "dev session", "hacking", "building"],
    "reading": ["book time", "literature", "page turning", "quiet reading"],
    "meditation": ["mindfulness", "zen", "breath work", "stillness"],
    "yoga": ["stretching", "flow practice", "asana", "mindful movement"],
    "cooking": ["kitchen time", "meal prep", "culinary", "home cooking"],
    # time / season
    "night": ["midnight", "after dark", "nocturnal", "twilight hours"],
    "midnight": ["witching hour", "after hours", "three am", "small hours"],
    "morning": ["sunrise", "dawn", "early hours", "daybreak"],
    "evening": ["dusk", "twilight", "sundown", "nightfall"],
    "summer": ["sunny season", "heatwave", "beach season", "warm season"],
    "winter": ["cold season", "snowfall", "frost", "icy season"],
    "autumn": ["fall", "golden season", "harvest time", "amber days"],
    "fall": ["autumn", "golden season", "amber days", "harvest time"],
    "spring": ["bloom season", "fresh start", "renewal", "blossom time"],
    "sunset": ["golden hour", "sundown", "dusk glow", "evening light"],
    "sunrise": ["dawn", "daybreak", "first light", "morning glow"],
    # generic / SEO
    "best": ["top", "ultimate", "finest", "premier"],
    "top": ["best", "leading", "premier", "elite"],
    "new": ["fresh", "latest", "brand new", "just dropped"],
    "latest": ["newest", "fresh", "current", "just released"],
    "viral": ["trending", "breakout", "buzzing", "blowing up"],
    "trending": ["viral", "hot", "rising", "buzzing"],
    "ultimate": ["definitive", "supreme", "essential", "peak"],
    "vibes": ["moods", "feels", "atmosphere", "energy"],
    "vibe": ["mood", "feel", "atmosphere", "tone"],
    "mood": ["vibe", "feeling", "atmosphere", "tone"],
    "love": ["affection", "passion", "devotion", "romance"],
    "life": ["living", "existence", "lifestyle", "journey"],
    "dream": ["reverie", "vision", "fantasy", "daydream"],
    "dreams": ["reveries", "visions", "fantasies", "daydreams"],
    "fire": ["flame", "heat", "blaze", "spark"],
    "free": ["liberated", "unbound", "untethered", "boundless"],
    "world": ["universe", "realm", "globe", "scene"],
    "city": ["metro", "urban sprawl", "downtown", "skyline"],
    "heart": ["soul", "core", "spirit", "center"],
    "power": ["force", "strength", "might", "drive"],
    "speed": ["velocity", "pace", "tempo", "rush"],
    "bass": ["low end", "sub", "bottom end", "boom"],
    "neon": ["glowing", "luminous", "electric glow", "vivid"],
    "retro": ["vintage", "throwback", "old school", "nostalgic"],
    "vintage": ["retro", "classic", "old school", "timeless"],
}

# Thematic descriptors for words not in the dictionary; the input token never
# survives, so the keyword is always changed to something on-theme.
FALLBACK = [
    "sonic", "melodic", "rhythmic", "atmospheric", "soulful", "groovy",
    "immersive", "vivid", "dynamic", "lush", "radiant", "kinetic",
    "hypnotic", "stellar", "velvet", "neon", "midnight", "electric",
    "golden", "cosmic", "smooth", "deep", "dreamy", "bold",
]


def _tokens(s):
    return set(re.findall(r"[a-z0-9]+", s.lower()))


def _pick(options, avoid, rnd):
    """Pick an option that shares no word-token with ANY input keyword token.

    `avoid` is the full set of tokens the user typed, so a synonym for one
    keyword can never echo a different keyword (e.g. "workout" must not become
    "gym session" when "gym" was also typed). Falls back to thematic
    descriptors, then (last resort) the raw options.
    """
    good = [o for o in options if _tokens(o) and _tokens(o).isdisjoint(avoid)]
    if not good:
        good = [o for o in FALLBACK if _tokens(o).isdisjoint(avoid)]
    if not good:
        good = list(options)
    return rnd.choice(good)


def synonymize_keywords(raw, rnd):
    """Return a keyword string where every token is swapped for a synonym.

    No original keyword token survives anywhere in the result. Phrases are
    matched before single words. Unknown tokens become a thematic descriptor.
    """
    if not raw or not raw.strip():
        return ""
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", raw.lower()) if t]
    avoid = set(tokens)  # every token the user typed, avoided in every pick
    out = []
    i = 0
    while i < len(tokens):
        if i + 1 < len(tokens):
            bigram = tokens[i] + " " + tokens[i + 1]
            if bigram in PHRASES:
                out.append(_pick(PHRASES[bigram], avoid, rnd))
                i += 2
                continue
        w = tokens[i]
        if w in WORDS:
            out.append(_pick(WORDS[w], avoid, rnd))
        else:
            out.append(_pick(FALLBACK, avoid, rnd))
        i += 1
    return " ".join(out).strip()
