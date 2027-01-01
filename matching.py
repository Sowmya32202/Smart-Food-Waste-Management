import math
def distance(a,b,c,d):
    if None in (a,b,c,d): return None
    r=6371; p1,p2=math.radians(float(a)),math.radians(float(c))
    dp=math.radians(float(c)-float(a)); dl=math.radians(float(d)-float(b))
    x=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(x))
def score(d,n):
    km=distance(d.get('latitude'),d.get('longitude'),n.get('latitude'),n.get('longitude'))
    ds=50 if km is None else max(0,100-km*5)
    cats=(n.get('categories') or 'all').lower().split(',')
    cs=100 if 'all' in cats or d['category'].lower() in [x.strip() for x in cats] else 0
    cap=int(n.get('capacity') or 0); qty=int(d['quantity'])
    cps=100 if cap>=qty else (cap/qty*100 if qty else 0)
    return round(ds*.4+cs*.3+cps*.3,2),km
