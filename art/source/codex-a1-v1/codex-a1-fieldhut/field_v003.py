"""QF02 harvest. Run in background from this folder after bake_v003.py."""
from pathlib import Path
base=Path(__file__).with_name('field_v002.py').read_text('utf-8-sig')
# Import the original mesh helpers, rack and basket. Never invoke either hut generator.
exec(base[:base.index('def strawtone')])
exec(base[base.index('def pointleaf'):base.index('def material')])
exec(base[base.index('def material'):base.index('def build()')].replace('textures_v002','textures_v003').replace('T_QF_','T_Rice_').replace('M_QF_Farmstead','M_QF_Rice_003'))
exec(base[base.index('def glb_export'):base.index('def produce')].replace('v002','v003').replace("ma['doubleSided']=True","ma.update(doubleSided=True,alphaMode='MASK',alphaCutoff=.36)"))
sys.path.insert(0,'C:/Users/User/.agents/skills/blender-asset-qa/scripts')
exec(base[base.index('def lathe'):base.index('def hat')])
oldhang,oldfree=hanging,freebunch
def isolated(fn,legacy):
 # Consume the v002 random sequence in an empty scratch mesh. This preserves every
 # subsequent rail, knot, basket and ground-bundle transform and vertex tint.
 def call(*a):
  global m
  real=m; m=Mesh();m.grains=0
  state=random.getstate()
  legacy(*a)
  tail=random.getstate();random.setstate(state);m=real
  m.ears.append([])
  fn(*a)
  random.setstate(tail)
 return call

def colour():
 return mul(pick([(1,.99,.97),(1,.962,.88),(.94,.985,1.1),(.86,.955,.772),(1,.927,.85),(.97,.98,.96)]),U(.61,1.02))
def fibre(c):
 return tuple(x*y for x,y in zip(mul(c,U(.73,1.29)),pick([(1,1,1),(.88,.97,.84),(1,.96,.94),(.95,.98,1.04)])))
def ribbon(pts,sides,widths,c,fade,ear=-1,ts=None):
 # Stalk tiles are six separated, tapered culms. Panicle tiles have one rachis.
 if ear<0:
  x=1024+128*random.randrange(4);w=128;y=0
 else:
  x=1024+256*ear;w=256;y=1024
  m.ears[-1].append(30+ear*3)
 if random.random()<.5:x+=w;w=-w
 if ts is None:
  ll=[0.]
  for a,b in zip(pts,pts[1:]):ll.append(ll[-1]+(b-a).length)
  ts=[a/ll[-1] for a in ll]
 for j,(p,u,r,t,f) in enumerate(zip(pts,sides,widths,ts,fade)):
  off=u.normalized()*(r*.5)
  l=m.vert(p-off,mul(c,f));h=m.vert(p+off,mul(c,f))
  uv=[((x+w*k)/2048,(y+1+1022*t)/2048) for k in (.006,.994)]
  if j:m.face([l-2,h-2,h,l],prev+uv[::-1],True)
  prev=uv

def panicle(root,reach,down,wide,c,scale,stand=False):
 # Bezier bend in 3D, with the long bare neck mapped separately from the grain cluster.
 kind=random.randrange(4)
 swing=U(-.027,.027)*scale
 drop=down*U(.131,.174)*scale
 if stand:
  ctrl=root+reach*.69-down*.093*scale
  shoulder=root+reach-down*.036*scale
 else:
  ctrl=root+reach*.60+down*.014*scale
  shoulder=root+reach+down*.044*scale
 tip=shoulder+drop+wide*swing+reach*U(.025,.13)
 def pt(t):
  return (1-t)**3*root+3*t*(1-t)**2*ctrl+3*t*t*(1-t)*shoulder+t**3*tip
 ts=[0,.48,.76,1] if low else [0,.26,.47,.66,.84,1]
 vs=[0,.30,.58,1] if low else [0,.154,.30,.46,.685,1]
 plane=wide.cross(down).normalized()
 twist=U(-.43,.43)
 dirs=[]
 for t in ts:
  tangent=(pt(t+.01)-pt(t-.01)).normalized()
  u=wide+plane*(twist*(t-.4))
  u-=tangent*u.dot(tangent)
  dirs.append(u.normalized())
 width=U(.039,.051)*scale
 ribbon([pt(t) for t in ts],dirs,[width]*len(ts),c,[.69+.33*t for t in ts],kind,vs)

def hang(p,index):
 drift=U(-.32,.32);fac=U(.81,1.23);rad=U(.076,.141);vary()
 lean=U(-.13,.13);skew=U(-.26,.26);waist=U(.11,.17)
 c=colour()
 def q(x,y,z):return p+v(x-drift*min(z,0)+skew*y,y-lean*min(0,z),z*fac if z<0 else z)
 for s in (-1,1):
  center=q(0,s*.094,-waist)
  axis=v(drift,s*.31+lean,-fac).normalized()
  if low:tube([center-axis*.013,center+axis*.013],(rad*.626,.046),C,6,.67,False,X)
  else:
   tube([center-axis*.013,center,center+axis*.013],[(rad*.612,.042),(rad*.686,.051),(rad*.608,.043)],C,8,.88,False,X,.034,[.48,1,.59])
 # Fan individual sheaves around a rounded saddle. No solid core or capped end.
 n=(10 if not short else 16) if low else (23 if not short else 39)
 ties={-1:[],1:[]}
 order=sorted(range(n),key=lambda j:sin(j*2.39996+index*.91)*sqrt((j+.5)/n))
 for j in range(n):
  a=j*2.39996+index*.91
  rho=sqrt((j+.5)/n)
  k=cos(a)*rho;dep=sin(a)*rho
  bend=U(-.022,.022)
  radius=.087+.043*dep+U(-.004,.004)
  width=U(.029,.043)*(1.37 if low else 1)
  tilt=U(-.55,.55)
  mid=q(k*rad*.92+bend*.26,.012*sin(j*5.63),radius+(.0076 if short else .005)*cos(j*4.12))
  def half(s):
   f=k*rad;h=U(.30,.45)
   tie=q(.48*f+U(-.006,.006),s*(.094+.035*dep),-waist+U(-.005,.005))
   ties[s].append(tie)
   end=q(f*1.24+U(-.057,.057),s*(U(.16,.249)+dep*.052),-h)
   angle=.80+.20*sin(5.72*j+s*1.47)
   shoulder=q(f*.95+s*bend*.73,s*radius*sin(angle),cos(angle)*radius)
   edge=q(f*.83+s*bend,s*(radius+.006+sin(j*4.17)*.007),U(-.041,.011))
   if low:return [end,tie,shoulder]
   return [end,tie,edge,shoulder]
  pts=half(-1)+[mid]+half(1)[::-1]
  widths=[1.10,.69,1,1.01,1,1.02,1,.69,1.15] if not low else [1.31,.70,1,1,1,.70,1.31]
  fade=[.98,.60,.91,1,1.09,1,.91,.60,.98] if not low else [1,.64,.94,1,.94,.64,1]
  if not low:
   # Concentrate subdivisions on the outside of the fold. Round three crown
   # corners by cutting each at 1/4 of its incident edge length.
   if j in order[-(14 if short else 7):]:
    pts=pts[:3]+[pts[i].lerp(pts[i+off],.255) for i in (3,4,5) for off in (-1,1)]+pts[6:]
    widths=widths[:3]+[1]*6+widths[6:]
    fade=fade[:3]+[.97,1,1.06,1.06,1,.97]+fade[6:]
   elif j in order[:9]:
    pts=[pts[0],pts[1],pts[2].lerp(pts[3],.62),pts[4],pts[6].lerp(pts[5],.62),pts[7],pts[8]]
    widths=[1.1,.69,1,1,1,.69,1.15]
    fade=[.98,.60,.94,1.02,.94,.60,.98]
  dirs=[X+(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized().cross(X)*tilt for i in range(len(pts))]
  ribbon(pts,dirs,[width*f for f in widths],fibre(c),fade)
 for s in (-1,1):
  # Separate whiskers in silhouette, and short, fanning lower culms.
  for j in range(3 if low else (19 if short else 7)):
   f=U(-1,1)
   r=min(ties[s],key=lambda pt:abs(pt.x-q(rad*.48*f,s*.094,-waist).x))
   e=q(rad*f*1.45+U(-.066,.066),s*U(.153,.302),-U(.281,.478))
   if j%3==0:pointleaf(r,e,(X+Y*U(-1,1)).normalized(),U(.002,.005),R,fibre(c))
   else:ribbon([r,r.lerp(e,.62)+v(U(-.018,.018),s*.014,.003),e],[X+Y*U(-.49,.49)]*3,[.019,.034,.03],fibre(c),[.62,1,.95])
  ne=(5 if low else (9 if short else 7))+(1 if s<0 else -1)
  for j in range(ne):
   f=(j+U(.06,.94))/ne*2-1
   root=q(f*rad*.48,s*(.104+U(-.021,.017)),-waist)
   root=min(ties[s],key=lambda t:(t-root).length)
   reach=v(rad*f*1.20+U(-.028,.028)+drift*.19,s*U(.125,.223)+lean*.13,-U(.016,.118)*fac)
   wide=(X+Y*(s*U(-.71,.71))).normalized()
   panicle(root,reach,-Z,wide,fibre(c),U(.94,1.20)*fac**.52)

def loose(base,d,side,length,scale=1,lay=False):
 if lay:
  # Settle the lower two sheaves onto the ground, with the third across them.
  base=base.copy()
  base.z=.095+(base.z-.154)*1.12
 d=d.normalized();side=(side-d*d.dot(side)).normalized();w=d.cross(side)
 def q(x,y,z):return base+(side*x+w*y)*scale+d*z*length
 hoop=q(0,0,.505);vary();scale*=U(.82,1.12)
 c=colour()
 wrap(hoop,d,.065*scale,.064,C,.55)
 n=(26 if low else 68) if not lay else (31 if low else 77)
 for j in range(n):
  a=j*2.39996+base.x*8;rho=sqrt((j+.4)/n)
  o=side*cos(a)+w*sin(a);u=o.cross(d);f=o*scale*rho
  a0=q(0,0,U(-.012,.04))+f*U(.137,.202)
  if not lay:a0.z=max(.001,a0.z-.042*scale)
  a1=hoop+f*U(.043,.059)
  a2=q(0,0,.77)+f*U(.093,.137)
  a3=q(0,0,U(.901,1.124))+f*U(.13,.204)+u*U(-.046,.046)
  if lay:
   a0.z=max(.005,a0.z-.029)
   a3.z=max(.006,a3.z-.026)
  b=U(.032,.052)*scale*(1.53 if low else 1)
  vec=u+o*U(-.83,.83)
  ribbon([a0,a1,a2,a3],[vec,u,vec,vec+o*.44],[b*1.12,b*.63,b,b*.94],fibre(c),[.60,.65,1,.87])
  if not low and j%4==1:
   pointleaf(a1,a0+u*.046+o*.016,u,U(.002,.006),R,fibre(c))
  if not low and j%6==0:
   pointleaf(a2,a3+o*.041,u,.005,R,fibre(c))
  if not lay and j%4==2:
   toe=a0+o*.011;toe.z=0
   pointleaf(a1,toe,u,.004,R,mul(c,.79))
 ne=10 if low else 15
 for j in range(ne):
  a=(j+U(.01,.99))*tau/ne if lay else (j/(ne-1)-.50)*3.48+U(-.14,.14)
  o=side*cos(a)+w*sin(a);u=o.cross(d).normalized()
  if lay:
   root=q(0,0,.76)+o*.060*scale
   panicle(root,(o*U(.102,.157)+d*.049)*scale,d,u,fibre(c),scale*1.12)
  else:
   root=q(0,0,U(.803,.927))+o*.066*scale
   panicle(root,o*U(.146,.236)*scale,-Z,u,fibre(c),scale*U(1.06,1.28),True)

hanging=isolated(hang,oldhang)
freebunch=isolated(loose,oldfree)
def main():
 global S,m,low
 bpy.ops.wm.open_mainfile(filepath=str(OUT/'A1_FieldHut_v002.blend'))
 S=bpy.context.scene
 mat=material()
 nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 mix=next(n for n in nt.nodes if n.type=='MIX_RGB')
 tex=mix.inputs[1].links[0].from_node
 assert tex.image and tex.image.channels==4
 mask=nt.nodes.new('ShaderNodeMath');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.36;mask.location=(-205,-635)
 nt.links.new(tex.outputs[1],mask.inputs[0]);nt.links.new(mask.outputs[0],bs.inputs['Alpha'])
 mat.surface_render_method='DITHERED'
 S.cycles.transparent_max_bounces=96
 bpy.ops.object.select_all(action='DESELECT')
 objects={}
 for k,(key,fn) in enumerate([('QF02a',lambda:rack(True)),('QF02b',lambda:rack(False)),('QF02c',stacks)]):
  if 'only' in args and key not in args:continue
  col=bpy.data.collections[key];pair=[]
  for low in (False,True):
   random.seed(4323+k)
   m=Mesh();m.ears=[];fn()
   name=key+'_LOD'+str(int(low))
   prev=bpy.data.objects[name]
   loc=prev.location.copy()
   bpy.data.objects.remove(prev,do_unlink=True)
   ob=m.build(name,col,mat);ob.data.name=name+'_v003'
   ob['LOD']=int(low);ob['Triangles']=m.count();ob['Units']='m'
   ob['Sheaves']=len(m.ears);ob['Panicles']=sum(map(len,m.ears));ob['Grains']=sum(map(sum,m.ears))
   ob['Panicles per sheaf']=[len(h) for h in m.ears]
   ob['Grains by panicle']=[g for h in m.ears for g in h]
   print(name,m.count(),[round(d,3) for d in ob.dimensions],ob['Sheaves'],ob['Panicles'],ob['Grains'],flush=True)
   if 'qa' in args:
    import qa_check
    def trace(frame,event,arg):
     if event=='call' and frame.f_code.co_name=='_describe':
      vals=frame.f_back.f_locals
      for i,j in frame.f_locals['pairs']:
       print('PAIR',[[tuple(round(x,5) for x in vals['verts'][k]) for k in vals['tris'][t]] for t in (i,j)])
    if 'trace' in args:sys.setprofile(trace)
    res=qa_check.run(objects=[ob.name],profile='game',eps=.000001,tol=.005,uv=False)
    sys.setprofile(None)
    print('QA',ob.name,res['pass'],len(res['errors']),res['errors'][:7],res['warnings'][:5],flush=True)
   pair.append(ob)
  objects[key]=(loc,pair)
 if 'export' in args:
  nt.links.new(tex.outputs[0],bs.inputs[0])
  nt.links.new(tex.outputs[1],bs.inputs['Alpha'])
  for key,(loc,pair) in objects.items():glb_export(key,pair)
  nt.links.new(mix.outputs[0],bs.inputs[0]);nt.links.new(mask.outputs[0],bs.inputs['Alpha'])
 if 'export' in args or 'preview' in args:
  bpy.ops.object.select_all(action='DESELECT')
  for key,(loc,pair) in objects.items():
   for j,ob in enumerate(pair):
    ob.location=loc;ob.hide_render=bool(j);ob.hide_set(bool(j))
  # Solid mode cannot cut out seed silhouettes. Use the actual material in preview.
  for area in bpy.context.screen.areas:
   if area.type=='VIEW_3D':area.spaces.active.shading.type='MATERIAL'
  bpy.context.view_layer.objects.active=objects['QF02a'][1][0]
  bpy.context.preferences.filepaths.save_version=0
  assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'A1_FieldHut_v003.blend'),compress=True)
main()
