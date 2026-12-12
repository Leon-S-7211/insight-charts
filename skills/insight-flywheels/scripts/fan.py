"""Build a tapered fan around the actual core. Positions follow type metrics and shared paths."""
from __future__ import annotations
import math
from artwork import Scene,Box,BLUE,GREEN,GOLD,direction,cubic,portion,sample,unit
from ecosystem import tagbox,return_port
z=complex
OCHRE='#ca651d'
COPPER='#d66a1c'
LIGHT='#ed9c55'

def tangent_label(g,txt,size,curve):
    """Measure both edges of the label against all lanes, including arrowheads."""
    text,measure=tagbox(txt,size,7*size,0)
    pts=sample(curve,80)
    optimum=None
    for t in (.216,.255,.29,.17,.33,.378,.42,.47,.525,.58,.635,.72):
        i=round(t*(len(pts)-1))
        normal=unit(pts[i+1]-pts[i-1])
        angle=round(max(39,min(72,math.degrees(math.atan2(normal.imag,normal.real)))),1)
        for side in (1,-1):
            for gap in (11,15,20,26,32,40,53):
                score=gap+abs(.235-t)*91+(16 if side<0 else 0)
                if optimum and score>=optimum[0]:break
                C=pts[i]-1j*direction(angle)*side*(measure.h/2+gap)
                box=Box(C,measure.w,measure.h,angle)
                if any(box.meets(o,7) for o in g.boxes):continue
                if any(box.near(p,5+w*.5) for _,_,line,w in g.traces for p in line):continue
                optimum=score,C,angle
    if not optimum:return False
    g.text(text,optimum[1],size,GREEN,angle=optimum[2])
    return True

def product_depth(product,note,angle):
    # Footprint of a short line set on the same inclined baseline as its product.
    return 10+product.hy+note.h*math.cos(math.radians(angle))+7

def unfurl(g,core,rows,L,R,P,title,scale):
    n=len(rows)
    # Create separate lanes for true dependencies. A platform named in another
    # line does not become a dependency merely by being next in the list.
    tiers=[]; anchors={core[1]:P}
    base_boxes=g.boxes.copy()
    ax=L.center.real
    prev=title.center.imag-title.hy
    for i,row in enumerate(rows):
        v=row.get('via','')
        t=row.get('tag','')
        m=row.get('metric',row.get('moat',''))
        outer=i==n-1
        color=LIGHT if outer else (OCHRE if i<2 else COPPER)
        grade=i/(n-1)
        # Let the crest progress outward. Measure both ends of the link before
        # choosing its span. Keep short inner names visible at slide scale.
        fs=33+6*grade
        vs=26.5+7.5*grade
        ts=34+8*grade
        ms=28 if outer and "metric" in row else 26
        ang=round(14+grade*3,1) if v else 8
        va=0 if '|' in v else -round(9+grade*6,1)
        left,lb=tagbox(v,vs,220,va) if v else ('',Box(0j,0,0))
        if '|' in left:va=0;left,lb=tagbox(v,vs,220,0)
        prod,pb=tagbox(row['product'],fs,230,ang)
        tag,tb=tagbox(t,ts,156,-5) if t else ('',Box(0j,0,0))
        moat,mb=tagbox(m,ms,246,0) if m else ('',Box(0j,0,0))
        # The inner tier hugs the core, outer tiers reach further right.
        ridge=(ax*.31 + (58+17*n)*grade)*scale
        length=max(96+25*math.sin(grade*math.pi),tb.w+30)*scale
        start=ridge-length/2
        end=ridge+length/2
        x1=start-15-lb.hx
        if not v:end=ridge
        x2=end+pb.hx+18
        lift=max(11,min(30,.115*length))
        mid=(start+end)/2
        tilt=ang if (outer and v and '|' not in prod and '|' not in moat and mb.w<=pb.w*1.5) else 0
        low=max(lb.hy+6,pb.hy+5)
        if m:
            low=max(low,(39 if lb.hy>25 and mb.w>135 else 32)+mb.h if v else 14+pb.hy+mb.h)
            if tilt:low=max(low,product_depth(pb,mb,ang)-18)
        y=prev-scale*(low+(16 if i==0 else 12))
        if i:y=min(y,tiers[-1]['Y']-116*scale)
        if row['from']!=core[0]:y-=36
        if v:
            g.text(left,z(x1,y+4),vs,BLUE,angle=va)
            A=z(start,y)
            B=z(end,y+1)
            bridge=[A,A+z(length*.27,-lift),B+z(-length*.38,-lift-4),B]
            g.arrow(bridge,color,4.55+grade*.32,21+grade*4,9+grade*2,v,row['product'],taper=True)
            far=z(x1-lb.hx-13,y+4+max(0,lb.hy-vs/2)*.96)
        else:far=z(end,y+6)
        product=g.text(prod,z(x2,y+5),fs,BLUE,angle=ang)
        anchors[row['product']]=product
        if tag:
            tg=z(mid-2,y-11-lift*.8-tb.hy) if v else z(x2,y-pb.hy-10-tb.hy)
            label=g.text(tag,tg,ts,GOLD,angle=-5 if v else 0)
            top=tg.imag-label.hy
        else:top=y
        prev=min(y-lb.hy+4,y+5-pb.hy,top)
        if moat:
            choices=[]
            def try_note(mc,angle):
                box=Box(mc,mb.w,mb.h,angle)
                if any(box.meets(o,10) for o in g.boxes):return
                if any(box.near(p,6+w*.5) for _,_,line,w in g.traces for p in line):return
                choices.append((mc,angle))
            if tilt:
                for dy in (10,16,22,30):
                    for dx in (-8,4,13,-21):
                        try_note(product.center+direction(ang)*z(dx,product.h/2+mb.hy+dy),ang)
            # Test the band under this bridge, starting near its optical centre.
            if v:
                for h in (33,29,37,43,48,56):
                    for shift in (39,26,14,56,2,-14):
                        try_note(z(mid+shift,y+h+mb.hy),0)
                    if choices:break
            if not choices:try_note(z(x2,y+5+pb.hy+mb.hy+10),0)
            if not choices:return None,['注释 '+moat]
            mc,tilt=choices[0]
            g.text(moat,mc,ms,GOLD,angle=tilt)
        B=z(x2+pb.hx+13,y+5+max(7,pb.hy-fs*.37))
        tiers.append(dict(row=row,Y=y,A=far,B=B,c=color,w=4.75+grade,landing=z(x1,y+lb.hy+19) if v else far))
    # A single stem rises from the left of the core. A daughter branch leaves
    # on the parent tangent, then turns progressively toward its own capability.
    for origin in core[:2]:
        stems=[d for d in tiers if d['row']['from']==origin]
        if not stems:continue
        primary=origin==core[1]
        S=(P.center+z(-P.hx-10,-P.hy*.65)) if primary else L.center+z(-L.hx-9,-L.hy*.72)
        T=stems[-1]['A']
        span=S.imag-T.imag
        lo=min(min(d['A'].real for d in stems)-65,S.real-55)
        reach=(77+40*(len(stems)-1))*scale
        if primary:
            # Leave the primary product through the band under the title.
            lo=min(lo,title.center.real-title.hx-66,L.center.real-L.hx-34)
            p1=z(lo-32,S.imag-7)
            p2=z(lo-reach*.84,T.imag+.27*span)
        else:
            p1=z(min(S.real-reach*.85,lo+25),S.imag-span*.185)
            p2=z(min(S.real-reach*1.25,lo-reach*.46),T.imag+.215*span)
        trunk=[S,p1,p2,T]
        ink=stems[-1]
        g.arrow(trunk,ink['c'],ink['w'],27,12.5,origin,ink['row'].get('via',ink['row']['product']),taper=True)
        parent=trunk
        for i in range(len(stems)-2,-1,-1):
            d=stems[i]
            a=d['A'];delta=(S.imag-a.imag)/span
            fork=portion(trunk,(.47 if primary else .29)*delta,1)
            k=fork[0]
            dist=k.imag-a.imag
            tang=unit(fork[1]-k)
            c1=k+unit(tang+.10-.065j)*dist*.39
            c2=z(min(a.real-49,c1.real-(.09+.045*i)*dist),a.imag+dist*.26)
            # Solve the inner control abscissa against the entire preceding stem.
            # Wide outer labels must not cause a daughter to cross back over it.
            for j in range(3,31):
                t=j/32
                pt=cubic((k,c1,c2,a),t)
                if pt.imag>parent[0].imag:continue
                lo,hi=0.,1.
                for _ in range(12):
                    k0=(lo+hi)/2
                    if cubic(parent,k0).imag>pt.imag:lo=k0
                    else:hi=k0
                stop=cubic(parent,hi).real+min(28,86*t*t)
                c2+=max(0,stop-pt.real)/(3*t*t*(1-t))
            c2=complex(min(c2.real,a.real-24),c2.imag)
            parent=[k,c1,c2,a]
            g.arrow(parent,d['c'],d['w'],20+2.5*min(4,i),9.4+i*.79,origin,d['row'].get('via',d['row']['product']),taper=True)
    for d in tiers:
        row=d['row']
        if row['from'] in core[:2]:continue
        src=anchors[row['from']]
        dst=d['A']
        start=src.center+z(-.54*src.hx,-src.hy-10)
        # Depart toward the inside of the child's label. Never turn back
        # across a complete lane to reach the left side of a short label.
        if row.get('via'):
            dst=d['landing']
        h=start.imag-dst.imag
        C=[start,start+z((dst.real-start.real)*.23,-h*.95),dst+z((start.real-dst.real)*.24,h*.69),dst]
        # If the departing product has its own tag directly over it,
        # lift from the free shoulder of the name instead of through the tag.
        def clear(path):
            return not any(o.near(p,7) for p in sample(path,32) for o in g.boxes)
        if not clear(C):
            for off in (-.84,-.97,.18,.57,.82,.98):
                k=src.center+z(off*src.hx,-src.hy-11)
                path=[k,k+z(-32,-h*.72),dst+z(0,h*.33),dst]
                if clear(path):
                    C=path
                    break
        g.arrow(C,d['c'],d['w'],18,7.6,row['from'],row.get('via',row['product']),taper=True)
    # Each return is convex and has an independent, optically separated tip.
    prev=None
    links=[]
    for j,d in enumerate(tiers):
        row=d['row'];B=d['B'];target=row['to']
        if target==core[2]:
            # Show the shared route as a cascade. Inner tiers resolve directly
            # to the common label. Higher arrows enter that same curve.
            Q=cubic(prev,.568)+z(12,-2) if prev else return_port(R,0,1,None)
        else:
            dest=anchors[target]
            Q=dest.center+z(dest.hx+13,-dest.hy+7) if target==core[1] else dest.center+z(dest.hx+13,-dest.hy-9)
        span=Q.imag-B.imag
        lane=max(B.real,Q.real)
        if target==core[2]:
            if prev:
                lane=max(lane,max(p.real for p in sample(prev))+21)
            else:
                # Reserve the channel outside the core effect before bending back.
                lane=max(lane,max(o.center.real+o.hx for o in base_boxes)+5)
        b=max(76,min(125,span*.385))*scale
        C=[B,z(lane+b*.82,B.imag+span*.227),z(lane+b,Q.imag-span*.31),Q]
        if target==core[2]:prev=C
        g.arrow(C,d['c'],d['w']+.35,22+2*j,10+j,row['product'],target,taper=True)
        links.append((row,C))
    for row,curve in links:
        if not tangent_label(g,row['effect'],24,curve):return None,['回流 '+row['effect']]
    return g,g.conflicts(3)
