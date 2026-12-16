import bpy, bmesh, collections
from mathutils.bvhtree import BVHTree
from mathutils import Vector

ob=bpy.data.objects['PR01_RopeBoundStall_v003_SOURCE']
bm=bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
verts=[v.co.copy() for v in bm.verts]
faces=[tuple(v.index for v in f.verts) for f in bm.faces]
norms=[f.normal.copy() for f in bm.faces]
mats=[ob.data.materials[f.material_index].name for f in bm.faces]
bvh=BVHTree.FromPolygons(verts,faces,epsilon=0)
pairs=set(); counts=collections.Counter(); zcounts=collections.Counter(); samples={}
for i,t in enumerate(faces):
 a,b,c=(verts[j] for j in t); n=norms[i]
 if n.length<.5:continue
 cen=(a+b+c)/3
 for p in (cen,cen.lerp(a,.6),cen.lerp(b,.6),cen.lerp(c,.6)):
  for _,_,j,_ in bvh.find_nearest_range(p,.001):
   if j is None or j==i or j in t:continue
   if set(t)&set(faces[j]):continue
   n2=norms[j];d=n.dot(n2)
   if d<.999:continue
   a2,b2,c2=(verts[k] for k in faces[j]);q=p-n2*n2.dot(p-a2)
   if any((v-u).cross(q-u).dot(n2)<-1e-9 for u,v in ((a2,b2),(b2,c2),(c2,a2))):continue
   pair=(min(i,j),max(i,j))
   if pair in pairs:continue
   pairs.add(pair)
   key=tuple(sorted((mats[i],mats[j])))
   counts[key]+=1
   zcounts[round(p.z,1)]+=1
   if key not in samples:samples[key]=tuple(round(v,3) for v in p)
print('PAIR_COUNT',len(pairs))
for key,n in counts.most_common(20):print('PAIR',n,key,'AT',samples[key])
print('Z_BINS',zcounts.most_common(15))
bm.free()
