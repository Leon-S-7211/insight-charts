"""Retain the graph and its silhouette, shape individual spans in usable space."""
from __future__ import annotations
from math import hypot, atan2, tau, cos, sin
from artwork import Box, dot, cross, direction, unit, width, sample
from flow import crossover, distinguish
from weight import shape

def _bounds(p,w,h):
    return (max(abs(z.real)+r for z,r in zip(p,w)),max(abs(z.imag)+r for z,r in zip(p,h)))

def _holes(p,curves,w,h):
    """Sample the band *between* the physical edge of the hub and the envelope.
    Near the outside use support lines, so exterior corners never count as gaps.
    """
    X,Y=_bounds(p,w,h)
    support=[]
    for a in range(0,360,20):
        d=direction(a)
        support.append((d,max(dot(d,z)+abs(d.real)*x+abs(d.imag)*y for z,x,y in zip(p,w,h))))
    ink=[z for c in curves.values() for z in sample(c,12)]
    boxes=list(zip(p[1:],w[1:],h[1:]))
    probes=[]
    for a in range(0,360,9):
        d=direction(a)
        d=unit(complex(X*d.real,Y*d.imag))
        boundary=1/hypot(d.real/w[0],d.imag/h[0])
        t=boundary+40
        while t<max(X,Y):
            z=t*d
            r=min(s-dot(d1,z) for d1,s in support)
            if r<40:break
            r=min(r,t-boundary)
            for c,x,y in boxes:
                r=min(r,hypot(max(0,abs(c.real-z.real)-x),max(0,abs(c.imag-z.imag)-y)))
                if r<39:break
            if r>=39:
                r=min(r,min(abs(q-z) for q in ink))
                if r>=39:probes.append((r,z))
            t+=19
    return sorted(probes,key=lambda k:-k[0])

def _balance(p,curves,main,w,h):
    """A good contour can still enclose an empty bay. Try moving an existing
    stage, re-route all edges and keep only readable, balanced improvements."""
    from adaptive import _connect
    edges=list(curves)
    if len(p)<8 or len(edges)<len(p):return p,curves
    baseline=shape(p,w,h)
    orig=p[:]
    X,Y=_bounds(p,w,h)
    def rate(q,cs):
        holes=_holes(q,cs,w,h)
        biggest=holes[0][0] if holes else 0.
        penalty=max(0.,biggest-56)**1.5*.16+sum((r-39)**2 for r,z in holes)*.0018
        penalty+=max(0.,shape(q,w,h)-baseline)*.44
        penalty+=sum(abs(z-z0) for z,z0 in zip(q,orig))*.019
        lines=[(edge,sample(c,15)) for edge,c in cs.items()]
        mixed=0
        for i,(e,pts) in enumerate(lines):
            for other,line in lines[:i]:
                hit=crossover(pts,line)
                if hit:
                    if (e in main)==(other in main) or set(e)&set(other):penalty+=46
                    else:mixed+=1
                    penalty+=max(0,.78-hit[1])**2*160
                    penalty+=max(0,31-min(abs(hit[0]-z) for z in (pts[0],pts[-1],line[0],line[-1])))*1.8
        penalty+=max(0,mixed-3)*7 - min(2,mixed)*14
        return penalty,holes
    # Scale search effort with graph size. All vertices remain present.
    budget=max(4,min(44, 44*22**2//len(edges)**2))
    score,holes=rate(p,curves)
    for _ in range(3):
        if not holes or holes[0][0]<65 or score<-19:break
        aims=[]
        for gap,z in holes:
            if all(abs(z-t)>103 for t in aims):aims.append(z)
            if len(aims)>=4:break
        attempts=[]
        for dest in aims:
            for i in sorted(range(1,len(p)),key=lambda i:abs(dest-p[i]))[:10]:
                if abs(dest-p[i])>max(X,Y)*1.14:continue
                for frac in (1.,.79,.48,1.18):
                    q=p[:];q[i]+=frac*(dest-q[i])
                    z=q[i]
                    if hypot(max(0,abs(z.real)-w[i])/(w[0]+25),max(0,abs(z.imag)-h[i])/(h[0]+23))<1:continue
                    if any(abs(z.real-t.real)<w[i]+w[k]+42 and abs(z.imag-t.imag)<h[i]+h[k]+36 for k,t in enumerate(q) if k and k!=i):continue
                    if any(abs(q[a]-q[b])<min(95,.88*abs(p[a]-p[b])) for a,b in edges if i in (a,b)):continue
                    delta=shape(q,w,h)-baseline
                    if delta>150:continue
                    attempts.append((delta*.18+abs(z-dest)*.16+abs(p[i]-z)*.015,q))
        chosen=None
        for _,q in sorted(attempts,key=lambda x:x[0])[:budget]:
            sol=_connect(q,edges,w,h,main)
            if holes[0][0]>79 and (not sol or sol[0]>42):
                rev=_connect(q,edges,w,h,main,True)
                if rev and (not sol or rev[0]<sol[0]):sol=rev
            if not sol or sol[0]>42:continue
            cost,cs=sol
            if any(sum(abs(b-a) for a,b in zip(c,c[1:]))>2.08*abs(c[-1]-c[0]) for c in cs.values()):continue
            value,voids=rate(q,cs)
            value+=.19*cost
            if value+1.1<score:
                score=value;chosen=q,cs,voids
        if not chosen:break
        p,curves,holes=chosen
    return p,curves

def finish(positions,curves,hub,labels,size,bold,rx,ry,main,stroke):
    keys=[hub,*labels]
    ids={u:i for i,u in enumerate(keys)}
    w=[rx]+[width(v,size,bold)*.5+1 for v in labels.values()]
    h=[ry]+[(v.count('|')*1.19+1)*size/2 for v in labels.values()]
    p=[positions[k] for k in keys]
    paths={(ids[a],ids[b]):c for (a,b),c in curves.items()}
    cycle={(ids[a],ids[b]) for a,b in distinguish(main,curves,hub,stroke)}
    p,paths=_balance(p,paths,cycle,w,h)
    p,paths=_smooth_rim(p,paths,cycle,w,h)
    paths=_shape_lines(p,paths,w,h)
    return dict(zip(keys,p)),{(keys[a],keys[b]):c for (a,b),c in paths.items()}

def _gestures(c,side,on_rim,first):
    """Build alternatives in chord space. A shared tangent at every internal
    knot keeps the turns continuous. The endpoints already fit the labels."""
    a,b=c[0],c[-1]
    v=b-a;L=abs(v)
    n=1j*unit(v)*side
    D=max(dot(z-a,n) for z in sample(c,12))
    if D>.33*L:return
    F=min(71,L*.205, max(.137*L, D*1.25))
    # Use a smooth inflection only if both sides of the chord are free.
    if L>=106 and D<.21*L and not on_rim:
        for k in [1,-1]:
            for scale in (1,.73):
                s=k*n*min(88,.338*L)*scale
                if L>245 and abs(v.imag)>abs(v.real)*2.5:
                    if k==1:yield 'switch',(a,a+v*.324+s*1.45,b-v*.39-s*.49,b)
                else:
                    yield 'switch',(a,a+v*.31+s,b-v*.34-s*.85,b)
    # Early/late weight, preserving a long lead on the other end.
    for reverse in (first,not first):
        x,y=(b,a) if reverse else (a,b)
        u=y-x
        for k in (1.,.76,1.35):
            rise=F*k*n
            if L>=115:
                m=x+u*.34+rise
                c1=(x,x+.09*u+.93*rise,m-.15*u,m,m+.209*u,y-.333*u+.49*rise,y)
                yield 'sweep',c1[::-1] if reverse else c1
            # Offset peak on a shorter turn, where a second knot crowds the tip.
            c1=(x,x+.153*u+rise*1.64,y-.45*u+rise*.77,y)
            yield 'lean',c1[::-1] if reverse else c1
            if L>=96:
                # A rounded shoulder carries the tangent through a flat section.
                m=x+u*.47+rise*1.18
                c1=(x,x+.12*u+.95*rise,m-.18*u,m,m+.3*u,y-.12*u+1.04*rise,y)
                yield 'shoulder',c1[::-1] if reverse else c1
    if L>=100:
        yield 'arc',(a,a+.28*v+n*F*1.31,b-.30*v+n*F*1.26,b)

def _span(c):
    v=c[-1]-c[0]
    inner=sample(c,14)
    s=sum(cross(v,z-c[0]) for z in inner)
    return 1 if s>0 else -1

def _quality(e,c,others,contacts,boxes,w,h):
    from adaptive import _near_line
    pts=sample(c,24 if len(c)==4 else 14)
    a,b=pts[0],pts[-1]
    u=unit(b-c[-2])
    head=[b-u*12+u*1j*k for k in (-6.8,6.8)]
    gap=-.4 if 0 in e else 10
    if any((z.real/(w[0]+gap))**2+(z.imag/(h[0]+gap))**2<1 for z in pts+head):return
    if any(box.near(z,7) for box in boxes for z in pts+head):return
    if dot(u,unit(b-pts[-3]))<.91:return
    penalty=0.
    for key,other in others.items():
        if key==e:continue
        # Ignore remote spans, check intersections and near misses locally.
        if min(abs(z-y) for z in (a,b) for y in (other[0],other[-1]))>abs(a-b)+abs(other[0]-other[-1])+33:continue
        if _near_line(a,other,14) or _near_line(b,other,21) or _near_line(other[0],pts,14) or _near_line(other[-1],pts,21):return
        if any(_near_line(z,other,10) for z in head):return
        hit=crossover(pts,other)
        if hit:
            if key not in contacts:return
            z,sine=hit
            dist=min(abs(t-z) for t in (a,b,other[0],other[-1]))
            if sine<.59 or dist<31:return
            penalty+=max(0,.91-sine)*4+max(0,42-dist)*.21
        elif key in contacts:return
        elif any(_near_line(t,other,15) for t in pts[2:-1:3]):return
    if any(box.near(z,6.8) for z in sample(c,56) for box in boxes):return
    return penalty

def _shape_lines(p,curves,w,h):
    X,Y=_bounds(p,w,h)
    boxes=[Box(z,2*x,2*y) for z,x,y in zip(p[1:],w[1:],h[1:])]
    others={e:sample(c,22) for e,c in curves.items()}
    result=curves.copy()
    nearby=_holes(p,curves,w,h)[:26]
    used={}
    ordering=sorted(curves,key=lambda e:-abs(curves[e][-1]-curves[e][0]))
    for e in ordering:
        c=curves[e]
        A,B=c[0],c[-1];L=abs(A-B)
        if L<82 or len(c)!=4:continue
        contacts={f for f,other in others.items() if f!=e and crossover(others[e],other)}
        lateral=0 in e or bool(contacts)
        rim=not lateral and min(hypot(z.real/X,z.imag/Y) for z in others[e])>.642
        turns=[k for f,k in used.items() if set(f)&set(e)]
        nSwitch=sum(k=='switch' for k in used.values())
        if lateral and nSwitch==0 and L>=115:
            prefs=['switch','sweep','lean','shoulder']
        elif rim and L>112:
            prefs=['shoulder','sweep','lean','arc']
        elif L>163 and not lateral:
            prefs=['shoulder','lean','sweep','arc']
        elif L>156:
            prefs=['sweep','shoulder','switch','lean']
        elif L>96:
            prefs=['arc','lean','shoulder','sweep']
        else:
            prefs=['arc','lean']
        best=9.;choice=None
        # Keep direction of travel unambiguous where a curve reaches text.
        start,end=unit(c[1]-A),unit(B-c[-2])
        first=abs(p[e[0]])>abs(p[e[1]])
        for style,q in _gestures(c,_span(c),rim,first):
            if style not in prefs:continue
            a=unit(q[1]-A);b=unit(B-q[-2])
            if dot(a,start)<.33 or dot(b,end)<.33:continue
            if 0 in e and (not e[0] and dot(a,unit(A))<.34 or not e[1] and dot(b,-unit(B))<.34):continue
            cost=prefs.index(style)*1.55+turns.count(style)*2.3+sum(t==style for t in used.values())*.48
            if style=='switch':
                cost+=max(0,nSwitch-1)*6
                # Avoid hiding an inflection in an otherwise straight span.
                cost+=max(0,.66-abs(cross(a,unit(B-A))))*3
            cost+=(2-dot(a,start)-dot(b,end))*.73
            if cost>=best+2.5:continue
            pts=sample(q,12)
            if any(abs(z.real)>X+34 or abs(z.imag)>Y+34 for z in pts):continue
            val=_quality(e,q,others,contacts,boxes,w,h)
            if val is None:continue
            cost+=val
            pull=sum(max(0,r-min(abs(t-z) for t in pts))*max(0,r-48) for r,z in nearby)
            cost-=min(2.4,pull*.00048)
            if cost<best:
                best=cost;choice=style,q
        if choice:
            style,q=choice
            result[e]=q;others[e]=sample(q,22);used[e]=style
    return result

def _smooth_rim(p,cs,cycle,w,h):
    """Reclaim an open sector left by a successful inward move. Let both ends
    of the sector share the correction, preserving their separate depths."""
    from adaptive import _connect
    if len(p)<8:return p,cs
    def gaps(q):
        nodes=sorted((atan2(z.imag,z.real),i) for i,z in enumerate(q) if i)
        return sorted([(b-a,i,k) for (a,i),(b,k) in zip(nodes,nodes[1:]+[(nodes[0][0]+tau,nodes[0][1])])],reverse=True)
    gap,i,k=gaps(p)[0]
    if gap<max(1.106,tau/(len(p)-1)*1.6):return p,cs
    def check(curves):
        rows=[(e,sample(c,24)) for e,c in curves.items()]
        joins=0
        for ix,(e,path) in enumerate(rows):
            for f,line in rows[:ix]:
                hit=crossover(path,line)
                if hit:
                    z,sine=hit
                    if (e in cycle)==(f in cycle) or sine<.60:return -1
                    if min(abs(z-x) for x in [line[0],line[-1],path[0],path[-1]])<30:return -1
                    joins+=1
        return joins
    base=check(cs)
    best=1e6;choice=p,cs
    for a,b in ((.13,.87),(.26,.74),(.45,.55),(.62,.38),(.77,.23),(0.,1.),(1.,0.)):
        for fraction in (.84,1.15,1.4):
            q=p[:]
            angle=(gap-.85)*fraction
            for step,key in ((angle*a,i),(-angle*b,k)):
                z=p[key]*complex(cos(step),sin(step))
                q[key]=complex(z.real*.5+p[key].real*.5,z.imag) if abs(p[key].real)>abs(p[key].imag) else complex(z.real,z.imag*.44+p[key].imag*.56)
            if any(abs(z.real-u.real)<w[l]+w[m]+36 and abs(z.imag-u.imag)<h[l]+h[m]+36 for l,z in enumerate(q) for m,u in enumerate(q[:l]) if l in (i,k) or m in (i,k)):continue
            for rev in (False,True):
                sol=_connect(q,list(cs),w,h,cycle,rev)
                if not sol or sol[0]>39 or check(sol[1])<max(0,base):continue
                holes=_holes(q,sol[1],w,h)
                peak=holes[0][0] if holes else 0
                cost=sum(max(0,g-.86)**2 for g,_,_ in gaps(q))*180+sol[0]*.25+shape(q,w,h)*.37
                cost+=max(0,peak-63)**1.4*.50+sum(abs(x-y) for x,y in zip(p,q))*.030
                if cost<best:
                    best=cost;choice=q,sol[1]
    q,lines=choice
    if gaps(q)[0][0]>=gap:return p,cs
    # Damp an overlong swing while keeping distinct approaches to a junction.
    for key in (i,k):
        if abs(q[key]-p[key])<103:continue
        candidates=[]
        for ratio in (.75,.83,.91):
            r=q[:];r[key]=p[key]+ratio*(q[key]-p[key])
            for rev in (False,True):
                sol=_connect(r,list(cs),w,h,cycle,rev)
                if sol and sol[0]<35 and check(sol[1])>=max(0,check(lines)) and gaps(r)[0][0]<gap:
                    candidates.append((shape(r,w,h)+sol[0]*.39,r,sol[1]))
        if candidates:_,q,lines=min(candidates,key=lambda x:x[0])
    return q,lines
