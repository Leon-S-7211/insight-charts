"""A fork and a join above one shared return path through the hub."""
from artwork import width

def split_cycle(hub,order,edges,labels,size,bold,rx,ry):
    # With one more edge than vertices, positive degrees imply one fork and one join.
    if len(edges)!=len(order)+2:return None
    pred={u:[] for u in [hub,*order]}
    succ={u:[] for u in pred}
    for u,v in edges:
        succ[u].append(v)
        pred[v].append(u)
    if any(not pred[u] or not succ[u] for u in pred):return None
    fork=next(u for u in succ if len(succ[u])==2)
    join=next(u for u in pred if len(pred[u])==2)
    if len({hub,fork,join})!=3:return None
    used={hub,fork,join}
    def follow(u,end,adj):
        path=[]
        while u!=end:
            if u in used:return None
            used.add(u)
            path.append(u)
            u=adj[u][0]
        return path
    arms=[follow(u,join,succ) for u in succ[fork]]
    sides=[follow(pred[fork][0],hub,pred),follow(succ[join][0],hub,succ)]
    if not any(arms) or None in arms+sides or len(used)!=len(pred):return None

    # Reserve a horizontal run for each label and a visible arrow between labels.
    w={u:width(labels[u],size,bold)*.5 for u in order}
    h={u:(labels[u].count('|')*1.19+1)*size*.5 for u in order}
    def span(row):return sum(2*w[u]+102 for u in row)-102
    upper,inner=sorted(arms,key=span,reverse=True)
    half=max(rx+83,span(upper)/2+121,span(inner)/2+max(w[fork],w[join])+85)
    flanks=[(-1,fork,sides[0]),(1,join,sides[1])]
    depth=ry+45
    clearance={}
    for sign,end,side in flanks:
        if side:
            bottom=ry+45 if len(side)>1 else .38*ry
            clearance[end]=bottom-h[end]-sum(2*h[u] for u in side)+h[side[-1]]
            depth=max(depth,64*len(side)-clearance[end]+5)
    pos={hub:0j,fork:complex(-half,-depth),join:complex(half,-depth+5)}
    curves={}
    def arc(a,b,p,q,v,t):
        curves[a,b]=(p,p+v,q-t,q)

    # Give the longer path an outside arc, leaving a lane above the ellipse.
    inner_h=max((h[u] for u in inner),default=0)
    inner_y=min(-ry-44-inner_h,-depth+44)
    rise=max(h[u] for u in upper)+max(h[fork],h[join],inner_h-inner_y-depth)+62
    for row,outer in [(upper,True),(inner,False)]:
        x=-span(row)/2
        for u in row:
            pos[u]=complex(x+w[u],-depth-rise if outer else inner_y)
            x+=2*w[u]+102
        for a,b in zip([fork,*row],[*row,join]):
            p=pos[a]+w[a]+13
            q=pos[b]-w[b]-14
            if outer and a==fork:
                p=pos[a]+13-1j*(h[a]+11)
                arc(a,b,p,q,complex(.23*(q-p).real,-.77*rise),.44*(q-p).real-5j)
            elif outer and b==join:
                q=pos[b]-12-1j*(h[b]+14)
                arc(a,b,p,q,.45*(q-p).real-5j,complex(.2*(q-p).real,.72*rise))
            else:
                bow=min(29,.16*(q-p).real) if row else -min(36,.73*(depth-ry-13))
                arc(a,b,p,q,.39*(q-p)-1j*bow,.31*(q-p)+1j*bow)

    # Draw each side downwards in its own coordinates, then reverse the left.
    for sign,end,side in flanks:
        def link(a,b,p,q,v,t):
            if sign<0:arc(b,a,q,p,-t,-v)
            else:arc(a,b,p,q*1.075 if b==hub else q,v,t)
        arm=max(half+44,rx+65+max((w[u] for u in side),default=0))
        if len(side)>1:arm=max(arm,rx+2*w[side[-1]]+50)
        if side:gap=(clearance[end]-pos[end].imag)/len(side)
        a=end
        for i,b in enumerate(side):
            last=i==len(side)-1 and i>0
            x=arm-21 if not i and len(side)>2 else arm
            if last:x=min(rx+w[b]+4,arm-w[b]-22)
            y=pos[a].imag+h[a]+gap+h[b]
            pos[b]=complex(sign*x,y)
            p=pos[a]+sign*4+1j*(h[a]+12)
            if last:
                q=pos[b]+sign*(w[b]+17)-4j
                link(a,b,p,q,sign*22+.67j*(q-p).imag,-sign*49+2j)
            else:
                q=pos[b]+sign*12-1j*(h[b]+13)
                bend=sign*min(27,.27*abs(q-p))
                link(a,b,p,q,.35*(q-p)+bend,.39*(q-p)-bend)
            a=b
        if len(side)>1:
            p=pos[a]-sign*(w[a]+13)
            q=complex(.42*sign*rx,.908*ry)
            v=-sign*min(26,abs(q-p)*.36)-1j
            link(a,hub,p,q,v,-sign*8-26j)
        else:
            p=pos[a]+1j*(h[a]+12)
            q=complex(.77*sign*rx,.64*ry)
            link(a,hub,p,q,sign*15+1j*(ry-p.imag+58),-sign*79-74j)
    return pos,curves

def parallel(hub,order,edges,labels,size,bold,rx,ry):
    """Two branches meet on the rim. The hub can drive a point of the shared return."""
    rim=[e for e in edges if hub not in e]
    if len(rim)!=len(order)+1:return None
    nxt={u:[b for a,b in rim if a==u] for u in order}
    deg={u:sum(b==u for _,b in rim) for u in order}
    if not all(nxt.values()) or not all(deg.values()):return None
    fork=next(u for u in order if len(nxt[u])==2)
    join=next(u for u in order if deg[u]==2)
    if fork==join:return None
    chain=[join]
    while nxt[chain[-1]][0]!=fork:
        v=nxt[chain[-1]][0]
        if v in chain or len(chain)>4:return None
        chain.append(v)
    chain.append(fork)
    via=chain[1:-1]
    if not via:return None
    shared=list(zip(chain,chain[1:]))
    top=[e for e in rim if e not in shared]
    upper=[u for u in order if u not in via]
    skeleton=split_cycle(hub,upper,top+[(hub,fork),(join,hub)],labels,size,bold,rx,ry)
    if not skeleton:return None
    pos,arcs=skeleton
    del arcs[hub,fork],arcs[join,hub]
    w={u:width(labels[u],size,bold)*.5 for u in order}
    h={u:(labels[u].count('|')*1.19+1)*size*.5 for u in order}
    length=sum(2*w[u] for u in via)+86*(len(via)-1)
    x=length*.5
    for v in via:
        x-=w[v]
        pos[v]=complex(x,ry+h[v]+65-23*(x/length)**2)
        x-=w[v]+86
    for a,b in shared:
        if a==join or b==fork:
            sign=1 if a==join else -1
            start,end=(a,b) if sign>0 else (b,a)
            p=pos[start]+sign*12+1j*(h[start]+14)
            q=pos[end]+sign*(w[end]+16)-3j
            span=q.imag-p.imag
            outside=sign*(max(abs(p.real),abs(q.real))+56)
            c=(p,complex(outside,p.imag+.48*span),complex(outside,q.imag-8),q)
            arcs[a,b]=c if sign>0 else c[::-1]
        else:
            p=pos[a]-w[a]-14
            q=pos[b]+w[b]+15
            arcs[a,b]=p,p-19+10j,q+18+8j,q
    for a,b in edges:
        if hub not in (a,b):continue
        if a!=hub or b not in via:return None
        q=pos[b]-1j*(h[b]+15)
        p=q/((q.real/rx)**2+(q.imag/ry)**2)**.5
        arcs[a,b]=(p,p+(q-p)*.4+8,q-(q-p)*.31+7,q)
    return pos,arcs
