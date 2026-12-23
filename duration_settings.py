"""Duration preference and API value conversion; no Qt or network dependencies."""
import math
import json
from functools import lru_cache
import re
from kinovi_options import valid_value

DEFAULT_DURATION = 10


def is_duration(name):
    return re.sub(r'[^a-z0-9]', '', name.lower()) in ('duration','durationseconds','seconds','videoduration','videodurationseconds','lengthseconds')


def seconds(value):
    if type(value) in (int, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        m = re.fullmatch(r'\s*(-?\d+(?:\.\d+)?)\s*(?:s|sec(?:onds?)?)?\s*', value, re.I)
        if m:
            n = float(m[1])
            return int(n) if n.is_integer() else n
    return None


def match_duration(value, choices):
    """Return the advertised value, not the spelling/type from the old model."""
    if value is None:
        return None
    for v in choices:
        if type(v) is type(value) and v == value:
            return v
    n = seconds(value)
    if n is not None and n > 0:
        return next((v for v in choices if seconds(v) == n), None)
    return None


def parse_duration(text, prop):
    """For sparse schemas only; prefer the contract's declared type."""
    if text is None or not str(text).strip():
        return None
    raw = str(text).strip()
    n = seconds(raw)
    candidates = [raw, n] if prop.get('type') == 'string' else [n, raw]
    for v in candidates:
        if v is not None and valid_value(prop, v):
            return v
    # Keep invalid input intact so normal local/API validation rejects it.
    return raw


def initial_duration(preference, choices, default, prop, open_range=False):
    selected = match_duration(preference, choices)
    if selected is not None:
        return selected
    if open_range and preference is not None:
        candidate = parse_duration(preference, prop)
        if candidate is not None and valid_value(prop, candidate):
            return candidate
    # Prefer the nearest available longer duration when the requested length
    # is unavailable. Shorter models still use their own valid fallback.
    target = seconds(preference)
    if target is not None and target > 0:
        longer = [(seconds(v), i, v) for i, v in enumerate(choices)
                  if seconds(v) is not None and seconds(v) >= target]
        if longer:
            return min(longer)[2]
    selected = match_duration(default, choices)
    if selected is not None:
        return selected
    if open_range and default is not None and valid_value(prop, default):
        return default
    return next((v for v in choices if seconds(v) is not None and seconds(v)>0), next(iter(choices), None))


@lru_cache(maxsize=512)
def _picker_choices(model_id, schema_json):
    # Models frequently share the same duration rules. Parse each distinct
    # rule once, independent of the full validation used for generation.
    from kinovi_options import duration_spec
    prop, field = json.loads(schema_json)
    options, complete = duration_spec(prop, model_id, field)
    return tuple(options) if complete else None


def max_duration(provider, model, detail=None):
    """Largest advertised video output in seconds. Never infer a cap from a default."""
    from kinovi_options import DOCUMENTED_DURATIONS, duration_metadata
    if provider == 'vivix':
        return 15
    values = []
    if provider == 'dreamina':
        for mode in (model.get('modes') or {}).values():
            for flag in mode.get('flags') or []:
                if flag.get('flag','').lstrip('-') == 'duration':
                    values.extend(flag.get('values') or [flag.get('max')])
    else:
        data = {**model, **(detail or {})}
        schema = data.get('jsonSchema' if provider == 'kinovi' else 'parameters') or {}
        props = schema.get('properties') or {} if isinstance(schema,dict) else {}
        for name, prop in props.items():
            if not is_duration(name) or not isinstance(prop,dict):
                continue
            # A plain integer range needs no enumeration of every second.
            lo, hi, step = prop.get('minimum'), prop.get('maximum'), prop.get('step',1)
            if (prop.keys() <= {'type','minimum','maximum','step','title','description','default'}
                    and prop.get('type') in (None,'number','integer')
                    and all(type(n) is int for n in (lo,hi,step)) and step>0 and hi>=lo):
                values.append(hi-(hi-lo)%step)
                continue
            mid = model['id'] if provider=='kinovi' and model['id'] in DOCUMENTED_DURATIONS else ''
            options = _picker_choices(mid,json.dumps([prop,duration_metadata(data,name)],sort_keys=True))
            if options is not None:
                values.extend(options)
            elif 'exclusiveMaximum' not in prop:
                values.append(prop.get('maximum',prop.get('max')))
        if not values:
            values.extend(data.get(k) for k in ('maxDuration','max_duration','max_duration_seconds','maxDurationSeconds'))
            for k in ('durations','supportedDurations','supported_durations'):
                if isinstance(data.get(k),list):
                    values.extend(data[k])
    return max((n for n in map(seconds,values) if n is not None and n>0),default=None)
