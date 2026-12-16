import bpy,bmesh,sys,os,json,pickle,random,struct
from math import *
import numpy as np
from mathutils import Vector as V
sys.dont_write_bytecode=True
random.seed(44)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; A=bpy.context.view_layer
S.render.engine='CYCLES';S.cycles.samples=12;S.cycles.max_bounces=5;S.cycles.use_denoising=True
S.render.image_settings.file_format='PNG';S.render.resolution_percentage=100
bpy.context.preferences.filepaths.save_version=0
args=sys.argv[sys.argv.index('--')+1:]
final='final' in args
def rgb(c):return np.array([((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)])
def sat(t):return max(0,min(1,t))
def blend(a,b,t):return a*(1-sat(t))+b*sat(t)
def mat(name,tag,strength):
    m=bpy.data.materials.new(name);m.use_nodes=True
    N=m.node_tree.nodes;L=m.node_tree.links
    B=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    B.inputs['Roughness'].default_value=.91;B.inputs['Specular IOR Level'].default_value=.24
    def load(s,y):
        t=N.new('ShaderNodeTexImage');t.location=(-820,y)
        t.image=bpy.data.images.load(os.path.abspath('work/'+tag+s+'.png'),check_existing=True)
        if s=='NORMAL':t.image.colorspace_settings.name='Non-Color'
        t.image.pack();return t.outputs[0]
    attr=N.new('ShaderNodeVertexColor');attr.layer_name='Dye';attr.location=(-790,485)
    mix=N.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.;mix.location=(-400,260)
    L.new(load('EMIT',265),mix.inputs[1]);L.new(attr.outputs[0],mix.inputs[2]);L.new(mix.outputs[0],B.inputs['Base Color'])
    nm=N.new('ShaderNodeNormalMap');nm.location=(-390,-130);nm.inputs[0].default_value=strength
    L.new(load('NORMAL',-135),nm.inputs['Color']);L.new(nm.outputs[0],B.inputs['Normal'])
    return m
cloth=mat('M_LF01_Cotton','Homespun',.82)
wood=mat('M_LF01_Heartwood','Weathered',.78)
bamboo=mat('M_LF01_Moso','Moso',.83)
def select(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:ob.select_set(True)
    A.objects.active=obs[0]
def apply(ob,mod):
    select([ob]);bpy.ops.object.modifier_apply(modifier=mod.name)
def count(o):return sum(len(p.vertices)-2 for p in o.data.polygons)
def reduce(o,target):
    if count(o)<=target:return
    mod=o.modifiers.new('Silhouette','DECIMATE');mod.ratio=target/count(o);mod.use_collapse_triangulate=True;apply(o,mod)
def copy(o):
    b=o.copy();b.data=o.data.copy();C.objects.link(b);return b
def join(obs,name):
    select(obs)
    if len(obs)>1:bpy.ops.object.join()
    o=obs[0];o.name=name;o.data.name=name;return o
def collection(name):
    c=bpy.data.collections.new(name);S.collection.children.link(c);return c
class Batch:
    def __init__(self):
        self.v=[];self.f=[];self.uv=[];self.cols=[]
    def pt(self,p,c,uv):
        self.v.append(tuple(p));self.cols.append((*np.clip(c,0,1),1));self.uv.append(uv);return len(self.v)-1
    def face(self,ids):self.f.append(tuple(ids))
    def grid(self,rows,flip=False):
        for aa,bb in zip(rows,rows[1:]):
            for a,b,c,d in zip(aa,aa[1:],bb[1:],bb):
                self.face((a,d,c,b) if flip else (a,b,c,d))
    def out(self,name,m,solid=0):
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update()
        ob=bpy.data.objects.new(name,me);C.objects.link(ob);me.materials.append(m)
        uv=me.uv_layers.new(name='UVMap')
        for l in me.loops:uv.data[l.index].uv=self.uv[l.vertex_index]
        col=me.color_attributes.new(name='Dye',type='FLOAT_COLOR',domain='POINT')
        col.data.foreach_set('color',np.array(self.cols,dtype=np.float32).ravel())
        me.color_attributes.active_color=col;me.color_attributes.render_color_index=0
        for p in me.polygons:p.use_smooth=True
        if solid:
            mod=ob.modifiers.new('Turned cloth • 2 mm','SOLIDIFY');mod.thickness=solid;mod.offset=-1;mod.use_even_offset=False
            apply(ob,mod)
        return ob
    def tube(self,points,radii,c,n=6,cap=True,kind='',noise=0):
        ps=list(map(V,points));rings=[];dist=0;normal=None
        for j,p in enumerate(ps):
            t=(ps[min(j+1,len(ps)-1)]-ps[max(0,j-1)]).normalized()
            if normal is None:normal=t.orthogonal().normalized()
            normal=(normal-t*normal.dot(t)).normalized();other=t.cross(normal)
            if j:dist+=(p-ps[j-1]).length
            r=radii[j] if isinstance(radii,list) else radii
            color=c[j] if isinstance(c,list) else c
            row=[]
            for i in range(n):
                a=i*2*pi/n
                rad=r*(1+noise*(.6*sin(3*a+.7*j)+.5*sin(7*a+j*.34)))
                q=p+rad*(normal*cos(a)+other*sin(a))
                if kind=="wood" and p.z==0:q.z=0
                uv=(i/n*.95,.006+q.z/2.24) if kind=='wood' else (dist/.38,i/n*.14)
                row.append(self.pt(q,color,uv))
            rings.append(row+[row[0]])
        self.grid(rings)
        if cap:
            for row in [rings[0][:n][::-1],rings[-1][:n]]:
                for i in range(1,n-1):self.face((row[0],row[i],row[i+1]))
H=1.865
def rack():
    w=Batch();r=Batch();b=Batch()
    for s in (-1,1):
        x=s*1.466
        def fork(path,rs,nn):
            w.tube([(x+s*u,y,z) for u,y,z in path],rs,np.array([.81,.84,.88]),nn,True,'wood',.105)
        fork([(.006,-.005,0),(.003,-.004,.05),(-.002,.0,.22),(-.016,.018,.5),(-.006,.012,.82),(.011,.0,1.08),(.015,-.012,1.21),(.001,-.009,1.48),(-.007,.002,1.68),(-.004,.003,1.762),(.0,.01,1.813),(.006,.044,1.862),(.016,.071,1.949),(.023,.082,1.984+.024*s)],[.068,.065,.055,.052,.05,.046,.049,.043,.044,.05,.049,.035,.029,.024],11)
        fork([(-.003,.003,1.751),(-.009,-.023,1.799),(-.012,-.052,1.845),(-.019,-.078,1.918),(-.03,-.088,1.946-.019*s)],[.043,.037,.028,.023,.019],9)
        z=.914+.25*s
        fork([(0,0,z),(.042,-.013,z+.054),(.084,-.028,z+.111),(.092,-.028,z+.135)],[.03,.026,.017,.014],7)
        fork([(.012,0,1.39),(-.032,.012,1.428),(-.06,.017,1.465)],[.021,.018,.013],7)
        rope=rgb('B39766')*1.4;dark=rgb('866846')*1.45
        for j in range(4):
            z=1.744+j*.0138
            r.tube([(x+.055*cos(a)-.004*s,.054*sin(a),z+.006*sin(a+1)+.002*sin(2*a+j)) for a in np.linspace(0,2*pi,12)],.00665,rope if j%2 else rope*.82,4,False)
        for k in [-1,1]:
            for offset in [-.006,.006]:
                pts=[(x+s*(u*k+offset),y,z) for u,y,z in [(-.041,-.026,1.752),(-.025,-.054,1.783),(.025,-.066,1.841),(.056,-.038,1.882),(.059,-.019,1.897),(.058,.01,1.9),(.05,.04,1.889),(.025,.066,1.842),(-.021,.057,1.784),(-.046,.025,1.751),(-.048,-.026,1.752)]]
                r.tube(pts,.0063,rope*.91,4,False)
        for k in [-1,1]:
            r.tube([(x,-.054,1.791),(x+.012*k,-.061,1.768),(x+.018*k,-.056,1.726),(x+.01*k,-.061,1.692+.016*k)], [.007,.006,.005,.003],dark,5)
    knots=[-1.56,-1.268,-.988,-.683,-.36,-.042,.274,.598,.928,1.22,1.536]
    profile=[(-1.612,.018,.43),(-1.619,.021,.85),(-1.618,.027,.9),(-1.607,.0275,1)]
    for k in knots:
        profile.extend([(k+d,r,c) for d,r,c in [(-.035,.026,.90),(-.007,.027,.41),(0,.0298,.24),(.004,.0299,.53),(.012,.0265,.88)]])
    profile.extend([(1.609,.026,1),(1.618,.026,.94),(1.618,.0195,.83),(1.598,.018,.36),(1.55,.017,.16)])
    rows=[]
    for j,(x,rad,col) in enumerate(profile):
        row=[]
        for i in range(12):
            a=i*pi/6;rr=rad*(1+.022*sin(5*a+x*8))
            row.append(b.pt((x,rr*cos(a),H+rr*sin(a)),np.array([.90,.86,.77])*col,(x/1.68+.517,i/12*.93)))
        rows.append(row+[row[0]])
    b.grid(rows)
    return [w.out('Branch forks',wood),b.out('Split cane',bamboo),r.out('Hemp lashing',cloth)]
with open('work/drape_v006.bin','rb') as fp:cache=pickle.load(fp)
with open('work/drape.bin','rb') as fp:legacy=pickle.load(fp)
for key in ('left','right'):cache[key]=legacy[key]

def garment(name,x0):
    v,a,f,ids=cache[name]
    shirt=name in ['river','loess'];sock=name in ['left','right'];tea=name in ['tea','madder','flax']
    last=max(j for s,i,j in ids);n=max(i for s,i,j in ids)
    a=v*.22+a*.78 if sock else v*.09+a*.91
    def cut(j):return -min(7,round((j-8)*.75))
    def fold(j):return -min(7.12,.72*(j-8)+.26*sin((j-8)*.41))
    phase={'river':.1,'loess':2.4,'quilt':1.3,'tea':2,'flax':4.5,'madder':1.1}.get(name,0)
    pre=a.copy()
    for h,(s,i,j) in {h:k for k,h in ids.items()}.items():
        k=abs(i);t=j/last
        if name=='quilt' or tea:
            end=last if s==-1 else last-3
            u=i/n;d=sat((j-2)/6)
            if 0<i<n and j>2:
                a[h]=.60*pre[h]+.20*(pre[ids[s,i-1,j]]+pre[ids[s,i+1,j]])
            # Straighten both turned hems in pattern space, leaving a shallow, long wave.
            height={'quilt':1.23,'tea':.554,'flax':.776,'madder':.672}[name]
            level=H-.023-height*(j-3)/(last-3)
            wave=.0031*sin(2*pi*u+phase)+.0016*sin(4*pi*u+.3*phase)
            hem=sat(1-(end-j)/7);hem=hem*hem*(3-2*hem)
            a[h,2]=blend(a[h,2],level+wave,hem)
            a[h,1]=blend(a[h,1],s*.023+.009*sin(8*u+phase)+.004*sin(18*u+phase),hem*.84)
            a[h,0]=blend(a[h,0],v[h,0],.52*d)
            if name=='quilt':
                # Let the reinforced linen around the repair carry less local crumpling.
                x,z=a[h,0],a[h,2]
                w=sat((.212-abs(x-.31))/.104)*sat((.176-abs(z-.97))/.103)
                a[h,1]=blend(a[h,1],s*.029+.007*sin((x-.31)*21+.7)+.004*sin(9*z+6*x),w*w*(3-2*w))
        if shirt:
            d=sat((j-3)/6)
            if k<=9:
                w=d*sat((9-k)/2)
                a[h,0]=blend(a[h,0],v[h,0],.36*d)
                a[h,1]+=w*(.0075*sin(1.37*i+phase+.42*sin(4*t+i*.22))+.005*sin(.71*i-5*t+phase)+.006*cos(.86*i+5*t+phase))
                a[h,2]=blend(a[h,2],H-.023-.029*(j-3)*(1 if name=='river' else .913)+.008*sin(.61*i+phase+.08*j)+.009*(k/9)**6,.59*d)
            if k>=9 and j<=9:
                u=(k-9)/7
                # A weighted sleeve bottom with the seam flowing out of the armpit.
                a[h,2]=blend(a[h,2],H-(.197 if name=='river' else .179)-.029*u+.012*sin(pi*u)+.006*sin(6*u+phase+i*.1),.84*d**3)
                a[h,1]=blend(a[h,1],s*.038*sin(pi*j/9)+.012*sin(5*u+phase+i*.13),.54*d)+.009*d*sin(8*u+.44*j+phase+i*.15)
                a[h,0]=blend(a[h,0],v[h,0],.48*d)
        if name=='coal' and j>12:
            a[h,1]+=.006*sin(i*1.45+tanh(j*.25-5))+.003*cos(j*.92+i*.48)
    if shirt:
        # The doubled placket is stiffer than the cotton either side. Let each loop
        # bridge a shallow fold so it stays visible from the porch and from the side.
        for j in range(8,24):
            for i in range(-8,4):
                h=ids[-1,i,j]
                w=exp(-((i+4.25)/2.45)**4-((j-14)/5.2)**4)
                a[h,1]=blend(a[h,1],-.043+.007*sin(.73*i-.19*j+phase),.76*w)
                if i<=-5:
                    a[h,1]=blend(a[h,1],-.055+.010*sin(i*.84+phase),.36*sat((j-15)/5))
        pre=a.copy()
        for j in range(9,24):
            k=cut(j);t=fold(j)-k
            for i in range(-8,9):
                h=ids[-1,i,j]
                a[h]=blend(pre[h],pre[ids[-1,i+(1 if t>0 else -1),j]],abs(t)*max(0,1-abs(i-k)*.45))
    rev={id:k for k,id in ids.items()}
    dye={'river':'33445F','loess':'9C8656','coal':'2B2B2E','quilt':'CFC6B0','flax':'B8AD92','tea':'B57451','madder':'924F3C','left':'C5B79F','right':'C5B79F'}
    base=rgb(dye[name]);thread=base*.62
    body=Batch();details=Batch();stitch=Batch()
    for h,p in enumerate(a):
        s,i,j=rev[h];t=j/last;u=i/n
        if sock or name=='coal':
            if j<6:p[:]=blend(p,v[h],.68)
        rad=hypot(p[1],p[2]-H)
        if j<=2:
            ext=min(abs(p[0]+x0-q) for q in [-1.56,-1.268,-.988,-.683,-.36,-.042,.274,.598,.928,1.22,1.536])
            size=((.02925 if j==0 else .0317) if sock else (.033 if j==0 else .0345))+.00345*sat(1-ext/.044)
            if rad<size or j==0:
                p[1]*=size/rad;p[2]=H+(p[2]-H)*size/rad
        elif rad<.0312 and j<5:
            p[1]*=.0312/rad;p[2]=H+(p[2]-H)*.0312/rad
        p[0]+=x0
        factor=.085*sin(i*.76+1.2*t)+.07*sin(i*.43-j*.23)+.045*cos(i*2.4+j*.84)
        c=base*(1+factor)
        if shirt:
            mid=base;dark=rgb('1F2A40') if name=='river' else base*.51;light=rgb('5D6F8C') if name=='river' else base*1.52
            fade=factor*1.75+.33*exp(-((j-2)/3.1)**2)+.24*sat((abs(i)-13)/3)
            c=blend(mid,light,fade) if fade>0 else blend(mid,dark,-fade*1.5)
            if j==9 and abs(i)>=9:c*=.62
            if j>=9 and s==-1 and i==cut(j):c*=.55
            if abs(i)==9 and j>=9:c*=.69
            if s==1 and j<=9 and abs(i)<5:c*=.67
        if name=='coal':
            wear=exp(-((j-23)/3.15)**2-((abs(i)-5.5)/2.35)**2)
            c=blend(c,rgb('595752'),wear*.67)
        if name=='quilt':
            for xx,yy,rx,ry in [(.22,.75,.085,.054),(.28,.72,.03,.025),(.76,.35,.065,.085),(.48,.56,.046,.04),(.79,.42,.05,.035)]:
                d=((u-xx)/rx)**2+((t-yy)/ry)**2
                c=blend(c,rgb('B69A5D'),exp(-d)*(.61+.19*sin(i*3+j)))
        if sock and (j>=18 or (i==0 and j>=13)):c*=.72
        if tea and j in [last-4,last-5]:c*=.57
        c*=1-.44*sat((t-.79)/.21)**1.5
        body.pt(p,c*1.53,(v[h,0]/.54+.5,(v[h,2]+abs(v[h,1])*.27)/.54))
    body.f=[]
    for face in f:
        if shirt and len(face)==4 and all(rev[q][0]==-1 for q in face) and rev[face[0]][2]>=8:
            j=rev[face[0]][2]
            if cut(j+1)<cut(j) and abs(rev[face[0]][1]-cut(j))<3:
                body.f.extend([[face[0],face[1],face[3]],[face[1],face[2],face[3]]]);continue
        body.f.append(face)
    if shirt:
        # Split the front at the slant, returning a narrow underlap beneath the bound upper leaf.
        split={};under={}
        for j in range(8,24):
            h=ids[-1,cut(j),j];p=V(a[h]);q=V(a[ids[-1,cut(j)+1,j]])
            def point(p):return body.pt(p,base*1.1,(p.x/.54,p.z/.54))
            split[h]=point(p+V((0,.005,0)))
            under[h]=point(q+V((0,.005,0)))
            if j>8:
                prevh=ids[-1,cut(j-1),j-1]
                body.face((split[prevh],split[h],under[h],under[prevh]))
        for t,face in enumerate(body.f):
            if any(q in split for q in face) and all(q in rev and rev[q][0]==-1 for q in face):
                if any(rev[q][1]<cut(rev[q][2]) for q in face):
                    body.f[t]=[split.get(q,q) for q in face]
    from mathutils.bvhtree import BVHTree
    main=body.out(name,cloth)
    if not sock:
        mod=main.modifiers.new('Relax weave | Catmull-Clark 1','SUBSURF')
        mod.levels=1;mod.render_levels=1;mod.boundary_smooth='PRESERVE_CORNERS'
        apply(main,mod)
        targets={'river':2390,'loess':2390,'coal':1680,'quilt':5400,'tea':635,'flax':2200,'madder':1650}
        reduce(main,targets[name])
        for vert in main.data.vertices:
            p=vert.co;r=hypot(p.y,p.z-H)
            if .001<r<.0325:
                p.y*=.0325/r;p.z=H+(p.z-H)*.0325/r
        main.data.update()
    tree=BVHTree.FromPolygons([p.co for p in main.data.vertices],[tuple(f.vertices) for f in main.data.polygons])
    if shirt:
        for z in [1.46,1.36]:
            xs=np.linspace(x0-.19,x0+.19,121)
            ys=[tree.ray_cast(V((x,-.35,z)),V((0,1,0)))[0].y for x in xs]
            ys=np.convolve(ys,np.hanning(9)/4,mode='valid')
            print('Front profile',name,z,'ridges mm',[round(1000*(xs[i+4]-x0)) for i in range(1,len(ys)-1) if ys[i-1]>ys[i]<ys[i+1]],flush=True)
    def follow(p):return tree.find_nearest(p)[0]
    def P(i,j,s=-1):return V(a[ids[s,i,j]])
    def surf(i,j,s=-1):
        i0=floor(i);j0=floor(j);k=i-i0;l=j-j0
        def row(y):return P(i0,y,s).lerp(P(i0+1,y,s),k) if k>.00001 else P(i0,y,s)
        return row(j0).lerp(row(j0+1),l) if l>.00001 else row(j0)
    def band(rows,color,off=(0,-.002,0),side=1,dash=True,scale=1):
        def raised(p):
            vec=V(off)
            if sock:return p+vec
            q,n,idx,dist=tree.find_nearest(p)
            if n.dot(vec)<0:n=-n
            if vec.length<.001:return p+vec
            return q.lerp(p,.11)+vec*.66+n*vec.length*.54
        if not sock:
            # Corner cutting on both rails before seating the ribbon on the low-poly cloth.
            rr=[rows[0]]
            for r,t in zip(rows,rows[1:]):
                for u in (.25,.75):rr.append([p.lerp(q,u) for p,q in zip(r,t)])
            rr.append(rows[-1]);rows=rr
        rows=[[raised(p) for p in row] for row in rows]
        grid=[]
        for j,row in enumerate(rows):
            grid.append([details.pt(p,color*(1.46 if k==0 else 1.19),(p.x/.54,p.z/.54+p.y*.73)) for k,p in enumerate(row)])
        details.grid(grid,side==-1)
        if dash:
            def pair(row):
                return [row[0].lerp(row[1],h)+V(off).normalized()*.00125 for h in [.22,.22+.0008*scale/max((row[0]-row[1]).length,.006)]]
            line=[pair(q) for q in rows]
            for aa,bb in zip(line,line[1:]):
                seg=max(1,round((aa[0]-bb[0]).length/(.012*scale)))
                for k in range(seg):
                    rect=[]
                    for t in [(.12+k)/seg,(.73+k)/seg]:
                        rect.append([stitch.pt(x.lerp(y,t),thread*(.88+.15*random.random()),(t,kk*.004)) for kk,(x,y) in enumerate(zip(aa,bb))])
                    stitch.grid(rect,side==-1)
    if shirt:
        trim=rgb('23334A') if name=='river' else rgb('6F5435')
        edge=rgb('50647D') if name=='river' else rgb('B49D6F')
        # V opening, inner right front and the outer left front sweeping to the wearer's right.
        for side in [-1,1]:
            rows=[]
            for j in range(9):
                k=4-j//2
                q=P(side*k,j);u=P(side*(k+1),j)
                rows.append([q.lerp(u,-.10),q.lerp(u,.98 if j%2==0 else .77)])
            if side==1:
                for j in range(9,24):
                    i=cut(j)
                    rows.append([surf(i,j),surf(i+1,j)])
            offset=(0,-.005 if side==1 else -.0032,.002)
            band(rows,trim,offset,-side,False)
            band([[q,q.lerp(r,.116)] for q,r in rows],edge,(0,offset[1]-.0007,.0026),-side,False)
            if side==1:
                band([[q.lerp(r,1),q.lerp(r,1.16)] for q,r in rows],edge,(0,-.003,.002),-side,False)
                band([[q+V((0,-.004,.002)),q+V((0,.0004,0))] for q,r in rows],trim*.65,(0,-.0004,0),1,False)
        
        band([[P(i,0,1),P(i,1,1)] for i in range(-4,5)],trim,(0,0,.002),1,False)
        for l in [-1,1]:
            for s in [-1,1]:
                band([[P(16*l,j,s),P(15*l,j,s)] for j in range(10)],trim,(l*.0003,s*.00275,.0003),-l*s)
                band([[P(15*l,j,s),surf(l*14.83,j,s)] for j in range(10)],edge,(0,s*.002,0),-l*s,False)
            band([[P(i*l,0),surf(i*l,.45)] for i in range(4,17)],edge,(0,-.001,.0018),l)
            band([[P(9*l,j),surf(8.48*l,j)] for j in range(9,24)],base*.7,(l*.0012,-.0018,0),l)
            band([[P(9*l,j),surf(8.71*l,j)] for j in range(1,10)],base*.74,(0,-.002,0),l)
        for s in [-1,1]:
            band([[P(i,last,s),surf(i,last-.55,s)] for i in range(-9,10)],trim,(0,s*.0028,-.0003),s)
        # Knotted cloth buttons and doubled rouleau loops.
        for j in (10,14,18):
            ii=cut(j)
            def B(u,w,depth):
                return follow(surf(ii+u,j+w))+V((0,-depth,0))
            cord=rgb('AB936B') if name=='river' else rgb('523D2D')
            details.tube([B(u,w,d) for u,w,d in [(-.86,-.16,.002),(-.38,-.11,.006),(.2,-.14,.011),(.76,-.15,.011),(.89,0,.011),(.72,.16,.011),(.12,.12,.01),(-.35,.1,.006),(-.86,.16,.002)]],.0029,cord,5)
            details.tube([B(.47,-.30,.012),B(.48,-.16,.014),B(.50,.0,.015),B(.53,.16,.014),B(.54,.29,.012)],[.003,.006,.0067,.006,.003],cord*1.33,7)
            details.tube([B(.64,0,.01),B(1.12,0,.006),B(1.52,-.08,.001)],.0036,cord,5)
    elif name=='coal':
        for s in [-1,1]:
            band([[P(i,5,s),P(i,3,s)] for i in range(-10,11)],rgb('403D38'),(0,.002*s,0),s)
            for l in [-1,1]:
                band([[P(l*i,last,s),P(l*i,last-1,s)] for i in range(1,11)],base*.78,(0,.0032*s,-.0002),s*l)
        for l in [-1,1]:
            band([[P(10*l,j),surf(9.52*l,j)] for j in range(6,35)],base*.76,(l*.0013,-.0022,0),l)
            details.tube([P(0,4),P(l,5)+V((0,-.012,0)),P(l,6)+V((0,-.015,0)),P(l,7)+V((.009,-.016,-.009*l))],.005,rgb('75664E'),6)
    else:
        for s in [-1,1]:
            end=last if s==-1 or sock else last-3
            j=5 if sock else end
            band([[P(i,j,s),surf(i,j-(1.5 if sock else .51),s)] for i in range(n+1)],base*(.5 if sock else .79),(0,s*.002,0),s,True,1.4)
            if tea:
                for j in [end-2,end-3]:
                    band([[P(i,j,s),surf(i,j-.23,s)] for i in range(n+1)],rgb('DAC8A1')*.82,(0,s*.002,0),s,False)
        if name=='quilt':
            # A cut rectangle, sampled in the front elevation of the final sheet.
            def patch(u,w,lift=0):
                x=x0+.31+.18*(u-.5);z=.97-.12*(w-.5)
                q,normal,_,_=tree.ray_cast(V((x,-.35,z)),V((0,1,0)))
                assert q is not None
                edge=max(abs(2*u-1),abs(2*w-1))
                return q+V((0,-.003-.0012*edge**6-lift,0))
            rows=[[patch(i/12,j/8) for i in range(13)] for j in range(9)]
            details.grid([[details.pt(q,rgb('475D77')*1.44,(q.x*1.8,q.z*1.8)) for q in row] for row in rows],True)
            for side in (0,1):
                for vertical in (True,False):
                    length=10 if vertical else 15
                    for m in range(length):
                        def needle(t,lift):
                            along=(m+.5+.040*sin(1.74*m+side)+t*(.16+.027*cos(3*m+side)))/length
                            across=side+(1-2*side)*(.0016+(.0054+.00043*sin(7*m+side))*t)/(.18 if vertical else .12)
                            return patch(across,along,lift) if vertical else patch(along,across,lift)
                        details.tube([needle(-1,-.0062),needle(-.36,.00028),needle(.25,.00065),needle(1,-.0023)],[.00068,.00116,.00118,.00076],rgb('304561'),4,False)
    lo=copy(main)
    mod=main.modifiers.new('Cloth gauge 2mm','SOLIDIFY');mod.thickness=.002;mod.offset=-1;apply(main,mod)
    trim=details.out(name+'_binding',cloth)
    stitches=stitch.out(name+'_stitches',cloth)
    return [main,trim,stitches],[lo,copy(trim)]

def clearance(o):
    from mathutils.bvhtree import BVHTree
    me=o.data
    for iteration in range(5):
        me.calc_loop_triangles()
        coords=[v.co.copy() for v in me.vertices]
        triangles=[tuple(t.vertices) for t in me.loop_triangles];normals=[t.normal.copy() for t in me.loop_triangles]
        tree=BVHTree.FromPolygons(coords,triangles,all_triangles=True)
        shifts={}
        for i,t in enumerate(triangles):
            vs=[coords[k] for k in t];center=sum(vs,V())/3
            for p in [center]+[center.lerp(v,.6) for v in vs]:
                for q,n,j,d in tree.find_nearest_range(p,.00014):
                    if i==j or set(t).intersection(triangles[j]) or abs(n.dot(normals[i]))<.999:continue
                    if (q-p).length>.00014:continue
                    k=j if me.loop_triangles[i].area>me.loop_triangles[j].area else i
                    for h in triangles[k]:shifts[h]=normals[k]
        if not shifts:break
        for h,d in shifts.items():me.vertices[h].co+=d*(.00038+iteration*.0001)
        me.update()
    print('relief',o.name,iteration,len(shifts),flush=True)
def clean(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.dissolve_degenerate(bm,dist=.000003,edges=list(bm.edges))
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_area()<1.1e-10],context='FACES_ONLY')
    bmesh.ops.delete(bm,geom=[e for e in bm.edges if not e.link_faces],context='EDGES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_edges],context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.verts.ensure_lookup_table()
    seen=set()
    for start in bm.verts:
        if start in seen:continue
        stack=[start];seen.add(start);island=[];closed=True
        while stack:
            v=stack.pop();island.append(v)
            for e in v.link_edges:
                if not e.is_manifold:closed=False
                b=e.other_vert(v)
                if b not in seen:stack.append(b);seen.add(b)
        if closed:
            faces=set(f for v in island for f in v.link_faces)
            vol=0
            for f in faces:
                a,b,c=[v.co for v in f.verts]
                vol+=a.dot(b.cross(c))/6
            if vol<0:bmesh.ops.reverse_faces(bm,faces=list(faces))
    uv=bm.loops.layers.uv.active
    for f in bm.faces:
        a1,b1,c1=[q[uv].uv for q in list(f.loops)[:3]]
        if abs((b1-a1).cross(c1-a1))<1e-8:
            u=f.normal.orthogonal().normalized();vv=f.normal.cross(u)
            for l in f.loops:l[uv].uv=((l.vert.co-f.verts[0].co).dot(u)*2,(l.vert.co-f.verts[0].co).dot(vv)*2)
    bm.to_mesh(o.data);bm.free();o.data.update()
def verify():
    sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
    import qa_check

    output={}
    for o in high+low:
        o.hide_set(False);o.hide_render=False
        qa=qa_check.run(objects=[o.name],profile='game',eps=.00010,tol=.009)
        output[o.name]=qa;print(o.name,qa['pass'],qa['errors'][:4],qa['warnings'][:2],flush=True)
        o.hide_set(o in low);o.hide_render=o in low
    with open('work/qa_v006.json','w') as file:json.dump(output,file,indent=1)
    if final:assert all(q['pass'] for q in output.values()),'See work/qa_v006.json'

variants=['LF01a_Laundry_Full','LF01b_Laundry_Sheet','LF01c_Laundry_Towels']
contents=[[('river',-.896),('coal',-.113),('loess',.655),('tea',1.266)],[('quilt',-.57),('river',.827)],[('flax',-.869),('madder',-.137),('left',.477),('right',.79)]]
high=[];low=[]
for index,(name,parts) in enumerate(zip(variants,contents)):
    C=collection(name)
    hi=rack();lo=[copy(o) for o in hi]
    for key,x in parts:
        h,l=garment(key,x);hi.extend(h);lo.extend(l)
    print(name,[(o.name,count(o)) for o in hi],flush=True)
    num=sum(count(o) for o in hi);print('initial',num,flush=True)
    if num>25950:
        reduce(hi[2],max(850,count(hi[2])-(num-25900)))
        num=sum(count(o) for o in hi)
    if num>25950:
        to_reduce=[o for o in hi if o in hi[:2] or o.name.startswith("quilt_stitches")]
        fac=1-(num-25900)/sum(count(o) for o in to_reduce)
        for o in to_reduce:reduce(o,int(count(o)*fac))
    for i,o in enumerate(lo):
        if i<3:reduce(o,[378,535,675][i])
        elif i%2==0 and count(o)>220:reduce(o,int(count(o)*.46))
    bodies=lo[3::2];b=sum(count(o) for o in bodies);fac=(7860-sum(count(o) for o in lo)+b)/b
    for o in bodies:
        reduce(o,int(count(o)*fac))
        for vert in o.data.vertices:
            p=vert.co;rad=hypot(p.y,p.z-H)
            if rad<.033 and rad>.001:
                p.y*=.033/rad;p.z=H+(p.z-H)*.033/rad
    h=join(hi,name+'_LOD0');l=join(lo,name+'_LOD1')
    clean(h);clean(l);clearance(h);clearance(l);high.append(h);low.append(l)
    print('budgets',count(h),count(l),flush=True)
    l.hide_render=True;l.hide_set(True)
def layout():
    for i,(h,l) in enumerate(zip(high,low)):h.location.x=l.location.x=(i-1)*3.47
layout()
verify()
C=collection('Studio | daylight')
S.world=bpy.data.worlds.new('North sky');S.world.use_nodes=True
bg=next(n for n in S.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.72,.826,1,1);bg.inputs[1].default_value=.42
def light(name,kind,loc,power,size,color):
    la=bpy.data.lights.new(name,kind);la.energy=power;la.color=color
    if kind=='SUN':la.angle=size
    else:la.shape='DISK';la.size=size
    o=bpy.data.objects.new(name,la);C.objects.link(o);o.location=loc;o.rotation_euler=(V((0,0,1))-V(loc)).to_track_quat('-Z','Y').to_euler()
light('Sun on limewash','SUN',(-6,-2.7,6),2.55,.105,(1,.872,.71))
light('Sky bounce','AREA',(2,-4,5),410,6,(.85,.92,1))
light('Rim','AREA',(-2,2,4),330,4,(1,.89,.71))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
floorob=bpy.context.object;floorob.name='Studio | clay'
ground=bpy.data.materials.new('Sun-baked earth');ground.use_nodes=True
N=ground.node_tree.nodes;L=ground.node_tree.links;B=next(n for n in N if n.type=='BSDF_PRINCIPLED')
tex=N.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=3.9;tex.inputs['Detail'].default_value=7
L.new(N.new('ShaderNodeTexCoord').outputs['Object'],tex.inputs[0])
r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.277,.245,.202,1);r.color_ramp.elements[1].color=(.498,.458,.382,1)
L.new(tex.outputs[0],r.inputs[0]);L.new(r.outputs[0],B.inputs[0]);B.inputs['Roughness'].default_value=.94
floorob.data.materials.append(ground)
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.exposure=.18
try:
    cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
    for d in cp.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in cp.devices):S.cycles.device='GPU'
except Exception as e:print(e)
def cam(tag,target,vec,width,rx,ry):
    data=bpy.data.cameras.new(tag);o=bpy.data.objects.new(tag,data);C.objects.link(o)
    o.location=V(target)+V(vec);o.rotation_euler=(-V(vec)).to_track_quat('-Z','Y').to_euler()
    data.type='ORTHO';data.ortho_scale=width;data.clip_end=200
    return (tag,o,rx,ry)
cams=[cam('check',(0,0,1.025),(1.5,-16,4.5),10.98,3360,900),cam('close',(-4.358,0,1.6),(-3.5,-5,1.28),1.136,1920,1432),cam('side',(.15,0,1.26),(5,-1.47,.91),1.40,1560,1800)]
def render(c):
    tag,o,rx,ry=c
    for i,obj in enumerate(high):obj.hide_render=(tag=="side" and i!=1)
    S.camera=o;S.render.resolution_x=rx;S.render.resolution_y=ry
    if not final:S.render.resolution_percentage=62;S.cycles.samples=9
    else:S.cycles.samples=40
    S.render.filepath=os.path.abspath(('out/' if final else 'work/')+tag+'_LF01_v006.png')
    bpy.ops.render.render(write_still=True)
if 'lod' in args:
    for h,l in zip(high,low):
        h.hide_render=True;l.hide_render=False
    cam0=cams[0];S.camera=cam0[1];S.render.resolution_x=2020;S.render.resolution_y=534
    S.render.filepath=os.path.abspath('work/lod_v006.png')
    bpy.ops.render.render(write_still=True)
    for h,l in zip(high,low):
        h.hide_render=False;l.hide_render=True
for c in cams:
    if not args or c[0] in args or final:render(c)
if 'patch' in args:
    render(cam('patch',(-.26,-.03,.97),(.17,-4,.17),.322,1320,896))

def export_all():
    for name,h,l in zip(variants,high,low):
        for ob in [h,l]:
            ob.hide_set(False);ob.hide_render=False;ob.location.x=0
        A.update();select([h,l])
        path=os.path.abspath(('out/' if final else 'work/')+name+'_v006.glb')
        bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True,export_animations=False,export_texcoords=True,export_normals=True,export_tangents=True,export_vertex_color='ACTIVE',export_materials='EXPORT',export_yup=True)
        with open(path,'rb') as file:raw=file.read()
        length=struct.unpack_from('<I',raw,12)[0]
        js=json.loads(raw[20:20+length]);tail=raw[20+length:]
        roots=[next(k for k,v in enumerate(js['nodes']) if v['name'].endswith(lod)) for lod in ('_LOD0','_LOD1')]
        js['scenes']=[dict(name=name+'_LOD'+str(i),nodes=[root]) for i,root in enumerate(roots)]
        js['scene']=0
        js['nodes'][roots[0]].setdefault('extensions',{})['MSFT_lod']={'ids':[roots[1]]}
        js.setdefault('extensionsUsed',[]).append('MSFT_lod')
        print('GLB',name,[(m['name'],m.get('pbrMetallicRoughness'),m.get('normalTexture')) for m in js['materials']],flush=True)
        for m in js['materials']:
            m['doubleSided']=True
            pbr=m['pbrMetallicRoughness']
            assert 'baseColorTexture' in pbr and 'normalTexture' in m
        for i,node in enumerate(roots):
            nd=js['nodes'][node]
            assert 'translation' not in nd or nd['translation']==[0,0,0]
            prims=js['meshes'][nd['mesh']]['primitives']
            assert all(set(['COLOR_0','TEXCOORD_0','NORMAL','TANGENT']).issubset(p['attributes']) for p in prims)
            tri=sum(js['accessors'][p['indices']]['count']//3 for p in prims)
            print('triangles',i,tri,flush=True)
            assert tri<=[26000,8000][i]
        chunk=json.dumps(js,separators=(',',':')).encode()
        chunk+=b' '*((-len(chunk))%4)
        with open(path,'wb') as file:file.write(struct.pack('<4sIII4s',b'glTF',2,20+len(chunk)+len(tail),len(chunk),b'JSON')+chunk+tail)
        l.hide_set(True);l.hide_render=True
    layout();A.update()
if final or 'test' in args:export_all()
if final:
    for o in high:o.hide_render=False
    select(high);S.camera=cams[0][1];S.render.resolution_x=cams[0][2];S.render.resolution_y=cams[0][3]
    S.render.filepath='//check_LF01_v006.png'
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.overlay.show_overlays=False;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=16
            sp.shading.type='SOLID';sp.shading.color_type='VERTEX';sp.shading.show_cavity=True
    for img in bpy.data.images:
        if img.packed_file:img.filepath_raw='//'+os.path.basename(img.filepath)
    for o in high+low:o['origin_note']='Ground center | X pole | -Y front'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('out/A1_Laundry_v006.blend'),compress=True)

