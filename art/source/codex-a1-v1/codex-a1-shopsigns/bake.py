import bpy,os,sys,numpy as np
from pathlib import Path
root=Path.cwd()
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'ref'))
import ct_mats as ct
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.get_devices()
for d in p.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU' if any(d.use for d in p.devices) else 'CPU'
s.cycles.samples=1
s.render.bake.margin=0
bpy.ops.mesh.primitive_plane_add(size=1)
o=bpy.context.object
work=root/'work'
def bake(mat,label,src,cs='Non-Color',mode='EMIT',folder=work):
    o.data.materials.clear();o.data.materials.append(mat)
    N,L,B=ct.nodes(mat);out=next(n for n in N if n.type=='OUTPUT_MATERIAL')
    if mode=='EMIT':
        e=N.new('ShaderNodeEmission');L.new(src,e.inputs[0]);L.new(e.outputs[0],out.inputs[0])
    else:L.new(B.outputs[0],out.inputs[0])
    im=bpy.data.images.new(label,2048,2048,alpha=False);im.colorspace_settings.name=cs
    t=N.new('ShaderNodeTexImage');t.image=im;N.active=t
    bpy.ops.object.bake(type=mode)
    im.file_format='PNG';im.filepath_raw=str(folder/(label+'.png'));im.save()
    N.remove(t);bpy.data.images.remove(im)
    print('BAKED',label,flush=True)
def wood():
    ct.TEX=r'D:\chengtian\4-素材與快取\polyhaven-village'
    orig=ct.tex_img
    ct.tex_img=lambda N,file,cs:orig(N,file.replace('_1k.jpg','_2k.png'),cs)
    m=ct.old_wood('Sun seasoned plank','Y',ct.WOOD_GREY,.9)
    N,L,B=ct.nodes(m)
    col,rough,norm=ct.scan(N,L,'old_planks_02',1.0)
    for n in N:
        if n.type=='MAPPING' and n.inputs['Scale'].default_value[0]==1:n.inputs['Location'].default_value=(.5,.5,0)
    c=ct.mix(N,L,.32,col,B.inputs['Base Color'].links[0].from_socket)
    bake(m,'plank',c,'sRGB')
def final(k):
    m=bpy.data.materials.new(k);N,L,B=ct.nodes(m)
    def im(suf,cs='Non-Color'):
        t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(work/(k+suf+'.png')));t.image.colorspace_settings.name=cs;t.interpolation='Closest';return t.outputs[0]
    folder=root/'out'/'textures'
    bake(m,k+'_BaseColor',im('C','sRGB'),'sRGB',folder=folder)
    bake(m,k+'_ORM',im('O'),folder=folder)
    n=N.new('ShaderNodeNormalMap');L.new(im('N'),n.inputs['Color']);L.new(n.outputs[0],B.inputs['Normal'])
    bake(m,k+'_Normal',None,mode='NORMAL',folder=folder)
for k in sys.argv[sys.argv.index('--')+1:]:
    if k=='wood':wood()
    else:final(k)

