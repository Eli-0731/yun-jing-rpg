import bpy, sys, os, math, pickle
import numpy as np
from math import pi,cos,sin,sqrt,exp
from mathutils import Vector
sys.dont_write_bytecode=True
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.fps=30
soft='v006' in sys.argv
output='work/drape_v006.bin' if soft else 'work/drape.bin'
last_frame=150 if soft else 80
H=1.865
S.gravity.z=-9.81
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.027,depth=17,rotation=(0,pi/2,0),location=(6,0,H))
bar=bpy.context.object
bar.modifiers.new('Moso | contact','COLLISION')
bar.collision.thickness_outer=.002
bar.collision.cloth_friction=35
def sat(x):return min(max(x,0),1)
def arch(j):
    return [(0,.032),(.0226,.0226),(.032,0),(.035,-.023)][j] if j<4 else (.039,-.023-.029*(j-3))
allcloth={}
def start(key):
    global v,f,idx,merge,weights,name
    v=[];f=[];idx={};merge={};weights=[];name=key
def vert(s,i,j,x,y,z,w=0):
    p=(x,y,H+z)
    key=tuple(round(a,7) for a in p)
    if key not in merge:
        merge[key]=len(v);v.append(p);weights.append(w)
    idx[s,i,j]=merge[key]
def mesh(rows,cols,side,skip=lambda i,j:False):
    for j in rows:
        for i in cols:
            if skip(i,j):continue
            q=[(side,i,j),(side,i,j+1),(side,i+1,j+1),(side,i+1,j)]
            if not all(t in idx for t in q):continue
            face=list(dict.fromkeys(idx[t] for t in q))
            if len(face)>2:f.append(face if side==-1 else face[::-1])
def finish():
    m=bpy.data.meshes.new(name)
    m.from_pydata(v,[],f);m.update()
    ob=bpy.data.objects.new(name,m);S.collection.objects.link(ob);ob.location.x=len(allcloth)*1.52
    g=ob.vertex_groups.new(name='Shoulder grip')
    for k,w in enumerate(weights):
        if w:g.add([k],w,'REPLACE')
    mod=ob.modifiers.new('Cotton settle','CLOTH');cs=mod.settings;col=mod.collision_settings
    cs.quality=7;cs.mass=.155;cs.tension_stiffness=32;cs.compression_stiffness=30;cs.shear_stiffness=20;cs.bending_stiffness=.15 if soft else .55
    cs.air_damping=4;cs.vertex_group_mass=g.name
    cs.tension_damping=12;cs.compression_damping=12;cs.shear_damping=9;cs.bending_damping=1.5
    col.use_collision=True;col.distance_min=.0015;col.collision_quality=4;col.use_self_collision=True;col.self_distance_min=.004
    cs.time_scale=.65;cs.keyframe_insert(data_path='time_scale',frame=1);cs.keyframe_insert(data_path='time_scale',frame=66 if soft else 32)
    cs.time_scale=.055;cs.keyframe_insert(data_path='time_scale',frame=130 if soft else 72)
    mod.point_cache.frame_end=last_frame+10
    allcloth[name]=(ob,np.array(v),f,idx)
def shirt(name,phase,width,length):
    start(name)
    for s in [-1,1]:
        for j in range(24):
            a,b=arch(j);t=j/23;d=sat((j-2)/8)
            for i in range(-16,17):
                k=abs(i);sign=1 if i>=0 else -1
                if j>9 and k>9:continue
                if s==-1 and j<8 and k<4-j//2:continue
                u=k
                if s==-1 and j<8 and j%2 and k==4-j//2:u-=.5
                x=sign*(min(u,9)*.0285+max(u-9,0)*.0305)*width
                if j>9:x*=1-.102*((j-9)/14)**.65
                x+=.011*t*sin(phase+5*t)+.005*d*sin(i*.92+3*t+phase)+sign*.012*sat((k-13)/3)*d*sin(j*.72+phase)
                z=b*(1+(length-1)*d)
                z+=d*(.012*sin(i*.67+phase+2*t)+.006*sin(i*1.54-3*t)+.012*(i/16)+.014*sat((k-9)/7))
                # Round the underarm and give the cuff a slack lower edge
                if k>9:z+=.026*sat((k-9)/5)*d
                if j>9:z+=.012*sat((k-6)/3)*sat((j-18)/5)
                r=a+.014*sin(d*pi*.92)
                if k>=9 and j<=9:r=[0,.0226,.032,.044,.052,.057,.055,.046,.029,0][j]*(1+.1*sin(i*1.6)*d)
                elif j>=7:r*=sqrt(max(0,1-(k/9)**7*sat((j-6)/3)))
                if k==8 and j==9:r=.025
                folds=.024*sin(.99*i+phase+.7*sin(t*5+i*.3))+.009*sin(1.78*i+2*t)+.007*cos(.48*i+6*t+phase)
                y=s*r+d*(folds*(.48+.52*d)+.012*sin(4*t+phase)+.012*i/16)
                if j>9:y+=.007*s*sin(i*1.6+t*6+phase)*sin(pi*k/9)
                if soft:
                    # Slack at the sleeve bottom, long folds originating beneath the shoulders.
                    z-=.040*sat((k-8)/7)*d**1.65
                    y+=d*sat((9-k)/2)*(.028*sin(1.37*i+phase+.42*sin(4*t+i*.22))-folds*.78)
                vert(s,i,j,x,y,z,1 if j==0 and (k>=4 or k==0) else 0)
        mesh(range(23),range(-16,16),s,lambda i,j:s==-1 and j<8 and -4+j//2<=i<4-j//2)
        if s==-1:
            for j in [1,3,5,7]:
                k=4-j//2
                for l in [-1,1]:
                    q=[idx[s,l*k,j],idx[s,l*(k-1),j+1],idx[s,l*k,j+1]]
                    f.append(q if l==1 else q[::-1])
    finish()
shirt('river',.1,1,1)
shirt('loess',2.4,.955,.913)
def flat(name,n,m,width,height,phase):
    start(name)
    for s in [-1,1]:
        end=m if s==-1 else m-3
        for j in range(end+1):
            a,b=arch(j);d=sat((j-2)/7);t=j/m
            for i in range(n+1):
                u=i/n;x=width*(u-.5)
                wav=sin(x*34+phase+sin(4*t+x*7)*.72)+.46*sin(62*x-3*t+phase)+.2*cos(90*x+t)
                y=s*(min(a,.034)-d*.009)+d*(wav*.024+.021*cos(t*4+phase+x*5))
                z=b if j<=3 else -.023-height*(j-3)/(m-3)
                z+=d*(.015*sin(x*24+phase+t*3)+.014*wav+.032*(u-.5)*sin(phase)+.028*(u-.5)**2)
                if soft:
                    z=(b if j<=3 else -.023-height*(j-3)/(m-3))+d*(.003*sin(9*u+phase)+.002*cos(4*u))
                x+=d*(.012*sin(phase+t*5+u*4)-.038*(u-.5)*t)
                vert(s,i,j,x,y,z,1 if j==0 and i%3==0 else 0)
        mesh(range(end),range(n),s)
    finish()
flat('quilt',44,39,1.51,1.23,1.3)
flat('tea',9,21,.212,.554,2)
flat('flax',17,27,.473,.776,4.5)
flat('madder',14,24,.386,.672,1.1)
def trousers():
    start('coal')
    for s in [-1,1]:
        for j in range(35):
            a,b=arch(j);d=sat((j-2)/7);t=j/34
            for i in range(-10,11):
                if j>12 and i==0:continue
                k=abs(i);l=1 if i>=0 else -1
                u=sat((j-11)/23)**.45
                x=i*.026+l*u*(.032-(k-1)*.008)+d*.008*cos(t*8+i*.7)
                z=b+d*(.01*sin(1.27*i+t*4)+.005*cos(.55*i-t*6)+.012*i/10)
                if k==0 and j>=10:z+=.029*(j-9)/3
                r=a*(1+.26*d)*sqrt(max(0,1-(k/10)**10))
                if j<5:r=a*(1-.4*sat((j-2)/2)*(k/10)**10)
                if j>=12:r=.049*sqrt(max(0,1-((k-5.5)/4.5)**4)) if k else 0
                y=s*r+d*(.015*sin(i*1.22+t*3)+.014*sin(i*.83-t*5)+.018*cos(7*t+i*.12))
                vert(s,i,j,x,y,z,1 if j==0 and i%2==0 else 0)
        mesh(range(34),range(-10,10),s)
    finish()
trousers()
def sock(name,phase):
    start(name)
    for s in [-1,1]:
        for j in range(21):
            a,b=arch(j);d=sat((j-2)/5);p=sat((j-14)/6)
            for i in range(7):
                u=i/6;ang=1.42*p
                x=(u-.5)*.129*cos(ang)+.09*(1-cos(ang))+.063*p+.009*sin(j*.35+phase)*d
                z=b if j<=3 else -.023-.024*(min(j,14)-3)-.1*sin(ang)+(u-.5)*.115*sin(ang)
                if j==20:x-=.022*(2*u-1)**2
                y=s*(.032-d*.012)*sqrt(max(0,1-(2*u-1)**4))+.009*d*sin(i+j*.23+phase)
                if j<5:y=s*a*(1-.45*sat((j-2)/2)*(2*u-1)**4)
                if j==0 or j==20:y=0 if j==0 else .009*d*sin(i+j*.23+phase)
                vert(s,i,j,x,y,z,1 if j==0 else 0)
        mesh(range(20),range(6),s)
    finish()
sock('left',1);sock('right',3)
print('COTTON',[(k,len(o.data.vertices)) for k,(o,*_) in allcloth.items()],flush=True)
prev={};result={}
for frame in range(1,last_frame+1):
    S.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get()
    move=[]
    for key,(o,v,f,ids) in allcloth.items():
        a=np.array([x.co[:] for x in o.evaluated_get(dg).data.vertices])
        if key in prev:move.append(round(float(np.linalg.norm(a-prev[key],axis=1).mean()*1000),3))
        prev[key]=a;result[key]=(v,a,f,ids)
    if frame%10==0:
        print(frame,'mean displacement mm',move,flush=True)
        with open(output,'wb') as h:pickle.dump(result,h)
        if not soft and frame>=70 and max(move)<.24:break
for k,(v,a,f,ids) in result.items():print(k,'drop, bounds',np.round((v-a).mean(axis=0),4),a.min(0),a.max(0),flush=True)

