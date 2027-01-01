# 12/23 即時材質分類（匯出與烘焙共用）：fam(材質) → None 或 dict
# g：輸出組（Stone/Planks/CapTile = 掃描照片箱型投影；Fibre = 木紋、茅草配方）
import os
_C={}
def _img(m): return [os.path.basename(n.image.filepath).lower() for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.projection=='BOX']
def _ramp(n): return [(e.position,tuple(e.color)[:3]) for e in n.color_ramp.elements]
def ev(r,t):
    if t<=r[0][0]: return r[0][1]
    for (a,ca),(b,cb) in zip(r,r[1:]):
        if t<=b: k=(t-a)/max(b-a,1e-6); return tuple(x+(y-x)*k for x,y in zip(ca,cb))
    return r[-1][1]
_T={}
def tex(m):
    """底色直接來自平鋪 UV 原圖的材質 → 用原圖（不重烘）"""
    if m.name in _T: return _T[m.name]
    _T[m.name]=None
    if m.name.startswith(('MapleLeaf','QP01_','QF_Hill','GodTreeBark')): return None
    bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs or not bs.inputs['Base Color'].is_linked: return None
    n=bs.inputs['Base Color'].links[0].from_node; mul=(1,1,1); vc=None; vf=1.
    if n.type in('MIX','MIX_RGB') and n.blend_type=='MULTIPLY':
        A,B=(n.inputs['Color1'],n.inputs['Color2']) if n.type=='MIX_RGB' else [next(i for i in n.inputs if i.identifier==k) for k in('A_Color','B_Color')]
        if not A.is_linked and B.is_linked: A,B=B,A
        if not A.is_linked: return None
        F=n.inputs[0]; f=1 if F.is_linked else F.default_value
        if not B.is_linked: mul=tuple(1+(c-1)*f for c in tuple(B.default_value)[:3])
        elif B.links[0].from_node.type=='VERTEX_COLOR': vc=B.links[0].from_node.layer_name; vf=f
        n=A.links[0].from_node
    if n.type!='TEX_IMAGE' or not n.image or n.projection!='FLAT': return None
    if n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type not in('UVMAP','TEX_COORD'): return None
    im=n.image; nm=None; k=bs.inputs['Normal']
    if k.is_linked and k.links[0].from_node.type=='NORMAL_MAP':
        c=k.links[0].from_node.inputs['Color']
        if c.is_linked and c.links[0].from_node.type=='TEX_IMAGE' and c.links[0].from_node.projection=='FLAT': nm=c.links[0].from_node.image
    al=bs.inputs['Alpha'].is_linked; import re,hashlib
    key=re.sub('[^A-Za-z0-9]','',os.path.splitext(os.path.basename(im.filepath) or im.name)[0])[:28]+hashlib.md5((im.name+str(mul)).encode()).hexdigest()[:4]+('C' if al else '')
    _T[m.name]=dict(key=key,img=im.name,nrm=nm.name if nm else None,cut=al,mul=mul,vc=vc,vf=vf); return _T[m.name]
def _fam(m):
    if not m or not m.node_tree: return None
    ns=m.node_tree.nodes; im=_img(m); b=m.name.split('.')[0]
    if b=='Ground': return dict(g='Earth',kind=0,src='col')
    if b=='V_RoadEarth': return dict(g='Earth',kind=1,src='wde')
    if b=='PZ_Flag2': return dict(g='Pave',kind=0,src='pt')
    if b.endswith('_Pottery') and not im:
        rr=[_ramp(n) for n in ns if n.type=='VALTORGB']; r=next((r for r in rr if len(r)==3 and abs(r[0][0]-.3)<.01 and abs(r[1][0]-.55)<.01),None); q=next((r for r in rr if len(r)==3 and r[0][0]==0),None)
        if r and q: return dict(g='Fibre',kind=2,axis=0,ramp=[(0,r[1][1]),(1,r[1][1])],rand=q)
    has=lambda s: any(s in x for x in im)
    # 12/23 第二批 ------------------------------------------------
    if has('rough_plaster_broken') and 'Plaster' in b: return dict(g='Plaster',kind=0,ramp=[(0,(1,1,1)),(1,(1,1,1))])
    if m.name.startswith('QX_OldTile'): return None
    vo=[n for n in ns if n.type=='TEX_VORONOI']
    if len(vo)==3 and not im:   # 花崗岩類（路石、溪石、岸石、石階）：跟石板同一套，只差底色、青苔量
        r=next((r for r in (_ramp(n) for n in ns if n.type=='VALTORGB') if len(r)==2 and abs(r[0][0]-.32)<.01 and abs(r[1][0]-.68)<.01),None)
        if r and b!='PZ_Flag2':
            moss=max([n.inputs[1].default_value for n in ns if n.type=='MATH' and n.operation=='MULTIPLY' and not n.inputs[1].is_linked and any(l.to_node.type=='MATH' and l.to_node.operation=='ADD' and any(k.from_node.type=='TEX_NOISE' for i in l.to_node.inputs for k in i.links) for l in n.outputs[0].links) and abs(n.inputs[1].default_value-.12)>1e-4],default=0)
            hi,lo=r[1][1],r[0][1]; ps=next((n for n in ns if n.type=='BSDF_PRINCIPLED'),None); q=ps and ps.inputs['Base Color'].is_linked and ps.inputs['Base Color'].links[0].from_node
            if q and q.type=='MIX_RGB' and q.blend_type=='MULTIPLY' and not q.inputs['Color2'].is_linked: mu=tuple(q.inputs['Color2'].default_value)[:3]; hi=tuple(x*y for x,y in zip(hi,mu)); lo=tuple(x*y for x,y in zip(lo,mu))   # 12/23 最後那層暖色
            r=[(0,lo),(1,hi)]
            if b=='QP_Rubble': return dict(g='Rock',kind=1+min(max(moss,0),.2)*4,ramp=[(t,tuple(x*y*.75 for x,y in zip(hi,c))) for t,c in((0,(.62,.6,.58)),(.35,(.86,.82,.76)),(.7,(1.02,.97,.88)),(1,(1.12,1.02,.86)))],lo=lo)
            if b=='PZ_WallStone2': return dict(g='Rock',kind=1+min(max(moss,0),.2)*2,ramp=[(t,tuple(x*y for x,y in zip(hi,c))) for t,c in((0,(.62,.56,.47)),(.5,(.89,.81,.685)),(.85,(1.16,1.06,.9)),(1,(1.3,1.187,1.008)))],lo=lo)
            ex=any(n.type=='MIX' for n in ns); return dict(g='Rock',kind=(2 if ex else 1)+min(max(moss,0),.2)*4,ramp=[(0,r[1][1]),(1,r[1][1])],lo=r[0][1])
    if b=='QX_Pot': return dict(g='Fibre',kind=3,axis=0,aux='genz',ramp=[(0,(.14,.07,.03)),(1,(.14,.07,.03))])
    if b=='QX_Log' or b=='MS02_Log' and not im and any(n.type=='TEX_WAVE' for n in ns): return dict(g='Fibre',kind=5,axis=0,ramp=[(0,(.16,.11,.07)),(1,(.16,.11,.07))])
    if b=='PZ_Joint': return dict(g='Earth',kind=2,ramp=[(0,(.5,.5,.5)),(1,(.5,.5,.5))])
    if b=='ZN06_RidgeMud': return dict(g='Earth',kind=4,ramp=[(0,(.5,.5,.5)),(1,(.5,.5,.5))])
    if b=='ZN05_YardDirt': return dict(g='Earth',kind=3,ramp=[(0,(.5,.5,.5)),(1,(.5,.5,.5))])
    t=tex(m)
    if t: return dict(g='T_'+t['key'],kind=0,tex=t)
    if has('japanese_stone_wall') and not has('rough_plaster') and len(im)==3 and len(ns)<30:
        rr=[_ramp(n) for n in ns if n.type=='VALTORGB']; tv=next((r for r in rr if len(r)==3),None)
        if tv is None: return None
        kind=0
        if any(n.type=='MAP_RANGE' for n in ns): kind=3
        else:
            r2=next((r for r in rr if len(r)==2),None)
            if r2: kind=2 if r2[1][1][0]>.8 else 1
        return dict(g='Stone',kind=kind,ramp=tv)
    if has('old_planks_02') and len(im)==3 and len(ns)<14:
        mx=[n for n in ns if n.type=='MIX_RGB']
        if len(mx)!=1 or mx[0].inputs['Color2'].is_linked: return None
        c=tuple(mx[0].inputs['Color2'].default_value)[:3]; return dict(g='Planks',kind=0,ramp=[(0,c),(1,c)])
    if has('brown_mud_02') and len(im)==3 and len(ns)<16 and not any(n.type=='VERTEX_COLOR' for n in ns): return None
    if has('ceramic_roof_01') and len(im)==3 and len(ns)<24: return dict(g='CapTile',kind=0,ramp=[(0,(.75,.75,.75)),(1,(1.25,1.22,1.18))])
    if im: return None
    mp=[tuple(round(x,2) for x in n.inputs['Scale'].default_value) for n in ns if n.type=='MAPPING']
    for s in mp:
        if sorted(s)==[1.6,38.0,38.0]:
            rr=[_ramp(n) for n in ns if n.type=='VALTORGB']; r=next((r for r in rr if len(r)==3 and abs(r[0][0]-.36)<.01),None)
            if not r: return None
            c=r[1][1]
            if m.name.startswith('BargeOld'):
                mx=max(c); c=tuple((mx+(x-mx)*.62)*.58 for x in c); c=tuple(x*.85+y*.15 for x,y in zip(c,(.13,.12,.105)))
            return dict(g='Fibre',kind=0,axis=s.index(1.6),ramp=[(0,c),(1,c)])
    if (60.0,2.5,60.0) in mp: return dict(g='Fibre',kind=1,axis=1,ramp=[(0,(.3,.22,.11)),(1,(.3,.22,.11))])
    return None
def fam(m):
    if m is None: return None
    k=m.name
    if k not in _C: _C[k]=_fam(m)
    return _C[k]
