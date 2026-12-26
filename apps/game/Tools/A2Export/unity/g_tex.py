# 可重複鋪的樣本圖：樹皮、葉、木頭、石板、大石、地面四種、灰泥
exec(open(UD + 'texlib.py', encoding='utf-8').read())
def mask_mean(o, k): a = o.data.color_attributes.get(k); q = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', q); return tuple(float(v) for v in q.reshape(-1, 4).mean(0)[:3])
M_ = D.materials; ONE = (1., 1., 1.); INFO = {}
for nm, coll, ob in (('bark_oak', 'A2_T_wa1', 'Limb0'), ('bark_persimmon', 'A2_Persimmon', 'Limb0.003')):
    o = next(x for x in D.collections[coll].objects if x.name.startswith('Limb0')); m = o.material_slots[0].material; save_png(nm, bake_plane(m, 2.3, {'Mask': mask_mean(o, 'Mask')})); save_nor(nm + '_n', nor_img(m))
leaf_tex('leaf_broad', M_['MapleLeafPhoto'], {'Tint': ONE}); leaf_tex('leaf_persimmon', M_['MapleLeafPhoto.004'], {'Tint': ONE}); save_nor('leaf_broad_n', nor_img(M_['MapleLeafPhoto']), 1024)
leaf_tex('leaf_rice', M_['RiceBlade'], {'Tint': ONE}, 1024)
for a, b in (('leaf_scallion', 'ZN04_ScallionLeaf'), ('leaf_squash', 'ZN04_SquashLeaf'), ('leaf_sweetpotato', 'ZN04_SweetPotatoLeaf')): leaf_tex(a, M_[b], {'Tint': ONE}, 1024)
m = D.materials['CF_Bark']; save_png('bark_pine', bake_plane(m, 1.)); save_nor('bark_pine_n', nor_img(m))
def swatch(nm, mat, size, attrs, uvm=1., spp=1, res=2048, tilt=0.):
    A = bake_plane(mat, size, attrs, uvm, res, tilt=tilt); A[:, :, 3] = 1; INFO[nm] = dict(size=size, mean=[float(x) for x in A[:, :, :3].reshape(-1, 3).mean(0)]); save_png(nm, A); B = bake_plane(mat, size, attrs, uvm, res, 'NORMAL', 8, tilt); B[:, :, 3] = 1; save_png(nm + '_n', B, srgb_=False)
wd = next(m for m in M_ if m.name.startswith('HK_Wood')); swatch('wood', wd, 3., {'tone': .5}, 3.); sl = next(m for m in M_ if m.name.startswith('HK_Slab')); swatch('slab', sl, 3., {'tone': .5})
swatch('boulder', M_['A2_Boulder'], 3., {}, tilt=1.75); wl = next(m for m in M_ if m.name.startswith('HK_Wall')); swatch('plaster', wl, 3., {'pl': 1.}); swatch('clay', wl, 3., {'pl': 0.}); swatch('tile', next(m for m in M_ if m.name.startswith('HK_Tile')), 2., {'tone': .5, 'mo': -2.})
g = M_['A2_Ground']; Z = dict(m_road=0., m_mud=0., m_bed=0., m_rut=0., m_grav=0.)
swatch('g_grass', g, 8., Z); swatch('g_road', g, 8., {**Z, 'm_road': 1., 'm_grav': .35}); swatch('g_mud', g, 8., {**Z, 'm_mud': 1.}); swatch('g_bed', g, 8., {**Z, 'm_bed': 1.}); swatch('g_rut', g, 8., {**Z, 'm_road': 1., 'm_rut': 1.})
json.dump(INFO, open(TEX + 'info.json', 'w'), indent=1)
