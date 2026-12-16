def raincoat():
    # Knotted, overlapping kerchief
    blob(V((0,-.006,1.511)),.148,.139,.137,14,.85,24,10)
    for j in range(2):
        rows=[]
        for t in seq(4):
            ring=[]
            for i in range(32):
                a=tau*i/32;r=.147+.014*sin(pi*t)+.004*sin(5*a+t*6)
                z=1.451+.069*t+.018*sin(a+.7+j*3.14)+j*.048+.006*sin(3*a)
                ring.append(V((r*sin(a),-r*.94*cos(a)-.009,z)))
            rows.append(ring)
        dr=cloth(rows,True,lambda i,h:1. if h in (0,4) else .31,12)
        shell(dr,14 if j==0 else 11,True,.88,thick=.003,window=(0,.2,1,.19))
    p=V((-.137,-.061,1.489));blob(p,.041,.035,.036,14,.77,9,5)
    for s in [-1,1]:
        rows=[[p+V((-.106*t+.021*s*t+.017*sin(t*5),-.056*t+s*.061*t,-t*(.196+.034*s)+.022*sin(pi*t)))+V((.4,s,.24))*(u-.5)*(.016+.071*sin(2.45*t)) for u in seq(4)] for t in seq(9)]
        dr=cloth(rows,False,lambda i,j:1 if j==0 else .07,14,-2.3)
        shell(dr,14,False,.93,window=win(.12,.43))
    mark('kerchief')
    # flared coir rain cape, staggered layers, ridged palm laths
    def coat(a,t):
        rx=interp([.104,.276,.305,.312,.331,.357],t)
        ry=interp([.096,.171,.188,.205,.232,.246],t)
        d=.009*sin(8*a+t*3)+.012*sin(5*a-t)
        return V(((rx+d)*sin(a)+.005*t,-(ry+d)*cos(a),1.343-.727*t+.028*sin(3*a+.8)*t-.013*sin(a)))
    grid([[coat(tau*i/32,t) for i in range(32)] for t in seq(8)],5,True,.56,rev=True)
    for h,(lo,hi,count) in enumerate([(.61,1.04,35),(.36,.784,35),(.151,.522,35),(.012,.317,31)]):
        for i in range(count):
            a=tau*(i+R(-.13,.13)+h*.45)/count;w=tau/count*R(.59,.84)
            fall=hi+R(-.053,.049);skew=R(-.114,.114)
            def leaf(u,t):
                ang=a+w*u*(1-.13*t)+skew*t
                dep=.004+.008*(h+1)+t*t*.036+.012*(1-abs(u))+.006*sin(a*11)-.026*(1-t)**6
                return coat(ang,mix(lo,fall,t))+rad(ang)*dep-Z*.016*u*t*t
            rows=[[leaf(u,t) for u in [-1,0,1]] for t in [0,.44,.83,1]]
            grid(rows,5 if i%8 else 4,False,R(.29,.79),win(.104,.62),rev=True)
            for j in range(3):
                x=R(-1,1)
                blade([leaf(x,t)+rad(a)*(-.017*(1-t)**3+.018*t*t)-Z*(.046*t**5) for t in [.12,.72,1]],R(.004,.013),side(a),pick([5,5,4]),R(.33,.86),.016)
    for i in range(3):
        hoop(Z*(1.329-.012*i),X*(.16+.014*i),Y*(.142+.009*i),.008,3,22,4,.8,.009,i)
    blob(V((0,-.162,1.303)),.026,.02,.019,3,.83,8,4)
    for s in [-1,1]:
        tube([V((0,-.16,1.31)),V((s*.021,-.217,1.25)),V((s*.034,-.238,1.157)),V((s*.056,-.25,1.064+.027*s))],.0055,3,5,.91)
    mark('palm')
    # open creel, hoops over alternating bamboo uprights
    p=arm(.688);base=p+V((.007,-.016,-.501))
    def wall(a,t,off=0):
        return base+rad(a)*(.105+.059*t+.009*sin(t*pi)+off)+Z*(.208*t)
    grid([[wall(tau*i/28,t) for i in range(28)] for t in seq(4)],7,True,.76)
    blob(base,.11,.11,.012,7,.69,20,2)
    for t in [0,.12,.87,.98,1.03]:
        hoop(wall(0,t)+Y*(.105+.059*t+.009*sin(t*pi)),X*(.108+.059*t+.009*sin(t*pi)),Y*(.108+.059*t+.009*sin(t*pi)),.0056,2,24,4,.7)
    for i in range(20):
        a=tau*i/20
        grid([[wall(a+u,t,.003+.002*cos(t*tau*3+i*pi)) for u in [-.033,.033]] for t in seq(7)],2,False,.84,win(.031,.47))
    for j in range(2):
        tube([base+X*(.16*cos(pi*t))+Z*(.195+.32*sin(t*pi))+Y*(.012*j-.004) for t in seq(20)],.007,2,6,.82)
    for dx in [-.012,.0,.012]:hoop(p+X*dx,Y*.078,Z*.076,.006,3,12,4,.8)
    mark('basket')

def bamboo(x,h,r,nodes,lean):
    def at(t):return V((x+lean*t**1.7,.009*sin(8*t),t*h))
    arr=[(0,1)]
    for j in range(1,nodes):
        t=(j+R(-.11,.11))/nodes
        arr.extend([(t-.009/h,.94),(t-.003/h,1.13),(t+.005/h,1.115),(t+.013/h,1)])
    arr.append((1,1))
    rings=[[at(t)+rad(tau*i/10)*(s*r*(1-.26*t)) for i in range(10)] for t,s in arr]
    grid(rings,1,True,lambda a,b:.52+.36*b,window=win(.53,.985),cap=True)
    for j in range(2,len(arr)-1,4):
        t=arr[j][0];p=at(t)
        if j%8==2:
            d=rad(j*2.44);u=p+d*(r*.79)
            tube([u,u+d*.017+Z*.016,u+d*.022+Z*.035],[r*.29,r*.21,r*.108],1,5,.65)
    return at
def streamer(p,ln,w,k,a,phase,rows=15,cols=5,wind=3):
    data=[];d=rad(a);u=side(a)
    for j,t in enumerate(seq(rows)):
        q=p-Z*(t*ln*.86)+d*(ln*(.51*t+.049*sin(t*tau+phase)-.049*sin(phase)))+X*ln*.13*t*t
        q+=u*ln*.057*(sin(8*t+phase)-sin(phase))
        rot=.85*sin(t*6+phase)+.78*t
        row=[]
        for v in seq(cols):
            b=v-.5
            row.append(q+((u*cos(rot)+d*sin(rot))*b*(.24+.8*min(1,t*6))+d*.107*cos(9*v+t*8)+Z*(.22*b+.41*sin(11*v+phase))*t**8)*w)
        data.append(row)
    dr=cloth(data,False,lambda i,j:1 if j<2 else (.085 if j<5 else 0.),14,wind)
    shell(dr,k,False,lambda a,b:.72+.27*b,thick=.0023,window=win(.17,.964))
    blob(p,.024,.019,.023,k,.75,6,3)
    for i in range(3):
        q=dr[-1][(i*2)%(cols+1)]
        blade([q,q-Z*.02+X*.011,q-Z*R(.033,.066)+X*.02],.004,u,k,.9)
def chime(p,ln,r,a):
    v=rad(a);d=(-Z+v*.19).normalized();u=side(a);b=d.cross(u)
    q=p+v*.025-Z*R(.078,.19)
    tube([p,q+u*r*.83,q+d*.022+u*r*.93],.004,3,5,.75)
    tube([p,q-u*r*.83,q+d*.022-u*r*.93],.004,3,5,.75)
    def ring(t,w):return [q+d*ln*t+(u*cos(i*tau/10)+b*sin(i*tau/10))*r*w for i in range(10)]
    grid([ring(t,w) for t,w in [(0,.79),(0,1),(.17,1),(.21,1.099),(.26,1),(1,.96),(1,.74),(.86,.73),(.15,.76),(.001,.79)]],1,True,lambda x,y:.86 if y<.71 else .33,window=win(.44,.79))
    hoop(q+d*.023,u*r,b*r,.004,3,10,4,.67)
def bird(ch):
    if ch=='d':
        at=bamboo(0,2.5,.033,10,.086)
        for j in range(6):hoop(at(.979-j*.005),X*.03,Y*.03,.007,3,13,4,.8,.004,j)
        for j,(ln,k,a) in enumerate([(.71,12,1.09),(.57,13,.13),(.83,8,-1.46),(.451,14,2.36)]):
            streamer(at(.976-j*.006)+rad(a)*.023,ln,.087,k,a,j*1.97,19,6,[-.1,2,-7,6][j])
        p=at(.957)-Y*.024
        # line of overlapping split bamboo clappers
        points=[p]+[p+V((-.089*sqrt(t),-.09*t-.04,-.71*t)) for t in seq(8)[1:]]
        tube(points,.0049,3,5,.8)
        for j,q in enumerate(points[1:]):
            a=R(-.65,.52);u=side(a);v=rad(a);d=(-Z+u*R(-.62,.51)).normalized()
            q=q-Y*.006
            rows=[[q+d*R(.137,.143)*t+u*(s-.5)*.063+v*(.009*sin(s*pi)+.004*t) for s in seq(3)] for t in [0,.16,1]]
            shell(rows,2,False,R(.55,.91),thick=.005,window=win(.125,.32))
            hoop(q+d*.016,u*.013,v*.013,.004,3,8,4,.7)
        mark('clappers')
    else:
        for s in [-1,1]:
            h=1.235+.042*s
            at=bamboo(s*2,h,.041,5,-.012*s)
            for j in range(4):hoop(at(1-(.078+j*.014)/h),X*.036,Y*.036,.008,3,11,4,.76,.004,j)
            p=at(1-.103/h)
            tube([p,p+X*.083*s-Y*.02,p+X*.114*s-Y*.043-Z*.128],.008,3,5,.85)
        def line(t):return V(((t-.5)*3.977,.004+.031*sin(pi*t),1.13+.042*(2*t-1)-.209*sin(pi*t)))
        tube([line(t) for t in seq(30)],.011,3,6,.82,window=win(.094,.997))
        for j,k in enumerate([12,13,8,14,12,13,8]):
            p=line([.061,.207,.352,.498,.636,.798,.923][j])
            streamer(p,R(.34,.587),R(.073,.106),k,R(.33,2.63),j*2.06,10,4,3.53)
        for j,t in enumerate([.158,.314,.593,.753,.866]):chime(line(t),R(.18,.263),R(.031,.047),j*2.4)
        mark('line')

def mesh(key):
    pts=vs
    if C:
        rot=Matrix.Rotation(radians(15),3,'Y')
        pts=[rot@p for p in vs]
        for p in pts:
            if p.z<.024:p.z=0
    bottom=min(v.z for v in pts)
    pts=[p-Z*bottom for p in pts]
    me=bpy.data.meshes.new(key);me.from_pydata(pts,[],fs)
    uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',np.asarray(uvs,'f').ravel())
    vc=me.color_attributes.new(name='Patina',type='FLOAT_COLOR',domain='CORNER');vc.data.foreach_set('color',np.asarray(cs,'f').ravel())
    me.polygons.foreach_set('use_smooth',np.asarray(sm,bool))
    me.materials.append(mat);me.update()
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY')
    bm.to_mesh(me);bm.free();me.update()
    o=bpy.data.objects.new(key+'_LOD0',me);sc.collection.objects.link(o)
    print(key,len(me.polygons),sections,flush=True)
    return o
def renderconfig():
    sc.cycles.device='CPU';sc.cycles.samples=6;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Courtyard');sc.world.color=(.48,.52,.59)

    bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.67,.74,.86,1);bg.inputs[1].default_value=.49
    ca=bpy.data.cameras.new('Portrait');ca.type='ORTHO';ca.clip_end=400
    sc.camera=bpy.data.objects.new('Portrait',ca);sc.collection.objects.link(sc.camera)
    for p,en,size,col in [((-3,-4,5.5),585,3.3,(1,.854,.66)),((4,-3,3.8),245,4,(.74,.85,1)),((.7,2.2,4.1),480,3,(1,.83,.61))]:
        l=bpy.data.lights.new('Softbox','AREA');l.energy=en;l.shape='DISK';l.size=size;l.color=col
        o=bpy.data.objects.new('Softbox',l);sc.collection.objects.link(o);o.location=p;o.rotation_euler=(Z-V(p)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=250,location=(0,0,-.001))
    plane=bpy.context.object;plane.name='Sweep'
    m=bpy.data.materials.new('Flax grey');bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs[0].default_value=(.39,.365,.322,1);bs.inputs['Roughness'].default_value=.98
    plane.data.materials.append(m)
def shot(path,w,h,width,tgt,direction):
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.camera.data.ortho_scale=width
    sc.camera.location=V(tgt)+V(direction).normalized()*12
    sc.camera.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(path)+'.png'
    bpy.ops.render.render(write_still=True)
def make(ch):
    global B,C,slope
    B=ch=='b';C=ch=='c';slope={'a':.051,'b':-.067,'c':-.042}.get(ch,0)
    random.seed(401+ord(ch));reset()
    if ch in 'abc':
        frame();head();sheaves()
        if B:raincoat()
        else:hat();jacket()
    else:bird(ch)
    return mesh('QC01'+ch)

