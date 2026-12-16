import bpy,sys,os,math
import numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
root=Path.cwd()
sys.path.insert(0,str(root/'ref'))
import ct_mats as ct
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=2
sc.render.bake.margin=0
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
# Grain is aligned with V on all 16 material strips
palette=[
('bark',(.114,.063,.034)),('bamboo',(.39,.285,.106)),('splint',(.49,.301,.125)),('cord',(.395,.238,.096)),
('straw',(.475,.285,.093)),('palm',(.255,.137,.046)),('plait',(.34,.179,.068)),('willow',(.285,.151,.054)),
('indigo',(.041,.079,.14)),('binding',(.023,.047,.077)),('cloud',(.104,.138,.159)),('coal',(.073,.098,.104)),
('madder',(.344,.094,.058)),('linen',(.528,.388,.232)),('sage',(.122,.184,.154)),('earth',(.178,.088,.049))]
vs=[];fs=[];uvs=[];mats=[]
for ix,(tag,col) in enumerate(palette):
    i=ix%4;j=ix//4
    if ix<3:
        m=ct.old_wood(tag,axis='Z',cols=[tuple(v*k for v in col) for k in (.34,1,1.65)],crack=[1,.36,.45][ix])
    else: m=bpy.data.materials.new(tag)
    N,L,B=ct.nodes(m)
    def op(kind,a,b=None):return ct.mth(N,L,kind,a,b)
    def mul(a,b):return op('MULTIPLY',a,b)
    def add(a,b):return op('ADD',a,b)
    def mix(t,a,b,mode='MIX'):return ct.mix(N,L,t,a,b,mode)
    def tint(a,t):return mix(1,a,t,'MULTIPLY')
    def nz(f,g=0,d=4):return ct.nz(N,L,1,d,.64,(f,f,g or f))
    def shade(src,l,h,k=.5):return ct.ramp(N,L,src,[(.29,(l,)*3),(k,(1.,)*3),(.7,(h,)*3)])
    p=N.new('ShaderNodeSeparateXYZ');L.new(N.new('ShaderNodeTexCoord').outputs['Object'],p.inputs[0])
    u=p.outputs[0];v=p.outputs[2]
    def wave(x,n):return op('SINE',mul(x,n*math.tau))
    if ix<3:
        base=B.inputs['Base Color'].links[0].from_socket
        h=nz([115,155,115][ix],7)
        if ix==0:
            h=add(mul(h,.44),mul(nz(61,6),.56))
            h=ct.mask(N,L,h,.31,.62)
        base=tint(base,shade(h,.39 if ix==0 else .69,1.3))
        if ix==1:base=mix(mul(.64,ct.mask(N,L,nz(53,27),.607,.7)),base,(.045,.025,.006))
        power=[.003,.00055,.00075][ix]
    elif ix in (3,4,5):
        h=nz(215,6,3)
        if ix==3:
            h=add(mul(.18,wave(add(u,mul(.87,v)),44)),mul(nz(210,44),1.0))
        base=tint(col,shade(h,.32,1.53))
        base=tint(base,shade(nz(33,3),.56,1.45))
        power=.0014
    elif ix in (6,7):
        # Twilled split bamboo, raised alternating strips
        x=add(u,mul(.004,nz(10)))
        y=add(v,mul(.004,nz(11)))
        a=wave(x,41 if ix==6 else 14);b=wave(y,47 if ix==6 else 23)
        h=add(.49,mul(.29,mul(a,b)))
        h=add(h,mul(.065,add(wave(x,164 if ix==6 else 56),wave(y,188 if ix==6 else 92))))
        base=tint(col,shade(h,.57,1.32))
        base=tint(base,shade(nz(174,13),.66,1.4))
        power=.00095
    else:
        x=add(u,mul(.002,nz(11)));y=add(v,mul(.002,nz(14)))
        grain=add(mul(.53,nz(287,32,2)),mul(.47,nz(32,278,2)))
        h=add(grain,mul(.032,add(wave(x,173),wave(y,182))))
        base=tint(col,shade(h,.60,1.32))
        base=tint(base,shade(nz(6,7,6),.47,1.46))
        base=tint(base,shade(nz(42,37),.76,1.19))
        base=mix(mul(.38,ct.mask(N,L,nz(23,45),.59,.717)),base,(.06,.034,.015))
        power=.00047
    L.new(base,B.inputs['Base Color'])
    L.new(ct.bump(N,L,h,.72,power),B.inputs['Normal'])
    out=next(n for n in N if n.type=='OUTPUT_MATERIAL')
    emit=N.new('ShaderNodeEmission')
    comb=N.new('ShaderNodeCombineXYZ')
    L.new(h,comb.inputs[0]);L.new(add(.605 if ix in (1,2,6,7) else .716,mul(.279,nz(36,65))),comb.inputs[1])
    target=N.new('ShaderNodeTexImage')
    mats.append((m,target,base,comb.outputs[0],out,emit,B))
    off=len(vs)
    for x,z in [(0,0),(1,0),(1,1),(0,1)]:
        vs.append(((i+x)*.5,0,(j+z)*.5));uvs.append(((i+x)/4,(j+z)/4))
    fs.append([off+k for k in range(4)])
me=bpy.data.meshes.new('Loom')
me.from_pydata(vs,[],fs)
uv=me.uv_layers.new()
uv.data.foreach_set('uv',np.array(uvs,'f').ravel())
for i,row in enumerate(mats):me.materials.append(row[0]);me.polygons[i].material_index=i
o=bpy.data.objects.new('Loom',me);sc.collection.objects.link(o)
o.select_set(True);bpy.context.view_layer.objects.active=o
for mode in ('BaseColor','Normal','ORM'):
    im=bpy.data.images.new(mode,2048,2048,alpha=False)
    im.colorspace_settings.name='sRGB' if mode=='BaseColor' else 'Non-Color'
    for m,t,c,hr,out,emit,B in mats:
        N,L=m.node_tree.nodes,m.node_tree.links
        t.image=im;N.active=t
        L.new(c if mode=='BaseColor' else hr,emit.inputs[0])
        L.new(B.outputs[0] if mode=='Normal' else emit.outputs[0],out.inputs['Surface'])
    assert 'FINISHED' in bpy.ops.object.bake(type='NORMAL' if mode=='Normal' else 'EMIT')
    if mode=='ORM':
        rgba=np.empty(2048*2048*4,'f');im.pixels.foreach_get(rgba)
        img=rgba.reshape(2048,2048,4);h=img[:,:,0].copy()
        # Local ambient visibility from multi-direction horizon slopes of relief map
        ao=np.zeros_like(h)
        for dx,dy in [(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1),(0,-1),(1,-1)]:
            rise=np.zeros_like(h)
            for r in [1,2,4,8]:
                rise=np.maximum(rise,(np.roll(h,(dx*r,dy*r),(0,1))-h)*(2.35/(r*math.hypot(dx,dy))))
            ao+=rise/np.sqrt(1+rise**2)
        img[:,:,0]=1-ao/8;img[:,:,2]=0;im.pixels.foreach_set(rgba);im.update()
    im.filepath_raw=str(root/'out'/('QC01_'+mode+'.png'));im.file_format='PNG';im.save()
    print('BAKED',mode,flush=True)

