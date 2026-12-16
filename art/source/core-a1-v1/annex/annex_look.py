import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]
sc = bpy.context.scene
mx = Vector((-1e9,)*3); mn = Vector((1e9,)*3)
for o in sc.objects:
    if o.type == 'MESH' and not o.hide_render:
        for c in o.bound_box:
            v = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, v)); mx = Vector(map(max, mx, v))
ctr = (mn + mx) / 2; sz = (mx - mn).length
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .65, .8, 1); bg.inputs['Strength'].default_value = .9
s = bpy.data.lights.new('S', 'SUN'); s.energy = 4; so = bpy.data.objects.new('S', s); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
bpy.ops.mesh.primitive_plane_add(size=60, location=(ctr.x, ctr.y, mn.z + .01))
gm = bpy.data.materials.new('G'); gm.use_nodes = True; next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.32, .27, .2, 1); bpy.context.object.data.materials.append(gm)
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam
cp = ctr + Vector((sz * .55, -sz * .9, sz * .25)); cam.location = cp; cam.data.lens = 35
cam.rotation_euler = (ctr + Vector((0, 0, -.3)) - cp).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.render.resolution_x, sc.render.resolution_y = 900, 700
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
