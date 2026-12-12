"""Embed the actual feedback network. No company coordinates or assumed path counts."""
from __future__ import annotations
import math
from weight import shape,distribute
from flow import crossover
from artwork import Box,unit,portion,sample,cubic,direction,dot,cross,width

def _cycles(adj):
    """Cycle starts and traversal order are stable even for branched networks."""
    out=[];budget=4096
    for start in range(1,len(adj)):
        stack=[(start,[start])]
        while stack:
            budget-=1
            if budget<0:return out
            u,seen=stack.pop()
            for v in adj[u]:
                if v==start and len(seen)>2:out.append(seen)
                elif v>start and v not in seen:stack.append((v,seen+[v]))
            if len(out)>32:return out
    return out

def _seeds(n,edges,order):
    succ=[[] for _ in range(n)]
    nb=[[] for _ in range(n)]
    for a,b in edges:
        succ[a].append(b)
        if b not in nb[a]:nb[a].append(b);nb[b].append(a)
    cycles=sorted(_cycles(succ),key=len,reverse=True)
    # Prefer an actual circuit to an angular order. Extra routes grow outside
    # the circuit unless they supply it directly from the core.
    seeds=[order,list(range(1,n))]
    if cycles:seeds.extend([cycles[0],cycles[-1],cycles[len(cycles)//2]])
    # Explore both sides of the hub on interleaved routes. A uniform polygon
    # can constrain a fork to the wrong side even when a planar embedding exists.
    for jump in (2,3,5,7):
        if math.gcd(jump,n-1)==1:
            seeds.append([order[(i*jump)%(n-1)] for i in range(n-1)])
    # A graph may be planar even if none of its directed cycles form its boundary.
    # Branches can fan from the inside or outside of undirected perimeter paths.
    paths=[]
    for start in range(1,n):
        budget=300
        stack=[(start,[start])]
        while stack and budget>0:
            a,path=stack.pop()
            budget-=1
            for b in nb[a]:
                if b==start and len(path)>2 and path[1]<path[-1]:
                    paths.append(path)
                elif b>start and b not in path:
                    stack.append((b,path+[b]))
    for path in sorted(paths,key=len,reverse=True)[:6]:
        seeds.append(path)
    for shift in range(4):
        seeds.append(sorted(order,key=lambda v: ((v+shift)**2*0.6180339887+shift*v*.181)%1))
    seen=set()
    for ring in seeds:
        if tuple(ring) in seen:continue
        seen.add(tuple(ring))
        N=len(ring)
        for side in (1,-1):
            if N==n-1 and side<0:continue
            p=[None]*n;p[0]=0j
            for i,v in enumerate(ring):
                p[v]=direction(360*i/N-95)*max(1.22,N/5.3)
            missing=[v for v in range(1,n) if p[v] is None]
            while missing:
                v=max(missing,key=lambda u:sum(p[j] is not None and j!=0 for j in nb[u]))
                linked=[p[j] for j in nb[v] if p[j] is not None and j!=0]
                mid=sum(linked,0j)/max(1,len(linked))
                ref=unit(mid) if abs(mid)>.01 else direction(v*137)
                r=max(1.06,abs(mid)+(.96 if 0 not in nb[v] else -.45))
                if not linked:r=1.5
                p[v]=ref*r*direction(side*(18 if len(linked)==1 else 4))
                missing.remove(v)
            yield p

def _balance(p,edges,rounds=56):
    # Work in units of one label + a legible arrow. Nearby nodes repel,
    # adjacent labels travel together. The origin remains fixed.
    n=len(p)
    links=set(edges)
    pairs=[(i,j,(i,j) in links or (j,i) in links) for i in range(n) for j in range(i)]
    for step in range(rounds):
        f=[0j]*n
        for i,j,linked in pairs:
            v=p[i]-p[j];d=abs(v)
            if d<.0001:v=direction(120*i+.3);d=1
            gap=1.39 if j==0 else 1.09
            weight=(gap-d)*(1.18 if linked else .85) if d<gap or linked else .032/d**2
            w=v*(weight/d)
            f[i]+=w;f[j]-=w
        # Make room for an edge through the space between neighboring labels.
        if step>rounds*.21 and step%2==1:
            for i,j in edges:
                a=p[i];v=p[j]-a;l=abs(v)
                if l<1.22:continue
                axis=v/l
                for k,c in enumerate(p):
                    if k==i or k==j:continue
                    q=(c-a)*axis.conjugate()
                    if q.real<.15 or q.real>l-.15:continue
                    w=(1.04 if k==0 else .68)-abs(q.imag)
                    if w<=0:continue
                    off=axis*1j*math.copysign(w*.92,q.imag)
                    f[k]+=off;f[i]-=off*(1-q.real/l);f[j]-=off*q.real/l
        center=sum(p)/n
        for i in range(1,n):
            p[i]+=(f[i]-.032*p[i]-.068*center)*(.16 if step<30 else .09)
    return p

def _crosses(a,b,c,d):
    return cross(b-a,c-a)*cross(b-a,d-a)<0 and cross(d-c,a-c)*cross(d-c,b-c)<0

def _uncross(positions,edges):
    """Try local swaps and reflections of interfering branches, keeping the hub fixed."""
    def grade(p):
        score=0.;collisions=[]
        for i,(a,b) in enumerate(edges):
            u,v=p[a],p[b]
            d=abs(u-v)
            score+=max(0,d-1.16)**2
            for c,e in edges[:i]:
                if a in (c,e) or b in (c,e):continue
                if _crosses(u,v,p[c],p[e]):
                    score+=13
                    collisions.append((a,b,c,e))
        return score,collisions
    start,conflicts=grade(positions)
    for _ in range(3):
        if not conflicts:break
        answers=[]
        for a,b,c,d in conflicts[:4]:
            for u,v in ((a,c),(a,d),(b,c),(b,d)):
                if u and v:
                    t=positions[:];t[u],t[v]=t[v],t[u]
                    answers.append((grade(t)[0],t))
            for u,x,y in ((a,c,d),(b,c,d),(c,a,b),(d,a,b)):
                if not u:continue
                t=positions[:]
                norm=1j*unit(t[x]-t[y]);offset=dot(norm,t[u]-t[x])
                t[u]-=norm*(offset+math.copysign(.85,offset))
                answers.append((grade(t)[0],t))
        prev=start
        for _,t in sorted(answers,key=lambda a:a[0])[:4]:
            t=_balance(t,edges,17)
            value,issues=grade(t)
            if value<start:
                start,conflicts,positions=value,issues,t
        if prev==start:break
    return positions

def _metrics(p,edges,w,h,main):
    n=len(p)
    score=0
    for i in range(1,n):
        a=p[i]
        for j in range(i):
            d=a-p[j]
            x=abs(d.real)-w[i]-w[j]
            y=abs(d.imag)-h[i]-h[j]
            gap=math.hypot(max(0,x),max(0,y))
            if gap<12 and j:return 1e9
            if not j:
                aspect=math.hypot(max(0,x+w[0])/w[0],max(0,y+h[0])/h[0])
                if aspect<1.17:return 1e9
            score+=max(0,49-gap)**2*.0025
    X=max(a.real+t for a,t in zip(p,w))-min(a.real-t for a,t in zip(p,w))
    Y=max(a.imag+t for a,t in zip(p,h))-min(a.imag-t for a,t in zip(p,h))
    score+=abs(math.log(X/Y/1.26))*25+X*Y/30000
    x0=max(q.real for q in p)+min(q.real for q in p)
    y0=max(q.imag for q in p)+min(q.imag for q in p)
    score+=abs(x0)/36+abs(y0)/41+shape(p,w,h)*4.3
    for index,(i,j) in enumerate(edges):
        a,b=p[i],p[j]
        d=b-a;l=abs(d)
        score+=(max(0,l-214)/95)**2
        if (i,j) in main and i and j:
            score+=max(0,-cross(unit(a),unit(b)))*5.1
        axis=unit(d)
        for k,c in enumerate(p):
            if k in (i,j):continue
            q=(c-a)*axis.conjugate()
            if not 0<q.real<l:continue
            space=abs(q.imag)-(abs(axis.real)*h[k]+abs(axis.imag)*w[k])
            score+=max(0,21-space)*(.45 if not k else .19)
        for u,v in edges[:index]:
            if i in (u,v) or j in (u,v):continue
            if _crosses(a,b,p[u],p[v]):score+=16 if ((i,j) in main)==((u,v) in main) else 3.8
    return score

def _ports(c,a,b,boxes,rx,ry):
    cuts=[]
    for node,rev in ((a,False),(b,True)):
        lo,hi=0.,1.
        for _ in range(10):
            t=(lo+hi)*.5
            z=cubic(c,1-t if rev else t)
            if node:
                inside=boxes[node].near(z,14 if rev else 12)
            else:
                gap=6 if rev else 0
                inside=(z.real/(rx+gap))**2+(z.imag/(ry+gap))**2<1.
            if inside:lo=t
            else:hi=t
        cuts.append(hi)
    if sum(cuts)>.92:return None
    return portion(c,cuts[0],1-cuts[1])

def _near_line(z,pts,gap):
    # At ordinary resolution a nearly touching tip looks like a T junction.
    # Check the complete local segment, including between curve samples.
    for a,b in zip(pts,pts[1:]):
        if z.real<min(a.real,b.real)-gap or z.real>max(a.real,b.real)+gap:continue
        if z.imag<min(a.imag,b.imag)-gap or z.imag>max(a.imag,b.imag)+gap:continue
        d=b-a
        u=max(0,min(1,dot(z-a,d)/max(.0001,dot(d,d))))
        if abs(z-a-d*u)<gap:return True
    return False

def _connect(p,edges,w,h,main,reverse=False):
    rx,ry=w[0],h[0]
    boxes=[Box(z,2*x,2*y) for z,x,y in zip(p,w,h)]
    result={};total=0.;drawn=[]
    for a,b in sorted(edges,key=lambda e:(e not in main,abs(p[e[1]]-p[e[0]])*(-1 if reverse else 1))):
        A,B=p[a],p[b]
        v=B-A;L=abs(v)
        normal=-1j*unit(v)
        if dot(normal,(A+B)/2)<0 and (b,a) not in edges:normal=-normal
        base=min(.232*L,78)
        best=1e8;choice=None
        for j,s in enumerate((1.,-.86,.58,-.44,1.53,-1.43,2.1,-2.2,2.94,-3.05,4.1,-4.1,5.4,-5.4,7,-7)):
            if j>3 and best<1.8 or j>9 and best<6:break
            bend=normal*base*s
            raw=(A,A+.30*v+1.06*bend,A+.72*v+.94*bend,B)
            curve=_ports(raw,a,b,boxes,rx,ry)
            if not curve:continue
            pts=sample(curve,20)
            length=abs(pts[-1]-pts[0])
            if length<34:continue
            u=unit(curve[-1]-curve[-2])
            heads=[pts[-1]-u*12+u*1j*sign for sign in (-6,6)]
            if a and b:
                if any((z.real/(rx+10))**2+(z.imag/(ry+10))**2<1 for z in pts+heads):continue
            elif any((z.real/(rx-.7))**2+(z.imag/(ry-.7))**2<1 for z in pts):continue
            if any(box.near(z,7) for box in boxes[1:] for z in pts+heads):continue
            # Avoid converging arrowheads and route past foreign labels.
            cost=abs(abs(s)-1)*1.1+(.53 if s<0 else 0)+max(0,72-length)*.045
            cost+=max(0,abs(bend)-L*.48)*.052
            cost+=max(0,abs(bend)-L*.72)*.21
            if (a,b) in main and a and b and L>332:
                # If a long return runs parallel to an outside branch, prefer
                # an inward bend while retaining clearance around the centre.
                if s>0:cost+=1.5
                if abs(s)<.7:cost+=1
            if cost>=best:continue
            for q,primary in drawn:
                if min(abs(t-z) for t in [pts[0],pts[-1]] for z in (q[0],q[-1]))<23:cost+=35
                if _near_line(pts[0],q,15) or _near_line(q[0],pts,15):cost+=42
                if _near_line(pts[-1],q,20) or _near_line(q[-1],pts,20):cost+=52
                if cost>=best:break
                hit=crossover(pts[::2],q[::2])
                if hit:
                    point,sine=hit
                    same=primary==((a,b) in main)
                    gap=min(abs(z-point) for z in (pts[-1],q[-1],pts[0],q[0]))
                    cost+=(21 if same else 2.6)+max(0,.82-sine)**2*125+max(0,29-gap)*2.1
                if cost<best and any(min(abs(t-z) for z in q[::2])<17 for t in (pts[-3],pts[2])):cost+=6
            if cost<best:
                choice=curve,pts;best=cost
                if best<.01:break
        if not choice:return None
        result[a,b]=choice[0];drawn.append((choice[1],(a,b) in main));total+=best
    return total,result

def adaptive(hub,order,edges,labels,size,bold,rx,ry,sequence,main):
    keys=[hub,*order]
    ids={u:i for i,u in enumerate(keys)}
    N=len(keys)
    w=[rx]+[width(labels[u],size,bold)/2+1 for u in order]
    h=[ry]+[(labels[u].count('|')*1.19+1)*size/2 for u in order]
    lanes=[(ids[a],ids[b]) for a,b in edges]
    order=[ids[x] for x in sequence]
    from rim import contour
    main=[(ids[a],ids[b]) for a,b in main]
    guided=contour(main,lanes,w,h,_connect,_metrics)
    if guided:
        p,cs=guided
        return dict(zip(keys,p)),{(keys[a],keys[b]):v for (a,b),v in cs.items()}
    main=set(main)
    pool=[]
    dx=114+sum(w[1:])*1.65/(N-1)
    dy=107+sum(h[1:])*1.66/(N-1)
    trials=[]
    for seed in _seeds(N,lanes,order):
        initial=_balance(seed,lanes)
        trials.append(initial)
        alt=_uncross(initial,lanes)
        if alt is not initial:trials.append(alt)
    base=trials[:]
    for t in base:
        trials.extend(distribute(t,k) for k in (.43,.78,1.0))
    for idx,relaxed in enumerate(trials):
        tests=[]
        for angle in range(0,180,12):
            rot=direction(angle)
            t=[z*rot for z in relaxed]
            p=[complex(dx*.957*z.real,dy*1.06*z.imag) for z in t]
            score=_metrics(p,lanes,w,h,main)
            if score>1e8:
                p=[q*1.13 for q in p]
                score=_metrics(p,lanes,w,h,main)
            if score<1e8:tests.append((score,angle,p))
        for score,angle,p in sorted(tests)[:3]:
            pool.append((score,idx,angle,p))
    best=1e12;answer=None
    # Bound search effort by candidate layouts, never by node or edge count.
    for i,(score,_,_,p) in enumerate(sorted(pool)[:28]):
        if score*.46>best:continue
        conn=_connect(p,lanes,w,h,main)
        if not conn or conn[0]>26:
            alt=_connect(p,lanes,w,h,main,True)
            if alt and (not conn or alt[0]<conn[0]):conn=alt
        if not conn and i<5:
            enlarged=[z*1.16 for z in p]
            conn=_connect(enlarged,lanes,w,h,main,True)
            if conn:
                p=enlarged
                score=_metrics(p,lanes,w,h,main)+12
        if not conn:continue
        cost,curves=conn
        quality=cost+score*.46
        if quality<best:
            # Recheck shortlisted plans using the same sampling as the exported ink.
            boxes=[Box(z,2*x,2*y) for z,x,y in zip(p,w,h)]
            lines=[sample(curve,56) for curve in curves.values()]
            if any(box.near(z,6) for line in lines for z in line for box in boxes[1:]):
                continue
            for k,line in enumerate(lines):
                direct=abs(line[-1]-line[0])
                travel=sum(abs(a-b) for a,b in zip(line,line[1:]))
                quality+=max(0,travel-1.52*direct)*.16
                for other in lines[:k]:
                    gap=min(min(abs(z-line[-1]),abs(z-line[0])) for z in other)
                    gap=min(gap,min(min(abs(z-other[-1]),abs(z-other[0])) for z in line))
                    quality+=max(0,13-gap)*4
            if quality>=best:continue
            best=quality
            locations=dict(zip(keys,p))
            result={(keys[a],keys[b]):c for (a,b),c in curves.items()}
            answer=locations,result
    return answer
