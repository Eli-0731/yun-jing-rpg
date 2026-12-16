import sys,os,math,random,json,struct,bpy,bmesh
from math import *
from mathutils import Vector as V, Matrix
import numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
root=Path.cwd();out=root/'out';wk=root/'work'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC';sc.render.engine='CYCLES'
bpy.context.preferences.filepaths.save_version=0
sc.render.fps=30
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1));O=V((0,0,0))
R=random.uniform;pick=random.choice
def rad(a):return X*sin(a)-Y*cos(a)
def side(a):return X*cos(a)+Y*sin(a)
def seq(n):return [i/n for i in range(n+1)]
def mix(a,b,t):return a*(1-t)+b*t
def clamp(x):return max(0,min(x,1))
def interp(ls,t):
    i=min(len(ls)-2,int(clamp(t)*(len(ls)-1)))
    return mix(ls[i],ls[i+1],clamp(t)*(len(ls)-1)-i)
def makeMat():
    m=bpy.data.materials.new('M_QC01_Field');N=m.node_tree.nodes;L=m.node_tree.links
    B=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    B.location=(430,250);next(n for n in N if n.type=='OUTPUT_MATERIAL').location=(790,250)
    def tex(name,y):
        t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(out/('QC01_'+name+'.png')))
        if name!='BaseColor':t.image.colorspace_settings.name='Non-Color'
        t.location=(-670,y);return t.outputs[0]
    vc=N.new('ShaderNodeVertexColor');vc.layer_name='Patina';vc.location=(-630,640)
    mult=N.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=1;mult.location=(-190,470)
    L.new(tex('BaseColor',410),mult.inputs[1]);L.new(vc.outputs[0],mult.inputs[2]);L.new(mult.outputs[0],B.inputs['Base Color'])
    nm=N.new('ShaderNodeNormalMap');nm.location=(-80,-286);nm.inputs[0].default_value=.85
    L.new(tex('Normal',-240),nm.inputs[1]);L.new(nm.outputs[0],B.inputs['Normal'])
    sep=N.new('ShaderNodeSeparateColor');sep.location=(-260,60)
    L.new(tex('ORM',76),sep.inputs[0]);L.new(sep.outputs[1],B.inputs['Roughness']);L.new(sep.outputs[2],B.inputs['Metallic'])
    ng=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    ng.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    occ=N.new('ShaderNodeGroup');occ.node_tree=ng;occ.location=(20,110);L.new(sep.outputs[0],occ.inputs[0])
    return m
mat=makeMat()
def reset():
    global vs,fs,uvs,cs,sm,part,sections
    vs=[];fs=[];uvs=[];cs=[];sm=[];sections={}
def mark(label):sections[label]=sum(len(f)-2 for f in fs)
def face(ids,k,uv,tint=1,smooth=True):
    fs.append(ids);sm.append(smooth)
    for idx,(a,b) in zip(ids,uv):
        uvs.append(((k%4+.023+.954*a)*.25,(k//4+.023+.954*b)*.25))
        s=tint(a,b) if callable(tint) else tint
        cs.append((s,s,s,1) if type(s) in (float,int) else (*s,1))
def grid(rows,k,wrap=False,tint=1,window=(0,0,1,1),skip=None,smooth=True,rev=False,cap=False):
    n=len(rows[0]);m=len(rows)-1;w=n if wrap else n-1
    inds=[]
    for row in rows:
        inds.append(list(range(len(vs),len(vs)+n)));vs.extend(row)
    x,y,a,b=window
    for j in range(m):
        for i in range(w):
            if skip and skip(i,j):continue
            q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            if rev:q.reverse()
            face([inds[l][r%n] for r,l in q],k,[(x+a*r/w,y+b*l/m) for r,l in q],tint,smooth)
    if cap:
        for row in (0,m):
            ids=inds[row][::(-1 if row==0 else 1)]
            for i in range(1,n-1):
                face([ids[r] for r in (0,i,i+1)],k,[(.5+.31*cos(tau*r/n),.5+.31*sin(tau*r/n)) for r in (0,i,i+1)],tint,False)
    return inds
def win(w=.12,h=.63):
    return R(.002,1-w),R(.002,1-h),w,h
def tube(path,r,k=3,n=6,tint=1,cap=True,rough=0,window=None,loop=False):
    path=list(map(V,path));rows=[];last=None
    for j,p in enumerate(path):
        d=(path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
        if last==None:last=(X if abs(d.x)<.83 else Y)
        a=(last-d*last.dot(d)).normalized();last=a;b=d.cross(a)
        rr=r[j] if type(r) in (tuple,list) else r
        rows.append([p+rr*(a*cos(tau*i/n)+b*sin(tau*i/n))*(1+rough*(sin(i*19+j*.57)+.35*sin(j*3.8+i*5))) for i in range(n)])
    return grid(rows,k,True,tint,window or win(.28,.86),cap=cap)
def hoop(o,a,b,r,k=3,n=20,s=4,tint=1,tilt=0,phase=0):
    path=[o+a*cos(t*tau)+b*sin(t*tau)+Z*tilt*sin(t*tau+phase) for t in seq(n)]
    tube(path,r,k,s,tint,False,window=win(.09,.99))
def blade(path,width,vec,k,tint,w=.037,twist=0):
    rows=[];vec=vec.normalized()
    for i,p in enumerate(path):
        t=i/(len(path)-1)
        d=(path[min(len(path)-1,i+1)]-path[max(0,i-1)]).normalized()
        off=(vec*cos(twist*t)+d.cross(vec)*sin(twist*t))*width*.5*interp([.77,1,.85,.14],t)
        rows.append([p-off,p+off])
    grid(rows,k,False,tint,win(w,R(.42,.96)))
def blob(p,rx,ry,rz,k,tint,n=12,m=6):
    grid([[p+V((rx*sin(i*tau/n)*sin(t),-ry*cos(i*tau/n)*sin(t),-rz*cos(t))) for i in range(n)] for t in [.13+u*(pi-.26) for u in seq(m)]],k,True,tint,cap=True)
def shell(rows,k,wrap,tint=1,skip=None,thick=.003,window=(0,0,1,1),rev=False):
    # Fold a narrow return along every exposed edge of the tailored panel
    start=len(fs);ids=grid(rows,k,wrap,tint,window,skip,rev=rev)
    edges={};nn={}
    for f in fs[start:]:
        no=(vs[f[1]]-vs[f[0]]).cross(vs[f[2]]-vs[f[0]]).normalized()
        for i,a in enumerate(f):
            b=f[(i+1)%len(f)];nn[a]=nn.get(a,O)+no
            if (b,a) in edges:del edges[(b,a)]
            else:edges[(a,b)]=1
    inside={}
    for a,b in edges:
        for q in (a,b):
            if q not in inside:
                inside[q]=len(vs);vs.append(vs[q]-nn[q].normalized()*thick)
        face([b,a,inside[a],inside[b]],k,[(.22,.2),(.27,.2),(.27,.211),(.22,.211)],.64,False)
def cloth(rows,wrap,pin,frames=18,force=1.45,holes=None):
    n=len(rows[0]);m=len(rows)-1;F=[]
    for j in range(m):
        for i in range(n if wrap else n-1):
            if holes and holes(i,j):continue
            a=j*n+i;b=j*n+(i+1)%n;F.append((a,b,b+n,a+n))
    me=bpy.data.meshes.new('cut');me.from_pydata(sum(rows,[]),[],F);me.update()
    o=bpy.data.objects.new('Drape',me);sc.collection.objects.link(o)
    g=o.vertex_groups.new(name='Pins')
    for j in range(m+1):
        for i in range(n):
            val=pin(i,j)
            if val:g.add([j*n+i],val,'REPLACE')
    sc.gravity=(force,.32,-9.81);sc.frame_set(1)
    md=o.modifiers.new('Hang','CLOTH')
    s=md.settings;s.quality=7;s.mass=.22;s.vertex_group_mass=g.name;s.pin_stiffness=1
    s.tension_stiffness=29;s.compression_stiffness=26;s.shear_stiffness=16;s.bending_stiffness=.34
    s.air_damping=3;s.time_scale=.65;md.collision_settings.use_collision=False
    for fr in range(1,frames+1):
        sc.frame_set(fr);dg=bpy.context.evaluated_depsgraph_get();eo=o.evaluated_get(dg)
    pp=[v.co.copy() for v in eo.data.vertices]
    delta=max((p-q).length for p,q in zip(pp,sum(rows,[])))
    print('cloth',n,m,frames,round(delta,4),flush=True)
    bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(me)
    sc.frame_set(1);sc.gravity=(0,0,-9.81)
    return [pp[j*n:(j+1)*n] for j in range(m+1)]

def frame():
    path=[V((.011*sin(t*6),.008*sin(t*9),1.49*t)) for t in seq(13)]
    tube(path,[.043-.012*t+.004*sin(t*17) for t in seq(13)],0,10,.74,rough=.12,window=(0,0,1,1))
    for z,a in [(.24,1.2),(.446,3.98),(.16,4.2)]:
        p=interp(path,z/1.49)
        tube([p,p+rad(a)*.046+Z*.035,p+rad(a)*.062+Z*.065],[.021,.014,.009],0,6,.73,rough=.15)
    tube([arm(x) for x in [-.782+1.564*t for t in seq(17)]],[.021+.009*sin(pi*t)+.002*sin(23*t) for t in seq(17)],0,8,.78,rough=.103,window=(0,0,1,1))
    for s in (-1,1):
        p=arm(.72*s);tube([p,p+V((.035*s,.022,.042)),p+V((.061*s,.031,.064))],[.015,.008,.004],0,5,.8)
    mark('cross')
def arm(x):return V((x,.008*sin(x*11),1.244+x*slope+.012*sin(7*x+.4)))
def head():
    def skull(a,t):
        r=interp([.062,.081,.114,.129,.125,.085,.049],t)*(1+.028*sin(7*a+t*3))
        return V((r*sin(a)+.008*t,-r*.91*cos(a)-.013,1.272+t*.308))
    grid([[skull(i*tau/24,t) for i in range(24)] for t in seq(7)],4,True,.56,cap=True)
    for i in range(113 if not B else 89):
        a=(i+R(-.35,.35))*tau/(113 if not B else 89)
        w=R(.004,.016);d=R(.0007,.012);lean=R(-.25,.32)
        path=[skull(a+lean*(t-.48),t)+rad(a)*d*sin(t*pi) for t in seq(5)]
        if i%4==0:path[0]+=rad(a)*R(.027,.064)-Z*R(.018,.069)
        if C and i%4==1:path[-1]+=rad(a)*R(.075,.186)+Z*R(.027,.11)
        if i%7==1:path[3]+=rad(a)*.012+side(a)*.01
        blade(path,w,side(a),4,R(.26,.97),.035,R(-.65,.65))
    for i in range(3):hoop(Z*(1.318+.009*i)-Y*.013,X*(.087+i*.005),Y*(.082+i*.004),.006,3,17,4,.69,.004,i)
    for i in range(18):
        a=tau*i/18+.01
        blade([skull(a,.19),skull(a,.06)+rad(a)*.013,skull(a,0)+rad(a)*.037-Z*R(.035,.108)],.009,side(a),4,R(.4,.92))
    mark('head')
def sheaves():
    for s in [-1,1]:
        x0=(.483 if not B else .296)*s;end=.64*s
        path=[arm(x) for x in [x0,.53*s,.59*s,end,.698*s]]
        tube(path,[.032,.033,.031,.031,.018],4,9,.50,rough=.19,window=win(.72,.9))
        for i in range(87 if not B else 62):
            a=R(0,tau);v=Y*sin(a)+Z*cos(a);u=Y*cos(a)-Z*sin(a)
            x=R(.668,.81)+(.045 if C else 0)
            d=R(.023,.04);spread=R(.018,.097)*(1.54 if C else 1)
            pp=[arm(x0)+v*d*.63,arm(s*.587)+v*d,arm(s*mix(.59,x,.55))+v*(d+spread*.26),arm(s*x)+v*(d+spread)+u*R(-.021,.021)-Z*R(.005,.048)]
            blade(pp,R(.003,.012),u,4,R(.45,1),.019,R(-1.4,1.4))
        if B:
            for h in [.37,.384,.497]:hoop(arm(s*h),Y*.042,Z*.043,.006,3,12,4,.7)
            for j in range(32):
                a=j*tau/32;v=Y*sin(a)+Z*cos(a);u=Y*cos(a)-Z*sin(a)
                blade([arm(s*x)+v*d for x,d in [(.251,.027),(.389,.041),(.51,.039),(.602,R(.029,.05))]],R(.006,.013),u,5,R(.45,.91),.045)
        for j in range(3):
            p=arm(s*(.58+j*.009));hoop(p,Y*.044,Z*.045,.0056,3,12,4,.76)
    mark('arms')
    # each sheaf has its own direction, taper, curved backbone and escaped blades
    num=13 if not B else 10
    for i in range(num):
        a=tau*i/num;v=rad(a);u=side(a)
        root=Z*.945+v*.047;mid=Z*.674+v*.071+X*(.036 if not C else .012)
        end=Z*(R(.413,.515) if not C else R(.35,.54))+v*R(.118,.188)+u*R(-.038,.038)+X*.047
        if C:end+=v*R(.02,.1)
        tube([root,mid,end.lerp(mid,.42),end.lerp(mid,.235)],[.033,.033,.029,.009],4,6,R(.36,.62),rough=.23,window=win(.64,.92))
        for j in range((26 if C else 28) if not B else 18):
            b=R(0,tau);w=v*cos(b)+u*sin(b);d=R(.015,.035)
            tip=end+w*R(.017,.083)*(1.5 if C else 1)-Z*R(-.024,.096)
            pp=[root+w*d,mid+w*d,mix(mid,tip,.55)+w*R(-.004,.016),tip]
            if C and j%5==0:pp[-1]+=w*.081+Z*.036
            blade(pp,R(.004,.015),u*cos(b)-v*sin(b),4,R(.26,1),.036,R(-1.2,1.2))
    if not B:
        blob(Z*1.186,.107,.084,.144,4,.60,15,5)
    if C:
        blob(Z*1.045,.149,.106,.189,4,.53,16)
    mark('skirt')
def hat():
    center=Z*(1.697 if not C else 1.664)-Y*.014+X*.01
    rot=Matrix.Rotation(.129 if not C else -.215,3,'Y')@Matrix.Rotation(-.045 if not C else .104,3,'X')
    n=56
    def pos(a,t):
        r=.016+.315*t
        z=-.175*t**.79+.009*sin(3*a+.3)*t+.006*cos(5*a)*t**2+.003*sin(13*a+.5)*t**3
        return center+rot@(rad(a)*r+Z*z)
    cuts={4:.10,5:.06,17:.17,18:.09,32:.085,47:.115,50:.08}
    if C:cuts.update({i:R(.27,.67) for i in range(42,53)})
    size=[1-R(0,.019)-cuts.get(i,0) for i in range(n)]
    rows=[[pos(i*tau/n,t*size[i]) for i in range(n)] for t in [0,.18,.39,.6,.79,.94,1]]
    shell(rows,6,True,lambda u,v:.83-.18*v,thick=.005,rev=True)
    blob(center-Z*.005,.024,.024,.012,3,.72,10,3)
    for t in [.15,.88,.995]:
        pp=[pos(i*tau/n,t*size[i%n] if t>.5 else t)+Z*.0025 for i in range(n+1)]
        if t==.15:pp=pp[::4]
        tube(pp,.0043 if t>.5 else .006,3,4,.57,False)
    for i in range(0,n,3):
        a=i*tau/n
        blade([pos(a,t*size[i])+Z*.004 for t in [.09,.39,.72,1]],.008,side(a),2,R(.57,.9),.023)
    for i in range(41 if C else 25):
        j=pick(list(cuts));a=tau*(j+R(-.3,.3))/n
        t=size[j]
        blade([pos(a,t-.086),pos(a,t),pos(a+R(-.09,.09),t+R(.05,.21))-Z*R(.008,.055)],R(.002,.009),side(a),4,R(.48,.94))
    mark('hat')

def jacket():
    k=10 if C else 8;edge=k+1
    n=40;m=20;rows=[]
    hem=[R(-.067,.055) if C else R(-.008,.008) for _ in range(n)]
    def holes(i,j):
        if not C:return False
        return any(((min(abs(i-x),n-abs(i-x))+.23*sin(j*4))/w)**2+((j-y+.4*cos(i*11))/h)**2<1 for x,y,w,h in [(4,14,2.25,2.1),(36,10,1.6,1.34),(32,2,1.35,2.6),(24,6,1.86,2.6),(15,13,1.8,1.75),(2,2,1.23,1.43),(9,8,1.1,1.55)])
    for j,t in enumerate(seq(m)):
        row=[]
        for i in range(n):
            a=i*tau/n
            folds=.023*sin(8*a+t*4+.75*sin(5*a))+.013*cos(13*a-t*6)+.008*sin(5*a+t*16)
            folds*=interp([1.29,1.14,.59,1.11,1,.41],t)
            rx=interp([.253,.218,.164,.204,.233,.23,.105],t)
            ry=interp([.206,.181,.129,.155,.16,.122,.098],t)
            x=(rx+folds)*sin(a)+(.071 if not C else .036)*max(0,1-t*2.82)**1.5
            y=-(ry+folds)*cos(a)
            z=.651+.676*t+(.034*sin(3*a+.45)+hem[i]+.036*sin(a))*max(0,1-t*3)**1.45
            z+=x*slope*t+.012*sin(4*a+t*9)*sin(t*pi)-.014*abs(sin(a))*t**6
            z-=.148*max(0,1-abs(atan2(sin(a),cos(a)))/1.18)*t**6
            row.append(V((x,y,z)))
        rows.append(row)
    def pin(i,j):
        if j in (8,19,20):return 1.
        if j in (7,9,17,18):return .77
        if j in (4,5,11,12,13,14,15,16):return .17
        return 0.
    dr=cloth(rows,True,pin,23,2.65,holes)
    if C:
        # Narrow channel of loose stuffing immediately underneath the torn panel.
        for i,j in [(4,14),(36,10)]:
            for h in range(4):
                a=i-1.35+h*.82
                ii=floor(a)
                pp=[mix(rows[r][ii%n],rows[r][(ii+1)%n],a-ii)-rad(tau*a/n)*(.017+.003*sin(14*h+r)) for r in [j+3,j+1,j-1,max(0,j-2)]]
                pp[0]=mix(dr[j+4][ii%n],dr[j+4][(ii+1)%n],a-ii)+rad(tau*a/n)*.001
                blade(pp,.008+.002*cos(h),side(a*tau/n),4,.46+.23*sin(31*h),.02,.65)
    def at(x,j,dr=dr):
        i=floor(x);return mix(dr[j][i%n],dr[j][(i+1)%n],x-i)
    # Top binding and lower hem use the same simulated garment surface.
    shell(dr,k,True,lambda u,v:.56+.35*v+.062*sin(17*u),holes,.0037)
    for j in [0,20]:
        rr=[]
        for a in [0,1.04 if j else .53]:
            rr.append([mix(dr[j][i],dr[1 if j==0 else 19][i],a)+rad(i*tau/n)*(.005 if j else .0035)+Z*(.005 if j else -.001) for i in range(n)])
        grid(rr,edge,True,.94,(0,.33,1,.05),rev=j==20,skip=lambda i,b:holes(i,0 if j==0 else 19))
    def pl(j):return -3.1*(1-(j/m)**4.2)
    def surf(a,j,d=.006):return at(a,j)+rad(a*tau/n)*d
    band=[[surf(pl(j)+i,j,.008) for i in (-.74,0,.74)] for j in range(m+1)]
    grid(band,edge,False,.95,(.2,0,.057,1))
    tube([b[2] for b in band],.0024,k,4,.98,False)
    for j in [12,16]:
        a=pl(j)
        for h in [-.003,.003]:
            tube([surf(a+q,j,.012)+Z*h for q in [-1.25,-.45,.23,.95]],.0032,3,4,.97)
        blob(surf(a+.43,j,.014),.011,.009,.011,3,.8,7,4)
    mark('coat')
    for s in [-1,1]:
        nn=18;mm=13
        rows=[]
        for j,t in enumerate(seq(mm)):
            row=[]
            for i in range(nn):
                a=tau*i/nn
                x=s*(.112+.429*t+.015*sin(2*a+t*3)+(.033*sin(7*a)*t**6 if C else 0))
                w=.117-.034*t+.014*sin(t*8+1)+.01*sin(a*4+11*t)+.006*cos(19*t+2*a)
                f=.565+.435*min(1,t*3.5)
                w+=.009*sin(20*t+2*a)+.011*sin(14*t-3*a)
                p=arm(x)+Y*(-w*f*cos(a))+Z*((.167-.025*t+.011*sin(12*t+a)+.009*sin(20*t+3*a))*f*sin(a)-.073-.023*sin(t*pi)+.005*t)
                row.append(p)
            rows.append(row)
        def rip(i,j):return C and ((j>10 and i in ([11,12,13] if s==1 else [16,17])) or ((i-16)**2+(j-6)**2<3 and s==-1))
        dr=cloth(rows,True,lambda i,j:1 if j==0 or i in (4,5) else (.26 if j<3 or j==mm else 0.),16,2,rip)
        shell(dr,k,True,.91,rip,.004,(.05,.04,.87,.9),rev=s<0)
        for j in (5,mm):
            def cuff(i,t):
                p=mix(dr[j][i],dr[j-1][i],t);d=p-arm(p.x)+Z*.066;d.x=0
                return p+d.normalized()*.004
            grid([[cuff(i,t) for i in range(nn)] for t in [0,.81 if j==mm else .27]],edge,True,.97,(0,.07,1,.05),lambda i,q:rip(i,j-1),rev=s>0)
    mark('sleeves')
    # Several rope turns and front knot follow the waist contour.
    for l in range(3):
        pts=[surf(i,8,.009)+Z*((l-1)*.012+.007*sin(i*tau/n+l*.87)) for i in range(0,n+1)]
        tube(pts,.008,3,5,.87,False,window=(0,.001,.09,.997))
    p=surf(-1,8,.02)
    blob(p,.029,.018,.023,3,.76,8,4)
    for s in [-1,1]:
        tail=[p,p+V((.049*s,-.023,-.041)),p+V((s*.061+.026,-.055,-.128)),p+V((.054*s+.047,-.069,-.179+.039*s))]
        tube(tail,.006,3,5,.88)
        for i in range(7):blade([tail[-2].lerp(tail[-1],R(.87,.97))+rad(i)*.002,tail[-1]+rad(i)*.004,tail[-1]+V((R(-.017,.021),R(-.016,.017),R(-.067,-.022)))],.0036,side(i),4,.73)
    mark('belt')

