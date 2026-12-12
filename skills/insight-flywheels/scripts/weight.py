"""Measure both near and far support of the wheel relative to its actual hub."""
from artwork import direction,dot
import math
_AXES=[direction(i) for i in range(0,180,15)]

def shape(p,w,h):
    if len(p)<5:return 0.
    nodes=p[1:]
    left=min(a.real-r for a,r in zip(p,w))
    right=max(a.real+r for a,r in zip(p,w))
    top=min(a.imag-r for a,r in zip(p,h))
    bottom=max(a.imag+r for a,r in zip(p,h))
    X=(right-left)/2;Y=(bottom-top)/2
    pts=[complex(z.real/X,z.imag/Y) for z in nodes]
    center=abs(sum(pts)/len(pts))
    angles=sorted(math.atan2(q.imag,q.real) for q in pts)
    average=math.tau/len(pts)
    gaps=[(b-a) for a,b in zip(angles,angles[1:]+[angles[0]+math.tau])]
    penalty=0.
    for axis in _AXES:
        projs=[dot(q,axis) for q in pts]
        l,r=-min(projs),max(projs)
        penalty+=max(0,abs(l-r)-.13)**2*27
        penalty+=max(0,.71-min(l,r))**2*42
    penalty+=sum(max(0,g-1.38*average)**2 for g in gaps)*49
    penalty+=max(0,max(gaps)-average*1.56)**2*50
    penalty+=(max(0,center-.065)*19)**2
    penalty+=(max(0,abs(right+left)/X-.09)**2+max(0,abs(top+bottom)/Y-.12)**2)*72
    penalty+=max(0,abs(math.log(X/Y/1.25))-.11)**2*220
    return penalty

def distribute(points,amount):
    # Keep relative order, closing over-wide sectors without quantizing directions.
    n=len(points)-1
    ids=sorted(range(1,n+1),key=lambda v:math.atan2(points[v].imag,points[v].real))
    angles=[math.atan2(points[v].imag,points[v].real) for v in ids]
    off=sum(a-i*math.tau/n for i,a in enumerate(angles))/n
    radius=sum(abs(z) for z in points)/n
    a=points[:]
    for i,u in enumerate(ids):
        theta=(angles[i]*(1-amount)+(off+i*math.tau/n)*amount)
        d=abs(points[u])*(1-amount*.63)+amount*.63*radius
        a[u]=d*complex(math.cos(theta),math.sin(theta))
    return a
