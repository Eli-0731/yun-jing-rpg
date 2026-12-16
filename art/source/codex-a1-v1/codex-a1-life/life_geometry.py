"""Deterministic geometric construction for the Qingxi Village life props."""
from math import cos, sin, tau, pi, sqrt, exp
from random import Random

import bpy
from mathutils import Vector


def unit(v):
    return Vector(v).normalized()


class Model:
    def __init__(self):
        self.points = []
        self.faces = []
        self.colors = []

    def vertex(self, p, wear=.5):
        self.points.append(tuple(p))
        self.colors.append(wear)
        return len(self.points) - 1

    def face(self, ids, material, smooth=True):
        self.faces.append((tuple(ids), material, smooth))

    def tube(self, path, radii, mat, sides=8, seed=0, rugged=.06, profile=None, paint=None):
        path = list(map(Vector, path))
        rng = Random(seed)
        phases = [rng.uniform(-1, 1) for _ in range(sides)]
        circles = []
        closed = len(path)>3 and (path[0]-path[-1]).length<1e-6
        if closed:
            path.pop()
        for i, p in enumerate(path):
            prev=(i-1)%len(path) if closed else max(0,i-1)
            following=(i+1)%len(path) if closed else min(i+1,len(path)-1)
            tangent = unit(path[following]-path[prev])
            ref = Vector((0, 1, 0))
            if abs(tangent.dot(ref)) > .94:
                ref = Vector((1, 0, 0))
            side = unit(ref.cross(tangent))
            other = tangent.cross(side)
            ring = []
            for j in range(sides):
                a = j * tau / sides
                r = radii[i] * (1 + rugged * (phases[j] + .35*sin(j*2.3+i*1.2)))
                if profile:
                    r *= profile(i, a)
                w = paint(i, a) if paint else .5 + .14 * phases[j]
                ring.append(self.vertex(p + r * (cos(a)*side + sin(a)*other), w))
            circles.append(ring)
        for i in range(len(path) if closed else len(path)-1):
            ni=(i+1)%len(path)
            for j in range(sides):
                k = (j+1) % sides
                face_mat = mat(i, j) if callable(mat) else mat
                self.face((circles[i][j], circles[i][k], circles[ni][k], circles[ni][j]), face_mat)
        if closed:
            return
        for ring, p, reverse, i in ((circles[0], path[0], True, 0),
                                    (circles[-1], path[-1], False, len(path)-2)):
            center = self.vertex(p)
            for j in range(sides):
                k = (j+1) % sides
                f = (center, ring[k], ring[j]) if reverse else (center, ring[j], ring[k])
                self.face(f, mat(i, j) if callable(mat) else mat, False)

    def shell(self, nu, nv, pos, mat, thickness, offset, skip=None, periodic=False, wear=None):
        """Create two surfaces and bridge their true boundary, including any tear."""
        front, back, boundary = {}, {}, {}
        def ids(key):
            if key not in front:
                i, j = key
                u, v = i/nu, j/nv
                p = Vector(pos(u, v))
                w = wear(u, v) if wear else .5
                front[key] = self.vertex(p, w)
                back[key] = self.vertex(p + Vector(offset(u, v)) * thickness, w)
            return front[key], back[key]

        for j in range(nv):
            for i in range(nu):
                if skip and skip(i, j):
                    continue
                k = (i+1) % nu if periodic else i+1
                corners = ((i,j), (k,j), (k,j+1), (i,j+1))
                pairs = [ids(key) for key in corners]
                self.face([p[0] for p in pairs], mat)
                self.face([p[1] for p in reversed(pairs)], mat)
                for a, b in zip(corners, corners[1:]+corners[:1]):
                    if (b,a) in boundary:
                        del boundary[b,a]
                    else:
                        boundary[a,b] = True
        for a, b in boundary:
            self.face((front[b], front[a], back[a], back[b]), mat)

    def mesh(self, name, collection, materials):
        import bmesh
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], [f[0] for f in self.faces])
        mesh.update()
        palette = list(dict.fromkeys(f[1] for f in self.faces))
        indices = {mat: i for i, mat in enumerate(palette)}
        for key in palette:
            mesh.materials.append(materials[key])
        for p, (_, mat, smooth) in zip(mesh.polygons, self.faces):
            p.material_index = indices[mat]
            p.use_smooth = smooth
        attr = mesh.attributes.new("wear", "FLOAT", "POINT")
        attr.data.foreach_set("value", self.colors)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new(name, mesh)
        collection.objects.link(ob)
        return ob


def cord(m, path, r, mat="hemp", sides=6, seed=0):
    m.tube(path, [r]*(len(path)-1)+[r*.74], mat, sides, seed, .10)


def knot(m, p, radius, axis="Z", loops=3.3, wire=None, mat="hemp", tail=True):
    p = Vector(p)
    wire = wire or radius*.18
    pitch = wire*1.8
    path = []
    for i in range(round(loops*14)+1):
        t = i/14
        a = tau*t
        rr = radius * (1 + .07*sin(a*3+t))
        x, y, z = rr*cos(a), rr*sin(a), (t-loops/2)*pitch
        path.append(p + Vector((z,x,y) if axis=="X" else (x,y,z)))
    if tail:
        last = path[-1]
        path += [last + Vector((radius*.18,radius*.46,-radius*.48)),
                 last + Vector((radius*.70,radius*.38,-radius*1.25)),
                 last + Vector((radius*.81,radius*.17,-radius*1.77))]
    cord(m, path, wire, mat, 6)


def rack(m, kind, revision):
    rng = Random(120+kind)
    for side, x, flip in [(0,-1.36,1),(1,1.36,-1)]:
        z = 1.9 + (0.009 if side else -.009)
        trunk = [(x-.06*flip,.015,0),(x-.06*flip,.015,.10),(x-.025*flip,.015,.29),
                 (x+.017*flip,-.015,.56),(x+.036*flip,-.039,.92),(x+.032*flip,-.014,1.27),
                 (x+.016*flip,.013,1.52),(x,.013,z-.146),
                 (x-.013*flip,-.039,z-.060),(x-.040*flip,-.103,z+.081),
                 (x-.064*flip,-.131,z+.162+rng.uniform(-.03,.03))]
        def peel(i,a):
            return .5+.30*sin(a+side*1.4+i*.16)+.14*sin(a*3+i*.52)+.07*sin(7*a+i*1.1)
        m.tube(trunk,[.074,.067,.060,.056,.058,.052,.055,.055,.049,.040,.028],
               "bark",17,side+12,.15,paint=peel)
        fork=[(x+.012*flip,.022,z-.20),(x+.024*flip,.077,z-.112),
              (x+.051*flip,.099,z+.026),(x+.099*flip,.143,z+.136),
              (x+.11*flip,.153,z+.20-rng.random()*.04)]
        m.tube(fork,[.043,.049,.036,.025,.018],"bark",13,side+22,.17,paint=peel)
        # Broken side twigs, exposed end grain, and a broad cross lashing.
        m.tube([(x+.032*flip,-.017,1.25),(x+.095*flip,-.037,1.32),(x+.112*flip,-.04,1.355)],
               [.032,.024,.015],"sapwood",9,82+side,.14)
        knot(m,(x,.016,z),.047,axis="X",loops=4.1,wire=.0042)
        lash=[(x+.054*flip,.073,z+.050),(x+.045*flip,-.017,z+.055),
              (x+.031*flip,-.091,z+.015),(x+.004*flip,-.104,z-.058),
              (x-.027*flip,-.064,z-.105),(x-.034*flip,.038,z-.101),
              (x-.026*flip,.086,z-.067),(x-.003*flip,.091,z+.021)]
        cord(m,lash,.0047)
        if revision:
            cord(m,[(x+.054*flip,.068,z+.040),(x+.067*flip,.049,z+.020),
                    (x+.087*flip,.072,z-.005),(x+.085*flip,.108,z-.063)],.004)
    # A hollow culm. The jagged end and open longitudinal split share the connected shell.
    nodes = [-1.30,-.94,-.53,-.11,.29,.73,1.12,1.46]
    xs = sorted({-1.6,-1.585,-1.57,-1.53,1.49,1.51,1.55,1.6} |
                {round(x+d,4) for x in nodes for d in (-.032,-.012,-.005,.006,.014,.033)})
    def bamboo(u,v):
        i=min(len(xs)-2,int(v*(len(xs)-1)))
        t=v*(len(xs)-1)-i
        x=xs[i]*(1-t)+xs[i+1]*t
        a=tau*u
        z=1.9-.017*(1-(x/1.6)**2)+.007*x
        r=.039-.005*(x/1.6)+.009*max(exp(-((x-n)/.009)**2) for n in nodes)
        r*=1+.037*sin(3*a+.9*x)
        edge=max(0,(x-1.48)/.12)
        x+= edge*min(0,.012*sin(3*a)+.008*sin(7*a)-.009)
        return (x,.014*cos(x*1.8)+r*cos(a),z+r*sin(a))
    def gap(i,j):
        if j < len(xs)-6:
            return False
        return (i==3 and j>=len(xs)-5) or (i==4 and j>=len(xs)-3)
    m.shell(23,len(xs)-1,bamboo,"bamboo",.006,
            lambda u,v:(0,-cos(tau*u),-sin(tau*u)),skip=gap,periodic=True,
            wear=lambda u,v:.45+.34*max(exp(-((xs[round(v*(len(xs)-1))]-n)/.012)**2) for n in nodes))
    # A splinter at the cracked tip is brighter than the exterior skin.
    cord(m,[(1.42,.030,1.929),(1.48,.027,1.938),(1.55,.026,1.940),(1.578,.015,1.934)],.003,"sapwood",5)


def drape(x, w, length, seed, mode):
    def point(u,v):
        q=2*u-1
        front=v < .5
        t=abs(v-.5)*2
        sag=(.011+.021*abs(q)**2)*sin(q*4.6+seed)
        if mode=="shirt":
            width=w*(.88+.10*t+.035*sin(t*4+seed))
        elif mode=="pants":
            width=w*(.99-.075*t)
        else:
            width=w*(1-.06*sin(pi*t)+.025*sin(q*8+seed)*t)
        xx=x+q*width*.5+.038*t*t*sin(seed+q*1.9)
        zz=1.9-.017*(1-(xx/1.6)**2)+.007*xx
        wrap=min(1,t/.11)
        loft=.046*cos(pi/2*wrap)
        yy=(.053*sin(pi/2*wrap))*(1 if front else -1)+.014*cos(xx*1.8)
        if t>.11:
            d=(t-.11)/.89
            zz-= d*length*(1 if front else .87)
            zz+=sag*d+.021*d**3*sin(q*14+seed)
            folds=(.027*sin(q*12+.75*d+seed)+.014*sin(q*22-3*d+seed)
                   +.010*sin(q*27+8*d+seed))
            yy+=folds*sin(pi/2*d)+.022*d*sin(q*4.5+seed)
            yy+= (1 if front else -1)*.019*d
            if mode=="pants":
                xx+= (.025 if q>0 else -.022)*max(0,d-.45)
        return (xx,yy,zz+loft)
    return point


def cloth(m, x, width, length, mat, seed, mode, revision):
    p=drape(x,width,length,seed,mode)
    nu,nv=(20,24) if mode!="sheet" else (38,34)
    def skip(i,j):
        q=abs((i+.5)/nu-.5)
        t=abs((j+.5)/nv-.5)*2
        if mode=="shirt":
            return q < .123*(1-t/.27) and t<.27
        if mode=="pants":
            return q < .11*(t-.41)/.59 and t>.50
        return False
    def weather(u,v):
        t=abs(v-.5)*2
        return .26 + .45*max(0,(t-.84)/.16) + .21*max(0,1-min(u,1-u)*18)
    m.shell(nu,nv,p,mat,.0034,lambda u,v:(0,-1 if v<.5 else 1,-.15),
            skip=skip,wear=weather)
    for v in [0,1]:
        if mode=="pants":
            parts=[(.008,.407),(.593,.992)]
        else:
            parts=[(.001,.999)]
        for a,b in parts:
            path=[Vector(p(a+(b-a)*i/23,v))+Vector((0,.0015 if v==0 else -.0015,.003))
                  for i in range(24)]
            cord(m,path,.0037 if mode=="sheet" else .0032,"linen_edge" if "linen" in mat else "blue_edge",5)
    if mode=="shirt":
        # Loose three-quarter sleeves with open cuffs. The upper ends tuck under each shoulder.
        for sign in (-1,1):
            mid=Vector(p(.03 if sign<0 else .97,.39))
            def sleeve(u,v):
                a=tau*u
                center=Vector((mid.x,.015,mid.z))+Vector((sign*(-.045+.211*v),.028*v,-.026-.166*v-.046*v*v))
                return center+Vector((sign*(.028+.021*v)*cos(a),(.036+.014*sin(pi*v)+.005*v)*sin(a),
                                      (.095-.023*v)*cos(a)))
            m.shell(12,7,sleeve,mat,.0032,
                    lambda u,v:(0,-sin(tau*u),-.55*cos(tau*u)),periodic=True,
                    wear=lambda u,v:.25+.62*v**5)
            cord(m,[sleeve(i/24,1) for i in range(25)],.0043,"blue_edge",5)
        def lapel(t, side):
            return Vector(p(.5+side*(.10*(1-t)+.012*t),.46-.137*t))+Vector((0,.006,.002))
        for side in (-1,1):
            cord(m,[lapel(i/13,side) for i in range(14)],.0032,"blue_edge",5)
        cord(m,[Vector(p(.50-.035*i/17,.323-.302*i/17))+Vector((0,.006,0))
                for i in range(18)],.003,"blue_edge",5)
        for j in range(4):
            center=Vector(p(.493-.010*j,.296-.068*j))+Vector((0,.012,0))
            cord(m,[center+Vector((dx,.002*cos(k*pi/2),.005*sin(k*pi/2)))
                    for k,dx in enumerate((-.030,-.014,0,.014,.029))],.0026,"linen_edge",5)
    if mode in ("shirt","pants") or (revision and mode=="towel"):
        u0=.16 if seed%2 else .66
        v0=.056 if seed%2 else .105
        def patch(u,v):
            u=u0+.142*u+.020*v+.005*sin(v*7)
            v=v0+.111*v+.005*sin(u*8)
            i,j=int(u*nu),int(v*nv)
            a,b=u*nu-i,v*nv-j
            low=Vector(p(i/nu,j/nv)).lerp(Vector(p((i+1)/nu,j/nv)),a)
            high=Vector(p(i/nu,(j+1)/nv)).lerp(Vector(p((i+1)/nu,(j+1)/nv)),a)
            return low.lerp(high,b)+Vector((0,.008,0))
        m.shell(7,7,patch,"patch" if "linen" not in mat else "linen_edge",
                .0014,lambda u,v:(0,-1,0),wear=lambda u,v:.4)
        if revision:
            for i in range(7):
                for side in (.07,.92):
                    a=Vector(patch(.07+i*.13,side))+Vector((0,.003,0))
                    b=Vector(patch(.115+i*.13,side+.026))+Vector((0,.003,0))
                    cord(m,[a,b],.0017,"stitch",4)


def laundry(m, kind, revision):
    rack(m,kind,revision)
    if kind==0:
        for data in [(-.92,.51,.58,"indigo",7,"shirt"),(-.28,.32,.70,"indigo_dark",4,"pants"),
                     (.31,.50,.54,"indigo_fade",6,"shirt"),(.94,.34,.43,"linen",13,"towel")]:
            cloth(m,*data,revision)
    elif kind==1:
        cloth(m,-.47,1.42,.96,"linen",3,"sheet",revision)
        cloth(m,.76,.55,.59,"indigo_dark",8,"shirt",revision)
    else:
        cloth(m,-.91,.40,.53,"linen",5,"towel",revision)
        cloth(m,.68,.43,.49,"indigo_fade",12,"towel",revision)


def hanging_loop(m,x,z,scale=1,iron=False):
    # Curve reaches exactly Z=0 once the wire radius is accounted for.
    radius=.0035*scale if iron else .0043*scale
    pts=[(x+dx*scale, .004*sin(i*.62)*scale, z+dz*scale)
         for i,(dx,dz) in enumerate([(.014,-.032),(.023,-.018),(.014,-.008),(0,-.0043),
            (-.014,-.009),(-.021,-.022),(-.016,-.034),(-.005,-.045),(0,-.059)])]
    cord(m,pts,radius,"iron" if iron else "hemp",7)
    cord(m,[(x,-.001,z-.055*scale),(x+.005*scale,.001,z-.075*scale),
            (x+.001*scale,0,z-.105*scale)],.005*scale,"hemp")


def lantern(m, paper, top, scale, seed, revision, mini=False):
    rng=Random(seed)
    def at(x,y,z):
        return (x*scale,y*scale,top+z*scale)
    def profile(v):
        return .068+.088*sin(pi*v)**.71 + .010*sin(pi*v)*(v-.3)
    def shape(u,v,skin=True):
        a=tau*u
        w=sin(pi*v)
        ripple=(.0015*sin(a*13+v*7)+.0015*sin(a*7-v*3))*w
        rib=(cos(tau*(5 if mini else 10)*v)-1)*(.0018 if revision else .0012) if skin else 0
        r=profile(v)+ripple+rib
        return at(r*cos(a)+.004*sin(v*5+seed),r*sin(a),-.345+.252*v+.0021*w*sin(5*a+seed))
    is_torn=paper=="paper_old"
    nu,nv=(20,10) if mini else (30,30)
    def torn(i,j):
        a=(i+.5)/nu
        v=(j+.5)/nv
        return ((a-.225)/.058)**2+((v-.50)/(.147 if revision else .108))**2 < 1+.32*sin(i*7+j*2)
    def skin_position(u,v):
        if is_torn and revision and .15<u<.30 and .30<v<.69:
            weight=sin(pi*(u-.15)/.15)*sin(pi*(v-.30)/.39)
            u+=weight*.013*sin(v*93+u*36)
            v+=weight*.018*sin(u*147-v*21)
        x,y,z=shape(u,v)
        if is_torn and .15<u<.30 and .30<v<.69:
            fac=1+.012*(.5+.5*sin(tau*(u*37+v*5)))
            x,y=x*fac,y*fac
            z+=.002*sin(u*100+v*24)
        return x,y,z
    m.shell(nu,nv,skin_position,paper,.00125*scale,
            lambda u,v:(-cos(u*tau),-sin(u*tau),0),skip=torn if is_torn else None,periodic=True,
            wear=lambda u,v:.18+.70*max(0,cos(tau*(5 if mini else 10)*v))**4+
                .24*(max(0,(.18-v)/.18)+max(0,(v-.88)/.12)))
    for i in range(11):
        if mini and i%2:
            continue
        v=i/10
        steps=18 if not mini else 12
        hoop=[shape(j/steps,v,False) for j in range(steps+1)]
        hoop=[(x*.960,y*.960,z) for x,y,z in hoop]
        cord(m,hoop,.00185*scale,"rib",4,i)
    # Uprights behind the torn paper. All single lanterns carry a visible mouth ring.
    if is_torn:
        for a in (.189,.26,.59,.90):
            path=[shape(a,i/16,False) for i in range(17)]
            cord(m,[(x*.935,y*.935,z) for x,y,z in path],.0021*scale,"rib",5)
        if revision:
            for u,v in [(.178,.45),(.275,.55),(.213,.63),(.247,.36),(.187,.54)]:
                tip=Vector(skin_position(u,v))
                inner=tip*.98+Vector((-.006,.005,top*.02))
                cord(m,[tip,inner+Vector((0,0,.005)),inner+Vector((0,.001,-.004))],
                     .0009*scale,"paper_edge",4)
    for z,flip in [(-.091,1),(-.346,-1)]:
        levels=[(-.013,.047),(-.010,.061),(-.004,.074),(.006,.072),(.011,.060),(.015,.050)]
        zs=sorted((z+flip*d,r) for d,r in levels)
        m.tube([at(0,0,v) for v,r in zs],[scale*r for v,r in zs],
               lambda i,j:"cap_edge" if i in (1,3) else "cap", 14 if mini else 28,
               seed+int(flip),.055)
        cord(m,[at(0,0,z),at(0,0,z+.021*flip)],.0085*scale)
    knot(m,at(0,0,-.372),.019*scale,loops=2.05,wire=.0038*scale,mat="tassel_dark",tail=False)
    for i in range(8 if mini else 18):
        a=tau*i/(8 if mini else 18)+rng.uniform(-.15,.15)
        length=rng.uniform(.075,.112)
        end= -.387-length
        r=rng.uniform(.011,.017)
        path=[at(r*cos(a),r*sin(a),-.374),at(1.16*r*cos(a),1.16*r*sin(a),-.407),
              at(1.36*r*cos(a)+.003,1.36*r*sin(a),end+.024),
              at(1.58*r*cos(a)+rng.uniform(-.005,.005),1.58*r*sin(a),end)]
        m.tube(path,[.0030*scale,.0025*scale,.0023*scale,.0011*scale],
               "tassel" if i%4 else "tassel_dark",4,seed+i,.13)


def lamps(m,kind,revision):
    if kind<3:
        hanging_loop(m,0,0,iron=True)
        lantern(m,("paper_red","paper_old","paper_white")[kind],0,
                (1.02,1,.99)[kind],25+kind,revision)
    else:
        hanging_loop(m,0,0,.85,iron=True)
        for i in range(3):
            z=-.021-i*.284
            lantern(m,"paper_red",z,.65-i*.026,73+i,revision,True)
            if i<2:
                cord(m,[(0,0,z-.22),(.008,.008,z-.29),(0,0,z-.384)],.004,"hemp",6)


def ribbon(m, a, b, width, mat, seed, nv=8, curled=.05):
    rng=Random(seed)
    a,b=Vector(a),Vector(b)
    d=b-a
    across=unit((rng.uniform(.7,1),rng.uniform(-.6,.6),rng.uniform(-.2,.2)))
    out=unit(d.cross(across))
    phase=rng.uniform(0,tau)
    def p(u,v):
        q=u*2-1
        w=(sin(pi*v)**.78+.04)*width*(.84+.16*sin(v*15+phase))
        p=a+d*v+across*(q*w+curled*.44*v*v*sin(v*6+phase))
        p+=out*(sin(v*5+phase)*curled*v+(q*q-.23)*w*
                (.42+sin(v*8+phase))+.14*w*sin(q*9+v*18))
        return p
    m.shell(4,nv,p,mat,.0016, lambda u,v:out,wear=lambda u,v:.18+.48*abs(2*u-1)**2)
    return p


def kernel(m,c,d,side,up,rx,ry,h,mat,phase):
    bottom=m.vertex(c-d*h*1.4,.35)
    top=m.vertex(c+d*h*.84,.63)
    ring=[]
    for j in range(6):
        a=j*tau/6+phase
        ring.append(m.vertex(c+side*(rx*cos(a))+up*(ry*sin(a))+d*h*.42,.45+.09*sin(a)))
    for j in range(6):
        k=(j+1)%6
        m.face((bottom,ring[k],ring[j]),mat)
        m.face((top,ring[j],ring[k]),mat)


def corn(m, revision):
    rng=Random(846)
    hanging_loop(m,0,0)
    cord(m,[(0,0,-.085),(.006,0,-.18),(-.003,.006,-.30)],.009)
    knot(m,(.003,.003,-.115),.029,loops=3.1,wire=.005)
    for i in range(12):
        band=i//4
        a=tau*(i%4)/4+band*.77+.18
        d=unit((.31*cos(a),.31*sin(a),-1))
        side=unit(d.cross((0,1,0)))
        up=d.cross(side)
        base=Vector((.063*cos(a),.062*sin(a),-.155-.082*band+rng.uniform(-.019,.014)))
        length=rng.uniform(.226,.276)
        width=rng.uniform(.025,.035)
        end=base+d*length
        cord(m,[(0,0,-.105-.028*band),base+d*.02],.0048,"husk_dark",5)
        m.tube([base,base+d*(.10*length),base+d*(.44*length),base+d*(.77*length),end],
               [width*.61,width*.75,width*.82,width*.64,width*.14],"corn_core",8,10+i,.11)
        rows=9
        sides=8
        for row in range(rows):
            t=(row+.35)/rows
            r=width*(.72+.26*sin(pi*t)-.51*t**4)
            for j in range(sides):
                aa=tau*(j+.21*(row%2))/sides
                ray=side*cos(aa)+up*sin(aa)
                tan=-side*sin(aa)+up*cos(aa)
                c=base+d*(length*t + rng.uniform(-.003,.003))+ray*(r+rng.uniform(-.0014,.0014))
                mat=rng.choices(["grain","grain_light","grain_amber","grain_brown"],[57,15,24,4])[0]
                kernel(m,c,ray,tan,d,r*.47,length/rows*.55,.0065+rng.random()*.003,mat,rng.random()*.40)
        for j in range(2 if revision and i%2==0 else 1):
            ray=side*cos(a+2.8*j)+up*sin(a+2.8*j)
            p=base+d*.023+ray*.008
            q=base-d*rng.uniform(.12,.20)+ray*rng.uniform(.083,.139)
            q.z=min(-.067-.01*j,q.z-.08*band)
            ribbon(m,p,q,rng.uniform(.017,.026),"husk" if j!=1 else "husk_dark",
                   10+i*9+j,6,.057)


def chilies(m,revision):
    rng=Random(876)
    hanging_loop(m,0,0)
    center=[(.018*sin(i*.85),.012*sin(i*.67),-.09-.056*i) for i in range(11)]
    cord(m,center,.0096)
    knot(m,center[0],.015,loops=3.1,wire=.0038)
    for i in range(35):
        band=i//4
        a=i*2.40+.4
        v=Vector(center[band])
        ray=Vector((cos(a),sin(a),0))
        sideways=Vector((-sin(a),cos(a),0))
        q=v+ray*rng.uniform(.040,.068)+Vector((0,0,-.026))
        s=q+ray*.020+Vector((0,0,-.019))
        stem=[v,v+ray*.021+Vector((0,0,.012)),q+Vector((0,0,.015)),s]
        m.tube(stem,[.0024,.003,.003,.0047],"stem",6,i,.17)
        length=rng.uniform(.130,.219)*(1-band*.031)
        rad=rng.uniform(.011,.019)*(1-band*.032)
        bend=rng.uniform(-.065,.075)
        steps=10
        path=[]
        rr=[]
        for j in range(steps+1):
            t=j/steps
            path.append(s+ray*(.058*sin(pi*.83*t)-.017*t)+sideways*(bend*t*t)
                        +Vector((0,0,-length*t+.015*t**4)))
            rr.append(rad*(.37+.87*sin(pi*t)**.69)*(1-.65*t)+.0006 if j<steps else .001)
        def ridged(j, theta):
            return 1+(.18 if revision else .095)*sin(theta*4+j*.91)+.08*sin(theta*7-j*1.6)
        m.tube(path,rr,("chili_deep","chili_red","chili_russet","chili_red")[i%4],
               10,200+i,.13,ridged,paint=lambda j,a:.34+.2*sin(a+j*.75))
        m.tube([s+Vector((0,0,.003)),s,s+Vector((0,0,-.021))],
               [rad*.39,rad*.75,rad*.36],"stem",7,67+i,.16)


def garlic(m,revision):
    rng=Random(441)
    hanging_loop(m,0,0)
    for j in range(3):
        phase=j*tau/3
        path=[(.019*cos(phase+t*.55),.015*sin(phase+t*.55),-.077-t*.012)
              for t in range(51)]
        cord(m,path,.0068,"husk_dark" if j==1 else "husk",7,j)
    knot(m,(0,0,-.098),.027,loops=3.30,wire=.0041)
    for i in range(11):
        a=i*2.40
        layer=i//3
        r=.061+.013*sin(i*4.3)
        x=r*cos(a)
        y=r*sin(a)
        z=-.162-layer*.115-(i%3)*.022
        size=1-.032*i+rng.uniform(-.11,.11)
        bend=Vector((.016*cos(a),.016*sin(a),0))
        base=Vector((x,y,z))
        cord(m,[(0,0,z+.077),(x*.37,y*.37,z+.060),(x*.81,y*.81,z+.027),base],
             .008*size,"husk",6,i)
        heights=[.027,.006,-.016,-.030,-.048,-.069,-.081,-.087]
        radius=[.008,.013,.025,.046,.052,.043,.029,.017]
        path=[base+Vector((0,0,t*size))+bend*j/7 for j,t in enumerate(heights)]
        m.tube(path,[r*size for r in radius],"garlic_purple" if i%3==0 else "garlic_skin",
               24,77+i,.065,lambda j,a:1+(.14 if revision else .12)*sin(6*a+.16*j)*sin(pi*j/8),
               paint=lambda j,a:.19+.61*(j/7)**2)
        if revision:
            for j in range(2):
                a1=a+j*2.7
                ray=Vector((cos(a1),sin(a1),0))
                p=base+ray*.026+Vector((0,0,-.013))
                q=base+ray*.064+Vector((0,0,-.084))
                ribbon(m,p,q,.013,"garlic_skin",51+i*3+j,6,.012)
        if revision >= 2:
            root = path[-1]
            for f in range(13):
                a1 = f*2.39996+i
                radial=Vector((cos(a1),sin(a1),0))
                anchor=root+radial*rng.uniform(.002,.011)*size+Vector((0,0,.001))
                reach=rng.uniform(.012,.030)*size
                bend=radial*reach*.6+Vector((0,0,-reach))
                m.tube([anchor,anchor+bend*.42,anchor+bend+Vector((.002*sin(f),0,0))],
                       [.0014*size,.00086*size,.00031*size],"root",4,f,.15)
            continue
        for f in range(5):
            a1=f*tau/5+i
            root=path[-1]
            growth=Vector((cos(a1),sin(a1),-.65))
            cord(m,[root+growth*.008,root+growth*.017,root+growth*rng.uniform(.021,.031)],
                 .0017,"root",4,f)


def greens(m,revision):
    rng=Random(91)
    span=.89
    for edge in (-1,1):
        x=edge*span/2
        hanging_loop(m,x,0,.84)
        knot(m,(x,0,-.083),.015,loops=2.2,wire=.003)
    line=[(span*(i/24-.5), .008*sin(i*.24),-.078-.081*sin(i*pi/24)) for i in range(25)]
    cord(m,line,.0069)
    for i in range(7):
        p=Vector(line[2+i*3])
        center=p+Vector((rng.uniform(-.018,.019),rng.uniform(-.016,.014),-.056))
        cord(m,[p+Vector((0,0,.001)),p+Vector((.013,.007,-.02)),center],.0053)
        knot(m,center,.019,loops=2.1,wire=.003)
        for j in range(6):
            dx=rng.uniform(-.060,.057)
            dy=rng.uniform(-.052,.052)
            dz=-rng.uniform(.24,.43)*(1-.19*abs(i-3)/3)
            start=center+Vector((dx*.18,dy*.18,.014))
            end=center+Vector((dx,dy,dz))
            if j<2:
                p=ribbon(m,start,end,rng.uniform(.014,.023),"root_slice",100+i*9+j,8,.053)
            else:
                p=ribbon(m,start,end,rng.uniform(.021,.036),"leaf_brown" if j%2 else "leaf_green",
                         100+i*9+j,8,.053)
            if (revision and j==3) or j<2:
                cord(m,[p(.49,v/12) for v in range(10)],.0026 if j<2 else .0018,
                     "root_slice" if j<2 else "stem",5,j)


def dried(m,kind,revision):
    (corn,chilies,garlic,greens)[kind](m,revision)

