"""Presentation-only policy for Kinovi's live model contracts.
Never invent API aliases, values or reference URLs. The original JSON Schema
remains authoritative for validation and submission.
"""
import re
import jsonschema
from kinovi import HAPPYWAN_COMBINED
from referencing.exceptions import Unresolvable

GROUPS = (
    ('Aspect Ratio', ('aspectRatio', 'aspect_ratio', 'ratio')),
    ('Duration', ('duration', 'durationSeconds', 'duration_seconds', 'seconds', 'videoDuration', 'video_duration', 'videoDurationSeconds', 'video_duration_seconds', 'length_seconds')),
    ('Resolution', ('outputResolution', 'resolution', 'output_resolution', 'videoResolution', 'video_resolution', 'imageResolution', 'image_resolution')),
    ('Audio', ('audio', 'generateAudio', 'generate_audio', 'enableAudio', 'enable_audio', 'withAudio', 'with_audio', 'sound')),
    ('Size', ('size', 'imageSize', 'image_size')),
    ('Seed', ('seed', 'randomSeed', 'random_seed')),
)


def presentation_schema(p):
    """Unwrap a single non-null alternative for widget selection only."""
    for key in ('anyOf', 'oneOf'):
        variants = p.get(key)
        if isinstance(variants, list):
            nonnull = [v for v in variants if isinstance(v, dict) and v.get('type') != 'null']
            if len(nonnull) == 1 and len(variants) > 1 and len(nonnull) == len(variants)-1:
                return {**p, **nonnull[0]}
    typ = p.get('type')
    if isinstance(typ, list) and len(typ) == 2 and 'null' in typ:
        return {**p, 'type': next(t for t in typ if t != 'null')}
    return p


def is_url_field(name, prop):
    normalized = re.sub(r'[^a-z0-9]', '', name.lower())
    p = presentation_schema(prop)
    return ('url' in normalized or p.get('format') in ('uri', 'uri-reference')
            or isinstance(p.get('items'), dict) and p['items'].get('format') in ('uri', 'uri-reference'))


def valid_value(p, value):
    try:
        jsonschema.validate(value, p)
        return True
    except (jsonschema.exceptions.ValidationError, jsonschema.exceptions.SchemaError, Unresolvable):
        return False


def friendly_name(name):
    return re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', name).replace('_', ' ').title()


def options_plan(schema, model_id):
    """Return main rows, extra rows, automatic required inputs, hidden names.
    A secondary alias is never merged or populated from a primary alias.
    Optional secondary aliases are left to the provider; required ones remain visible.
    """
    props = schema.get('properties', {})
    required = set(schema.get('required', []))
    main, extra, auto, hidden = [], [], {}, set()
    available = {}
    for name, prop in props.items():
        if name == 'prompt' or 'const' in prop or is_url_field(name, prop) or (name == 'mode' and model_id == HAPPYWAN_COMBINED):
            hidden.add(name)
        else:
            available[name] = prop
    for label, aliases in GROUPS:
        names = [n for n in aliases if n in available]
        if not names:
            continue
        # A required key takes priority, then a schema default, then canonical spelling.
        names.sort(key=lambda n: (n not in required, 'default' not in presentation_schema(available[n]), aliases.index(n)))
        primary = names[0]
        if label == 'Seed' and primary not in required:
            extra.append((primary, label))
        else:
            main.append((primary, label))
        available.pop(primary)
        for name in names[1:]:
            if name in required:
                main.append((name, label + ' (' + name + ')'))
            else:
                hidden.add(name)
            available.pop(name)
    for name, prop in available.items():
        if name not in required:
            hidden.add(name)
            continue
        p = presentation_schema(prop)
        candidates = []
        if 'default' in p:
            candidates.append(p['default'])
        enum = p.get('enum', [])
        if isinstance(enum, list) and len(enum) == 1:
            candidates.append(enum[0])
        # The catalog ID is safe only if explicitly listed in the contract enum.
        if name in ('model', 'modelId', 'model_id') and model_id in enum:
            candidates.append(model_id)
        for value in candidates:
            if value is not None and valid_value(prop, value):
                auto[name] = value
                hidden.add(name)
                break
        else:
            main.append((name, friendly_name(name) + ' (required)'))
    return main, extra, auto, hidden


def integer_choices(p):
    """Compact dropdown only for small, explicitly bounded integer ranges."""
    if p.get('type') != 'integer' or type(p.get('minimum')) is not int or type(p.get('maximum')) is not int:
        return []
    lo, hi = p['minimum'], p['maximum']
    if hi < lo or hi-lo > 60:
        return []
    return [n for n in range(lo, hi+1) if valid_value(p, n)]


# Documented fallback only for exact model IDs. The MCP projection sometimes
# omits duration bounds even though the public model page specifies them.
# https://kinovi.ai/models/happywan-ref-to-video
# https://kinovi.ai/docs/models/wan3.0-ref-to-video
DOCUMENTED_DURATIONS = {
    'happywan-ref-to-video': [-1, *range(2, 46)],
    'wan3.0-ref-to-video': list(range(2, 31)),
    'wan3.0-text-to-video': list(range(2, 31)),
    'magi-2/text-to-video': list(range(4, 31)),
    'magi-2/image-to-video': list(range(4, 31)),
    'magi-2/reference-to-video': list(range(4, 31)),
    'minimax-h3-text-to-video': list(range(4, 16)),
    'minimax-h3-max-text-to-video': list(range(5, 16)),
    'minimax-h3-max-reference-to-video': list(range(5, 16)),
    'minimax-h3-max-turbo-text-to-video': list(range(5, 16)),
    'minimax-h3-turbo-text-to-video': list(range(2, 16)),
}


def duration_metadata(contract, name):
    """Find the Studio field descriptor in common map/list wrapper shapes."""
    def scan(obj, depth=0):
        if depth > 5: return None
        if isinstance(obj, list):
            for item in obj:
                result = scan(item, depth+1)
                if result is not None: return result
        elif isinstance(obj, dict):
            if any(obj.get(k)==name for k in ('name','key','field','id','fieldName','parameter')):
                return obj
            if isinstance(obj.get(name), dict): return obj[name]
            for key in ('fields','properties','parameters','params','inputs','groups','children','items','uiSchema','form','schema','config','fieldOptions','inputFields','modelParams','studioFields'):
                if key in obj:
                    result = scan(obj[key], depth+1)
                    if result is not None: return result
        return None
    return scan(contract)


def duration_spec(prop, model_id='', field=None):
    """(choices, complete) — a default alone is not a complete option list."""
    def explicit(p):
        if 'const' in p: return [p['const']]
        if isinstance(p.get('enum'), list): return p['enum']
        q = presentation_schema(p)
        if isinstance(q.get('enum'), list): return q['enum']
        if 'const' in q: return [q['const']]
        for key in ('oneOf','anyOf'):
            variants = p.get(key)
            if isinstance(variants,list):
                result=[]
                for v in variants:
                    if not isinstance(v,dict) or v.get('type')=='null': continue
                    part=explicit(v)
                    if part is None: break
                    result.extend(part)
                else: return result
        lo,hi=q.get('minimum',q.get('min')),q.get('maximum',q.get('max'))
        if q.get('type') in (None,'integer','number','slider','range','select') and type(lo) in (int,float) and type(hi) in (int,float):
            import math
            if not math.isfinite(lo) or not math.isfinite(hi): return None
            if type(q.get('exclusiveMinimum')) in (int,float):lo=max(lo,math.floor(q['exclusiveMinimum'])+1)
            if type(q.get('exclusiveMaximum')) in (int,float):hi=min(hi,math.ceil(q['exclusiveMaximum'])-1)
            lo,hi=math.ceil(lo),math.floor(hi)
            if 0<=hi-lo<=600:
                step=q.get('step',1)
                if type(step) is int and step>0: return list(range(lo,hi+1,step))
                # Noninteger step isn't a complete whole-second list.
                return None
        return None

    def filtered(values):
        result=[]
        for v in values:
            if type(v) not in (int,float,str) or not valid_value(prop,v):continue
            if not any(type(old) is type(v) and old==v for old in result):result.append(v)
        return result

    raw=explicit(prop)
    if raw is not None:
        return filtered(raw),True
    if isinstance(field,dict):
        for source in (field,field.get('props'),field.get('config'),field.get('schema'),field.get('constraints')):
            if not isinstance(source,dict):continue
            for key in ('options','enum','choices','values','allowedValues','enumValues'):
                raw=source.get(key)
                if isinstance(raw,dict):raw=list(raw.keys())
                if isinstance(raw,list) and raw:
                    candidates=[next((v[k] for k in ('value','const','id','key') if k in v),None) if isinstance(v,dict) else v for v in raw]
                    # UI metadata can encode number options as strings. Convert only
                    # when the actual API property explicitly requires a number.
                    if presentation_schema(prop).get('type') in ('integer','number'):
                        for i,v in enumerate(candidates):
                            if isinstance(v,str) and re.fullmatch(r'-?\d+(?:\.\d+)?',v.strip()):
                                n=float(v);candidates[i]=int(n) if n.is_integer() else n
                    vals=filtered(candidates)
                    if vals:return vals,True
            raw=explicit(source)
            if raw is not None:
                vals=filtered(raw)
                if vals:return vals,True
    vals=filtered(DOCUMENTED_DURATIONS.get(model_id,[]))
    if vals:return vals,True
    q=presentation_schema(prop)
    default=q.get('default',field.get('default') if isinstance(field,dict) else None)
    return filtered([default]),False


def duration_choices(prop, model_id, field=None):
    return duration_spec(prop,model_id,field)[0]
