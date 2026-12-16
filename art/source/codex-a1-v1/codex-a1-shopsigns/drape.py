import bpy,math,json,sys
from math import sin,cos,pi
from pathlib import Path
from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.gravity=(.48,-.95,-9.81)
def simulate(k,w,h,n,m):
    flag=k=='LF06a'
    verts=[];faces=[]
    for j in range(m+1):
        v=j/m
        for i in range(n+1):
            u=i/n;a=u-.5;z=-h*v
            y=w*(.043*sin(5.2*pi*u+v*3.8+.53*sin(v*8+u*5))+.014*sin(11*pi*u-v*6.5)+.006*sin(21*pi*u+v*4))*(.26+.74*min(1,v*10))
            verts.append((w*a*(.919+.057*v),y,z-.012*sin(pi*u*4)**2*math.exp(-v*5)))
            if i*j:
                b=j*(n+1)+i;faces.append((b-n-2,b-1,b,b-n-1))
    me=bpy.data.meshes.new(k);me.from_pydata(verts,[],faces);o=bpy.data.objects.new(k,me);s.collection.objects.link(o)
    g=o.vertex_groups.new(name='Tabs');g.add([0,n//4,n//2,n*3//4,n],1,'REPLACE')
    mod=o.modifiers.new('Hanging linen','CLOTH');c=mod.settings
    c.quality=7;c.mass=.22;c.tension_stiffness=42;c.compression_stiffness=38;c.shear_stiffness=18;c.bending_stiffness=.19;c.vertex_group_mass=g.name
    s.frame_set(1)
    for i in range(1,18):
        s.frame_set(i);dg=bpy.context.evaluated_depsgraph_get();dg.update()
    obj=o.evaluated_get(dg);mesh=obj.to_mesh()
    pts=[list(v.co) for v in mesh.vertices]
    print(k,len(pts),min(z for x,y,z in pts),min(y for x,y,z in pts),max(y for x,y,z in pts))
    Path('work/'+k+'.json').write_text(json.dumps([n,m,pts]))
    obj.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True)
simulate('LF06a',.6,1.6,24,59)
simulate('LF06b',.4,1.2,24,65)

