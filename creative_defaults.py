"""Choose Studio startup preferences from advertised options, not invented API values."""
import re

ASPECT = {'aspectratio', 'ratio'}
RESOLUTION = {'resolution', 'outputresolution', 'videoresolution', 'imageresolution'}
AUDIO = {'audio', 'generateaudio', 'enableaudio', 'withaudio', 'sound'}


def kind(name):
    key = re.sub(r'[^a-z0-9]', '', name.lower())
    if key in ASPECT: return 'aspect'
    if key in RESOLUTION: return 'resolution'
    if key in AUDIO: return 'audio'
    return None


def resolution_rank(value):
    # Rank explicit raster sizes by their short edge (orientation-independent),
    # then area. Unrecognized/auto/quality labels are not assumed to be sizes.
    if type(value) is int and value > 0:
        return value, value * value
    if not isinstance(value, str): return None
    s = value.strip().lower()
    m = re.fullmatch(r'(\d+)\s*[x×*]\s*(\d+)', s)
    if m:
        w, h = map(int, m.groups())
        return (min(w, h), w*h) if w and h else None
    m = re.fullmatch(r'(\d+)\s*p?', s)
    if m:
        n = int(m.group(1))
        return (n, n*n) if n else None
    n = {'2k':1080, '4k':2160, '8k':4320, 'sd':480, 'hd':720, 'fhd':1080, 'full hd':1080, 'uhd':2160}.get(s)
    return (n, n*n) if n else None


def preferred_default(name, choices, fallback=None):
    """Return an existing option exactly as advertised, otherwise leave fallback unchanged."""
    group = kind(name)
    if group == 'aspect':
        return next((v for v in choices if isinstance(v, str) and v.strip() == '9:16'), fallback)
    if group == 'audio':
        return next((v for v in choices if v is True or isinstance(v, str) and v.strip().lower() in ('on','true','enabled','enable','yes')), fallback)
    if group == 'resolution':
        ranked = [(resolution_rank(v), i, v) for i,v in enumerate(choices)]
        known = [item for item in ranked if item[0] is not None]
        # If a concrete option cannot be ranked, do not guess how it compares.
        unknown = [v for rank,_,v in ranked if rank is None and v is not None and not (isinstance(v,str) and v.strip().lower() in ('auto','default','provider default',''))]
        if known and not unknown:
            return min(known, key=lambda item:(item[0],item[1]))[2]
    return fallback
