"""Local estimates only; never an authorization or confirmed provider charge."""
from decimal import Decimal
import json
DEFAULT = {'usd_per_credit': 0.00299, 'published_usd_per_credit': 0.003, 'reference_fee_usd': 0.015, 'rates': dict(zip(['vivix-w1.2','vivix-w1.2-auto','vivix-w1.2-fast','vivix-w1.2-ultrafast'], [dict(zip(['720p','1080p','1440p'], row)) for row in [(0.005,0.010,0.015),(0.009,0.019,0.0285),(0.016,0.030,0.045),(0.028,0.040,0.060)]]))}
DEFAULT.update(video_rates={"720p":.06,"1080p":.09,"1440p":.12},audio_block_usd=.003)
def estimate(model, resolution, duration, refs, config, video=0, audio=0, keyframes=0):
    d=lambda x: Decimal(str(x))
    if not 5<=duration<=15 or not 0<=refs<=8: raise ValueError('Unsupported duration or reference count')
    rate=d(config['rates'][model][resolution]); fee=d(config['reference_fee_usd']); unit=d(config['published_usd_per_credit']); paid=d(config['usd_per_credit'])
    if not all(x.is_finite() and x>0 for x in (rate,fee,unit,paid)): raise ValueError('Invalid pricing configuration')
    from math import ceil
    if not 0<=video<=20 or not 0<=audio<=20:raise ValueError('Invalid reference duration')
    vr=d(config.get('video_rates',DEFAULT['video_rates'])[resolution]); ar=d(config.get('audio_block_usd',DEFAULT['audio_block_usd']))
    if not all(x.is_finite() and x>0 for x in (vr,ar)):raise ValueError('Invalid media pricing')
    image_cost=fee*(1+max(0,refs-5) if refs else 0); video_cost=vr*d(video); audio_cost=ar*ceil(audio/5)
    credits=(rate*duration+image_cost+video_cost+audio_cost)/unit
    return {'keyframe_fee_unknown':bool(keyframes),'base_usd':float(rate*duration*paid/unit),'image_usd':float(image_cost*paid/unit),'video_usd':float(video_cost*paid/unit),'audio_usd':float(audio_cost*paid/unit),'estimated_credits':float(credits),'estimated_usd':float(credits*paid),'usd_per_credit':float(paid),'source':'Local published promotional rate estimate; not confirmed billing','rate_usd_per_second':float(rate),'reference_fee_usd':float(fee),'published_usd_per_credit':float(unit)}
def label(e):
    return f"Estimated cost: ${e['estimated_usd']:.4f} · {e['estimated_credits']:.4f}".rstrip('0').rstrip('.')+' credits'+(' · keyframe fee not documented' if e.get('keyframe_fee_unknown') else '')
