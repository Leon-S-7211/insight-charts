"""Identify and style actual return paths. Positions do not create edges."""
from artwork import INK,sample,cross,unit

def _cycles(hub,order,edges):
    """Prefer the most informative directed return, respecting the author's order on ties."""
    vertices=[hub,*order]
    adj={x:[] for x in vertices}
    for a,b in edges:adj[a].append(b)
    ids={x:i for i,x in enumerate(vertices)}
    for start in vertices:
        todo=[(start,[start])]
        for _ in range(512):
            if not todo:break
            x,path=todo.pop()
            for y in reversed(adj[x]):
                if y==start:
                    yield list(zip(path,path[1:]+path[:1]))
                elif ids[y]>ids[start] and y not in path:todo.append((y,path+[y]))

def spine(hub,order,edges):
    best=max(_cycles(hub,order,edges),key=lambda row:len(row)-.4*any(a==hub for a,b in row),default=[])
    if best:return best
    # Even if bounded search ran out of alternatives, a valid operating
    # graph has no terminal vertices. Following successors reaches a return.
    nxt=dict(edges)
    chain=[];u=edges[0][0]
    while u not in chain:
        chain.append(u)
        u=nxt[u]
    chain=chain[chain.index(u):]
    return list(zip(chain,chain[1:]+chain[:1]))

def distinguish(main,curves,hub,stroke):
    """Prefer a comparable real return separating ambiguous equal-style crossings."""
    if stroke!='mixed' or not main or len(main)==len(curves):return main
    traces=[(edge,sample(curve,16)) for edge,curve in curves.items()]
    crossings=[(a,b) for i,(a,p) in enumerate(traces) for b,q in traces[:i] if crossover(p,q)]
    if not crossings:return main
    def penalty(path):
        primary=set(path)
        return sum((a in primary)==(b in primary) for a,b in crossings)
    if not penalty(main):return main
    # A shorter, more legible parallel path is still a connected directed
    # cycle. Do not toggle individual segments or invent a return edge.
    nodes=list(dict.fromkeys(u for e in curves for u in e if u!=hub))
    best=main
    for candidate in _cycles(hub,nodes,curves):
        if len(candidate)<len(main)*.75:continue
        if (penalty(candidate),-len(candidate))<(penalty(best),-len(best)):best=candidate
    return best

def intersection(a,b,c,d):
    u=b-a;v=d-c;div=cross(u,v)
    if abs(div)<1.e-7:return None
    x=cross(c-a,v)/div
    y=cross(c-a,u)/div
    if 0<=x<1 and 0<=y<1:
        return a+x*u,abs(cross(unit(u),unit(v)))
    return None

def crossover(first,second):
    # Test only overlapping spans, including on non-monotone cubic curves.
    for a,b in zip(first,first[1:]):
        l,r=sorted((a.real,b.real));t,h=sorted((a.imag,b.imag))
        for c,d in zip(second,second[1:]):
            if c.real<l and d.real<l or c.real>r and d.real>r:continue
            if c.imag<t and d.imag<t or c.imag>h and d.imag>h:continue
            hit=intersection(a,b,c,d)
            if hit:return hit
    return None

def ink(sc,curves,main,stroke,bold,hub):
    resolved=distinguish(main,curves,hub,stroke)
    sc.main=resolved
    upper=set(resolved)
    def dashed(e):
        if stroke=='mixed':return e not in upper
        return stroke=='dashed'
    lines=[]
    for key in sorted(curves,key=lambda e:not dashed(e)):
        points=curves[key]
        trace=sample(points,18)
        faint=dashed(key)
        if faint:
            color='#455a72' if bold else '#40546b'
            thickness=2.47 if bold else 2.36
        else:
            color=INK if bold else '#23384e'
            thickness=3.29 if bold else 3.12
        if any(crossover(trace,q) for q in lines):
            sc.line(points,'#ffffff',thickness+5.8)
        sc.arrow(points,color,thickness,11.0 if faint else 12.0,6.1 if faint else 6.65,*key,dashed=faint)
        lines.append(trace)
