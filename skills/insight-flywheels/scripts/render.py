#!/usr/bin/env python3
"""Render the supplied causal graph without trimming it to a fixed shape."""
import argparse,json,sys,subprocess
from pathlib import Path
from xml.etree import ElementTree
sys.dont_write_bytecode=True
from operating import operating,require,clean,parse
from mechanism import describe,same_shape
from ecosystem import ecosystem

def prior_panels(paths):
    """Compare only supplied material. Do not maintain a global history of companies."""
    for path in map(Path,paths):
        if path.suffix.lower()=='.svg':
            try:
                data=json.loads(ElementTree.parse(path).findtext('{*}metadata','{}'))
            except ElementTree.ParseError as exc:
                raise ValueError('参照 SVG 无法解析。') from exc
            require(data.get('panels'),'参照 SVG 未保留经营图关系。')
            for panel in data['panels']:
                yield data['company'],describe(panel['hub'],[],panel['edges'])
        else:
            data=json.loads(path.read_text(encoding='utf-8-sig'))
            require(data.get('operating'),'参照 JSON 中没有经营图。')
            for block in data['operating']:
                yield data['company'],describe(*parse(block))

def review(company,panels,compare):
    prior=list(prior_panels(compare))
    matches=[];checks=[]
    for i,info in enumerate(panels,1):
        hub=info['hub']
        if info['feedback']==1 or len(info['forks'])<=1:
            checks.append(f'{hub} 复核共同驱动、其他反馈和独立分支，有依据才补充。')
        for name,prev in prior:
            if same_shape(info,prev):
                matches.append(dict(panel=i,hub=hub,compared_company=name,compared_hub=prev['hub']))
            if company==name and hub==prev['hub']:
                # Counts alone miss a lost return replaced by another edge.
                def signature(edge):
                    return tuple(u.replace('|','').replace(' ','') for u in edge)
                now={signature(e) for e in info['edges']}
                missing=['→'.join(e) for e in prev['edges'] if signature(e) not in now]
                if missing:
                    checks.append(hub+' 对照旧图，逐条核对改写或缺失的关系 '+'、'.join(missing))
                lost=[k for k in ('outer','arrows','feedback') if info[k]<prev[k]]
                changes=[f"{k} {prev[k]}→{info[k]}" for k in lost]
                for key in ('forks','joins'):
                    before,after=len(prev[key]),len(info[key])
                    if after<before:changes.append(f'{key} {before}→{after}')
                if changes:
                    change='、'.join(changes)
                    checks.append(f'{hub} {change}，核对是否遗漏已有机制。')
        prior.append((company,info))
    if matches:checks.append('存在同构图，逐条核对独立依据。真实同构可保留，勿为求变化增删节点。')
    return dict(repeat_shape=matches,review=checks)

def run(spec,out,px=None,svg_only=False,compare=(),individual=False):
    require(isinstance(spec,dict) and set(spec)<={'company','operating','ecosystem','sources','notes'},'输入字段为 company、sources、notes、operating、ecosystem。')
    company=clean(spec['company'])
    require('operating' in spec or 'ecosystem' in spec,'至少提供 operating 或 ecosystem 中的一种。')
    require(isinstance(spec.get('sources',[]),list) and all(isinstance(t,str) for t in spec.get('sources',[])),'sources 请使用公开链接或简短出处组成的数组。')
    meta={'company':company,'sources':spec.get('sources',[]),'analysis':spec.get('notes','箭头表示经营机制推演，不代表已验证的因果关系。')}
    result=[]
    # Reject an invalid selection before writing a partial chart set.
    if 'ecosystem' in spec:
        fan,fan_info=ecosystem(company,spec['ecosystem'])
    if 'operating' in spec:
        op_width=4800 if px is None else px
        separate=[] if individual else None
        scene,info=operating(spec['operating'],separate)
        audit=review(company,info,compare)
        scene.save(out/'operating',company+'经营飞轮',{**meta,'panels':info},op_width,svg_only)
        for i,(panel,details) in enumerate(zip(separate or [],info),1):
            panel.save(out/f'operating-{i}',company+'经营飞轮 · '+details['hub'],{**meta,'panels':[details]},op_width,svg_only)
        fields={k:[i[k] for i in info] for k in ('nodes','outer','arrows','feedback','forks','joins')}
        result.append(dict(chart='operating',panels=len(info),**fields,**audit))
    if 'ecosystem' in spec:
        fan.save(out/'ecosystem',company+'生态飞轮',{**meta,**fan_info},3600 if px is None else px,svg_only)
        result.append(dict(chart='ecosystem',layers=fan_info['layers'],primary=fan_info['primary'],
                           products=[b['product'] for b in fan_info['branches']],
                           core_nodes=len(fan_info['core']),arrows=fan_info['arrows'],depth=fan_info['depth']))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spec',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--width',type=int,help='指定导出宽度。经营图默认 4800 像素，生态图默认 3600 像素。')
    parser.add_argument('--svg-only',action='store_true')
    parser.add_argument('--compare',type=Path,action='append',default=[],help='旧经营图 JSON 或含元数据的 SVG，可多次指定')
    parser.add_argument('--individual',action='store_true',help='同时导出每一幅经营图，保留拼图中的样式')
    args=parser.parse_args()
    try:
        require(args.width is None or 360<=args.width<=8000,'--width 需要 360 到 8000 之间的整数像素值。')
        spec=json.loads(args.spec.read_text(encoding='utf-8-sig'))
        print(json.dumps(run(spec,args.out,args.width,args.svg_only,args.compare,args.individual),ensure_ascii=False,indent=2))
    except subprocess.CalledProcessError as ex:
        sys.exit('导出失败 '+str(ex.stderr or ex))
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as ex:
        sys.exit('无法完成排版，请检查数据和路径。'+str(ex))
if __name__=='__main__':main()
