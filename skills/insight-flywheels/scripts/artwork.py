"""Shared SVG drawing primitives. Coordinates are logical pixels. No embedded bitmaps."""
from __future__ import annotations
import functools, math, os, shutil, subprocess, json
from pathlib import Path
from html import escape
from dataclasses import dataclass
from math import sin, cos, radians, hypot, sqrt
from xml.sax.saxutils import quoteattr
import unicodedata
try:
    from fontTools.ttLib import TTFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.transformPen import TransformPen
except ImportError:
    TTFont = None

INK,SLATE,BLUE,NAVY,GOLD,GREEN='#131e2b','#2b3849','#154479','#0e305a','#b45a11','#427339'
DARKORANGE,AMBER='#ef7c10','#f79505'

def fmt(v):
    return ('%.4f'%v).rstrip('0').rstrip('.') or '0'
def pt(z):return fmt(z.real)+' '+fmt(z.imag)
def unit(z):return z/abs(z) if abs(z)>1.e-7 else 1+0j
def dot(a,b):return a.real*b.real+a.imag*b.imag
def cross(a,b):return a.real*b.imag-a.imag*b.real
def direction(deg):return complex(cos(radians(deg)),sin(radians(deg)))
def cubic(p,t):
    a,b,c,d=p
    r=1-t
    return r**3*a+3*r*r*t*b+3*r*t*t*c+t**3*d
def portion(p,lo,hi):
    a,b,c,d=p
    def tangent(t):
        return (b-a)*(1-t)**2+2*(c-b)*t*(1-t)+(d-c)*t*t
    first,last=cubic(p,lo),cubic(p,hi)
    return (first,first+(hi-lo)*tangent(lo),last-(hi-lo)*tangent(hi),last)
def sample(curve,n=32):
    return [cubic(curve[j:j+4],k/n) for j in range(0,len(curve)-1,3) for k in range(n)]+[curve[-1]]

@functools.lru_cache(None)
def face(bold,western):
    if TTFont is None: return None
    family='Liberation Sans' if western else 'Noto Sans CJK SC'
    key='FLYWHEEL_'+('LATIN_' if western else '')+('BOLD' if bold else 'REGULAR')
    path=os.environ.get(key)
    if path:
        filename,_,idx=path.partition('#')
    elif shutil.which('fc-match'):
        result=subprocess.check_output(['fc-match','-f','%{file}#%{index}',family+(':style=Bold' if bold else ':style=Regular')],text=True)
        filename,_,idx=result.partition('#')
    else:return None
    if not filename:return None
    font=TTFont(filename,fontNumber=int(idx or 0),lazy=True)
    return font.getBestCmap(),font.getGlyphSet(),font['head'].unitsPerEm

@functools.lru_cache(maxsize=4096)
def glyphs(row,size,bold):
    if not TTFont or not face(bold,False):
        return ('',0,0,sum(size*(1 if unicodedata.east_asian_width(x) in 'WF' else .59) for x in row),size)
    pen=SVGPathPen(None,ntos=fmt)
    box=BoundsPen(None)
    offset=0.
    for c in row:
        west=ord(c)<128
        data=face(bold,west) or face(bold,False)
        if ord(c) not in data[0]:data=face(bold,not west) or data
        cmap,gs,up=data
        if ord(c) not in cmap:raise ValueError('字体缺字 '+c+'。设置 FLYWHEEL_REGULAR 和 FLYWHEEL_BOLD 为包含该字形的字体路径。')
        glyph=gs[cmap[ord(c)]]
        k=size/up*(1.05 if west else 1)
        m=(k,0,0,-k,offset,-.017*size if west else 0)
        # Composite latin glyphs can contain components, decompose before measuring.
        if getattr(gs,'glyfTable',None) is not None:
            from fontTools.pens.recordingPen import DecomposingRecordingPen
            raw=DecomposingRecordingPen(gs)
            glyph.draw(raw)
            raw.replay(TransformPen(box,m));raw.replay(TransformPen(pen,m))
        else:
            try:
                glyph.draw(TransformPen(box,m));glyph.draw(TransformPen(pen,m))
            except (TypeError,KeyError):
                from fontTools.pens.recordingPen import DecomposingRecordingPen
                raw=DecomposingRecordingPen(gs)
                glyph.draw(raw)
                raw.replay(TransformPen(box,m));raw.replay(TransformPen(pen,m))
        offset+=glyph.width*k
    if not box.bounds:raise ValueError('标签必须包含可见文字')
    x,y,X,Y=box.bounds
    return pen.getCommands(),(x+X)/2,(y+Y)/2,X-x,Y-y

def width(s,size,bold=True):
    return max(glyphs(r,size,bold)[3] for r in s.split('|'))
def wrap(text,size,limit,bold=True):
    if '|' in text or width(text,size,bold)<=limit:return text
    options=[]
    for k in range(1,len(text)):
        if text[k-1].isascii() and text[k].isascii() and text[k-1].isalnum() and text[k].isalnum():continue
        a,b=text[:k].strip(),text[k:].strip()
        if not a or not b:continue
        if b[0] in '、,，。的）)]' or a[-1] in '（([':continue
        # Prefer meaningful Chinese breaks to a single-character orphan
        # or the middle of a fixed phrase. Explicit breaks still win.
        cost=max(width(a,size,bold),width(b,size,bold))
        if min(len(a),len(b))==1:cost+=1.4*size
        if b[0] in '量率化度性数端商者型力' or b[0] in '-/':cost+=1.5*size
        if b.startswith(('增长','增加','减少','提高','提升','复用','下降','扩大','积累','优化','降低','改善','加快','增强','延长','支持','适配','缩短','融合','更')):cost-=1.22*size
        if text[k-1:k+1] in ('技术','产品','平台','设备','服务','系统','研发','生产','开发','用户','客户','供应','应用','模型','驾驶','网络','效率','需求','管理','算法','渠道','订单','智能','互联','规模','回报','收入','成本','复购','库存','转化','传感','运营','销售','数据','场景','部署','训练','推理','体验','行业'):cost+=1.7*size
        if a[-1] in '和与及或':cost+=.6*size
        if b[0] in '和与及或':cost-=1.15*size
        options.append((cost,a+'|'+b))
    return min(options)[1] if options else text

@dataclass
class Box:
    center:complex
    w:float
    h:float
    angle:float=0
    name:str=''
    def __post_init__(self):
        self.axis=direction(self.angle)
        u,v=self.axis*self.w/2,self.axis*1j*self.h/2
        self.corners=[self.center+a*u+b*v for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.hx=abs(u.real)+abs(v.real)
        self.hy=abs(u.imag)+abs(v.imag)
    def near(self,z,pad=0):
        d=z-self.center
        if abs(d.real)>self.hx+pad*1.42 or abs(d.imag)>self.hy+pad*1.42:return False
        p=d*self.axis.conjugate()
        return abs(p.real)<self.w*.5+pad and abs(p.imag)<self.h*.5+pad
    def meets(self,b,pad=0):
        for ax in (self.axis,self.axis*1j,b.axis,b.axis*1j):
            r=sum((abs(dot(ax,t.axis))*t.w+abs(cross(ax,t.axis))*t.h)*.5 for t in (self,b))
            if abs(dot(self.center-b.center,ax))>=r+pad:return False
        return True

class Scene:
    def __init__(self):
        self.items=[];self.bounds=[];self.boxes=[];self.traces=[]
    def ext(self,points,pad=0):
        for v in points:self.bounds.extend([v-complex(pad,pad),v+complex(pad,pad)])
    def limits(self):
        x=[q.real for q in self.bounds];y=[q.imag for q in self.bounds]
        return min(x),min(y),max(x),max(y)
    def merge(self,other,delta):
        self.items.append('<g transform="translate('+pt(delta)+')">'+''.join(other.items)+'</g>')
        self.bounds.extend(z+delta for z in other.bounds)
    def text(self,s,z,size,color=INK,bold=True,angle=0,weight=0):
        lines=s.split('|')
        leading=size*1.19
        box=Box(z,width(s,size,bold)+weight,(len(lines)-1)*leading+size*.97+weight,angle,s)
        self.boxes.append(box);self.ext(box.corners)
        out=[f'<g role="img" aria-label={quoteattr(s.replace("|"," "))} transform="translate({pt(z)}) rotate({angle})" fill="{color}"><title>{escape(s.replace("|"," "))}</title>']
        for i,row in enumerate(lines):
            d,cx,cy,w,h=glyphs(row,size,bold)
            cy-=(i-(len(lines)-1)/2)*leading
            if d:
                thick=f' stroke="{color}" stroke-width="{weight}" stroke-linejoin="round"' if weight else ''
                out.append(f'<path transform="translate({fmt(-cx)} {fmt(-cy)})" d="{d}"{thick}/>')
            else:
                out.append(f'<text x="0" y="{fmt(-cy+size*.355)}" font-family="Noto Sans CJK SC,Microsoft YaHei,PingFang SC,sans-serif" text-anchor="middle" font-size="{size}" font-weight="{700 if bold else 400}">{escape(row)}</text>')
        self.items.append(''.join(out)+'</g>')
        return box
    def ellipse(self,z,rx,ry,fill):
        self.items.append(f'<ellipse cx="{z.real}" cy="{z.imag}" rx="{rx}" ry="{ry}" fill="{fill}"/>')
        self.ext([z-complex(rx,ry),z+complex(rx,ry)])
    def line(self,curve,color,w,dashed=False):
        d='M'+pt(curve[0])+' C'+' '.join(pt(k) for k in curve[1:])
        dash=f' stroke-dasharray="{w*2.65:g} {w*3.25:g}"' if dashed else ''
        self.items.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w:g}"{dash} stroke-linecap="round" stroke-linejoin="round"/>')
        self.ext(sample(curve),w/2)
    def arrow(self,curve,color,w,length,half,source,target,dashed=False,taper=False):
        assert (len(curve)-1)%3==0
        self.items.append(f'<g data-from={quoteattr(source)} data-to={quoteattr(target)}><title>{escape(source)} → {escape(target)}</title>')
        p=sample(curve,56)
        self.ext(p,w/2)
        if taper:
            norm=[unit(p[min(i+1,len(p)-1)]-p[max(i-1,0)])*1j for i in range(len(p))]
            side=[n*w*(.16+.34*sin(min(i/(len(p)-1)*1.32,1)*math.pi/2)) for i,n in enumerate(norm)]
            poly=[q+d for q,d in zip(p,side)]+[q-d for q,d in zip(p,side)][::-1]
            outline='M'+' L'.join(pt(q) for q in poly)+'Z'
            self.items.append(f'<path fill="{color}" d="{outline}"/>')
        else:self.line(curve,color,w,dashed)
        tip=curve[-1];u=unit(tip-curve[-2])
        base=tip-u*length
        l,r=base+u*1j*half,base-u*1j*half
        bow=1j*u*(.16*half if taper else 0)
        d=f'M{pt(l)} Q{pt((l+tip)/2-bow)} {pt(tip)} Q{pt((r+tip)/2+bow)} {pt(r)}'
        self.items.append(f'<path fill="none" stroke="{color}" stroke-width="{w:g}" stroke-linecap="round" stroke-linejoin="round" d="{d}"/></g>')
        self.ext([l,r],w)
        self.traces.append((source,target,p+[l,r,(l+tip)/2,(r+tip)/2],w))
    def conflicts(self,gap=3):
        errors=[]
        for i,box in enumerate(self.boxes):
            for other in self.boxes[i+1:]:
                if box.meets(other,gap):errors.append(f'{box.name} / {other.name}')
            for a,b,points,w in self.traces:
                if any(box.near(z,w*.5+gap) for z in points):
                    errors.append(f'{a}→{b} / {box.name}')
        return errors
    def save(self,prefix,title,meta,px=3600,svg_only=False):
        x,y,X,Y=self.limits()
        margin=getattr(self,"margin",min(46,max(22,(Y-y)*.063)))
        x,y=x-margin,y-margin
        w,h=X+margin-x,Y+margin-y
        if h>w*1.6:px=round(px*w/h*1.6)
        px=min(8000,px)
        svg=Path(str(prefix)+'.svg')
        svg.parent.mkdir(parents=True,exist_ok=True)
        content=f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px*h/w:.2f}" viewBox="{x:g} {y:g} {w:g} {h:g}" role="img"><title>{escape(title)}</title><metadata>{escape(json.dumps(meta,ensure_ascii=False))}</metadata>\n'
        svg.write_text(content+'\n'.join(self.items)+'</svg>',encoding='utf-8')
        if svg_only:return
        png=Path(str(prefix)+'.png')
        if shutil.which('inkscape'):
            subprocess.run(['inkscape',str(svg.resolve()),'--export-filename='+str(png.resolve()),'--export-width='+str(px),'--export-background=white','--export-background-opacity=1'],check=True,stderr=subprocess.PIPE)
        else:
            try:import cairosvg
            except ImportError:raise ValueError('SVG 已生成。输出 PNG 需要 Inkscape 或 CairoSVG。')
            cairosvg.svg2png(url=str(svg),write_to=str(png),output_width=px,background_color='white')
