# 12/25 臉部表情：眨眼、微笑、眼睛笑、張嘴（哈欠）、說話、眉毛抬／皺 → 變形目標
import bpy,numpy as np,math,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D='D:/chengtian/1-進行中/player-trial/tripo_export_v1/'; bpy.ops.wm.open_mainfile(filepath=D+'heroine01_base_v29.blend')
o=bpy.data.objects['Hero_Head']; me=o.data; n=len(me.vertices); M=np.array(o.matrix_world); Mi=np.linalg.inv(M); L=np.empty(n*3); me.vertices.foreach_get('co',L); L=L.reshape(-1,3); V=L@M[:3,:3].T+M[:3,3]
ti=bpy.data.images.load(D+'head_rgb.png'); W,H=ti.size; T=np.empty(W*H*4,np.float32); ti.pixels.foreach_get(T); T=T.reshape(H,W,4)[:,:,:3]
uv=np.empty(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2); lv=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',lv); col=np.zeros((n,3)); u=np.clip((uv[:,0]%1*W).astype(int),0,W-1); v=np.clip((uv[:,1]%1*H).astype(int),0,H-1); col[lv]=T[v,u]
# 先把嘴唇接縫切開、裡面加口腔，張嘴才不會把牙齒拉長
import bmesh
CX=-.0024; ZL=lambda ax:np.interp(ax,[0,.0055,.0085],[.88265,.88245,.8821])
def bag():
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); lay=bm.loops.layers.uv.active; w=[Vector(M[:3,:3]@np.array(v.co)+M[:3,3]) for v in bm.verts]; kill=[]
    for f in bm.faces:
        c=[w[v.index] for v in f.verts]
        if all(abs(q.x-CX)<.0079 and -.099<q.y<-.070 and .879<q.z<.886 for q in c):
            a=[q.z>float(ZL(abs(q.x-CX))) for q in c]
            if any(a) and not all(a): kill.append(f)
    dark=min((l for f in bm.faces for l in f.loops if abs(w[l.vert.index].x-CX)<.009 and .880<w[l.vert.index].z<.8845 and -.1<w[l.vert.index].y<-.07 and col[l.vert.index][0]>col[l.vert.index][1]*1.5),key=lambda l:col[l.vert.index].sum()); du=dark[lay].uv.copy(); mi=dark.face.material_index
    ylip=min(w[v.index].y for f in kill for v in f.verts); print('FC cut faces',len(kill),'lip y',round(ylip,4),'dark',col[dark.vert.index].round(2)); bmesh.ops.delete(bm,geom=kill,context='FACES_ONLY')
    dl=bm.verts.layers.deform.active; hg=o.vertex_groups['mixamorig:Head'].index; NX,NZ=16,10; rows=[]
    for j in range(NZ+1):
        t=math.pi*j/NZ; row=[]
        for i in range(NX+1):
            a=math.pi*i/NX; x=CX+math.cos(a)*.0084*(math.sin(t)*.35+.65)*(1 if 0<j<NZ else .9); z=.8824+math.cos(t)*.0034; y=ylip+.0042+math.sin(a)*math.sin(t)*.015; q=Mi@np.array((x,y,z,1)); v=bm.verts.new(q[:3]); v[dl][hg]=1.0; row.append(v)
        rows.append(row)
    for j in range(NZ):
        for i in range(NX):
            f=bm.faces.new((rows[j][i],rows[j+1][i],rows[j+1][i+1],rows[j][i+1])); f.material_index=mi; f.smooth=True
            for l in f.loops: l[lay].uv=du
    bm.to_mesh(me); bm.free(); me.update()
isbag=np.zeros(n,bool)   # 12/25：不切嘴、不做張嘴
sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)); g2=lambda dx,dz,r:np.exp(-(dx**2+dz**2)/(2*r*r))
lum=col.mean(1); skin=(col[:,0]-col[:,2]>.05)&(col[:,0]>.55)
fr=(V[:,1]<-.055)&(np.abs(V[:,0]-CX)<.040)&(V[:,2]>.855)&(V[:,2]<.935)
# 臉面深度格（1 mm）：只用皮膚
G=np.full((90,90),np.nan); xi=((V[:,0]-CX+.045)*1000).astype(int); zi=((V[:,2]-.850)*1000).astype(int); s=fr&skin; order=np.argsort(-V[s,1]); ii=np.where(s)[0][order]; ok=(xi[ii]>=0)&(xi[ii]<90)&(zi[ii]>=0)&(zi[ii]<90); G[zi[ii[ok]],xi[ii[ok]]]=V[ii[ok],1]
for _ in range(60):
    P=np.pad(G,1,constant_values=np.nan); N=np.stack([P[:-2,1:-1],P[2:,1:-1],P[1:-1,:-2],P[1:-1,2:]]); m=np.nanmean(N,0) if True else 0; G=np.where(np.isnan(G),m,G)
F=lambda x,z:G[np.clip(((z-.850)*1000).astype(int),0,89),np.clip(((x-CX+.045)*1000).astype(int),0,89)]
face=fr&(np.abs(V[:,1]-F(V[:,0],V[:,2]))<.0042); print('FC face verts',face.sum())
bv=BVHTree.FromPolygons([Vector(p) for p in V],[tuple(p.vertices) for p in me.polygons]) if n<400000 else None
def front(x,z):   # 從臉前 1 公分往後打，跳過瀏海
    h=bv.ray_cast(Vector((x,-.100,z)),Vector((0,1,0)),.05); return h[0].y if h[0] else np.nan
EY={}
for s_,ex in (('R',.0140),('L',-.0188)):
    zs=np.arange(.9045,.9215,.00025); xs=np.arange(ex-.0095,ex+.0096,.0005); up=[];lo=[];xx=[]
    for x in xs:
        y=np.array([front(x,z) for z in zs]); c=int(np.argmin(abs(zs-.9125))); base=np.nanmedian(y[max(c-4,0):c+5]); a=b=None
        for k in range(c,len(zs)):
            if y[k]<base-.0007 or (k>c and y[k]-y[k-1]<-.0005): a=zs[k]; break
        for k in range(c,-1,-1):
            if y[k]<base-.0007 or (k<c and y[k]-y[k+1]<-.0005): b=zs[k]; break
        if a and b: xx.append(x); up.append(a); lo.append(b)
    xx=np.array(xx);up=np.array(up);lo=np.array(lo); pu=np.polyfit(xx-ex,up,4 if len(xx)>12 else 2); r=np.abs(np.polyval(pu,xx-ex)-up); k=r<np.percentile(r,75)+1e-6; pu=np.polyfit(xx[k]-ex,up[k],4); pl=np.polyfit(xx-ex,lo,3); r=np.abs(np.polyval(pl,xx-ex)-lo); k=r<np.percentile(r,75)+1e-6; pl=np.polyfit(xx[k]-ex,lo[k],3)
    # 眼球球面
    pts=np.array([(x,front(x,z),z) for x in np.linspace(ex-.005,ex+.005,9) for z in np.linspace(.9105,.9145,7)]); pts=pts[~np.isnan(pts[:,1])]; A_=np.c_[2*pts,np.ones(len(pts))]; c=np.linalg.lstsq(A_,(pts**2).sum(1),rcond=None)[0]; R=math.sqrt(c[3]+(c[:3]**2).sum()); print('FC eye',s_,'x',xx.min().round(4),xx.max().round(4),'up',up.min().round(4),up.max().round(4),'lo',lo.min().round(4),lo.max().round(4),'ball',c[:3].round(4),round(R,4)); EY[s_]=(ex,pu,pl,xx.min(),xx.max(),c[:3],R)
SH={}
def lid(close,lowup):
    d=np.zeros((n,3)); S0=F(V[:,0],V[:,2]); depth=S0-V[:,1]
    for s_,(ex,pu,pl,x0,x1,c,R) in EY.items():
        dx=V[:,0]-ex; x=np.clip(dx,x0-ex,x1-ex); zu=np.polyval(pu,x); zl=np.polyval(pl,x); edge=sm((V[:,0]-x0+.0015)/.004)*sm((x1+.0015-V[:,0])/.004); gap=np.maximum(zu-zl,0)*edge
        near=fr&(V[:,0]>x0-.006)&(V[:,0]<x1+.006)&(V[:,2]>.898)&(V[:,2]<.934)&~BANG&(depth<.0044)
        prot=sm((depth-.0002)/.0006)*(1-sm((depth-.0034)/.0010))   # 凸出臉面的（睫毛）整根剛性平移；臉面本身往上漸弱
        w=np.maximum((1-sm((V[:,2]-zu)/.0110))*(V[:,2]>=zu-.0004),prot*(1-sm((V[:,2]-zu-.0062)/.0025))*(V[:,2]>zu-.0022)); w=w*near; w=np.where((V[:,2]<zu-.0004)&(prot<.5),0,w)
        d[:,2]-=gap*.95*close*w; d[:,1]-=(.0011*np.sin(np.pi*np.clip(w,0,1))+.0008*(w>.9))*close*edge*(w>0)
        lw=near&(V[:,2]<=zl+.0003)&(V[:,2]>zl-.009)&(depth<.0016); d[:,2]+=lw*gap*(1-sm((zl-V[:,2])/.008))*lowup
    return d
# 瀏海：凸出臉面、而且整根往上連到額頭以上的
import collections
_dp=F(V[:,0],V[:,2])-V[:,1]; _out=(~fr)|(_dp>.0007); _pr=np.arange(n); _e=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',_e); _e=_e.reshape(-1,2); _e=_e[_out[_e[:,0]]&_out[_e[:,1]]]
for _ in range(400):
    m0=np.minimum(_pr[_e[:,0]],_pr[_e[:,1]]); q=_pr.copy(); np.minimum.at(q,_e[:,0],m0); np.minimum.at(q,_e[:,1],m0); q=q[q]
    if (q==_pr).all(): break
    _pr=q
_top=np.full(n,-1.); np.maximum.at(_top,_pr,V[:,2]); BANG=_out&(_top[_pr]>.928); print('FC bangs',(BANG&fr).sum(),'lash verts',(_out&fr&~BANG&(V[:,2]>.905)&(V[:,2]<.925)).sum())
SH['Blink']=lid(1.0,.10); SH['EyeSmile']=lid(.30,.30); SH['EyeHalf']=lid(.55,.06)
mx=V[:,0]-CX; MZ=.8821
def smile(k=1.0):
    d=np.zeros((n,3))
    for sg in (-1,1):
        dx=mx-sg*.0082; dz=V[:,2]-MZ; w=np.exp(-(dx**2/(2*.0052**2)+dz**2/(2*.0050**2)))*face; d[:,0]+=sg*.0017*w; d[:,2]+=.0021*w; d[:,1]+=.0010*w
        w=np.exp(-((mx-sg*.0170)**2/(2*.0075**2)+(V[:,2]-.8945)**2/(2*.0065**2)))*face; d[:,2]+=.0012*w; d[:,1]-=.0009*w
    w=np.exp(-(mx**2/(2*.0040**2)+(V[:,2]-.8800)**2/(2*.0026**2)))*face; d[:,2]-=.0004*w; return d*k
SH['Smile']=smile()
def jaw(deg,wide=0):
    piv=np.array((CX,-.030,.8960)); ax=np.abs(mx); h=.0006+np.clip((ax-.0068)/.010,0,1)**1.3*.016; zm=np.where(ax<.0079,ZL(ax),MZ); h=np.where(ax<.0079,.0002,.0002+np.clip((ax-.0079)/.010,0,1)**1.2*.018); w=sm((zm-V[:,2])/h+.02); w*=sm((-.034-V[:,1])/.022); w*=sm((V[:,2]-.845)/.022+.0) if False else 1; w*=1-sm((.866-V[:,2])/.016); w*=(V[:,2]<zm+.0001)*(ax<.034); inn=face|((np.abs(mx)<.012)&(V[:,1]>F(V[:,0],V[:,2])-.003)&(V[:,1]<-.05)&(V[:,2]>.855)&(V[:,2]<.8835)); w=np.where(isbag,sm((.8830-V[:,2])/.0030),w*inn)
    a=math.radians(deg)*w; y=V[:,1]-piv[1]; z=V[:,2]-piv[2]; d=np.zeros((n,3)); d[:,1]=y*np.cos(a)-z*np.sin(a)-y; d[:,2]=y*np.sin(a)+z*np.cos(a)-z
    if d[np.argmax(w),2]>0: d[:,1]=y*np.cos(-a)-z*np.sin(-a)-y; d[:,2]=y*np.sin(-a)+z*np.cos(-a)-z
    for sg in (-1,1): q=np.exp(-((mx-sg*.0080)**2/(2*.0040**2)+(V[:,2]-MZ)**2/(2*.0040**2)))*face; d[:,0]-=sg*wide*q; d[:,2]-=abs(wide)*.25*q
    q=np.exp(-(mx**2/(2*.0055**2)+(V[:,2]-.8850)**2/(2*.0022**2)))*face*(V[:,2]>MZ+.0008); d[:,2]+=.0007*q*(deg/12); return d
bw=lambda x0,r:np.exp(-((np.abs(mx)-x0)**2/(2*r**2)+(V[:,2]-.9222)**2/(2*.0042**2)))*(fr&(V[:,1]>F(V[:,0],V[:,2])-.0022))
d=np.zeros((n,3)); d[:,2]=.0019*(bw(.012,.007)+bw(.020,.006)*.7); SH['BrowUp']=d
d=np.zeros((n,3)); w=bw(.0085,.0050); d[:,2]=-.0013*w+.0005*bw(.021,.005); d[:,0]=-np.sign(mx)*.0007*w; SH['BrowFocus']=d
if me.shape_keys: o.shape_key_clear()
o.shape_key_add(name='Basis')
for k,d in SH.items():
    s=o.shape_key_add(name=k); s.data.foreach_set('co',(L+d@np.linalg.inv(M[:3,:3]).T).ravel()); s.value=0; print('FC',k,'moved',(np.abs(d).sum(1)>1e-5).sum(),'max mm*1.66 %.1f'%(np.linalg.norm(d,axis=1).max()*1660))
# 影子專用的簡化頭
sh=o.copy(); sh.data=o.data.copy(); sh.name='Hero_ShadowHead'; bpy.context.scene.collection.objects.link(sh); sh.shape_key_clear(); bpy.context.view_layer.objects.active=sh; [x.select_set(x==sh) for x in bpy.data.objects]; dm=sh.modifiers.new('dec','DECIMATE'); dm.ratio=.03
while sh.modifiers[0].name!='dec': bpy.ops.object.modifier_move_up(modifier='dec')
bpy.ops.object.modifier_apply(modifier='dec'); print('FC shadow head faces',len(sh.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=D+'heroine01_base_v29f.blend')
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; s=sc.display.shading; s.light='FLAT'; s.color_type='TEXTURE'; sc.render.resolution_x=sc.render.resolution_y=700; sc.view_settings.view_transform='Standard'
for x in bpy.data.objects: x.hide_render=x!=o
for m in me.materials:
    m.use_nodes=True; nt=m.node_tree; q=nt.nodes.new('ShaderNodeTexImage'); q.image=ti; nt.nodes.active=q
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); cam.data.type='ORTHO'; sc.camera=cam; cam.data.ortho_scale=.072
KB=me.shape_keys.key_blocks
def shot(nm,vals,side=False):
    for k in KB[1:]: k.value=vals.get(k.name,0)
    a=.6 if side else 0; cam.location=(CX+math.sin(a),-math.cos(a),.893); cam.rotation_euler=(math.pi/2,0,a); sc.render.filepath=D+f'fx_{nm}.png'; bpy.ops.render.render(write_still=True)
shot('0',{}); shot('1',{'Blink':1}); shot('2',{'Smile':1,'EyeSmile':.6}); shot('3',{'Blink':.75,'BrowUp':.7}); shot('4',{'Smile':.6}); shot('5',{'BrowFocus':1}); shot('6',{'Blink':1},True); shot('7',{'Smile':1,'EyeSmile':1},True); print('FC done')
