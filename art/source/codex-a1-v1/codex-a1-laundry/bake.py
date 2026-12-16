import bpy,sys,os
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.abspath('ref'))
import ct_mats as c
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.engine='CYCLES';S.cycles.samples=2;S.render.bake.margin=8
def base(name):
    m=bpy.data.materials.new(name)
    return m,*c.nodes(m)
def bake(tag,m,w,h,nx,ny,axis):
    me=bpy.data.meshes.new(tag)
    me.from_pydata([(x*w,0,z*h) if axis=='Z' else (x*w,z*h,0) for x,z in [(0,0),(1,0),(1,1),(0,1)]],[],[(0,1,2,3)])
    ob=bpy.data.objects.new(tag,me);S.collection.objects.link(ob)
    uv=me.uv_layers.new()
    for l,xy in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):l.uv=xy
    me.materials.append(m);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    N,L,B=c.nodes(m)
    output=next(i for i in N if i.type=='OUTPUT_MATERIAL')
    emit=N.new('ShaderNodeEmission');L.new(B.inputs['Base Color'].links[0].from_socket,emit.inputs[0])
    for mode in ['EMIT','NORMAL']:
        img=bpy.data.images.new(tag+mode,width=nx,height=ny,alpha=False)
        if mode=='NORMAL':img.colorspace_settings.name='Non-Color'
        img.filepath_raw=os.path.abspath('work/'+tag+mode+'.png');img.file_format='PNG'
        target=N.new('ShaderNodeTexImage');target.image=img;N.active=target
        L.new(emit.outputs[0] if mode=='EMIT' else B.outputs[0],output.inputs[0])
        print('baking',img.name,flush=True)
        bpy.ops.object.bake(type=mode,use_clear=True);img.save()
        N.remove(target)
    bpy.data.objects.remove(ob,do_unlink=True)
m,N,L,B=base('Cotton')
warp=c.nz(N,L,1,3,.61,(590,48,1));weft=c.nz(N,L,1,3,.63,(45,720,1))
nap=c.nz(N,L,920,2,.62);blotch=c.nz(N,L,10,5,.65)
slub=c.mix(N,L,.48,warp,weft)
yarn=c.mix(N,L,.32,slub,nap)
tone=c.mix(N,L,.27,yarn,blotch)
color=c.ramp(N,L,tone,[(.31,(.19,.18,.17)),(.46,(.51,.50,.48)),(.54,(.76,.75,.73)),(.67,(1,1,.98))])
L.new(color,B.inputs['Base Color']);L.new(c.bump(N,L,yarn,.73,.0013),B.inputs['Normal'])
bake('Homespun',m,.54,.54,1024,1024,'X')
m=c.old_wood('Forked ash','Z',[(.062,.043,.030),(.184,.14,.099),(.405,.344,.249)],.96)
N,L,B=c.nodes(m);z=c.obj_z(N,L);g=c.nz(N,L,22,6,.7)
mud=c.mask(N,L,c.mth(N,L,'ADD',z,c.mth(N,L,'MULTIPLY',g,.16)),.15,.34)
col=c.mix(N,L,mud,c.ramp(N,L,g,[(.32,(.03,.018,.013)),(.67,(.131,.076,.038))]),B.inputs['Base Color'].links[0].from_socket)
L.new(col,B.inputs['Base Color'])
bake('Weathered',m,.48,2.24,512,2048,'Z')
m,N,L,B=base('Bamboo')
n=c.nz(N,L,1,5,.66,(3,86,1));stain=c.nz(N,L,39,7,.66);n2=c.nz(N,L,6)
v=c.mix(N,L,.52,n,n2)
col=c.ramp(N,L,v,[(.30,(.146,.095,.051)),(.5,(.45,.347,.183)),(.68,(.68,.559,.348))])
col=c.mix(N,L,c.mask(N,L,stain,.58,.686),col,(.083,.054,.021))
L.new(col,B.inputs['Base Color']);L.new(c.bump(N,L,n,.55,.0015),B.inputs['Normal'])
bake('Moso',m,1.68,.22,2048,256,'X')
print('DONE')
