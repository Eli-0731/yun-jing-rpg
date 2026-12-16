"""Third-review changes for the Qingxi life props."""
from collections import Counter
from math import cos, exp, pi, sin, tau
from random import Random

import bpy
from mathutils import Vector

import life_geometry_v002 as previous
from life_geometry import Model as BaseModel, cord, unit
from life_geometry_v002 import bamboo_axis


class Model(BaseModel):
    def __init__(self):
        super().__init__()
        self.paper_dust = {}

    def shell(self, nu, nv, pos, mat, thickness, offset, skip=None, periodic=False, wear=None):
        if mat == "paper_red":
            original_pos=pos

            def pos(u,v):
                first=len(self.points)
                dust=max(0,(v-.82)/.18)**1.35
                self.paper_dust[first]=self.paper_dust[first+1]=dust
                return original_pos(u,v)

            original_wear=wear

            def wear(u,v):
                return max(0,original_wear(u,v)-.45*max(0,(v-.81)/.19))/.53
        super().shell(nu,nv,pos,mat,thickness,offset,skip,periodic,wear)

    def mesh(self,name,collection,materials):
        ob=super().mesh(name,collection,materials)
        if self.paper_dust:
            attr=ob.data.attributes.new("paper_dust","FLOAT","POINT")
            for i,value in self.paper_dust.items():
                attr.data[i].value=value
        return ob


def laundry(m,kind,revision):
    previous.laundry(m,kind,revision,folded_cloth)


def lamps(m,kind,revision):
    previous.lamps(m,kind,revision)


def dried(m,kind,revision):
    if kind==0:
        previous.corn(m,cob,stem_origin,leaf_vein)
    else:
        previous.dried(m,kind,revision)


def stem_origin(angle,band,index):
    # Bury the start of each husk stem at a different point inside the main rope.
    return (.004*cos(angle),.004*sin(angle),-.105-.028*band+.0018*sin(index*2.01))


def leaf_vein(surface):
    def normal(v):
        width=Vector(surface(.59,v))-Vector(surface(.39,v))
        tangent=Vector(surface(.49,v+.015))-Vector(surface(.49,v-.015))
        return width.cross(tangent).normalized()

    facing=1 if normal(.5).y>=0 else -1
    path=[]
    for k in range(1,12):
        v=k/14
        height=.00065 if k in (1,11) else .00275
        path.append(Vector(surface(.49,v))+facing*height*normal(v))
    return path


def folded_cloth(m, x, width, length, material, seed, style):
    """Pin a single row of fabric across a collider, then capture both hanging leaves."""
    nu = 20 if style != "sheet" else 32
    straight, arc = (12 if style != "sheet" else 15), 8
    nv = straight*2+arc
    fold = nv//2
    collar = style == "shirt"
    pole_radius = .051 if any(abs(x-r)<width*.52 for r in (-1.30,-.94,-.53,-.11,.29,.73,1.12,1.46)) else .044
    verts, faces, index = [], [], {}

    def point(i, j):
        if (i,j) in index:
            return index[i,j]
        q = 2*i/nu-1
        row = j-fold
        t = max(0, (abs(row)-arc/2)/straight)
        sign = 1 if row <= 0 else -1
        span = width
        if collar:
            # Drooped sleeve wings are part of the panel pattern.
            span *= .63 + .37*exp(-((t-.18)/.17)**2)
            side_drop = .122*abs(q)**4*sin(pi*min(t/.53,1))
        else:
            span *= 1-.055*t+.022*sin(q*6+seed)*t
            side_drop = 0
        xx = x+q*span/2+.027*t*t*sin(q*2+seed)
        yy, zz = bamboo_axis(xx)
        a = min(pi/2, abs(row)*pi/arc)
        yy += sign*(pole_radius*sin(a)+.011*t)
        zz += pole_radius*cos(a)-length*t*(1 if sign>0 else .82)
        yy += (.017*sin(q*11+seed+t*2)+.008*sin(q*21-t*2.8+seed))*t
        if material.startswith("indigo"):
            yy += sign*.019*t**.65*sin(q*15+seed+sign*t*2.2)
        yy += sign*(.012*sin(q*5+seed)**2*t+.009*abs(q)**2*t)
        zz -= side_drop
        zz += .005*t*(1-t)*sin(q*8+seed)
        if abs(row)<arc/2:
            zz -= .005*(1-q*q)*sin(a)**2
        if j in (0,nv) and style=="towel" and seed==13 and 2 <= i <= 5:
            zz += (.002,.004,.003,.001)[i-2]
        index[i,j] = len(verts)
        verts.append((xx,yy,zz))
        return index[i,j]

    for j in range(nv):
        for i in range(nu):
            q = abs(2*(i+.5)/nu-1)
            t = max(0,(abs(j+.5-fold)-arc/2)/straight)
            if style=="pants" and q < max(.10, .20*t) and t > .44:
                continue
            faces.append([point(i,j),point(i,j+1),point(i+1,j+1),point(i+1,j)])

    scene = bpy.context.scene
    scene.frame_set(1)
    mesh = bpy.data.meshes.new("Cotton pattern")
    mesh.from_pydata(verts,[],faces)
    garment = bpy.data.objects.new("Pinned folded cotton",mesh)
    scene.collection.objects.link(garment)
    pin = garment.vertex_groups.new(name="Fold on bamboo")
    pin.add([v for (i,j),v in index.items() if j==fold],1,'REPLACE')

    proxy = Model()
    p = [(x+width*(s/10-.5)*1.16, *bamboo_axis(x+width*(s/10-.5)*1.16)) for s in range(11)]
    proxy.tube(p,[pole_radius-.006]*len(p),"collision",16,0,0)
    collider_mesh = bpy.data.meshes.new("Bamboo collision")
    collider_mesh.from_pydata(proxy.points,[],[f[0] for f in proxy.faces])
    collider = bpy.data.objects.new("Bamboo collision",collider_mesh)
    scene.collection.objects.link(collider)
    collider.modifiers.new("Bamboo contact",'COLLISION')
    collider.collision.thickness_outer=.003

    sim = garment.modifiers.new("Cotton gravity settle",'CLOTH')
    settings = sim.settings
    settings.vertex_group_mass = pin.name
    settings.quality = 6
    settings.mass = .25
    settings.tension_stiffness = 38
    settings.compression_stiffness = 32
    settings.shear_stiffness = 12
    settings.bending_stiffness = .055
    settings.air_damping = 4.5
    settings.pin_stiffness = .9
    sim.collision_settings.distance_min=.003
    sim.collision_settings.use_self_collision=True
    sim.collision_settings.self_distance_min=.006
    for frame in range(1,57):
        scene.frame_set(frame)
        scene.view_layers[0].update()
        evaluated = garment.evaluated_get(bpy.context.evaluated_depsgraph_get())
        # Access the evaluated mesh on every frame to advance the cloth cache.
        settled = [v.co.copy() for v in evaluated.data.vertices]
    movement = max((p-Vector(q)).length for p,q in zip(settled,verts))
    if len(settled)!=len(verts) or movement<.001 or movement>.35:
        raise RuntimeError((style,seed,"unexpected cloth displacement",movement))
    print("CLOTH",style,seed,"pins",sum(j==fold for i,j in index),
          "frame",scene.frame_current,"displacement",round(movement,4),flush=True)
    bpy.data.objects.remove(garment,do_unlink=True)
    bpy.data.objects.remove(collider,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.meshes.remove(collider_mesh)
    scene.frame_set(1)

    neighbors=[set() for p in settled]
    for f in faces:
        for a,b in zip(f,f[1:]+f[:1]):
            neighbors[a].add(b)
            neighbors[b].add(a)
    for _ in range(5):
        settled=[p.lerp(sum((settled[w] for w in sorted(neighbors[v])),Vector((0,0,0)))/len(neighbors[v]),.21)
                 if abs(j-fold)>arc/2 and neighbors[v] else p for (i,j),v in index.items() for p in [settled[v]]]

    # Relax collision pinches, keeping the front and rear leaves on their own side.
    if material.startswith("indigo"):
        for (i,j),v in index.items():
            row=abs(j-fold)
            if row<=arc/2:
                continue
            t=(row-arc/2)/straight
            sign=1 if j<fold else -1
            center=bamboo_axis(settled[v].x)[0]
            old=sign*(settled[v].y-center)
            baseline=.025+.014*(1-t)
            scallop=.009*sin((2*i/nu-1)*14.5+seed+sign*t*2)
            target=baseline+scallop*sin(t*pi*.62)
            settled[v].y=center+sign*max(.012,.49*old+.51*target)

    # Smooth the cut edge in height without ironing out the folds in depth.
    for j in (0,nv):
        inner=1 if j==0 else nv-1
        for _ in range(6):
            heights={}
            for i in range(1,nu):
                if all((k,j) in index for k in (i-1,i,i+1)):
                    z=(settled[index[i-1,j]].z+settled[index[i+1,j]].z)*.5
                    heights[i]=settled[index[i,j]].z*.27+z*.73
            for i,z in heights.items():
                v=index[i,j]
                delta=z-settled[v].z
                settled[v].z=z
                settled[index[i,inner]].z+=.27*delta

    rims = Counter()
    normals = [Vector((0,0,0)) for p in settled]
    for f in faces:
        a,b,c,d = (settled[v] for v in f)
        n = (b-a).cross(d-a).normalized()
        for v,w in zip(f,f[1:]+f[:1]):
            normals[v] += n
            rims[min(v,w),max(v,w)] += 1
    for n in normals:
        n.normalize()
    # Pattern winding points out from both faces of the fold.
    front, back = {}, {}
    for (i,j),v in index.items():
        q=2*i/nu-1
        t=abs(j-fold)/fold
        shade=.26+.48*exp(-(t/.24)**2)+.16*sin(q*8+t*4+seed)-.11*t
        if material.startswith("indigo"):
            shoulder = exp(-(t/.31)**2)
            low_folds = .5+.5*sin(q*15+seed+t*(2.2 if j<fold else -2.2))
            shade = min(1, max(0, .51+.53*shoulder-.46*low_folds*t**.7))
        front[v]=m.vertex(settled[v],shade)
        back[v]=m.vertex(settled[v]-.0022*normals[v],shade)
    for f in faces:
        # Keep the diagonal shared by the mesh and the surface sampler.
        for a,b,c in ((f[0],f[1],f[2]),(f[0],f[2],f[3])):
            m.face((front[a],front[b],front[c]),material)
            m.face((back[c],back[b],back[a]),material)
        for v,w in zip(f,f[1:]+f[:1]):
            if rims[min(v,w),max(v,w)]==1:
                m.face((front[w],front[v],back[v],back[w]),material)
    edge="linen_edge" if material=="linen" else "blue_edge"

    def mark(keys, radius, mat=edge, closed=False):
        ids=[index[i] for i in keys if i in index]
        if len(ids)>1:
            path=[settled[v]+normals[v]*(radius*.46) for v in ids]
            cord(m,path+path[:1] if closed else path,radius,mat,5)

    def sample(u,v):
        i,j=min(nu-1,int(u)),min(nv-1,int(v))
        fu,fv=u-i,v-j
        # At the cuff ends of split trousers, pick the adjacent existing quad.
        if (i+1,j) not in index or (i+1,j+1) not in index:
            i,fu=i-1,fu+1
        a,b,c,d=[index[k] for k in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
        if fu>=fv:
            weights=((a,1-fu),(b,fu-fv),(c,fv))
        else:
            weights=((a,1-fv),(c,fu),(d,fv-fu))
        p=sum((settled[k]*w for k,w in weights),Vector((0,0,0)))
        n=sum((normals[k]*w for k,w in weights),Vector((0,0,0))).normalized()
        return p,n

    def surface(u,v,offset=.0021):
        p,n=sample(u,v)
        return p+n*offset

    for j in (0,nv):
        # The fine, inset thread follows the finished edge of each leaf and leg.
        row=.22 if j==0 else nv-.22
        segments=[]
        for i in range(nu):
            if all((k,r) in index for k in (i,i+1) for r in (j,1 if j==0 else nv-1)):
                if not segments or segments[-1][-1]!=i:
                    segments.append([i])
                segments[-1].append(i+1)
        for span in segments:
            positions=[span[0]+.02,*span[1:-1],span[-1]-.02]
            path=[surface(u,row,.00076) for u in positions]
            cord(m,path,.00112,"linen_edge" if material=="linen" else "hem_thread",4)
    if collar:
        shoulder_end=fold-arc//2-4
        for i in (0,nu):
            mark([(i,j) for j in range(shoulder_end,nv-shoulder_end+1)],.0023)
        mid=nu*.50
        for sign in (-1,1):
            path=[surface(mid+sign*(1.1+1.8*sin(pi*s/2)), 8.2+4.8*s+.5*sin(pi*s))
                  for s in [i/16 for i in range(17)]]
            cord(m,path,.0033,"blue_edge",6)
        path=[surface(mid+.93+.31*sin(j*.36+seed),j*.42) for j in range(2,21)]
        cord(m,path,.0023,"blue_edge",5)
        for j in (3.2,5.2,7.2):
            path=[surface(mid+u,j+.20*sin(u*2.7)) for u in [-1.34,-.68,0,.73,1.59]]
            cord(m,path,.00135,"linen_edge",5)
    if style in {"shirt","pants"}:
        # The center follows the garment, with narrow turned edges and curled corners.
        left = 3 if seed%2 else nu-7
        patch_mat="patch_ochre" if seed in (4,7) else "patch"
        def patch_uv(u,v):
            return left+u*4, 1+v*3
        def lift(u,v):
            edge=max(abs(2*u-1),abs(2*v-1))
            return .0023+edge**7*(.0007+.0022*sin(5*u+4*v+seed)**2)
        def patch_point(u,v,offset=0):
            return surface(*patch_uv(u,v),lift(u,v)+offset)
        first_face=len(m.faces)
        m.shell(8,6,patch_point,patch_mat,.00083,
                lambda u,v:-sample(*patch_uv(u,v))[1],
                wear=lambda u,v:.40+.16*sin(u*4+v*3))
        # Both patch surfaces use the panel's diagonals for a close, even fit.
        patch_faces=m.faces[first_face:]
        del m.faces[first_face:]
        for i,((a,b,c,d),mat,smooth) in enumerate(patch_faces):
            if i<8*6*2 and i%2:
                m.face((a,b,d),mat,smooth)
                m.face((b,c,d),mat,smooth)
            else:
                m.face((a,b,c),mat,smooth)
                m.face((a,c,d),mat,smooth)
        for side in range(4):
            count=7 if side in (0,2) else 6
            def seam(t,inset):
                return ((t,inset),(1-inset,t),(1-t,1-inset),(inset,1-t))[side]
            for i in range(count):
                t=(i+.5)/count
                a=seam(t-.20/count,.081)
                b=seam(t+.20/count,.15)
                cord(m,[patch_point(*a,.0010),patch_point(*b,.0010)],
                     .00090,"stitch",4,i+side*count)
    if style=="towel" and seed==13:
        for i in range(2,6):
            v=index[i,0]
            p=settled[v]
            cord(m,[p,p+Vector((.002,.001,-.003)),p+Vector((.001,0,-.005))],.00048,edge,4)



def cob(m,base,d,length,width,seed):
    rng=Random(seed)
    axis=unit(d.cross((0,1,0)))
    side=d.cross(axis)
    columns=15 if seed%2 else 16
    courses=12
    def point(col,row,height=0):
        t=min(1,max(0,row/courses))**1.17
        theta=tau*col/columns
        r=width*(.79+.22*sin(pi*t)-.69*t**6)
        r*=1+.05*sin(theta*3+seed)+.024*cos(theta*5)
        radial=axis*cos(theta)+side*sin(theta)
        return base+d*(t*length)+radial*(r+height)
    seam=[[(j+.078*sin(k*2.2+j*.29+seed)+rng.uniform(-.072,.072),
            k+rng.uniform(-.15,.15) if 0<k<courses else k)
           for j in range(columns)] for k in range(courses+1)]
    border=[[m.vertex(point(j,k),.36) for j,k in row] for row in seam]
    for k in range(courses):
        for j in range(columns):
            nxt=(j+1)%columns
            coords=[seam[k][j],seam[k][nxt],seam[k+1][nxt],seam[k+1][j]]
            if nxt==0:
                coords[1]=(coords[1][0]+columns,coords[1][1])
                coords[2]=(coords[2][0]+columns,coords[2][1])
            mid_u=sum(c[0] for c in coords)/4
            mid_v=sum(c[1] for c in coords)/4
            mat=rng.choices(["grain","grain_light","grain_amber","grain_brown"],
                            [59,17,21,3])[0]
            corners=[border[k][j],border[k][nxt],border[k+1][nxt],border[k+1][j]]
            if rng.random()<.013 and k>1:
                m.face(corners,"corn_core")
                continue
            # Use a fully shaped shoulder on exposed kernels. The crowns between
            # neighboring ears keep the same raised silhouette with fewer facets.
            h=.0038*rng.uniform(.85,1.15)*(1-.64*(k/courses)**5)
            du,dv=rng.uniform(-.15,.15),rng.uniform(-.15,.15)
            size_u,size_v=rng.uniform(.85,1.15),rng.uniform(.85,1.15)
            skew=rng.uniform(-.16,.16) if rng.random()<.21 else rng.uniform(-.05,.05)

            def crown(u,v,rise):
                return point(mid_u+du+u*size_u+skew*v,mid_v+dv+v*size_v,rise)
            ray=axis*cos(tau*mid_u/columns)+side*sin(tau*mid_u/columns)
            exposed=ray.y>.42
            if exposed:
                # Bevel the crown into an octagon before the gently rounded tip.
                shoulder=[]
                for s,(u,v) in enumerate(coords):
                    for neighbor in (coords[s-1],coords[(s+1)%4]):
                        a=u*.69+neighbor[0]*.31
                        b=v*.69+neighbor[1]*.31
                        shoulder.append(m.vertex(crown((a-mid_u)*.74,(b-mid_v)*.79,h*.76),.61))
                cup=m.vertex(crown(.023,.022,h*1.05),.60)
                for s in range(4):
                    n=(s+1)%4
                    a,b=shoulder[2*s:2*s+2]
                    c=shoulder[2*n]
                    m.face((corners[s],b,a),mat)
                    m.face((corners[s],corners[n],c,b),mat)
                    m.face((a,b,cup),mat)
                    m.face((b,c,cup),mat)
            else:
                a=m.vertex(crown(-.10,-.20,h),.61)
                b=m.vertex(crown(.10,.20,h*.95),.61)
                i,j,k0,l=corners
                for f in ((i,j,a),(j,k0,b),(k0,l,b),(l,i,a),(a,j,b),(a,b,l)):
                    m.face(f,mat)
    for k in (0,courses):
        center=m.vertex(base+d*(length*k/courses),.3)
        for j in range(columns):
            m.face((center,border[k][j],border[k][(j+1)%columns]),"corn_core")
