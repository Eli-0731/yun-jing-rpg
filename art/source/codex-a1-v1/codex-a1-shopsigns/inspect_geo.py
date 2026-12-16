def orient(o):
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
    done=set()
    for face in list(bm.faces):
        if not face.is_valid or face in done:continue
        faces=[];todo=[face];org=face.verts[0].co.copy();v=0;v0=0
        while todo:
            f=todo.pop()
            if f in done:continue
            done.add(f);faces.append(f)
            a,b,c=[p.co for p in f.verts]
            v+=(a-org).dot((b-org).cross(c-org))/6
            v0+=a.dot(b.cross(c))/6
            for e in f.edges:todo.extend(fi for fi in e.link_faces if fi not in done)
        if len(faces)<4 or abs(v)<1e-13:
            bmesh.ops.delete(bm,geom=list(set(p for f in faces for p in f.verts)),context='VERTS')
        elif v<0:
            bmesh.ops.reverse_faces(bm,faces=faces)
            print('Reoriented',o.name,len(faces),tuple(round(x,4) for x in org),v)
        elif v0<-1e-9:print('Float precision',o.name,len(faces),tuple(round(x,4) for x in org),v,v0)
    bm.to_mesh(o.data);bm.free();o.data.update()
def zdetail(o,eps):
    from mathutils.bvhtree import BVHTree
    verts=[v.co for v in o.data.vertices];tris=[tuple(f.vertices) for f in o.data.polygons]
    bvh=BVHTree.FromPolygons(verts,tris,all_triangles=True)
    for i,t in enumerate(tris):
        a,b,c=[verts[k] for k in t];n=o.data.polygons[i].normal;cen=(a+b+c)/3
        for p in (cen,cen.lerp(a,.6),cen.lerp(b,.6),cen.lerp(c,.6)):
            for _,n2,j,_ in bvh.find_nearest_range(p,eps):
                if j<=i or set(t)&set(tris[j]) or n.dot(n2)<.999:continue
                a2,b2,c2=[verts[k] for k in tris[j]];q=p-n2*n2.dot(p-a2)
                if qa_check._point_in_tri(q,a2,b2,c2,n2):print('CONTACT',i,j,tuple(round(x,5) for x in p),flush=True);break



