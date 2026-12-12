"""Asymmetric flaring layers, explicit cross-layer dependencies and directed returns."""
from __future__ import annotations
import math
import unicodedata
from artwork import (Scene,Box,INK,BLUE,NAVY,GREEN,GOLD,direction,wrap,
                     width,cubic,portion,sample,unit)
from operating import require,clean
ORANGE='#d16b20'
def z(x,y):return complex(x,y)

def product_key(name):
    # Treat punctuation intrinsic to a brand (C++, C#) as significant.
    return ''.join(unicodedata.normalize('NFKC',name).casefold().replace('|','').split())

def prepare(data):
    require(isinstance(data,dict) and set(data)<={'hub','core','tag','effect','branches','name','period','metric'},'生态图字段为 hub/core/tag/effect/branches/name/period/metric。')
    require(isinstance(data.get('core'),list),'请用节点数组描述核心回路。')
    require('hub' in data,'请写明生态图核心主题 hub。')
    core=list(map(clean,data['core']))
    products={product_key(t) for t in core}
    require(len(products)==len(core) and len(core)>=3,'core 应列出至少三个不重复的节点，末尾不用重复起点。')
    rows=data.get('branches')
    require(isinstance(rows,list),'branches 应为独立业务数组。')
    layers=1+len(rows)
    require(layers>=3, f'生态图共 {layers} 项（含底环主业），需要 3–5 项。核对是否还有独立业务，证据不足时仅画经营图，勿凑数。')
    require(layers<=5, f'生态图共 {layers} 项（含底环主业），只保留 3–5 项。按商业贡献和独立反馈重新精选，合并同类产品并复核 from/to。请勿按顺序截取。')
    if 'period' in data:require('|' not in clean(data['period']),'period 应为单行报告期。')
    if 'metric' in data or any(isinstance(r,dict) and 'metric' in r for r in rows):
        require('period' in data and clean(data['period']),'如使用量化依据，请在 period 标明可比期间。')
    pending=[]
    for raw in rows:
        require(isinstance(raw,dict) and set(raw)<={'via','tag','product','moat','effect','from','to','metric'},'检查支线字段 via/tag/product/moat/effect/from/to/metric。')
        branch={k:clean(v) for k,v in raw.items()}
        require('product' in branch and 'effect' in branch and ('via' in branch or 'moat' in branch),'每条生态支线需要 product、effect 和可验证的 via 或 moat。')
        require('metric' not in branch or 'moat' not in branch,'数字和壁垒同占一个注释位。请把关键能力写入 via，选择 metric 或 moat 之一。')
        key=product_key(branch['product'])
        require(key not in products,'产品重复或与核心节点重名。请合并同一业务，核对核心与支线。')
        products.add(key)
        branch.setdefault('from',core[0]);branch.setdefault('to',core[2])
        pending.append(branch)
    # Product references, not business name or array length, determine the inner tiers.
    ordered=[];depth={}
    while pending:
        eligible=[b for b in pending if (b['from'] in core[:2] or b['from'] in depth) and (b['to'] in core[1:3] or b['to'] in depth)]
        require(eligible,'支线引用不存在或互相依赖。from/to 应指向内层产品或默认核心起点、回流点。循环依赖请放入经营图。')
        for b in eligible:
            depth[b['product']]=1+max(depth.get(b['from'],0),depth.get(b['to'],0))
            pending.remove(b);ordered.append(b)
    return core,ordered,depth

def return_port(box,index,count,previous):
    # Separate up to three direct arrows along the right edge. At higher
    # density, let the outer returns join a shared path close to its stroke.
    if count>3 and previous:
        return cubic(previous[-4:],.62)+z(11,-2)
    if count==1 or count>3:return box.center+z(box.hx+12,-4)
    gap=min(25,max(17,box.hy*.86))
    off=gap*(index-(count-1)/2)*(1.45 if count==2 else 1)
    return box.center+z(box.hx+11+index*4,off)

def tagbox(s,size,limit,angle=0):
    t=wrap(s,size,limit)
    return t,Box(0j,width(t,size),(len(t.split('|'))*1.19-.21)*size,angle)

def build(company,data,core,rows,scale,compact=True):
    g=Scene()
    g.margin=19
    def add(s,x,y,size,angle=0,color=BLUE,limit=160):
        return g.text(wrap(s,size,limit),z(x,y),size,color,True,angle)
    def arc(points,src,dst,w=3.4,L=17,col=ORANGE):
        g.arrow(points,col,w,L,L*.44,src,dst,taper=True)
    hub=clean(data['hub']);name=clean(data.get('name',company+'飞轮'))
    htxt,box=tagbox(hub,37,196 if 'metric' in data else 152)
    r=max(62,box.hx+24,box.hy+25,max(map(abs,box.corners))+9)
    # A single small, open brush-stroke at the source. No concentric business circles.
    if 'metric' in data:
        # Keep the headline number, its unit and comparison inside the open hub.
        label=htxt.split('|')
        stats=[(t,24 if len(label)>1 and j==0 else 32,NAVY) for j,t in enumerate(label)]
        stats.extend((t,23,GOLD) for t in clean(data['metric']).split('|'))
        H=sum(sz for _,sz,_ in stats)+8*(len(stats)-1)
        y=-H/2
        r=max(73,H*.57)
        for t,sz,color in stats:
            y+=sz*.5
            b=g.text(t,z(0,y),sz,color)
            r=max(r,max(abs(a) for a in b.corners)+10)
            y+=sz*.5+8
    else:
        g.text(htxt,0j,37,NAVY)
    ring=[]
    for ang in [-119,-39,41,121]:
        end=min(ang+80,184)
        a,b=r*direction(ang),r*direction(end)
        v=4/3*math.tan(math.radians((end-ang)/4))
        ring.extend(([a] if not ring else [])+[a+1j*a*v,b-1j*b*v,b])
    g.line(ring,INK,3.55)
    ltxt,lb=tagbox(core[0],26.5,146);rtxt,rb=tagbox(core[2],26.5,79)
    # The first level is the commercial anchor, even with long outer brand names.
    primary_size=35
    ptxt,pb=tagbox(core[1],primary_size,200,9)
    from_product=any(r['from']==core[1] for r in rows)
    tag=clean(data['tag']) if data.get('tag') else ''
    effect=clean(data['effect']) if data.get('effect') else ''
    tagw=tagbox(tag,26,142,-17)[1].hx if tag else 0
    effw=tagbox(effect,23,162,51)[1].hx if effect else 0
    extra=(len(core)-4)
    lx=-max(r+14+lb.hx,pb.hx+tagw*1.02+21, 44+max(0,extra)*48)*scale
    rx=max(r+13+rb.hx,pb.hx+20,44+max(0,extra)*48)*scale
    ly=0;ry=r*.49
    ty=-(r+11+pb.hy)*scale
    L=g.text(ltxt,z(lx,ly),26.5,BLUE)
    R=g.text(rtxt,z(rx,ry),26.5,BLUE)
    P=g.text(ptxt,z(17,ty),primary_size,NAVY,angle=9)
    start=z(lx+3,-L.hy-14);end=z(P.center.real-P.hx-9,ty+8)
    a1=[start,start+z(6,(ty+25)*.30),end+z(-20,8),end]
    arc(a1,core[0],core[1],4,18)
    if tag:
        tagz=cubic(a1,.53)
        add(tag,min(tagz.real-tagw*.75,end.real-tagw-8),tagz.imag-(38 if not from_product else 24)*scale,26,-17,GOLD,142)
    start=z(P.center.real+P.hx+7,ty+10);end=z(rx-2,ry-R.hy-14)
    a2=[start,start+z(24,15),end+z(5,-36),end]
    arc(a2,core[1],core[2],4,18)
    if effect:
        pos=cubic(a2,.38)
        # Give an upper return aimed at the product its own clear landing area.
        shift=8 if any(b['to']==core[1] for b in rows) else 0
        add(effect,pos.real+effw+11*scale+shift,pos.imag-15+shift*.5,23,51,GREEN,162)
    # The lower feedback path can contain any number of distinct drivers.
    bottom=core[3:]
    pieces=[tagbox(t,26,143) for t in bottom]
    space=sum(b.w for _,b in pieces)+max(0,len(pieces)-1)*68*scale
    bw=max((rx-lx)*.53,space/2+50)
    base=ry+R.hy+10
    pts=[R]
    for i,(txt,measure) in enumerate(pieces):
        x=space/2-sum(b.w+68*scale for _,b in pieces[:i])-measure.hx-9
        y=max(r+23+measure.hy,base+27+measure.hy)+max(0,len(pieces)-1)*21*(1-(x/bw)**2)
        pts.append(g.text(txt,z(x-9,y),26,BLUE))
    pts.append(L)
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        if not bottom:
            A=a.center+z(0,a.hy+12);B=b.center+z(0,b.hy+13)
            mid=z(0,r+60)
            controls=[A,A+z(-7,41),mid+z(rx*.55,0),mid,mid+z(lx*.55,0),B+z(8,52),B]
        elif i==0:
            A=a.center+z(0,a.hy+10)
            if b.center.real+b.hx+31>=a.center.real:
                B=b.center+z(b.hx*.44,-b.hy-11)
                controls=[A,A+z(6,19),B+z(3,-21),B]
            else:
                B=b.center+z(b.hx+11,-2)
                controls=[A,A+z(-8,24),B+z(23,-1),B]
        elif i==len(pts)-2:
            B=b.center+z(0,b.hy+13)
            if a.center.real-a.hx-29<=b.center.real:
                A=a.center+z(-a.hx*.44,-a.hy-11)
                controls=[A,A+z(-10,-17),B+z(0,32),B]
            else:
                A=a.center+z(-a.hx-10,-3)
                controls=[A,A+z(-24,-8),B+z(1,35),B]
        else:
            A=a.center+z(-a.hx-10,0);B=b.center+z(b.hx+12,0)
            controls=[A,A+z(-17,7),B+z(17,7),B]
        arc(controls,core[(i+2)%len(core)],core[(i+3)%len(core)],3.96,17)
    # Use actual text extents, not slot numbers, to set layer spacing.
    top=min(b.center.imag-b.hy for b in g.boxes)
    core_bridge=from_product or any(r['to']==core[1] for r in rows)
    product0=P
    if 'period' in data:
        date=add(clean(data['period']),-20,top-21*scale,22,0,'#526881',286)
        top=date.center.imag-date.hy-4
    if core_bridge:top-=3 if 'period' in data else (36 if from_product else 18)
    title_size=min(49,max(34,325/width(name,1)))
    title,measure=tagbox(name,title_size,332)
    tb=add(title,-22 if core_bridge and not from_product else -4,top-10*scale-measure.hy,title_size,0,INK,334)
    high=tb.center.imag-tb.hy
    if compact:
        from fan import unfurl
        return unfurl(g,core,rows,L,R,P,tb,scale)
    left0=min(b.center.real-b.hx for b in g.boxes)
    right0=max(b.center.real+b.hx for b in g.boxes)
    if core_bridge:left0-=35;right0+=56
    staged=[];levels={core[1]:{'product':product0,'top':top,'B':product0.center+product0.hx+12}}
    for j,b in enumerate(rows):
        via,product=b.get('via'),b['product']
        fs=28.5;vs=25.5
        angle=13+min(j,4)
        va=0 if not via or '|' in via else -min(8+3*j,15)
        vt,vb=tagbox(via,vs,174,va) if via else ('',Box(0j,0,0))
        if not via:angle=7
        pt,pb=tagbox(product,fs,198,angle)
        fx=min(24.2,20+j*1.35)
        et,eb=tagbox(b['effect'],18.3,130,58)
        tg,gb=tagbox(b['tag'],fx,112,-6) if 'tag' in b else ('',Box(0j,0,0))
        note=b.get('metric',b.get('moat'))
        mt,mb=tagbox(note,21.4,234,0) if note else ('',Box(0j,0,0))
        bridge=max(84,gb.w+30)*scale
        apex=(13+24*j)*scale
        X1=apex-bridge/2-vb.hx-13
        X2=apex+bridge/2+pb.hx+13 if via else apex+27
        Y=high-scale*(max(vb.hy,pb.hy)+(mb.h+11 if mt else 0)+24)
        if any(r.get('from')==product for r in rows):Y-=10
        viaBox=g.text(vt,z(X1,Y-1),vs,BLUE,angle=va) if via else None
        prodBox=g.text(pt,z(X2,Y+3),fs,BLUE,angle=angle)
        if mt:
            mx=X2-4 if j==len(rows)-1 or j==0 else (apex+X2)*.5
            mx=min(mx,X2+pb.hx-mb.hx)
            moat=g.text(mt,z(mx,Y+max(pb.hy,vb.hy)+mb.hy+14),21.4,GOLD)
        A=z(X1+vb.hx+12,Y);B=z(X2-pb.hx-13,Y+1)
        if via:arc([A,A+z(.26*bridge,-12),B+z(-.33*bridge,-9),B],via,product,3.6,17.5)
        if tg:g.text(tg,z(apex if via else X2,Y-(19 if via else pb.hy+11)-gb.hy),fx,GOLD,angle=-6 if via else 0)
        high=Y-max(pb.hy+1,vb.hy+1,(19 if via else pb.hy+11)+gb.hy*2)
        if any(r.get('from')==product for r in rows):high-=57
        farleft=X1-vb.hx-13 if via else X2-pb.hx-12
        farright=X2+pb.hx+13
        # Horizontal lanes widen only when labels or additional dependencies require it.
        left0=min(left0-40*scale,farleft-44*scale)
        right0=max(right0+58*scale,farright+47*scale)
        item={'data':b,'via':viaBox,'product':prodBox,'top':high,'left':left0,'right':right0,
              'A':z(farleft,Y+vb.hy*.58),'B':z(farright,Y+pb.hy*.59),'et':et,'eb':eb}
        staged.append(item);levels[product]=item
    previous=None;connect=[]
    total=sum(b['to']==core[2] for b in rows)
    index=0
    # Grow the left-hand branches from one shared long curve with a common tangent.
    stems=[b for b in staged if b['data']['from']==core[0]]
    if stems:
        start=L.center+z(-L.hx-9,-7)
        peak=stems[-1]['A'];span=start.imag-peak.imag
        extent=min(stems[-1]['left']-45,peak.real-118,start.real-110)
        trunk=[start,z(extent+20,start.imag-.235*span),z(extent-16,peak.imag+.22*span),peak]
    for j,item in enumerate(staged):
        b=item['data'];P=item['product'];A,B=item['A'],item['B']
        origin,target=b['from'],b['to']
        left,right=item['left'],item['right']
        col='#e59650' if j==len(staged)-1 and len(staged)>1 else ('#c96925' if j%2==0 else ORANGE)
        w=min(4.3,3.23+.25*j)
        if origin==core[0]:
            if item is stems[-1]:
                C=trunk
            else:
                fraction=(start.imag-A.imag)/(start.imag-peak.imag)
                part=portion(trunk,.29*fraction,1)
                S=part[0]
                span=S.imag-A.imag
                tangent=unit(part[1]-part[0])
                K=S+unit(tangent+.24-.16j)*(.33*span)
                C=[S,K,z(min(left-20,K.real-8),A.imag+.24*span),A]
        else:
            prior=levels[origin];anchor=prior['product']
            S=anchor.center+z(-anchor.hx*.25,-anchor.hy-10)
            if prior.get('data') and not prior['data'].get('via'):
                S=z(S.real,min(S.imag,prior['top']+47))
            y=prior['top']+19
            # Respect dependencies even when several intervening labels are wide.
            # Try a short rising connection first. Reserve a side lane only
            # if a label blocks it, with a gradual turn across both cubics.
            dest=item['via'] or item['product']
            stop=dest.center+z(-dest.hx*.27,dest.hy+13)
            h=S.imag-stop.imag
            dx=stop.real-S.real
            choices=[[S,S+z(dx*.19,-h*f),stop+z(-dx*.16,h*.47),stop] for f in (.84,.56,1)]
            def clear(c):
                return not any(box.near(pt,6) for pt in sample(c) for box in g.boxes)
            C=next((c for c in choices if clear(c)),None)
            if C is None:
                x=min(left-10,A.real-54)
                mid=z(x,y-12)
                C=[S,S+z(-12,-64),mid+z(9,35),mid,mid+z(-10,-(y-A.imag)*.46),A+z(-43,14),A]
        arc(C,origin,b.get('via',b['product']),w,17,col)

        if target==core[2]:
            Q=return_port(R,index,total,previous)
            index+=1
        else:
            dest=levels[target]['product']
            Q=dest.center+z(dest.hx+12,-9 if target!=core[1] else -dest.hy-5)
        span=Q.imag-B.imag
        right=max(right,Q.real+45*scale,B.real+48*scale)
        if target==core[2]:
            sweep=.81+.077*(index-1) if total<=3 else .81
            C=[B,z(right+16,B.imag+.22*span),z(right+20,B.imag+sweep*span),Q]
        else:
            endx=levels[target]['B'].real
            knee=z(right,B.imag+.53*span)
            if target==core[1]:
                ledge=z((right+Q.real)*.57,top+24)
                C=[B,z(right,B.imag+.17*span),z(right+60,ledge.imag),ledge,
                   ledge+z(-62,0),Q+z(64,-44),Q]
            else:
                C=[B,B+z((right-B.real)*.57,13),knee+z(0,-span*.32),knee,
                   knee+z(0,span*.35),Q+z(max(38,.7*(right-endx)),0),Q]
        arc(C,b['product'],target,w+.22,18,col)
        if target==core[2]:previous=C
        connect.append((item,C))
    # Put green feedback labels directly beside their corresponding curved returns.
    for item,curve in connect:
        points=sample(curve,64)
        start=points[0];et=item['et'];eb=item['eb']
        picked=None
        for t in (.25,.33,.40,.49,.19,.55,.65,.12):
            i=round(t*(len(points)-1))
            pos=points[i];u=unit(points[i+1]-points[i-1])
            angle=max(43,min(69,math.degrees(math.atan2(u.imag,u.real))))
            for flip in [1,-1]:
                for dx in [13,19,26,38,53,69,91,115]:
                    centre=pos-1j*direction(angle)*(eb.h/2+dx)*flip
                    bb=Box(centre,eb.w,eb.h,angle)
                    if any(bb.meets(ob,8) for ob in g.boxes):continue
                    if any(bb.near(p,8) for _,_,trace,_ in g.traces for p in trace):continue
                    score=dx+abs(.28-t)*68+(9 if flip<0 else 0)
                    if picked is None or score<picked[0]:picked=score,centre,angle
        if picked is None:return None,['回流标签过长 '+et]
        g.text(et,picked[1],18.3,GREEN,angle=round(picked[2],1))
    return g,g.conflicts(2.4)

def ecosystem(company,data):
    core,rows,depth=prepare(data)
    for compact,scale in [(True,1),(True,1.08),(True,1.19),(True,1.32)]+[(False,k) for k in [1,1.12,1.28,1.49,1.74]]:
        scene,errors=build(company,data,core,rows,scale,compact)
        if not errors:
            return scene,{'primary':core[1],'layout':'fan' if compact else 'extended','core':core,'layers':1+len(rows),'depth':depth,'branches':rows,'arrows':len(scene.traces),**{k:data[k] for k in ('period','metric','tag','effect','hub') if k in data}}
    raise ValueError('排版冲突，请精简以下标签或调整断行。'+'、'.join(errors[:5]))
