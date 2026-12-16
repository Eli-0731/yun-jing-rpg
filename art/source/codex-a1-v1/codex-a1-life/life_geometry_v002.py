"""Geometry for the second review of the Qingxi life props."""
from collections import Counter
from math import cos, exp, pi, sin, sqrt, tau
from random import Random

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from life_geometry import Model, cord, hanging_loop, knot, rack, ribbon, unit, chilies, garlic, greens


def bamboo_axis(x):
    return .014*cos(1.8*x), 1.9-.017*(1-(x/1.6)**2)+.007*x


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
        yy += sign*(.012*sin(q*5+seed)**2*t+.009*abs(q)**2*t)
        zz += .018*t*t*sin(q*8+seed)-side_drop
        if abs(row)<arc/2:
            zz -= .005*(1-q*q)*sin(a)**2
        if j in (0,nv) and style=="towel" and seed==13 and 2 <= i <= 5:
            zz += (.004,.008,.006,.002)[i-2]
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
    settings.shear_stiffness = 18
    settings.bending_stiffness = .22
    settings.air_damping = 3
    settings.pin_stiffness = .9
    sim.collision_settings.distance_min=.003
    sim.collision_settings.use_self_collision=True
    sim.collision_settings.self_distance_min=.006
    for frame in range(1,33):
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
    for _ in range(2):
        settled=[p.lerp(sum((settled[w] for w in sorted(neighbors[v])),Vector((0,0,0)))/len(neighbors[v]),.12)
                 if abs(j-fold)>arc/2 and neighbors[v] else p for (i,j),v in index.items() for p in [settled[v]]]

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
        front[v]=m.vertex(settled[v],shade)
        back[v]=m.vertex(settled[v]-.0022*normals[v],shade)
    for f in faces:
        m.face([front[v] for v in f],material)
        m.face([back[v] for v in reversed(f)],material)
        for v,w in zip(f,f[1:]+f[:1]):
            if rims[min(v,w),max(v,w)]==1:
                m.face((front[w],front[v],back[v],back[w]),material)
    edge="linen_edge" if material=="linen" else "blue_edge"

    def mark(keys, radius, mat=edge, closed=False):
        ids=[index[i] for i in keys if i in index]
        if len(ids)>1:
            path=[settled[v]+normals[v]*(radius*.46) for v in ids]
            cord(m,path+path[:1] if closed else path,radius,mat,5)

    for j in (0,nv):
        spans=[range(nu+1)] if style!="pants" else [range(nu//2-1),range(nu//2+2,nu+1)]
        for span in spans:
            mark([(i,j) for i in span],.00235)
    if collar:
        shoulder_end=fold-arc//2-4
        for i in (0,nu):
            mark([(i,j) for j in range(shoulder_end,nv-shoulder_end+1)],.00265)
        # Bound neck and overlapping lapel stitched onto the settled front.
        def sample(u,v):
            i,j=min(nu-1,int(u)),min(nv-1,int(v))
            fu,fv=u-i,v-j
            a,b,c,d=[index[k] for k in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            p=settled[a].lerp(settled[b],fu).lerp(settled[d].lerp(settled[c],fu),fv)
            normal=normals[a].lerp(normals[b],fu).lerp(normals[d].lerp(normals[c],fu),fv)
            return p+normal*.0021
        mid=nu*.50
        for sign in (-1,1):
            path=[sample(mid+sign*(1.1+1.8*sin(pi*s/2)), 8.2+4.8*s+.5*sin(pi*s))
                  for s in [i/16 for i in range(17)]]
            cord(m,path,.0033,"blue_edge",6)
        path=[sample(mid+.93+.31*sin(j*.36+seed),j*.42) for j in range(2,21)]
        cord(m,path,.0023,"blue_edge",5)
        for j in (3.2,5.2,7.2):
            path=[sample(mid+u,j+.20*sin(u*2.7)) for u in [-1.34,-.68,0,.73,1.59]]
            cord(m,path,.00135,"linen_edge",5)
    if style in {"shirt","pants"}:
        # The patch is cut from the final panel rather than placed on an approximated plane.
        left = 3 if seed%2 else nu-7
        patch_faces=[]
        patch_ids={}
        for j in range(1,4):
            for i in range(left,left+4):
                keys=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
                if not all(k in index for k in keys):
                    continue
                face=[]
                for k in keys:
                    v=index[k]
                    if k not in patch_ids:
                        patch_ids[k]=(m.vertex(settled[v]+normals[v]*.0042,.38),
                                      m.vertex(settled[v]+normals[v]*.0027,.38))
                    face.append(patch_ids[k])
                patch_faces.append(face)
        patch_edges=Counter(tuple(sorted((a,b))) for f in patch_faces for a,b in zip(f,f[1:]+f[:1]))
        patch_mat="patch_ochre" if seed in (4,7) else "patch"
        for f in patch_faces:
            m.face([a for a,b in f],patch_mat)
            m.face([b for a,b in reversed(f)],patch_mat)
            for a,b in zip(f,f[1:]+f[:1]):
                if patch_edges[tuple(sorted((a,b)))]==1:
                    m.face((a[0],b[0],b[1],a[1]),patch_mat)
        for j in (1,4):
            for i in range(left,left+4):
                keys=((i,j),(i+1,j))
                if all(k in patch_ids for k in keys):
                    a,b=(Vector(m.points[patch_ids[k][0]]) for k in keys)
                    normal=normals[index[keys[0]]]*.00075
                    cord(m,[a.lerp(b,.19)+normal,a.lerp(b,.70)+normal],.00085,"stitch",4)
    if style=="towel" and seed==13:
        for i in range(2,6):
            v=index[i,0]
            p=settled[v]
            cord(m,[p,p+Vector((.002,.001,-.004)),p+Vector((.001,0,-.007))],.00065,edge,4)


def laundry(m, kind, revision, cloth_builder=folded_cloth):
    rack(m,kind,1)
    patterns = [
        [(-.96,.61,.57,"indigo",7,"shirt"),(-.28,.39,.68,"indigo_dark",4,"pants"),
         (.33,.60,.54,"indigo_fade",6,"shirt"),(.94,.33,.40,"linen",13,"towel")],
        [(-.48,1.38,.94,"linen",3,"sheet"),(.75,.67,.58,"indigo_dark",8,"shirt")],
        [(-.91,.41,.51,"linen",5,"towel"),(.68,.44,.48,"indigo_fade",12,"towel")],
    ]
    for pattern in patterns[kind]:
        cloth_builder(m,*pattern)


def torn_paper(m, nu, nv, shape, seed):
    """Constrain the triangulation to a hand-drafted rip in unwrapped paper."""
    rng=Random(seed+398)
    center=(.248,.52)
    outline=[]
    for i in range(33):
        a=i*tau/33
        r=rng.uniform(.73,1.22)
        u=center[0]+r*(.065*cos(a)+.029*sin(a))
        v=center[1]+r*.132*sin(a)+.019*sin(3*a)
        outline.append(Vector((u,v)))
    pts=[Vector((i/nu,j/nv)) for j in range(nv+1) for i in range(nu+1)]
    start=len(pts)
    pts+=outline
    boundary=[(start+i,start+(i+1)%len(outline)) for i in range(len(outline))]
    left=set(range(0,start,nu+1))
    right={k+nu for k in left}
    lines=boundary+[(j*(nu+1)+i,j*(nu+1)+i+1) for j in (0,nv) for i in range(nu)]
    lines += [(k,k+nu+1) for k in sorted(left|right) if k<nv*(nu+1)]
    points, _, faces, *_=delaunay_2d_cdt(pts,lines,[list(range(start,len(pts)))],0,1e-7)

    def inside(p):
        crossings=0
        for a,b in zip(outline,outline[1:]+outline[:1]):
            if (a.y>p.y)!=(b.y>p.y):
                crossings += p.x < a.x+(p.y-a.y)*(b.x-a.x)/(b.y-a.y)
        return crossings%2

    def distance(p):
        best=1
        for a,b in zip(outline,outline[1:]+outline[:1]):
            d=b-a
            t=max(0,min(1,(p-a).dot(d)/d.length_squared))
            best=min(best,(p-a-d*t).length)
        return best

    front,back,edges={}, {}, Counter()
    quads=[]
    for face in faces:
        center= sum((points[i] for i in face),Vector((0,0)))/len(face)
        if inside(center):
            continue
        keys=[]
        for i in face:
            u,v=points[i]
            key=(round(u%1,7),round(v,7))
            if key not in front:
                d=distance(points[i])
                # Curl alternates across the cut, with the heavier lower flap kicked outward.
                lift=exp(-(d/.019)**2)*(.0035+.007*sin(u*96+v*26)+.009*sin(v*12-u*19)**2)
                a=tau*u
                p=Vector(shape(u,v))+lift*Vector((cos(a),sin(a),.15*sin(v*34)))
                wear=paper_wear(u,v,10)+.68*exp(-(d/.065)**2)
                front[key]=m.vertex(p,wear)
                back[key]=m.vertex(p-.00044*Vector((cos(a),sin(a),0)),wear)
            keys.append(key)
        edges.update(tuple(sorted((a,b))) for a,b in zip(keys,keys[1:]+keys[:1]))
        quads.append(keys)
    for f in quads:
        m.face([front[k] for k in f],"paper_old")
        m.face([back[k] for k in reversed(f)],"paper_old")
        for a,b in zip(f,f[1:]+f[:1]):
            if edges[tuple(sorted((a,b)))]==1:
                m.face((front[b],front[a],back[a],back[b]),"paper_edge")
    for i in (0,4,7,11,14,19,24,28):
        u,v=outline[i]
        k=(round(u,7),round(v,7))
        p=Vector(m.points[front[k]])
        d=Vector((.248-u,.52-v))
        tip=Vector(shape(u+.03*d.x,v+.04*d.y))
        cord(m,[p,p.lerp(tip,.49)+Vector((0,.0017,.0012)),p.lerp(tip,.78)],
             .00022,"paper_edge",4,i)


def paper_wear(u,v,hoops):
    return .53*max(0,cos(tau*hoops*v))**9+.45*max(0,(v-.81)/.19)


def lantern(m,paper,top,scale,seed,mini=False):
    rng=Random(seed)
    hoops=5 if mini else 10
    def at(x,y,z):
        return (x*scale,y*scale,top+z*scale)
    def shape(u,v,skin=True):
        a=tau*u
        w=sin(pi*v)
        profile=.066+.091*w**.73+.008*w*(v-.30)
        ripple=w*(.0015*sin(13*a+v*7)+.0012*sin(7*a-v*3))
        radius=profile+ripple
        if skin:
            radius -= (.0025+.0012*sin(4*a+v*8)**2)*(1-cos(tau*hoops*v))*.5
        return at(radius*cos(a)+.004*sin(v*5+seed),radius*sin(a),
                  -.345+.252*v+.0017*w*sin(5*a+seed))
    if paper=="paper_old":
        torn_paper(m,28,30,shape,seed)
    else:
        m.shell(20 if mini else 32,hoops*(2 if mini else 3),shape,paper,.00045*scale,
                lambda u,v:(-cos(u*tau),-sin(u*tau),0),periodic=True,
                wear=lambda u,v:paper_wear(u,v,hoops))
    for i in range(hoops+1):
        v=i/hoops
        steps=14 if mini else 24
        hoop=[shape(j/steps,v,False) for j in range(steps+1)]
        cord(m,[(x*.966,y*.966,z) for x,y,z in hoop],.0015*scale,"rib",4,i)
    if paper=="paper_old":
        for a in (.065,.44,.63,.95):
            path=[shape(a,i/14,False) for i in range(15)]
            cord(m,[(x*.944,y*.944,z) for x,y,z in path],.00165*scale,"rib",4)
    for z,flip in [(-.091,1),(-.346,-1)]:
        levels=[(-.013,.047),(-.010,.061),(-.004,.074),(.006,.072),(.011,.060),(.015,.050)]
        zs=sorted((z+flip*d,r) for d,r in levels)
        m.tube([at(0,0,v) for v,r in zs],[scale*r for v,r in zs],
               lambda i,j:"cap_edge" if i in (1,3) else "cap", 14 if mini else 24,
               seed+int(flip),.055)
        cord(m,[at(0,0,z),at(0,0,z+.021*flip)],.007*scale)
    knot(m,at(0,0,-.372),.019*scale,loops=1.75,wire=.0036*scale,mat="tassel_dark",tail=False)
    count=8 if mini else 18
    for i in range(count):
        a=tau*i/count+rng.uniform(-.15,.15)
        end=-.387-rng.uniform(.075,.112)
        r=rng.uniform(.009,.017)
        path=[at(r*cos(a),r*sin(a),-.374),at(1.23*r*cos(a),1.24*r*sin(a),-.417),
              at(1.48*r*cos(a)+rng.uniform(-.004,.004),1.52*r*sin(a),end)]
        m.tube(path,[.0027*scale,.0021*scale,.00085*scale],
               "tassel" if i%4 else "tassel_dark",5,seed+i,.12)


def lamps(m,kind,revision):
    hanging_loop(m,0,0,.85 if kind==3 else 1,iron=True)
    if kind<3:
        lantern(m,("paper_red","paper_old","paper_white")[kind],0,(1.02,1,.99)[kind],25+kind)
    else:
        for i in range(3):
            z=-.021-i*.284
            lantern(m,"paper_red",z,.65-i*.026,73+i,True)
            if i<2:
                cord(m,[(0,0,z-.22),(.008,.008,z-.29),(0,0,z-.384)],.004,"hemp",6)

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
    seam=[[(j+rng.uniform(-.065,.065),k+rng.uniform(-.105,.105) if 0<k<courses else k)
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
                            [64,13,22,1])[0]
            corners=[border[k][j],border[k][nxt],border[k+1][nxt],border[k+1][j]]
            if (seed+j*29+k*71)%223==0 and k>1:
                m.face(corners,"corn_core")
                continue
            # Use a fully shaped shoulder on exposed kernels. The crowns between
            # neighboring ears keep the same raised silhouette with fewer facets.
            h=rng.uniform(.0032,.0045)*(1-.64*(k/courses)**5)
            ray=axis*cos(tau*mid_u/columns)+side*sin(tau*mid_u/columns)
            exposed=ray.y>.42
            if exposed:
                shoulder=[m.vertex(point(mid_u+(u-mid_u)*.49,mid_v+(v-mid_v)*.58,h),.64)
                          for u,v in coords]
                cup=m.vertex(point(mid_u+.035,mid_v+.035,h*.94),.56)
                for s in range(4):
                    n=(s+1)%4
                    m.face((corners[s],corners[n],shoulder[n],shoulder[s]),mat)
                    m.face((shoulder[s],shoulder[n],cup),mat)
            else:
                a=m.vertex(point(mid_u-.10,mid_v-.20,h),.61)
                b=m.vertex(point(mid_u+.10,mid_v+.20,h*.95),.61)
                i,j,k0,l=corners
                for f in ((i,j,a),(j,k0,b),(k0,l,b),(l,i,a),(a,j,b),(a,b,l)):
                    m.face(f,mat)
    for k in (0,courses):
        center=m.vertex(base+d*(length*k/courses),.3)
        for j in range(columns):
            m.face((center,border[k][j],border[k][(j+1)%columns]),"corn_core")


def corn(m, cob_builder=cob, stem_origin=None, leaf_vein=None):
    rng=Random(846)
    hanging_loop(m,0,0)
    cord(m,[(0,0,-.085),(.006,0,-.18),(-.003,.006,-.30)],.009)
    knot(m,(.003,.003,-.115),.027,loops=3.1,wire=.0045)
    for i in range(10):
        band=0 if i<4 else 1 if i<7 else 2
        slot=i-([0,4,7][band])
        a=tau*slot/(4 if band==0 else 3)+band*.77+.18
        d=unit((.34*cos(a),.34*sin(a),-1))
        side=unit(d.cross((0,1,0)))
        up=d.cross(side)
        base=Vector((.063*cos(a),.062*sin(a),-.152-.081*band+rng.uniform(-.019,.014)))
        length=rng.uniform(.206,.252)
        width=rng.uniform(.028,.036)
        anchor=(0,0,-.105-.028*band) if stem_origin is None else stem_origin(a,band,i)
        cord(m,[anchor,base+d*.023],.005,"husk_dark",5)
        cob_builder(m,base,d,length,width,347+i*19)
        for j in range(2 if i%2==0 else 1):
            ray=side*cos(a+2.8*j)+up*sin(a+2.8*j)
            p=base+d*.025+ray*.017
            q=base-d*rng.uniform(.12,.20)+ray*rng.uniform(.074,.129)
            q.z=min(-.069-.01*j,q.z-.074*band)
            p=ribbon(m,p,q,rng.uniform(.015,.027),"husk" if j!=1 else "husk_dark",
                     10+i*9+j,7,.048)
            if i%2==0:
                vein=leaf_vein(p) if leaf_vein else [
                    Vector(p(.49,k/14))+Vector((0,.0009,0)) for k in range(1,12)]
                cord(m,vein,.001,"husk_dark",4,i)


def dried(m,kind,revision):
    if kind==0:
        corn(m)
    else:
        (chilies,garlic,greens)[kind-1](m,revision)


