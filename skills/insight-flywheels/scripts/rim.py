"""Construct candidate contours from paths sharing one fork or one destination."""
from __future__ import annotations
from artwork import direction,Box,sample
from weight import shape

def _arc(p,row,begin,finish,x,y):
    if not row:return
    for i,u in enumerate(row):
        a=begin+(finish-begin)*(i/(len(row)-1) if len(row)>1 else .5)
        q=direction(a)
        p[u]=complex(x*q.real,y*q.imag)

def _span(row,w):
    return sum(2*w[u]+81 for u in row)-81 if row else 0

def _chain(p,row,w,y,mid=0):
    at=mid-_span(row,w)/2
    for u in row:
        p[u]=complex(at+w[u],y)
        at+=2*w[u]+81

def _routes(edges,main):
    remaining=[e for e in edges if e not in main]
    stops={0}|{a for a,b in main}
    by_start={};origins=[]
    for a,b in remaining:
        by_start.setdefault(a,[]).append(b)
        if a in stops:origins.append((a,b))
    routes=[]
    for a,b in origins:
        path=[a]
        while b not in stops:
            if b in path or len(by_start.get(b,[]))!=1:return []
            path.append(b)
            b=by_start[b][0]
        routes.append(path+[b])
    for i,row in enumerate(routes):
        if not row[0]:continue
        for j,v in enumerate(row[1:],1):
            if any(v in line[1:-1] for line in routes if line[0]==0):
                routes[i]=row[:j+1];break
    return routes

def _spread(edges,ring,paths,w,h):
    # The core participates in a cycle. Open an alternate arm across the
    # return so that several parallel paths do not all crowd the same sector.
    seq=ring[ring.index(0):]+ring[:ring.index(0)]
    fork,end=paths[0][0],paths[0][-1]
    if fork not in seq or end not in seq or 0 in (fork,end) or not all(q[0]==fork and q[-1]==end for q in paths):return
    a=seq.index(fork);b=seq.index(end)
    if b<=a:return
    branches=[q[1:-1] for q in paths if len(q)>2]
    if len(branches)<2:return
    top=seq[a:b+1]
    for low in branches:
        inner=[r for r in branches if r!=low]
        base=seq[b:]+low+seq[1:a+1]
        span=max([_span(r,w) for r in inner]+[0])
        clear=h[0]+32
        levels=[]
        for arm in inner:
            half=max(h[v] for v in arm)
            clear+=half
            levels.append(-clear);clear+=half+38
        Y=max(238,h[0]+139,clear+max(h[v] for v in top),len(base)*32)
        X=max(285,1.21*Y,span/2+max(w[fork],w[end])+112,_span(top[1:-1],w)*.79)
        split=min(150,max(110,360*(len(top)-1)/(len(top)+len(base)-2)))
        for swing in (0,4,-2,6):
            p=[0j]*len(w)
            start=-90-split*.5-swing;stop=-90+split*.5+swing
            _arc(p,top,start,stop,X,Y)
            _arc(p,base,stop,360+start,X,Y)
            if len(base)>4:
                p[base[1]]+=12j
                p[base[-2]]-=10j
                for k in low:
                    p[k]-=24+6j
            for arm,y in zip(inner,levels):_chain(p,arm,w,y)
            yield p

def _feed(edges,ring,paths,w,h):
    # A driver enters a feedback loop from two sides. Put its long precursor
    # chain on the open cap, the shorter one between the hub and the return.
    bylen=sorted((q for q in paths if q[0]==0),key=len,reverse=True)
    if len(bylen)!=2:return
    high,short=bylen
    if len(high)<3 or len(short)<3 or high[-1] not in ring:return
    anchor=high[-1]
    i=ring.index(anchor)
    seq=ring[i:]+ring[:i]
    if len(seq)<4 or seq[-1]!=short[-1]:return
    # A secondary return may end on a node of the precursor itself.
    tail=[q for q in paths if q[0]==anchor and q[-1] in high[1:-1]]
    if len(tail)>1 or len(tail)+2!=len(paths):return
    top=high[1:-1]+(list(reversed(tail[0][1:-1])) if tail else [])
    bottom=seq[:-1]
    mid=short[1:-1]+[seq[-1]]
    X=max(300,w[0]+206,_span(mid,w)*.77,_span(top,w)*.392)
    Y=max(h[0]+134,X*.765,len(bottom)*37)
    opening=min(146,max(92,360*len(top)/(len(top)+len(bottom))*.71))
    for lean in (0,4,9,11):
        p=[0j]*len(w)
        _arc(p,bottom,14,203+lean*.45,X,Y)
        if len(bottom)>3:
            p[bottom[-2]]-=18+20j
            p[bottom[-1]]+=18+14j
        _arc(p,top,-80-opening*.5+lean,-80+opening*.5+lean,X*1.055,Y*1.02)
        _chain(p,mid,w,-h[0]-46,16)
        p[seq[-1]]+=complex(8,21)
        for lift in (0,14,29,45):
            q=p[:]
            for k in top[:-1]:q[k]-=lift*1j
            if len(top)>2:
                q[top[0]]-=17j
                q[top[-2]]-=8
            yield q
            # A return from the previous stage can run below the hub instead
            # of being squeezed into the same upper cap as the other branches.
            if len(short)==3:
                for side in (-1,1):
                    r=q[:]
                    r[short[1]]=complex(side*X*.455,Y*.53)
                    r[seq[-1]]=complex(side*X*.35,-h[0]-54)
                    yield r
                    r=r[:]
                    r[seq[-1]]=complex(side*X*.18,-h[0]-58)
                    r[short[1]]=complex(side*X*.34,Y*.565)
                    yield r

def contour(main,lanes,w,h,connect,metric):
    ring=[a for a,b in main]
    paths=_routes(lanes,set(main))
    if not paths or len(ring)<4:return
    method=_spread if 0 in ring else _feed
    best=1e6;answer=None
    trials=list(method(lanes,ring,paths,w,h))
    if not trials:
        extra=[]
        for i,(family,p) in enumerate(_laced(lanes,ring,paths,w,h)):
            score=metric(p,lanes,w,h,set(main))
            if score<1e6:extra.append((score,i,p,family))
        ordered=sorted(extra)
        trials=[p for _,_,p,_ in ordered[:36]]
        # Diversify the orientation and the side where each return rejoins.
        seen=set()
        for _,i,p,family in ordered:
            if family not in seen:
                seen.add(family);trials.append(p)
            if len(seen)>=12:break
    for p in trials:
        if not all(p[1:]):continue
        boxes=[Box(z,x*2,y*2) for z,x,y in zip(p,w,h)]
        if any(a.meets(b,13) for i,a in enumerate(boxes) for b in boxes[:i]):continue
        for rev in (False,True):
            sol=connect(p,lanes,w,h,set(main),rev)
            if not sol:continue
            cost,curves=sol
            if cost>68:continue
            if any(box.near(t,5.8) for c in curves.values() for t in sample(c,56) for box in boxes[1:]):continue
            cost+=shape(p,w,h)
            # Penalise hairpin detours more than a well-spaced crossing.
            for c in curves.values():
                travel=sum(abs(v-u) for u,v in zip(c,c[1:]))
                cost+=max(0,travel-abs(c[-1]-c[0])*1.59)*.22
            points=[z for c in curves.values() for z in sample(c,16)]
            x=max(z.real for z in points)+min(z.real for z in points)
            y=max(z.imag for z in points)+min(z.imag for z in points)
            cost+=(max(0,abs(x)-62)+max(0,abs(y)-53))*.27
            # Include ink in the final balance test. Long outside detours can
            # leave a diagram visually lopsided even with balanced text.
            px=max(w[i]+z.real for i,z in enumerate(p))
            nx=min(-w[i]+z.real for i,z in enumerate(p))
            py=max(h[i]+z.imag for i,z in enumerate(p))
            ny=min(-h[i]+z.imag for i,z in enumerate(p))
            dx=max(px,max(q.real for q in points))+min(nx,min(q.real for q in points))
            dy=max(py,max(q.imag for q in points))+min(ny,min(q.imag for q in points))
            cost+=max(0,abs(dx)-28)*.09+max(0,abs(dy)-22)*.096
            if cost<best:
                answer=p,curves;best=cost
    return answer if best<99 else None

def _perimeters(ring,paths,inner):
    # Walk the actual directed backbone. A branch can wrap a junction
    # from either side, be attached in reverse, or tuck inside the arc.
    import itertools
    rim=[x for x in ring if x]
    opts=[]
    for path in paths:
        a,b=path[0],path[-1]
        row=path[1:-1]
        if not row:continue
        if (a and a not in ring) or (b and b not in ring):return
        choices=[]
        if a==b and a:
            choices.extend([('junction',a,row),('junction',a,row[::-1])])
        elif not a or not b:
            key=a or b
            if not key:continue
            branch=row if a else row[::-1]
            choices.extend([('after',key,branch),('before',key,branch[::-1])])
            if len(row)==1: choices.append(('inner',key,row))
        else:
            if len(row)==1:choices.append(('across',(a,b),row))
            if (rim.index(b)-rim.index(a))%len(rim)==1:
                choices.append(('after',a,row))
            if (rim.index(a)-rim.index(b))%len(rim)==1:
                choices.append(('after',b,row[::-1]))
        if not choices:return
        opts.append(choices)
    if not opts:return
    for choice in itertools.islice(itertools.product(*opts),64):
        row=rim[:];hints=[]
        for how,anchor,part in choice:
            if how=='across':
                hints.append((part[0],*anchor))
            elif how=='inner':
                hints.append((part[0],anchor,anchor))
            elif anchor in row:
                k=row.index(anchor)
                if how=='junction':
                    hints.append((anchor,part[0],part[-1]))
                    row[k:k+1]=part
                elif how=='after':row[k+1:k+1]=part
                else:row[k:k]=part
        if len(row)<5 or len(hints)>inner:continue
        if len(set(row))!=len(row):continue
        # Order a secondary loop's junction before any dependent shortcuts.
        anchors=set(row);pending=list(hints);resolved=[]
        while pending:
            available=[x for x in pending if x[1] in anchors and x[2] in anchors]
            if not available:break
            for item in available:
                resolved.append(item);pending.remove(item);anchors.add(item[0])
        if not pending:yield row,resolved

def _laced(edges,ring,paths,w,h):
    # The return arc and its subordinate loops can occupy different
    # depths. Vary offsets to avoid angular alignments at branch mouths.
    for family,(row,hints) in enumerate(_perimeters(ring,paths,4)):
        m=len(row)
        if m+len(hints)!=len(w)-1:continue
        X=max(w[0]+174,290,30*m+sum(w[i] for i in row)*.045)
        Y=max(h[0]+136,X*.77)
        for offset in (0,18,-20):
            for phase in range(-180,0,10):
                p=[0j]*len(w)
                for j,u in enumerate(row):
                    a=direction(phase+j*360/m)
                    p[u]=complex(X*a.real,Y*a.imag)
                places={u:i for i,u in enumerate(row)}
                for u,a,b in hints:
                    i=places[a];j=places[b]
                    diff=(j-i+m/2)%m-m/2
                    places[u]=(i+diff*.5)%m
                    theta=phase+(i+diff*.5)*360/m
                    q=direction(theta+offset)
                    px=max(w[0]+w[u]+34,.59*X)
                    py=max(h[0]+h[u]+32,.59*Y)
                    p[u]=complex(px*q.real,py*q.imag)
                if all(p[1:]):yield family,p
