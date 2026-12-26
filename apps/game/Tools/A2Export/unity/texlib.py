# 把材質烘成一張圖：平面、UV 0–1；attrs＝平面上的屬性值；size＝平面邊長（公尺，物件座標材質用）
import shutil
def img_np(im): a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)
def save_png(name, A, srgb_=True, q=None):
    from bpy import data as d; h, w = A.shape[:2]; B = A.copy(); im = d.images.new('sv', w, h, alpha=True, float_buffer=False); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
    if srgb_: B[:, :, :3] = srgb(B[:, :, :3])
    im.pixels.foreach_set(np.clip(B, 0, 1).astype(np.float32).ravel()); im.filepath_raw = TEX + name + '.png'; im.file_format = 'PNG'; im.save(); d.images.remove(im); log('  tex', name, A.shape[:2])
def plane(size, attrs={}, uvm=1., n=2):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2); me = D.meshes.new('pl'); bm.to_mesh(me); bm.free(); ul = me.uv_layers.new(name='UVMap'); t = me.uv_layers.new(name='T'); V = np.array([v.co for v in me.vertices]); li = np.array([l.vertex_index for l in me.loops]); uv = V[li, :2] / size + .5; t.data.foreach_set('uv', uv.astype(np.float32).ravel()); ul.data.foreach_set('uv', (uv * uvm).astype(np.float32).ravel())
    for k, v in attrs.items():
        if isinstance(v, tuple): a = me.color_attributes.new(k, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.tile(np.array([*v, 1], np.float32), len(V)))
        else: a = me.attributes.new(k, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.full(len(V), v, np.float32))
    o = D.objects.new('pl', me); WORK.collection.objects.link(o); return o
def bake_plane(mat, size=1., attrs={}, uvm=1., res=2048, kind='EMIT', spp=1, tilt=0.):
    o = plane(size, attrs, uvm); o.rotation_euler.x = tilt; bpy.context.view_layer.update(); m = emit(mat).copy() if kind == 'EMIT' else mat.copy(); im = D.images.new('bk', res, res, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; u = m.node_tree.nodes.new('ShaderNodeUVMap'); u.uv_map = 'T'; m.node_tree.links.new(u.outputs[0], n.inputs[0]); [setattr(q, 'select', False) for q in m.node_tree.nodes]; n.select = True; m.node_tree.nodes.active = n; o.data.materials.append(m); o.data.uv_layers.active = o.data.uv_layers['T']; o.data.uv_layers['UVMap'].active_render = True
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; WORK.cycles.samples = spp; o.data.uv_layers.active = o.data.uv_layers['T']
    bpy.ops.object.bake(type=kind, target='IMAGE_TEXTURES', margin=0, uv_layer='T', **(dict(normal_space='TANGENT') if kind == 'NORMAL' else {})); A = img_np(im).copy(); D.objects.remove(o, do_unlink=True); D.images.remove(im); D.materials.remove(m); WORK.cycles.samples = 1; return A
def alpha_mat(mat):
    P = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); im = next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and any(l.to_socket.name in ('Alpha', 'Factor', 'Fac') for l in n.outputs['Color'].links)); return im.image
def dilate(A, k=24):       # 透明處補上鄰近葉色，避免黑邊
    C, a = A[:, :, :3].copy(), A[:, :, 3] > .4; C[~a] = 0; w = a.astype(np.float32)
    for _ in range(k):
        s, t = C * w[..., None], w.copy(); S, T = s.copy(), t.copy()
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): S += np.roll(s, d, ax); T += np.roll(t, d, ax)
        new = (w == 0) & (T > 0); C[new] = S[new] / T[new][:, None]; w[new] = 1
    C[w == 0] = C[a].mean(0); A[:, :, :3] = C; return A
def scaled(im, res):
    c = im.copy(); c.scale(res, res); A = img_np(c).copy(); D.images.remove(c); return A
def leaf_tex(name, mat, attrs, res=2048):
    A = bake_plane(mat, 1., attrs, res=res); A[:, :, 3] = scaled(alpha_mat(mat), res)[:, :, 0]; save_png(name, dilate(A))
def nor_img(mat): return next((n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and any(k in n.image.name.lower() for k in ('nor_gl', 'normal'))), None)
def save_nor(name, im, res=2048): A = scaled(im, res); A[:, :, 3] = 1; save_png(name, A, srgb_=False)
