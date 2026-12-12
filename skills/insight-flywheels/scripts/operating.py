"""Order nodes from a directed graph, then route only the given edges."""
from __future__ import annotations
import math,itertools
from collections import Counter
from mechanism import describe
from flow import ink,spine
from artwork import (Scene,Box,INK,SLATE,AMBER,DARKORANGE,direction,wrap,
                     width,cubic,portion,sample,cross,unit,dot)

def require(b,msg):
    if not b: raise ValueError(msg)

def clean(label):
    require(isinstance(label,str) and 0<len(label.strip())<100,'节点应为非空短语，不能超过 99 字。')
    parts=label.strip().replace('\n','|').split('|')
    require(all(x.strip() for x in parts),'空行没有语义，请删去空白标签。')
    return '|'.join(x.strip() for x in parts)

def parse(block):
    hub=clean(block['hub'])
    paths,relations=block.get('paths',[]),block.get('relations',[])
    require(isinstance(paths,list) and isinstance(relations,list) and (paths or relations),
            '请用 paths 或 relations 提供经营关系。')
    pairs=[]
    for path in paths:
        require(isinstance(path,list) and len(path)>=2,'每条路径至少两个节点。')
        chain=list(map(clean,path))
        pairs.extend(zip(chain,chain[1:]))
    for row in relations:
        require(isinstance(row,dict) and set(row)=={'from','to','why'} and
                isinstance(row['why'],str) and row['why'].strip(),
                'relations 每项需要 from、to 与非空的 why，说明这一条关系。')
        pairs.append((clean(row['from']),clean(row['to'])))
    edges=list(dict.fromkeys(pairs))
    require(all(a!=b for a,b in edges),'自环不能解释机制，请补充中间因果环节。')
    nodes=list(dict.fromkeys(k for e in edges for k in e))
    # A contiguous chain is not a flywheel. All drivers must at least feed a cycle.
    adj={u:{b for a,b in edges if a==u} for u in nodes}
    reach={u:set(adj[u]) for u in nodes}
    for k in nodes:
        for u in nodes:
            if k in reach[u]:reach[u].update(reach[k])
    cyclic=[u for u in nodes if u in reach[u]]
    require(cyclic,'经营路径缺少回路。核对最后一条因果边，勿自动首尾相接。')
    require(all(reach[u].intersection(cyclic) for u in nodes),'存在不能回流的终点。解释反馈路径，或删去仅作结果说明的指标。')
    connected={nodes[0]}
    for _ in nodes:
        for a,b in edges:
            if a in connected or b in connected:connected.update([a,b])
    require(len(connected)==len(nodes),'发现独立机制。请将不连通的路径拆为多个 operating 元素。')
    order=[v for v in nodes if v!=hub]
    require(len(order)>=2,'一个经营机制至少包含两个外围节点。')
    return hub,order,edges

def sequence(order,edges,hub):
    """Minimise crossings and long chords without altering directions or vertices."""
    n=len(order)
    outer=[(a,b) for a,b in edges if hub not in (a,b)]
    def cost(seq):
        ix={u:i for i,u in enumerate(seq)}
        arc=[(ix[u],ix[v]) for u,v in outer]
        score=0
        for i,(a,b) in enumerate(arc):
            dist=(b-a)%n
            delta=min(dist,n-dist)
            score+=(delta-1)**1.45+.20*(dist>n*.5)
            for c,d in arc[:i]:
                if a in (c,d) or b in (c,d):continue
                if ((c-a)%n<dist)!=((d-a)%n<dist):score+=3.1
        return score
    seq=order[:]
    for _ in range(min(n,10)):
        best=cost(seq);proposal=seq
        for i in range(n):
            rest=seq[:i]+seq[i+1:]
            for j in range(n):
                p=rest[:j]+[seq[i]]+rest[j:]
                s=cost(p)
                if s<best-1e-7:best=s;proposal=p
        if seq==proposal:break
        seq=proposal
    # A branch leaving the hub belongs at the top, freeing space for the return.
    outgoing=[v for u,v in edges if u==hub]
    start=seq.index(outgoing[0]) if outgoing else seq.index(order[0])
    return seq[start:]+seq[:start]

def layout(seq,hub,edges,boxes,rx,ry,scale,phase):
    n=len(seq)
    if n==2:return {hub:0j,seq[0]:complex(-rx-boxes[seq[0]].w/2-123*scale,5),seq[1]:complex(rx+boxes[seq[1]].w/2+123*scale,-6)}
    degree={u:sum(u in e for e in edges) for u in seq}
    mean=sum(boxes[u].w for u in seq)/n
    # Number of nodes, typeset widths and incident edge counts govern angular space.
    demand=[.56+.44*boxes[u].w/max(mean,1)+.13*(degree[u]-2) for u in seq]
    steps=[(demand[i]+demand[(i+1)%n])*180/sum(demand) for i in range(n)]
    a0=-115 if any(a==hub for a,b in edges) else -90
    if n==4:a0=-90
    if n==3:a0=-92
    angles=[a0+sum(steps[:i])+phase for i in range(n)]
    major=max(rx+104+mean*.33, n*(mean+83)/5.15,221)
    minor=max(ry+93,n*(mean*.35+89)/5.05,158)
    tx,ty=major*scale,minor*scale
    pos={hub:0j}
    for i,u in enumerate(seq):
        angle=angles[i]
        ray=direction(angle)
        rise=1+.09*(degree[u]-2)+.037*math.sin(2.1*i+phase/11)
        # Unequal radii leave room at forks. No geometric rings are drawn.
        pos[u]=complex(tx*ray.real*rise,ty*ray.imag*(rise+.03*ray.real)-ty*.088)
    return pos

def trim(curve,inside,rev=False):
    lo,hi=0.,1.
    for _ in range(12):
        mid=(lo+hi)*.5
        if inside(cubic(curve,1-mid if rev else mid)):lo=mid
        else:hi=mid
    return (1-hi) if rev else hi

def intersects(a,b,c,d):
    return cross(b-a,c-a)*cross(b-a,d-a)<0 and cross(d-c,a-c)*cross(d-c,b-c)<0

def route(seq,hub,edges,positions,boxes,rx,ry):
    n=len(seq)
    ix={u:i for i,u in enumerate(seq)}
    def dist(edge):
        a,b=edge
        if hub in edge:return 1.5
        return min((ix[b]-ix[a])%n,(ix[a]-ix[b])%n)
    def incircle(z,pad=0):
        return (z.real/(rx+pad))**2+(z.imag/(ry+pad))**2<1
    def inside(u,t):
        if u==hub:return lambda p:incircle(p,2 if t else -.6)
        return lambda p:boxes[u].near(p,13 if t else 11)
    # Adjacent arcs reserve their lanes first, then the wider bypass arcs and chords.
    drawn=[]; curves={};total=0.
    for a,b in sorted(edges,key=dist):
        p,q=positions[a],positions[b]
        v=q-p
        normal=-1j*unit(v)
        step=dist((a,b))
        if hub in (a,b):
            sign=1; pref=min(72,.19*abs(v))
        else:
            sign=1 if (ix[b]-ix[a])%n<=n/2 else -1
            pref=min(76,.19*abs(v)) if step<2 else min(150,.27*abs(v))
        if (b,a) in edges:sign=1
        if n==2:pref=135
        answer=None;best=1e20
        options=[1,1.45,.65,1.94,.35,-.6,-1,-1.6,2.5,-2.2,3.22,-3.2,4,-4.1,5,-5,6.7,-6.7]
        if step>=2:options=[-.31,.33,-.74,.52,.76,1,1.23,1.5,1.76,2.1,-1.45,2.7,3.5,-2.4,4,-3.2,5,-4.3,6.2,-6.2]
        for warp in [0,-.25,.25]:
            if warp and best<3:break
            for m in options:
                bend=normal*pref*sign*m
                c=(p,p+v*(.31+warp)+bend*(1.1-warp),p+v*(.72+warp)+bend*(.90+warp),q)
                lo,hi=trim(c,inside(a,False)),trim(c,inside(b,True),True)
                if hi-lo<.073:continue
                cc=portion(c,lo,hi)
                s=sample(cc,26)
                if abs(s[-1]-s[0])<39:continue
                # Obstacles include the circle and all labels, including the two endpoints.
                if hub not in (a,b) and any(incircle(z,9) for z in s):continue
                if hub in (a,b) and any(incircle(z,-.95) for z in s):continue
                u=unit(cc[-1]-cc[-2])
                heads=[s[-1]-u*11+u*1j*k for k in (-6,6)]
                if any(any(box.near(z,6) for z in s+heads) for box in boxes.values()):continue
                penalty=(abs(m-1)*.8 if step<2 else abs(m)*.77)+abs(warp)*2
                penalty+=max(0,90-abs(s[-1]-s[0]))/48
                xmin,xmax=min(b.center.real-b.hx for b in boxes.values()),max(b.center.real+b.hx for b in boxes.values())
                ymin,ymax=min(b.center.imag-b.hy for b in boxes.values()),max(b.center.imag+b.hy for b in boxes.values())
                extra=max(max(xmin-z.real,z.real-xmax,ymin-z.imag,z.imag-ymax) for z in s)
                penalty+=max(0,extra-56)**1.45/55 + max(0,abs(bend)-.37*abs(v)-18)/37
                # Busy shared endpoints must have distinguishable arrowheads.
                for other,op,oq in drawn:
                    if min(abs(z-t) for z in (s[0],s[-1]) for t in (other[0],other[-1]))<19:
                        penalty+=19
                    if any(abs(s[-1]-z)<19 or abs(other[-1]-t)<19 for z,t in zip(other,s)):
                        penalty+=8
                    if any(intersects(p1,p2,q1,q2) for p1,p2 in zip(s[::3],s[3::3]) for q1,q2 in zip(other[::3],other[3::3])):
                        penalty+=3.6
                    parallel=sum(min(abs(z-y) for y in other[::2])<11 for z in s[::2])
                    if parallel>=3:penalty+=(parallel-2)*2
                if penalty<best:
                    answer=cc,s;best=penalty
                    if best<.08:break
        if answer is None:return None
        curve,points=answer
        curves[a,b]=curve;drawn.append((points,a,b));total+=best
    return total,curves

def designed(hub,order,edges,labels,center,size,bold,rx,ry,index,main,stroke):
    from feedback import feedback
    from split_cycle import split_cycle,parallel
    for designer in [feedback,split_cycle,parallel]:
        candidate=designer(hub,order,edges,labels,size,bold,rx,ry)
        if not candidate:continue
        positions,curves=candidate
        if set(curves)!=set(edges) or min(abs(c[0]-c[-1]) for c in curves.values())<24:continue
        for (a,b),c in curves.items():
            if hub not in (a,b) and any((p.real/(rx+7))**2+(p.imag/(ry+7))**2<1 for p in sample(c)):break
        else:
            scene=draw(positions,curves,hub,labels,center,size,bold,rx,ry,index,main,stroke)
            if not scene.conflicts(4.0):
                return scene,designer.__name__
    return None

def draw(positions,curves,hub,labels,center,size,bold,rx,ry,index,main,stroke):
    from sculpt import finish
    revised=finish(positions,curves,hub,labels,size,bold,rx,ry,main,stroke)
    for p,cs in (revised,(positions,curves)):
        sc=_paint(p,cs,hub,labels,center,size,bold,rx,ry,index,main,stroke)
        if not sc.conflicts(4.1):break
    return sc

def _paint(positions,curves,hub,labels,center,size,bold,rx,ry,index,main,stroke):
    sc=Scene()
    ink(sc,curves,main,stroke,bold,hub)
    sc.ellipse(0j,rx,ry,DARKORANGE if index%2==0 else AMBER)
    dashed=not bold
    for u,s in labels.items():sc.text(s,positions[u],size,SLATE if dashed else INK,bold,weight=.64 if dashed else 0)
    sc.text(center,0j,24,'#ffffff')
    return sc

def panel(block,index,total):
    hub,order,edges=parse(block)
    seq=sequence(order,edges,hub)
    stroke=block.get('stroke','mixed')
    bold=stroke=='solid' or stroke=='mixed' and (total==1 or index%2==1)
    dashed=not bold
    main=spine(hub,order,edges)
    size=21.5 if bold else 21.7
    labels={u:wrap(u,size,152,bold) for u in order}
    hs=24;center=wrap(hub,hs,152)
    rx=max(90,width(center,hs)*.5+24);ry=max(81,rx*.9,36+len(center.split('|'))*14)
    if total==1 and len(seq)<=3:rx*=.91;ry*=.91
    rx=max(rx,98 if dashed else 90)
    ry=max(ry,87 if dashed else 90)
    info=dict(describe(hub,order,edges),main=main,stroke=stroke)
    chosen=designed(hub,order,edges,labels,center,size,bold,rx,ry,index,main,stroke)
    if chosen:
        return chosen[0],dict(info,layout=chosen[1],main=chosen[0].main)
    from adaptive import adaptive
    if len(edges)>len(order) or len(order)>5:
        trial=adaptive(hub,order,edges,labels,size,bold,rx,ry,seq,main)
        if trial:
            sc=draw(*trial,hub,labels,center,size,bold,rx,ry,index,main,stroke)
            if not sc.conflicts(4):
                return sc,dict(info,layout='adaptive',main=sc.main)
    best=1e20;selected=None
    for k in range(7):
        scale=1.138**k
        for phase in [0,-15,17,36]:
            boxes={u:Box(0j,width(s,size,bold)+1,(len(s.split('|'))*1.19-.2)*size,0,u) for u,s in labels.items()}
            positions=layout(seq,hub,edges,boxes,rx,ry,scale,phase)
            for u,box in boxes.items():
                box.center=positions[u];box.__post_init__()
            if any(a.meets(b,18) for a,b in itertools.combinations(boxes.values(),2)):continue
            if any((max(0,abs(p.center.real)-p.hx)/(rx+20))**2+(max(0,abs(p.center.imag)-p.hy)/(ry+20))**2<1 for p in boxes.values()):continue
            routed=route(seq,hub,edges,positions,boxes,rx,ry)
            if not routed:continue
            score,curves=routed
            score+=k*2.3+abs(phase)*.023
            if score<best:
                selected=positions,curves;best=score
            if best<2:break
        if best<8+k*2.5 or (k>=2 and selected):break
    require(selected is not None,'关系过密，无法清晰避让。请精简标签或按独立经营机制拆图。')
    positions,curves=selected
    sc=draw(positions,curves,hub,labels,center,size,bold,rx,ry,index,main,stroke)
    errors=sc.conflicts(1.9)
    require(not errors,'线条与节点重合。请缩短以下文案 '+str(errors))
    return sc,dict(info,layout='network',main=sc.main)

def operating(blocks,individual=None):
    require(isinstance(blocks,list) and len(blocks)>0,'operating 应为一个或多个机制构成的数组。')
    panels=[];infos=[]
    for i,block in enumerate(blocks):
        require(set(block)<={'hub','paths','relations','stroke'},'经营图的有效字段为 hub/paths/relations/stroke。')
        require(block.get('stroke','mixed') in ('solid','dashed','mixed'),'stroke 可选择 mixed、solid 或 dashed。')
        scene,info=panel(block,i,len(blocks))
        require(Counter((a,b) for a,b,_,_ in scene.traces)==Counter(info['edges']),
                '图中箭头与输入不一致，已停止导出。')
        panels.append(scene);infos.append(info)
    if individual is not None:individual.extend(panels)
    widths=[];heights=[]
    for sc in panels:
        x,y,X,Y=sc.limits()
        widths.append(X-x);heights.append(Y-y)
    n=len(panels)
    cols=1 if n==1 else (2 if n<5 else math.ceil(math.sqrt(n)))
    if n==2 and sum(widths)>4.1*max(heights):cols=1
    result=Scene()
    rows=[list(range(i,min(n,i+cols))) for i in range(0,n,cols)]
    y=0
    for row in rows:
        h=max(heights[i] for i in row);w=sum(widths[i] for i in row)+86*(len(row)-1);x=-w/2
        for i in row:
            b0,b1,_,_=panels[i].limits()
            result.merge(panels[i],complex(x-b0,y-b1+(h-heights[i])/2))
            x+=widths[i]+86
        y+=h+85
    return result,infos
