# 暫代物件（A1 現成的）：客棧、農舍、茶亭、土地祠、乾草堆、板車、石板橋、矮石牆；隊友的 GD 工作包交了就換掉
A1P = A1S + 'team-assets/'; FSP = 'D:/chengtian/1-進行中/unity63-main/art/exports/roadside-landmarks-b/FS01_FieldShrine/FS01_FieldShrine_v001.glb'
def blend_coll(path, nm): c_ = bpy.data.collections.new(nm); [c_.objects.link(o) for o in load(path, lambda n: not n.startswith(('Plane', 'Cube', 'Camera', 'Light', 'Sun', 'Point'))) if o.type in ('MESH', 'EMPTY', 'CURVE')]; return c_
def glb_coll(path, nm):
    b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in b4]; bpy.context.view_layer.update(); c_ = bpy.data.collections.new(nm)
    for o in new:
        [q_.objects.unlink(o) for q_ in list(o.users_collection)]
        if o.type != 'MESH' or not any(t in o.name for t in ('LOD1', 'LOD2', 'LOD3', 'Collision', 'UCX')): c_.objects.link(o)
    return c_
face = lambda x, y, tx, ty: math.atan2(ty - y, tx - x) + math.pi / 2      # 房子正面朝 -y
def at(c_, x, y, rot, s_=1., z=None, dz=0.): e = put(c_, x, y, s_, 'A2_PROP_' + c_.name, z); e.rotation_euler.z = rot; e.location.z += .08 + dz; return e
G2 = A1S + 'gen2/'; H_ = lambda n: blend_coll((G2 if os.path.exists(G2 + n + '.blend') else A1S + 'gen/') + n + '.blend', 'A2_' + n)
for nm_, p_, t_, *_ in HOMES:       # 自己做的房子（a2-plan/houses）
    c_ = bpy.data.collections.new(nm_ + '_C'); [c_.objects.link(o) for o in load(A2P + 'houses/%s.blend' % nm_, lambda n: n.startswith(nm_[3:7]) or n.startswith('TEA_'))]; at(c_, p_[0], p_[1], home_yaw(p_, t_), dz=-.03)
at(glb_coll(FSP, 'A2_FS01'), SHRINE[0], SHRINE[1], face(*SHRINE, 9, -326))
HS_ = [glb_coll(A1P + 'yard-roadside-c/VG04_0%d_v001.glb' % k, 'A2_VG04_%d' % k) for k in (1, 2)]
for x, y, s_ in [(33, -318, 1.05), (30, -297, .9), (13.5, -268, .9), (31, -380, 1.), (61, -262, .9), (-56, -258, 1.)]:
    if lk(DR, x, y) > 4.5: at(RR.choice(HS_), x, y, RR.uniform(0, 6.28), s_ * 1.1)
at(glb_coll(A1P + 'yard-roadside-c/VG05_v001.glb', 'A2_VG05'), -17.6, -396.5, 1.15, 1.15)
XB = glb_coll(A1P + 'village-yards-b/XB01_A_SlabBridge_v001.glb', 'A2_XB01'); k = int(np.argmin(np.hypot(SFARM[:, 0] - 47, SFARM[:, 1] + 300))); at(XB, SFARM[k, 0], SFARM[k, 1], 0., .8, z=float(lk(BANK, SFARM[k, 0], SFARM[k, 1])))
WL_ = [glb_coll(A1P + 'QP04/QP04a_Straight_%s.glb' % k, 'A2_QP04' + k) for k in 'ABC']
def wall(P, step=1.95):
    P = [Vector(p) for p in P]
    for a, b in zip(P[:-1], P[1:]):
        d = (b - a).normalized(); n = int((b - a).length / step)
        for i in range(n): q_ = a + d * step * (i + .5); at(RR.choice(WL_), q_.x, q_.y, math.atan2(d.y, d.x) + (math.pi if RR.random() < .5 else 0), RR.uniform(.96, 1.04), dz=-.06)
wall([(-40, -291), (-41, -284), (-40, -277)]); wall([(-14.5, -243), (-19, -232), (-20, -224)]); wall([(-16, -368), (-13, -377)]); wall([(16.5, -318), (15.5, -326)])
# A1 青溪村：坡頂看得到的那幾棟（之後兩區直接相連）
src_ = open(BS_ + 'a1_plan.py', encoding='utf-8').read(); ns_ = {}; exec(src_[src_.index('HOUSES = ['):src_.index(']\n', src_.index('HOUSES = [')) + 2], ns_); HC = {}
for i, (x, y, w, d, s_, fc, tag) in enumerate(ns_['HOUSES']):
    if y > -20: continue
    n_ = 'H%02d' % (i + 1)
    if not os.path.exists(G2 + n_ + '.blend') and not os.path.exists(A1S + 'gen/' + n_ + '.blend'): continue
    at(H_(n_), x, y, face(x, y, *fc), z=0. if y > Y1 else None)
CAM_T = bpy.data.collections.new('A2_Camphor'); [CAM_T.objects.link(o) for o in load(BS_ + 'camphor_lo2.blend', lambda n: not n.startswith('Grid')) if o.type == 'MESH']; at(CAM_T, 0, 0, 0, z=0.)
st('props')
exec(open(A2P + 'a2_v9e.py', encoding='utf-8').read())
