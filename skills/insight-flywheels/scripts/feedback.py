"""Trace a driver into a cycle and lift any bypass over the shorter feedback path."""
from __future__ import annotations
from artwork import width
z=complex

def decompose(hub,order,edges,widths):
    def span(run):
        return sum(widths[node] for node in run)+max(0,len(run)-1)*78
    nxt={u:[b for a,b in edges if a==u] for u in [hub,*order]}
    if len(nxt[hub])!=1 or any(b==hub for a,b in edges):return
    if any(len(nxt[u]) not in (1,2) for u in order):return
    if sum(len(nxt[u])==2 for u in order)>1:return
    lead=[hub]
    for _ in order:
        v=nxt[lead[-1]][0]
        if v in lead:break
        lead.append(v)
        if len(nxt[v])>1:break
    # Seek a cycle that meets the incoming path and a second route into
    # an earlier node. Balance the occupied spans after line breaking.
    options=[]
    for idx in range(2,len(lead)):
        entry=lead[idx]
        upstream=lead[1:idx]
        if span(upstream)>660:continue
        run=[entry]
        while len(nxt[run[-1]])==1 and nxt[run[-1]][0] not in lead[:idx]+run:
            run.append(nxt[run[-1]][0])
        exit=run[-1]
        if len(nxt[exit])==1:
            if nxt[exit]!=[entry]:continue
            # A single cycle has no preferred left-hand corner.
            splits=range(1,len(run))
        else:splits=[len(run)-1]
        for cut in splits:
            bend=run[cut];trunk=run[1:cut]
            if span(trunk)>570 or cut<1:continue
            routes={}
            for node in nxt[bend]:
                arm=[]
                while node not in lead[:idx]+run[:cut+1]+arm and len(nxt[node])==1:
                    arm.append(node);node=nxt[node][0]
                routes[node]=arm
            if len(routes)!=len(nxt[bend]) or entry not in routes:continue
            inner=routes.pop(entry)
            if span(inner)>530:continue
            if routes and set(routes)!={upstream[-1]}:continue
            over=routes.get(upstream[-1])
            if over and span(over)>400:continue
            ids=[entry,bend]+upstream+trunk+inner+(over or [])
            if len(ids)!=len(order) or set(ids)!=set(order):continue
            score=abs(span(trunk)-span(inner))+.20*abs(span(upstream)-max(span(trunk),span(inner)))
            options.append((score,(upstream,entry,trunk,bend,inner,over)))
    if options:return min(options,key=lambda x:x[0])[1]

def feedback(hub,order,edges,labels,size,bold,rx,ry):
    widths={u:width(labels[u],size,bold) for u in order}
    parts=decompose(hub,order,edges,widths)
    if not parts:return
    lead,join,low,fork,mid,over=parts
    w={u:widths[u]/2 for u in order}
    h={u:(1+1.19*labels[u].count('|'))*size/2 for u in order}
    def span(row,gap):
        return sum(2*w[u] for u in row)+max(0,len(row)-1)*gap
    pos={hub:0j};curves={}
    def route(a,b,*points):curves[a,b]=points
    def across(row,midpoint,y,gap,slant):
        x=midpoint-span(row,gap)/2
        for i,u in enumerate(row):
            pos[u]=z(x+w[u],y+slant*(i-(len(row)-1)*.5))
            x+=2*w[u]+gap
    # Dense lower arcs need a wider turning radius. Endpoints move away
    # from the hub independently with their own measured label extents.
    inner=-ry-24-max([h[u] for u in mid]+[13])
    top=inner-max(86,max([h[u] for u in mid]+[0])+max(h[u] for u in lead)+46)
    bottom=ry+29+max([h[u] for u in low]+[10])
    across(mid,-3,inner,75,4)
    across(low[::-1],2,bottom,77,5)
    across(lead,(-17 if over is not None else 6),top,107 if len(lead)==2 else 79,-4)
    if len(lead)==2:
        a,b=lead
        pos[a]=z(min(-138 if over is not None else -129,pos[a].real),top)
        pos[b]=z(max(105 if over is not None else 147,pos[b].real),top-4)
    if len(lead)==1:pos[lead[0]]=z(-38,top)
    side=max(194,rx+max(w[fork],w[join])+48,span(mid,75)/2+89,span(low,77)/2+94,
             pos[lead[-1]].real+w[lead[-1]]*.55+28)
    pos[fork]=z(-side,-4 if over is not None else -8)
    pos[join]=z(side+6,-8)
    # Start on the orange rim, sweep past the local branch, then turn up.
    a=lead[0];b=lead[-1]
    if over is not None:
        A=-rx+0j
        B=pos[a]+z(-8,h[a]+22)
        route(hub,a,A,A+z(-27,-6),B+z(7,61),B)
    else:
        A=z(-.709*rx,-.705*ry)
        B=pos[a]+z(-w[a]*.66,h[a]+13)
        elbow=z(min(B.real-30,-side-21),B.imag+66)
        route(hub,a,A,A+z(-60,-8),elbow+z(42,26),elbow,elbow+z(-34,-21),B+z(-19,19),B)
    for a,b in zip(lead,lead[1:]):
        A=pos[a]+z(w[a]+13,3 if over is not None else -6)
        B=pos[b]+z(-w[b]-15,14 if over is not None else -5)
        drop=3 if over is not None else -33
        route(a,b,A,A+(B-A)*.34+1j*drop,B-(B-A)*.39+1j*(drop-3),B)
    if over is not None:
        A=pos[b]+z(.86*w[b],h[b]+9)
        B=pos[join]+z(14,-h[join]-20)
        route(b,join,A,A+z(49,32),B+z(-4,-60),B)
        tip=pos[b]+z(-w[b]-16,-10)
        tail=pos[fork]+z(-6,-h[fork]-16)
        if over:
            across(over,-157,top-51-max(h[t] for t in over),84,-4)
            u=over[0]
            left=pos[u]-w[u]-13+9j
            lim=min(tail.real-56,left.real-32)
            route(fork,u,tail,z(lim-64,tail.imag-86),z(lim-35,left.imag+38),left)
            for u,v in zip(over,over[1:]):
                A=pos[u]+w[u]+14;B=pos[v]-w[v]-14
                route(u,v,A,A+21-12j,B-22-10j,B)
            u=over[-1];A=pos[u]+w[u]+13
            route(u,b,A,A+.36*(tip.real-A.real)+5j,tip-44-6j,tip)
        else:
            knee=z(min(-side-68,pos[lead[0]].real-w[lead[0]]-42),top+2)
            route(fork,b,tail,tail+z(-72,-51),knee+z(-39,72),knee,
                  knee+z(60,-112),tip-z(111,24),tip)
    else:
        A=pos[b]+z(w[b]+12,h[b]*.82)
        B=pos[join]+z(22,-h[join]-14)
        route(b,join,A,A+z(54,32),B+z(23,-60),B)
    for a,b in zip([fork,*mid],[*mid,join]):
        A=pos[a]+(z(14,-h[a]-15) if a==fork else z(w[a]+14,1))
        B=pos[b]+(z(-22,-h[b]-16) if b==join else z(-w[b]-14,1))
        if not mid:
            apex=z(0,inner-15)
            route(a,b,A,A+z(24,-94),apex-135,apex,apex+127,B+z(-31,-94),B)
        elif a==fork:route(a,b,A,A+z(18,-60),B+z(-57,12),B)
        elif b==join:route(a,b,A,A+z(57,-4 if bold else 5),B+z(-14,-45),B)
        else:route(a,b,A,A+z(16,-7),B+z(-17,-9),B)
    for a,b in zip([join,*low],[*low,fork]):
        A=pos[a]+(z(-12,h[a]+18) if a==join else z(-w[a]-13,-4))
        B=pos[b]+(z(12,h[b]+15) if b==fork else z(w[b]+14,-4))
        if not low:
            apex=z(-4,bottom+7)
            route(a,b,A,A+z(0,80),apex+103,apex,apex-113,B+z(0,80),B)
        elif a==join:route(a,b,A,A+z(11 if bold else -12,65),B+z(67,2 if bold else -13),B)
        elif b==fork:route(a,b,A,A+z(-68,-2 if bold else -10),B+z(17,56),B)
        else:route(a,b,A,A+z(-15,10),B+z(20,9),B)
    if set(curves)==set(edges):return pos,curves
