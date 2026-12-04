from decimal import Decimal, InvalidOperation, ROUND_CEILING

def authorized_limit(baseline, percent, ceiling=''):
    try:
        b=Decimal(str(baseline)); p=Decimal(str(percent)); c=Decimal(str(ceiling).strip() or '10000')
        if not all(x.is_finite() for x in (b,p,c)) or b<0 or not 0<=p<=100 or not Decimal('0.0001')<=c<=10000:return None
        limit=(b*(1+p/100)).quantize(Decimal('0.00000001'),rounding=ROUND_CEILING)
        return float(min(max(limit,Decimal('0.0001')),c))
    except (InvalidOperation,ValueError,TypeError):return None
