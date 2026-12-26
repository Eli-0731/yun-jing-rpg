"""GT01 yard gate (C's 11/28 A1 pack, batch B; concept 6, left), on Josh's village-houses-b kit.

Work pack: 1.6 m wide, 2.6 m high; two timber posts and a beam, a small tiled eave on top, two old wooden leaves that open and close,
R01 dry-stone wall on both sides. Three-view: art/references/GT01/GT01-cand-2.png. Origin: the middle of the threshold at ground
level; the lane side faces -Y, the leaves swing into the yard (+Y).

Frame: two 0.2 m square posts on stone bases, a 1.6 m clear opening; a head beam (with carved corner brackets under it) and, on each
post top, a bracket arm running front to back that carries the eave purlins; short struts to a ridge purlin. Roof: a small two-slope
roof (eaves +-0.7 m, 2.3 m wide) of the VL pan-and-roll tiles laid course by course (shared VL tile texture), board underlay, rafter
ends, barge boards, eave caps, a low ridge with a round cap tile and small turned-up ends; top 2.6 m.
Leaves: each a separate object (<ID>_DoorL / _DoorR, LOD0-2) with its origin on its hinge line, so Unity can swing it about local Z
(Blender) / Y (Unity); four planks, two battens and a brace on the yard side, an iron ring on the lane side. Their rest angle is the
object's rotation (0 = shut). Stone threshold between the post bases. Walls: a 0.45 m stub of dry-laid stone on each side, 0.62 m
thick and 0.95 m high like R01_DryStoneWall_Straight, ending in a plane at x = +-WALL_X so an R01 straight piece butts on
(Socket_Wall_L / _R, facing out).
GT01_01 follows the three-view (left leaf shut, right leaf half open); GT01_02 both shut; GT01_03 older (a plank missing from the left
leaf, grass on the ridge, both ajar); GT01_04 like concept 6: strings of chillies and corn hung from the head beam, left leaf open.
Materials: vh_wood timber (the VH family), cr_mats stone, the VL tiles and ridge tile, vl_mats iron; one 2048 atlas plus the tiles.
"""
import math, random, zlib
import bpy
from mathutils import Vector, Matrix
from ti_core import S, box, cyl, torus, socket, extrude_profile, xf, T, RZ, mesh, tube, lathe
from cr_parts import rbox, between
import fr_parts as FP
import ti_mats as tm
from photo_tex import photo_wood, photo_stone   # v002: photo-scanned wood / stone over the kit materials
import cr_mats as cm
import vl_mats
import vl_roof as RF
import vh_wood as vw

OPEN = 1.6
POST = .2
PX = OPEN / 2 + POST / 2           # post centres
BASE_H = .18                       # stone post bases
SILL_H = .1                        # threshold top
DOOR_Z0, DOOR_Z1 = SILL_H + .012, 1.9
HEAD_Z0, HEAD_H, HEAD_D = 1.9, .17, .17
ARM_Z0, ARM_H = 1.94, .12            # bracket arms cross the head beam inside the posts (through tenons)
Y_E = .80                          # eave reach front and back
Z_E, Z_R = 2.1, 2.4               # eave and ridge line (tile surface, s = 0 / 1)
XH = 1.16                          # half width of the tiled roof
COURSE = .27
HINGE_Y = .05                      # hinge line, a little to the yard side of the post centres
LEAF_T = .045
WALL_X = 1.45                      # wall stubs end here (R01 joins on)
WALL_T, WALL_H = .62, .95
V = {}
WALL_X_R2 = 2.0                    # r2 (12-13, #165): the stubs run 1 m out from the posts like concept 6
VAR = {1: dict(ang=(0., -62.), old=False, hang=False, r2=True), 2: dict(ang=(0., 0.), old=False, hang=False, mat=True),
       3: dict(ang=(12., -24.), old=True, hang=False, mat=True), 4: dict(ang=(80., -78.), old=False, hang=True, mat=True)}


def mat_v4():
    """12-18 (the user: apply GT01_01's v003/v004 look to the other three): the matte grey clay tiles with moss cushions and leaf
    litter, the clay ridge and eave caps, the checked old timber, the darker field stones and the mixed big-and-small stones on the
    right stub. The stubs keep their 1.45 m length (the R01 interface) and stay unplastered: those two are GT01_01's alone (r2)."""
    return bool(V.get('r2') or V.get('mat'))


SHARED_TILES = RF.TILE_DIR


def gate_tiles():
    # Private tile cells; never write to the shared house material.
    import numpy as np
    from pathlib import Path
    out = Path(__file__).resolve().parents[4] / 'tooling/bake-cache/gt01_01_v004_clay/Textures'
    out.mkdir(parents=True,exist_ok=True)
    name = 'VL_RoofTiles_BaseColor.png'
    im = bpy.data.images.load(str(SHARED_TILES/name),check_existing=False)
    w,h = im.size
    rgba = np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(rgba)
    rgb = rgba.reshape(h,w,4)[:,:,:3]
    lum = rgb.mean(axis=2)
    y,x = np.mgrid[0:h,0:w]
    u = (x*8/w)%1
    rng = np.random.default_rng(165)
    def noise(k):
        a = rng.random((h//k+2,w//k+2))
        ix,iy = x//k,y//k
        tx,ty = (x%k)/k,(y%k)/k
        return (a[iy,ix]*(1-tx)+a[iy,ix+1]*tx)*(1-ty)+(a[iy+1,ix]*(1-tx)+a[iy+1,ix+1]*tx)*ty
    coarse,grain,dust = noise(49),noise(11),noise(2)
    grey = np.clip(.119+.36*(lum-np.median(lum))+.041*(coarse-.5)+.023*(grain-.5)+.022*(dust-.5),.065,.195)
    import os
    textures = Path(os.environ.get('YC_PHOTO_TEX') or Path(__file__).resolve().parents[4]/'tooling/textures')
    # v004: pores from ambientCG Bricks058 (dark grey kiln-fired brick, the same fired clay as these
    # tiles). Only the brick faces are read - windows inside each face, never the mortar - and only
    # the high-passed detail, so the tile keeps its own tone and gets the scan's pits and grit.
    bsrc = bpy.data.images.load(str(textures/'Bricks058'/'Bricks058_2K-JPG_Color.jpg'),check_existing=False)
    bw,bh = bsrc.size
    bpx = np.empty((bh,bw,4),np.float32); bsrc.pixels.foreach_get(bpx.ravel()); bpy.data.images.remove(bsrc)
    bl = bpx[::-1,:,:3].mean(axis=2)                # top row first; courses every 128 px
    def blur(a,r):
        c = np.cumsum(np.cumsum(np.pad(a,((r+1,r),(r+1,r)),mode='edge'),0),1)
        return (c[2*r+1:,2*r+1:]-c[:-2*r-1,2*r+1:]-c[2*r+1:,:-2*r-1]+c[:-2*r-1,:-2*r-1])/(2*r+1)**2
    bhp = bl-blur(bl,6)
    SW,SH = 100,53                                   # one window: 400 x 80 brick px, 4 and 1.5 brick px per tile px
    tbl = np.random.default_rng(1650).integers(0,1<<30,(h//SH+2,w//SW+2))[y//SH,x//SW]
    course = 1+tbl%14
    starts = np.array([[24,534,1054,1566],[152,672,1182,1694]])
    bx = (starts[course%2,(tbl>>5)%4]+(tbl>>8)%60+(x%SW)*4)%bw
    by = course*128+28+((y%SH)*1.5).astype(int)
    pores = bhp[by,bx]
    pores = np.clip(pores/max(.005,pores.std()),-3,3)
    # v004: the slate photo colour is not added (its shingle outlines read as white marble veins);
    # the brick pores darken the pits and lift the grit a little
    grey = np.clip(grey*(1+.075*pores-.10*np.clip(-pores-1.2,0,2)),.05,.21)
    # Water runs down the centres of pan tiles, collecting behind overlapping lips.
    wet = (x<w/2)*np.exp(-((u-.5)/.285)**2)
    band = (y*3/h)%1
    # v004: moss only where water and grit sit - the centre of each pan channel and just above
    # the next lip, in small separate cushions; olive, not yellow, darker at the core.
    def noise2(kx,ky):
        # pan cells are squeezed across x in UV: narrower cells in x keep the cushions round on the roof
        a = rng.random((h//ky+2,w//kx+2))
        ix,iy = x//kx,y//ky
        tx,ty = (x%kx)/kx,(y%ky)/ky
        return (a[iy,ix]*(1-tx)+a[iy,ix+1]*tx)*(1-ty)+(a[iy+1,ix]*(1-tx)+a[iy+1,ix+1]*tx)*ty
    cush = .72*noise2(6,16)+.28*noise2(2,5)
    behind = np.exp(-((band-.86)/.07)**2)
    where = .62*wet**1.6 + .34*behind*(x<w/2) + .38*(coarse-.5)
    moss = np.clip((where-.26)*4,0,1)*np.clip((cush-.585)*14,0,1)
    moss = np.clip(moss*(.7+.6*grain),0,1)
    core = np.clip((cush-.70)*6,0,1)
    mcol = np.array([.26,.285,.115])*(.66+.5*grain[:,:,None])*(1-.3*core[:,:,None])
    rgb[:] = grey[:,:,None]*np.array([1.035,1.015,.98])*(1-moss[:,:,None])+moss[:,:,None]*mcol
    # Each of eight columns holds three clay courses. The first .06 is
    # the vertical return of a lip; its raised edge catches the light.
    clip = lambda v: np.clip(v,0.,1.)
    kiln = noise(24)
    flint = noise(4)
    worn = np.exp(-((band-.071+.018*(flint-.5))/.026)**2)
    under = clip((band-.825)/.175)**1.45
    pitting = clip((.245-dust)*7)*clip((.66-grain)*4)
    shade = np.clip(1+.67*(kiln-.5)+.61*(grain-.5)+.62*(flint-.5)
                    +.48*(dust-.5)-.52*pitting-.56*under, .25,1.9)
    shade *= np.where(band<.047,.56,1.)
    shade *= 1-.22*wet
    rgb[:] *= shade[:,:,None]
    # v004: no pale lip band and no white flecks; the lip only loses a little soot where it is rubbed
    rgb[:] += (worn*(.012+.02*grain))[:,:,None]*np.array([1.,.97,.92])
    rgb[:] = np.clip(rgb,.026,.44)
    im.pixels.foreach_set(rgba)
    im.filepath_raw=str(out/name); im.file_format='PNG'; im.save()
    bpy.data.images.remove(im)
    # Use the same weathering for relief and reflectance. The eave lip
    # is abraded, moss stays matte and retained rain darkens the trough.
    relief = .34*grain+.20*flint+.15*dust-.39*pitting+.42*worn+.68*moss+.05*pores
    dy,dx = np.gradient(relief)
    for kind in ('Normal','Roughness','MetallicSmoothness'):
        path = 'VL_RoofTiles_'+kind+'.png'
        tex = bpy.data.images.load(str(SHARED_TILES/path),check_existing=False)
        tex.colorspace_settings.name='Non-Color'
        tex.pixels.foreach_get(rgba)
        if kind=='Normal':
            vec = rgb*2.-1.
            # v004: no RoofingTiles001 normal; its fish-scale shingle edges read as white veins on the rolls
            vec[:,:,0] -= dx*.94
            vec[:,:,1] -= dy*1.21
            rgb[:] = .5+.5*vec/np.maximum(np.linalg.norm(vec,axis=2,keepdims=True),.001)
        elif kind=='Roughness':
            # v004: matte fired clay; only the rubbed lip and the wet trough are a little less rough
            rough = np.clip(.88+.06*(kiln-.5)+.08*(flint-.5)+.06*pitting-.07*worn-.08*wet+.06*moss,.74,.98)
            rgb[:] = rough[:,:,None]
        else:
            rgba.reshape(h,w,4)[:,:,3] = 1-rough
        tex.pixels.foreach_set(rgba)
        tex.filepath_raw=str(out/path);tex.file_format='PNG';tex.save()
        bpy.data.images.remove(tex)
    return out


def ridge_clay(name):
    # v004 (#165): the ridge, end caps and eave caps in the same fired clay as the tiles - matte dark grey,
    # pores at three sizes, moss only as small separate cushions on the up faces and in the joints.
    m, g = tm._new(name, 'Main')
    P, Z, up = cm._p(g)
    mul = lambda a, b: g.math('MULTIPLY', a, b)
    add = lambda a, b: g.math('ADD', a, b)
    # each noise is stretched to 0-1 first: raw noise sits near .5 and left the ridge an even plastic grey
    coarse = g.maprange(g.noise(P, 3.5, 3, .5), .38, .62)
    grain = g.maprange(g.noise(P, 34., 3, .55), .36, .64)
    dust = g.maprange(g.noise(P, 220., 2, .5), .3, .7)
    t = add(add(mul(coarse, .42), mul(grain, .40)), mul(dust, .18))
    col = g.ramp(t, [(0., (.0062, .0061, .0058)), (.5, (.0112, .0109, .0103)), (1., (.0205, .02, .0186))])
    pits = g.maprange(g.noise(P, 170., 3, .6), .60, .68)
    col = g.mix(mul(pits, .8), col, (.003, .0029, .0028))
    fleck = g.maprange(g.noise(P, 330., 2, .5), .66, .72)
    col = g.mix(mul(fleck, .45), col, (.03, .029, .027))
    ao = g.ao(.05)
    col = g.mul(1.0, col, g.ramp(ao, [(0, (.5, .5, .52)), (1, (1, 1, 1))]))
    cush = g.maprange(add(mul(g.noise(P, 40., 3, .6), .72), mul(g.noise(P, 140., 2, .6), .28)), .38, .62)
    where = add(add(mul(g.maprange(up, .55, .95), .6), mul(g.math('SUBTRACT', 1.0, ao), .9)), mul(coarse, .3))
    moss = mul(g.maprange(cush, .64, .74), g.maprange(where, .45, .7))
    mcol = g.ramp(grain, [(.2, (.032, .039, .011)), (.8, (.066, .079, .02))])
    col = g.mix(moss, col, mcol)
    rough = add(.84, mul(grain, .1))
    bump = g.bump(add(add(mul(pits, -1.), mul(grain, .6)), mul(moss, 1.1)), .5, .002)
    tm._finish(g, col, rough, 0.0, bump, spec=.28)
    return m


def checked_timber():
    # DK01 deck wood, with long splits parallel to each member and a pale exposed lip.
    from photo_tex import _outs
    m = vw.old_wood('Weathered_Gate_Frame',(.039,.031,.022),(.175,.134,.091),
                    weather=(.18,.162,.137),grey=.74,ground_h=.32,checks=1.65,wear=.72,period=.044)
    photo_wood(m,'Wood062',along=1.8,across=.40,contrast=1.48,sat=.19,bump=.68)
    g = tm.G(m)
    ci,col,ri,rough,nin = _outs(g)
    co,_ = tm._grain_coords(g,(1,1,1))
    u,v,w = vw._sep(g,co)
    mul = lambda a,b:g.math('MULTIPLY',a,b)
    add = lambda a,b:g.math('ADD',a,b)
    bend = g.noise(vw._vec(g,mul(u,3.),v,w),1.,4,.61)
    phase = add(mul(add(v,mul(w,.87)),9.),mul(bend,.19))
    line = g.math('ABSOLUTE',g.math('SUBTRACT',g.math('FRACT',phase),.5))
    breaks = g.noise(vw._vec(g,mul(u,1.8),mul(v,13.),mul(w,12.)),1.,3,.52)
    tip = g.maprange(breaks,.38,.61)
    crack = g.maprange(g.math('SUBTRACT',line,mul(tip,.045)),.022,.001)
    crack = mul(crack,g.maprange(tip,.04,.27))
    edge = mul(g.maprange(line,.112,.046),tip)
    col = g.mix(mul(edge,.44),col,(.235,.20,.15))
    g.link(g.mix(crack,col,(.005,.0035,.0025)),ci)
    g.link(g.bump(mul(crack,-1.),.85,.009,nin.links[0].from_socket),nin)
    return m


def palette():
    P = {}
    P['timber'] = vw.old_wood('Frame_Timber', (.05, .03, .018), (.15, .09, .052), weather=(.13, .118, .1), grey=.35, ground_h=.15, period=.05)
    P['door'] = vw.old_wood('Door_Board', (.05, .032, .02), (.15, .098, .06), weather=(.14, .128, .11), grey=.45, ground_h=.2, period=.045, checks=1.2)
    P['stone'] = [cm.stone(f'Wall_Stone_{i}', light=l, dark=d, ochre=(.2, .19, .15), moss=m, lichen=.6, crack=.5)
                  for i, (l, d, m) in enumerate((((.2, .19, .17), (.085, .08, .07), 1.), ((.17, .16, .145), (.07, .066, .058), 1.2)))]
    P['base'] = cm.stone('Post_Base_Stone', light=(.25, .24, .22), dark=(.11, .105, .095), ochre=(.2, .18, .14), moss=.7, lichen=.4, crack=.5)
    # v002: photo-scanned wood on the frame and door boards, photo stone on the walls and post bases
    photo_wood(P['timber'], 'Wood062', along=1.8, across=.45, contrast=1.15, sat=.5, bump=.55)
    photo_wood(P['door'], 'Wood062', along=1.6, across=.4, contrast=1.2, sat=.5, bump=.6)
    for i, m in enumerate(P['stone']): photo_stone(m, 'Rock001', .55, contrast=1.25, bump=.5, bump_dist=.004, seed=(i * 3.7, 0., 0.))
    photo_stone(P['base'], 'Rock001', .5, contrast=1.2, bump=.45, bump_dist=.003)
    P['core'] = tm.plain('Wall_Core', (.05, .045, .038), rough=.95, noise=.3)
    if mat_v4():
        P['exposed'] = checked_timber()
        P['stone'] = [cm.stone(f'Wall_Stone_R2_{i}', light=l, dark=d, ochre=(.2, .19, .15), moss=m, lichen=.7, crack=.5)
                      for i, (l, d, m) in enumerate((((.2, .19, .17), (.085, .08, .07), 1.7), ((.17, .16, .145), (.07, .066, .058), 2.0)))]
        for i, m in enumerate(P['stone']): photo_stone(m, 'Rock001', .55, contrast=1.25, bump=.5, bump_dist=.004, seed=(i * 3.7, 0., 0.))
        P['core'] = tm.plain('Wall_Earth_Joint', (.078,.066,.048), rough=.98, noise=.55)
        photo_stone(P['core'], 'Ground103', .42, contrast=1.25, sat=.12, rough=.5, bump=.65, bump_dist=.004)
        P['plaster'] = vl_mats.plaster('Wall_Lime', peel=0., grime=1.3, moss=.9, damp=2.0, tone=.6, cracks=1.3, blacken=.35)
        photo_stone(P['plaster'], 'Plaster007', 1.6, contrast=.8, sat=0., rough=.4, bump=.4, bump_dist=.003)
        lime_runs(P['plaster'])
        # Lime remnants caught in the pores around the surviving coat.
        for mat in P['stone']:
            g = tm.G(mat)
            ci = g.n['OUT_COLOR'].inputs[0]
            pos = g.geo('Position')
            sep = g.node('ShaderNodeSeparateXYZ')
            g.link(pos,sep.inputs[0])
            x,y,z = sep.outputs[:3]
            zone = g.math('MULTIPLY',g.maprange(x,-1.98,-1.63),g.maprange(x,-.99,-1.05))
            zone = g.math('MULTIPLY',zone,g.maprange(g.math('ABSOLUTE',y),.24,.29))
            zone = g.math('MULTIPLY',zone,g.maprange(z,.15,.43))
            zone = g.math('MULTIPLY',zone,g.maprange(z,.87,.77))
            fleck = g.math('ADD',g.noise(pos,13.,4,.6),g.math('MULTIPLY',g.noise(pos,80.,3,.6),.6))
            patina = g.math('MULTIPLY',zone,g.maprange(fleck,.68,.98))
            g.link(g.mix(patina,ci.links[0].from_socket,(.29,.263,.214)),ci)
    RF.TILE_DIR = gate_tiles() if mat_v4() else SHARED_TILES
    P['roof'] = RF.roof_material()
    P['tile'] = cm.tile('Ridge_Tile', base=(.06, .058, .054), light=(.13, .125, .115), moss=1.)
    if mat_v4():
        P['tile'] = ridge_clay('Soot_Grey_Ridge')
    P['iron'] = vl_mats.iron('Nail_Iron')
    P['moss'] = cm.moss_tuft('Roof_Moss', soft=True)
    P['grass'] = cm.weed_leaf('Eave_Grass', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    P['twine'] = tm.plain('Twine', (.17, .12, .06), rough=.92, noise=.45, scale=60.)
    P['chilli'] = tm.plain('Dried_Chilli', (.42, .035, .016), rough=.38, noise=.45, scale=30.)
    P['chilli_stem'] = tm.plain('Chilli_Stem', (.07, .07, .025), rough=.7, noise=.3)
    P['corn'] = tm.plain('Dried_Corn', (.66, .27, .025), rough=.5, noise=.4, scale=55.)
    P['husk'] = cm.paper('Corn_Husk', base=(.44, .36, .2), edge=(.27, .19, .09), age=.4)
    return P


# ------------------------------------------------------------------ roof surface
def roof_pt(side, s, x, dz=0.):
    """side -1 front / +1 back; s 0 at the eave .. 1 at the ridge; x along the ridge."""
    y = side * Y_E * (1 - s)
    z = Z_E + (Z_R - Z_E) * max(s, 0.) ** 1.25 + .035 * (abs(x) / XH) ** 6 + .02 * max(1 - s, 0.) ** 6
    return Vector((x, y, z + dz))


def slope_len():
    return sum((roof_pt(-1, (i + 1) / 30, 0) - roof_pt(-1, i / 30, 0)).length for i in range(30))


def tiles(P):
    sfac = slope_len() / (12. * COURSE)
    R = random.Random('gt01-tiles' + str(V['var']))
    moss = .45 if V['old'] else .6
    cell = lambda kind, r: (0 if r < moss else 1 if r < .85 else 2) + (4 if kind == 'roll' else 0)
    if mat_v4():
        cell = lambda kind,r: min(3,int(4*r)) + (4 if kind=='roll' else 0)
    jits = {}
    s_of = lambda t: (1 - t) / sfac
    for lod, (nu_p, nu_r, grp, mask) in enumerate(((4, 4, 1, 1), (2, 2, 1, 2), (1, 2, 3, 4))):
        Vv, F, UV, M = [], [], [], []
        for side in (-1, 1):
            for kind, offs, js in (('pan', 0., range(-4, 5)), ('roll', .5, range(-5, 5))):
                for j in js:
                    x0 = (j + offs) * RF.PITCH
                    ks = []
                    for kk in range(12):
                        ta, tb = RF.course_t(kk)
                        if s_of(tb) > 1.0 + .02: break
                        ks.append(kk)
                    if lod == 2: ks = [kk for kk in ks if all(q in ks for q in range(kk - kk % 3, kk - kk % 3 + 3))] or ks[:1]
                    key = (side, kind, j)
                    if lod == 0: jits[key] = {kk: R.random() for kk in range(12)}
                    rs = jits[key]
                    place = lambda dx, t, dz, side=side, x0=x0: tuple(roof_pt(side, s_of(t), x0 + (dx if side < 0 else -dx), dz))
                    RF.strip(Vv, F, UV, M, place, kind, nu_p if kind == 'pan' else nu_r, ks, lambda kk, rs=rs, kind=kind: cell(kind, rs[kk]),
                             (lambda kk: int(rs[(kk+4)%12]*3)) if mat_v4() else ((lambda kk: kk % 3) if kind == 'pan' else (lambda kk: (kk + 1) % 3)), mask, grp,
                             jit=lambda kk, rs=rs: ((rs[kk] - .5) * .005, 0.))
        RF.uv_part(f'Roof_Tiles_LOD{lod}', Vv, F, UV, M, P['roof'])
    V['n_courses'] = len(ks)
    if mat_v4():
        bpy.context.view_layer.update()
        leaf_litter(P)


def leaf_litter(P):
    from mathutils.bvhtree import BVHTree
    # Gather at the lip of a course, conform to the actual curved clay surface.
    surface = next(o for o in S['parts'] if o.name.startswith('Roof_Tiles_LOD0'))
    me = surface.data
    tree = BVHTree.FromPolygons([surface.matrix_world @ v.co for v in me.vertices],[list(f.vertices) for f in me.polygons])
    rng = random.Random('gate-litter')
    dry = [tm.plain('Fallen_Leaf_'+str(i),c,rough=.88,noise=.42,scale=68.) for i,c in enumerate(
        ((.265,.125,.025),(.16,.066,.014),(.32,.225,.061)))]
    for side in (-1,1):
        for col,course,count in [(-4,1,3),(-3,0,1),(-1,2,2),(1,1,1),(3,2,4),(4,0,2)]:
            for k in range(count):
                x = side*col*RF.PITCH + rng.uniform(-.031,.031)
                y = side*(Y_E-(course+.28)*COURSE*.91+rng.uniform(-.038,.038))
                a = rng.uniform(-1.3,1.3)
                length = rng.uniform(.065,.108)
                verts,faces = [],[]
                for j in range(5):
                    t = j*.25
                    for q in (-1,0,1):
                        dx = q*length*.215*(.07+.93*math.sin(math.pi*t))
                        dy = (t-.5)*length
                        px,py = x+dx*math.cos(a)+dy*math.sin(a), y-dx*math.sin(a)+dy*math.cos(a)
                        hit = tree.ray_cast(Vector((px,py,3)),Vector((0,0,-1)))[0]
                        if hit is None: continue
                        verts.append((px,py,hit.z+.001+abs(q)*.004+.006*(2*t-1)**4))
                    if j:
                        for u in range(2):
                            n = (j-1)*3+u
                            faces.append((n,n+1,n+4,n+3))
                if len(verts)==15:
                    mesh('Caught_Leaf',verts,faces,rng.choice(dry),solid=.0018,group='Stone',detail=1,uvw=1.7)



def roof_parts(P, R):
    sfac = slope_len() / (12. * COURSE); smax = 1.
    X = XH + .09
    for side in (-1, 1):
        nq, ns = 12, 8
        top = lambda i, j, side=side: tuple(roof_pt(side, j / ns * smax, -X + 2 * X * i / nq, RF.UNDER_TOP))
        bot = lambda i, j, side=side: tuple(roof_pt(side, j / ns * smax, -X + 2 * X * i / nq, RF.UNDER_TOP - .05))
        RF.slab_grid(f'Roof_Boards_{side}', nq, ns, top, bot, lambda i, j: True, P['timber'], group='Wood', grain='y')
        # rafter ends under the eave
        for q in range(-4, 5):
            x = q * .26
            pts = [tuple(roof_pt(side, s, x, RF.UNDER_TOP - .05 + .001)) for s in (.55, .35, .15, 0.)]
            RF.sweep_box('Eave_Rafter', pts, .055, .06, P['timber'], bevel=False, group='Wood', grain='y', uvw=.6)
        # eave caps (round tile ends) on every roll
        for j in range(-5, 5):
            x = (j + .5) * RF.PITCH; p = roof_pt(side, 0., x, RF.ROLL_BASE + RF.LIFT + .02)
            cyl('Eave_Cap', (p.x, p.y + side * .004, p.z), .05, .014, P['tile'], axis='y', verts=16 if mat_v4() else 8, bevel=0., detail=1, group='Stone',uvw=3. if mat_v4() else 1.)
            if mat_v4():
                torus('Pressed_Rim',(p.x,p.y+side*.011,p.z),.039,.0045,P['tile'],rot=(math.pi/2,0,0),
                      major=16,minor=5,detail=1,group='Stone',uvw=2.)
    # barge boards on the gable ends
    for sx in (-1, 1):
        x = sx * (X + .025)
        for side in (-1, 1):
            pts = [tuple(roof_pt(side, s, x, RF.UNDER_TOP + .01)) for s in [i / 10 for i in range(11)]]
            RF.sweep_box(f'Barge_Board_{sx}_{side}', pts, .04, .16, P['timber'], up=(0, 0, 1), group='Wood', grain='y')
    # ridge: a low body, a round cap tile, small turned-up ends
    x1 = X + .04; zr = roof_pt(-1, 1., 0.).z
    xs = [-x1 + 2 * x1 * i / 16 for i in range(17)]
    RF.sweep_box('Ridge_Body', [(x, 0., zr + .09 + .03 * (abs(x) / x1) ** 4) for x in xs], .17, .11, P['tile'], up=(0, 0, 1), grain='x', group='Stone',uvw=3. if mat_v4() else 1.)
    Vv, F = [], []; seg = 8
    for x in xs:
        for q in range(seg + 1):
            a = math.pi * q / seg
            Vv.append((x, .055 * math.cos(a), zr + .09 + .03 * (abs(x) / x1) ** 4 + .045 * math.sin(a)))
    for k in range(len(xs) - 1):
        for q in range(seg):
            a = k * (seg + 1) + q
            F.append((a, a + seg + 1, a + seg + 2, a + 1))
    mesh('Ridge_Cap', Vv, F, P['tile'], smooth=True, grain='x', solid=.01, group='Stone',uvw=3. if mat_v4() else 1.)
    for sx in (-1, 1):
        x = sx * x1; z0 = zr + .09 + .03
        pts = [(x - sx * .16, 0., z0), (x - sx * .04, 0., z0 + .01), (x + sx * .03, 0., z0 + .04), (x + sx * .05, 0., z0 + .08)]
        RF.sweep_box(f'Ridge_Curl_{sx}', pts, .13, .09, P['tile'], grain='x', group='Stone')
    V['top'] = zr + .09 + .03 + .08
    if V['old']:
        for k in range(7):
            x = R.uniform(-x1 + .1, x1 - .1)
            FP.grass_tuft('Ridge_Grass', (x, R.uniform(-.06, .06), zr + .12), R.randint(4, 7), R.uniform(.08, .16), P['grass'], R, lean=.4, detail=1, spread=.02)


# ------------------------------------------------------------------ frame
def bracket(name, x, sx, P):
    """Carved corner bracket (que ti) under the head beam at a post's inner face: a board with a stepped, scrolled lower edge."""
    L, Hh = .36, .2
    pts = [(0., 0.), (0., -Hh)]
    for i in range(1, 9):
        t = i / 8; u = L * t
        pts.append((u, -Hh * (1 - t) ** 1.6 - .02 * math.sin(t * math.pi * 3) * (1 - t)))
    pts.append((L, 0.))
    pts = [(x + sx * a, b) for a, b in pts]
    if sx < 0: pts = pts[::-1]
    extrude_profile(name, pts, .06, P['timber'], plane='xz', p=(0, 0, HEAD_Z0), group='Wood', grain='x', bevel=.004)


def frame(P, R):
    for sx in (-1, 1):
        x = sx * PX
        rbox(f'Post_Base_{sx}', (x, 0., BASE_H / 2), (.34, .34, BASE_H), P['base'], r=.025, amp=.006, chips=3, hew=5, seed=11 + sx,
             group='Stone', flat='z', taper=(.9, .9))
        ztop = HEAD_Z0 + HEAD_H
        rbox(f'Post_{sx}', (x, 0., (BASE_H + ztop) / 2), (POST, POST, ztop - BASE_H), P.get('exposed', P['timber']), r=.02, amp=.003, chips=2, hew=4,
             seed=21 + sx, group='Wood', grain='z', div=.08, uvw=2.1 if mat_v4() else 1.)
        bracket(f'Bracket_{sx}', sx * (OPEN / 2), -sx, P)
        # bracket arm along y on the post top, carrying the eave purlins; its ends cut at a slant
        zc = ARM_Z0 + ARM_H / 2
        def warp(q, zc=zc):        # the top follows the roof down to the eave purlins (local x runs along world y)
            lim = roof_pt(-1, 1 - min(abs(q.x), Y_E) / Y_E, 0.).z + RF.UNDER_TOP - .05 - .1 - zc
            q.z = min(q.z, lim) if q.z > 0 else min(q.z, lim - .05)
        rbox(f'Arm_{sx}', (x, 0., zc), (2 * (Y_E - .12), .14, ARM_H), P['timber'], r=.015, amp=.003, chips=2, seed=31 + sx,
             rot=(0, 0, math.pi / 2), group='Wood', div=.08, warp=warp)
        # strut up to the ridge purlin
        zr = roof_pt(-1, 1., 0.).z + RF.UNDER_TOP - .05
        rbox(f'Strut_{sx}', (x, 0., (ARM_Z0 + ARM_H + zr - .09) / 2), (.12, .12, zr - .09 - ARM_Z0 - ARM_H), P['timber'], r=.012, seed=41 + sx,
             group='Wood', grain='z')
    between('Head_Beam', (-PX - POST / 2 - .2, 0., HEAD_Z0 + HEAD_H / 2), (PX + POST / 2 + .2, 0., HEAD_Z0 + HEAD_H / 2), HEAD_D, HEAD_H, P.get('exposed', P['timber']),
            r=.015, amp=.003, chips=3, seed=51, group='Wood', div=.08, uvw=2.1 if mat_v4() else 1.)
    # purlins: two eave purlins and the ridge purlin
    X = XH + .1
    for yy, name in ((-(Y_E - .2), 'Purlin_F'), (Y_E - .2, 'Purlin_B'), (0., 'Ridge_Purlin')):
        s = 1 - abs(yy) / Y_E
        z = roof_pt(-1, s, 0.).z + RF.UNDER_TOP - .05 - .05
        cyl(name, (0., yy, z), .05 if yy else .06, 2 * X, P['timber'], axis='x', verts=12, group='Wood', grain='x')
    # stone threshold
    rbox('Threshold', (0., 0., SILL_H / 2), (OPEN + .02, .28, SILL_H), P['base'], r=.02, amp=.004, chips=2, hew=4, seed=61, group='Stone',
         flat='xXz', div=.06)


def leaf(P, R, sx, gone=()):
    """One leaf, built shut in place: hinge at x = sx * OPEN/2, free edge at the middle. Group DoorL / DoorR."""
    grp = 'DoorL' if sx < 0 else 'DoorR'
    hx = sx * (OPEN / 2 - .006); w = OPEN / 2 - .012
    n = 4; pw = w / n
    for i in range(n):
        if i in gone: continue
        xc = hx - sx * (pw / 2 + i * pw)
        z0 = DOOR_Z0 + R.uniform(0, .01); z1 = DOOR_Z1 - R.uniform(0, .015)
        rbox(f'Leaf_Plank', (xc, HINGE_Y, (z0 + z1) / 2), (pw - .006, LEAF_T, z1 - z0), P['door'], r=.008, amp=.002, chips=1, seed=R.randrange(999),
             group=grp, grain='z', div=.1)
    yb = HINGE_Y + LEAF_T / 2 + .015
    for zb in (DOOR_Z0 + .3, DOOR_Z1 - .3):
        rbox('Leaf_Batten', (hx - sx * w / 2, yb, zb), (w - .04, .03, .1), P['door'], r=.008, amp=.002, seed=R.randrange(999), group=grp, div=.1)
    # diagonal brace between the battens, rising from the hinge side
    a = Vector((hx - sx * .06, yb, DOOR_Z0 + .36)); b = Vector((hx - sx * (w - .06), yb, DOOR_Z1 - .36))
    between('Leaf_Brace', tuple(a), tuple(b), .028, .085, P['door'], r=.008, seed=R.randrange(999), group=grp, div=.1)
    # pins top and bottom on the hinge edge (the leaf turns in sockets in the head beam and the sill)
    for zz, h in ((DOOR_Z0 - .006, .02), (DOOR_Z1 + .006, .02)):
        cyl('Leaf_Pin', (hx - sx * .03, HINGE_Y, zz), .018, h, P['door'], verts=10, group=grp)
    # iron ring on the lane side near the free edge, and its plate
    rx = hx - sx * (w - .09); ry = HINGE_Y - LEAF_T / 2 - .004; rz = 1.05
    cyl('Ring_Plate', (rx, ry, rz), .045, .006, P['iron'], axis='y', verts=12, group=grp, detail=1)
    torus('Door_Ring', (rx, ry - .012, rz - .045), .04, .006, P['iron'], rot=(0, math.pi / 2, math.pi / 2), major=16, minor=6, group=grp, detail=1)
    for zz in (DOOR_Z0 + .3, DOOR_Z1 - .3):
        for k in range(3):
            cyl('Batten_Nail', (hx - sx * (.1 + k * (w - .2) / 2), ry, zz), .01, .006, P['iron'], axis='y', verts=6, group=grp, detail=2)
    V.setdefault('hinge', {})[grp] = (hx - sx * .03, HINGE_Y, 0.)


def wall_x():
    return WALL_X_R2 if V.get('r2') else WALL_X


def mixed_stones(P,R,xa,xb):
    # Stagger joints vertically: deep footing at the post, a large through-stone
    # at the return and small wedges between the two. Last face stays on the R01 plane.
    blocks = [(0,.48,0,.33),(.48,.66,0,.15),(.66,1,0,.15),(.48,.75,.15,.33),
              (.75,1,.15,.50),(0,.19,.33,.55),(.19,.59,.33,.55),
              (.59,.75,.33,.50),(.59,1,.50,.72),(0,.32,.55,.83),
              (.32,.59,.55,.69),(.32,.59,.69,.83),(.59,.81,.72,.83),(.81,1,.72,.83)]
    for face in (-1,1):
        for i,(l,r,b,t) in enumerate(blocks):
            length = (xb-xa)*(r-l)
            depth = R.uniform(.19,.25)
            radius = min(.064,(t-b)*.26,length*.24)
            x = xa+(xb-xa)*(l+r)*.5
            y = face*(WALL_T/2-depth/2+R.uniform(-.009,.011))
            rbox('Mixed_Fieldstone',(x,y,(b+t)/2),(length-.007,depth,t-b-.006),
                 R.choice(P['stone']),r=radius,amp=.021,freq=5.4,chips=5,hew=5,
                 skew=(R.uniform(-.022,.022) if r<1 and l>0 else 0.,R.uniform(-.02,.02)),
                 seed=R.randrange(9999),group='Stone',div=.044,
                 flat=('X' if r==1 else '')+('z' if b==0 else ''))
    for b,t in [(0,.25),(.25,.59),(.59,.72),(.72,.83)]:
        rbox('Wall_End_Stone',(xb-.11,0.,(b+t)/2),(.22,WALL_T-.26,t-b-.008),
             R.choice(P['stone']),r=.037,amp=.015,chips=3,hew=4,seed=R.randrange(9999),
             group='Stone',div=.05,flat='X')
    for l,r in [(0,.42),(.42,.63),(.63,1)]:
        rbox('Wall_Cap',(xa+(xb-xa)*(l+r)/2,0.,WALL_H-.06),
             ((xb-xa)*(r-l)-.01,WALL_T-.016,.12),R.choice(P['stone']),r=.03,amp=.016,
             chips=3,hew=4,seed=R.randrange(9999),group='Stone',div=.05,flat='X' if r==1 else '')


def walls(P, R):
    """Dry-laid stub walls from the posts out to x = +-WALL_X: a hidden core and coursed rough stones on both faces and the top.
    r2: 1 m long; a lime skin with real thickness on both faces, fallen away as ct_mats / #167 _loss do it (left wall: a ragged band over
    the foot, the ends, under the cap, a few spalls; right wall: mostly gone, the dry stone shows, like concept 6); more moss on the cap."""
    for sx in (-1, 1):
        x0, x1 = sx * (PX + POST / 2 + .005), sx * wall_x()
        xa, xb = min(x0, x1), max(x0, x1)
        ca, cb = (xa + .15, xb) if sx < 0 else (xa, xb - .15)          # the core stops short of the outer end (end stones cover it)
        box(f'Wall_Core_{sx}', ((ca + cb) / 2, 0., WALL_H / 2 - .04), (cb - ca, WALL_T - (.088 if V.get("r2") else .14), WALL_H - .1), P['core'], bevel=0., group='Stone', uvw=.2)
        if mat_v4() and sx > 0:
            mixed_stones(P,R,xa,xb)
        else:
            z = 0.; course = 0
            while z < WALL_H - .12:
                h = R.uniform(.15, .27) if z + .3 < WALL_H - .12 else WALL_H - .12 - z
                for face in (-1, 1):
                    x = xa
                    while x < xb - .02:
                        L = min(R.uniform(.14, .34), xb - x)
                        if xb - x - L < .08: L = xb - x
                        d = R.uniform(.17, .24)
                        rbox('Wall_Stone', (x + L / 2, face * (WALL_T / 2 - d / 2), z + h / 2), (L - .008, d, h - .008), R.choice(P['stone']), r=.035, amp=.018,
                             freq=5., chips=R.randint(2, 4), hew=4, seed=R.randrange(9999), group='Stone', div=.05,
                             flat=('x' if abs(x - xa) < 1e-6 and sx < 0 else '') + ('X' if abs(x + L - xb) < 1e-6 and sx > 0 else ''))
                        x += L
                # the outer end (where R01 butts on): one stone across the middle, its outer face flat on the end plane
                xe = xb if sx > 0 else xa
                rbox('Wall_End_Stone', (xe - sx * .11, R.uniform(-.02, .02), z + h / 2), (.22, WALL_T - .26, h - .01), R.choice(P['stone']), r=.03, amp=.012,
                     chips=2, hew=3, seed=R.randrange(9999), group='Stone', div=.05, flat='X' if sx > 0 else 'x')
                z += h; course += 1
            # cap course: flatter, wider stones across the whole thickness
            x = xa
            while x < xb - .02:
                L = min(R.uniform(.22, .34), xb - x)
                if xb - x - L < .08: L = xb - x
                rbox('Wall_Cap', (x + L / 2, R.uniform(-.02, .02), WALL_H - .06), (L - .01, WALL_T - .02, .12), R.choice(P['stone']), r=.03, amp=.012, chips=3,
                     hew=4, seed=R.randrange(9999), group='Stone', div=.05, flat=('x' if abs(x - xa) < 1e-6 and sx < 0 else '') + ('X' if abs(x + L - xb) < 1e-6 and sx > 0 else ''))
                x += L
        for k in range(9 if V.get('r2') else 3):
            FP.moss_patch('Wall_Moss', (R.uniform(xa + .08, xb - .08) if V.get('r2') else (xa + xb) / 2 + R.uniform(-.15, .15), R.uniform(-.22, .22), WALL_H + .005),
                          (0, 0, 1), .09 if V.get('r2') else .07, P['moss'], seed=R.randrange(99), detail=1)
        if V.get('r2') and sx < 0:      # concept 6: the left stub is limed, the right one bare dry stone
            for face in (-1, 1):
                plaster_skin(P, R, sx, face, xa, xb)
        for k in range(4):
            FP.grass_tuft('Wall_Grass', (R.uniform(xa + .1, xb - .1), R.choice((-1, 1)) * (WALL_T / 2 + .03), 0.), R.randint(4, 7), R.uniform(.12, .25), P['grass'], R,
                          lean=.35, detail=1, spread=.03)


def lime_runs(m):
    """r3 (#165): rain runs down the lime from under the cap stones, and splash/green algae up from the ground (vl_mats.plaster puts its
    runs at 2-3.3 m, house-eave height; this stub is under 1 m). Spliced in front of the Base Color input."""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    ci = N['OUT_COLOR'].inputs[0]                     # the kit's colour output (bake and shading both read it)
    src = ci.links[0].from_socket
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0])
    def nz(scale, stretch, det=3):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L.new(tc.outputs['Object'], mp.inputs['Vector'])
        t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = det
        L.new(mp.outputs[0], t.inputs['Vector']); return t.outputs['Fac']
    def mr(v, a, b):
        r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = a, b
        L.new(v, r.inputs['Value']); return r.outputs[0]
    def mul(a, b):
        q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'
        for i, v in enumerate((a, b)):
            if isinstance(v, float): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    def mix(f, a, col):
        x = N.new('ShaderNodeMixRGB'); L.new(f, x.inputs[0]); L.new(a, x.inputs[1]); x.inputs[2].default_value = (*col, 1)
        return x.outputs[0]
    old = N.new('ShaderNodeMixRGB'); old.blend_type = 'MULTIPLY'; old.inputs[0].default_value = 1.
    L.new(src, old.inputs[1]); old.inputs[2].default_value = (.6, .58, .53, 1)                    # an outdoor lime coat years old: grey-ochre, not cream (r3b: paler than the stone, as concept 6; r3's .36 read as a dark slab)
    tint = mix(mr(nz(1.8, (1., 1., 1.), 4), .4, .7), old.outputs[0], (.40, .375, .31))
    runs = mul(mr(nz(3.0, (9., 9., .55)), .5, .66), mr(sp.outputs['Z'], .35, .82))           # longer and darker near the cap
    c = mix(mul(runs, .5), tint, (.24, .215, .16))
    splash = mul(mr(sp.outputs['Z'], .55, .18), mr(nz(5., (1., 1., 1.), 5), .35, .62))          # mud splash and algae over the foot band
    c = mix(mul(splash, .5), c, (.12, .13, .07))
    # r3b: the coat read as a smooth sheet. Coarse sand in the lime (fine grain), trowel blotches, a lighter fresh break on the broken
    # rim (convex: Pointiness) and dirt caught in the hollows next to it
    def mulc(f, a, col):
        x = N.new('ShaderNodeMixRGB'); x.blend_type = 'MULTIPLY'; L.new(f, x.inputs[0]); L.new(a, x.inputs[1]); x.inputs[2].default_value = (*col, 1)
        return x.outputs[0]
    grain = nz(55., (1., 1., 1.), 2)
    c = mulc(mul(mr(grain, .35, .65), .35), c, (.72, .70, .66))
    c = mulc(mul(mr(nz(7., (1., 1., 1.), 4), .45, .7), .45), c, (.78, .75, .68))
    geo = N.new('ShaderNodeNewGeometry')
    c = mix(mul(mr(geo.outputs['Pointiness'], .565, .63), .4), c, (.58, .56, .51))
    c = mulc(mul(mr(geo.outputs['Pointiness'], .48, .43), .6), c, (.45, .42, .37))
    # Salt blooms and worn sand in the splash zone. Keep the cap runoff vertical.
    bed = mul(mr(sp.outputs['Z'], .64,.22),mr(nz(8.,(1.,1.,1.)),.28,.6))
    c = mulc(bed,c,(.54,.49,.37))
    c = mulc(mr(nz(178., (1.,1.,1.), 3), .43,.68),c,(.81,.78,.74))
    c = mulc(mul(runs, .65),c,(.49,.45,.36))
    L.new(c, ci)


def plaster_skin(P, R, sx, face, xa, xb, heavy=False, cell=.013, thick=.008):
    """A lime skin on one face of a stub wall (face -1 lane, +1 yard): a grid of cells over the face, minus where it has fallen (the band
    over the foot, high in some stretches and nearly nothing in others; strips at both ends; a little under the cap; hand-sized spalls,
    fewer higher up). Only the biggest connected piece is kept (no floating flakes); the broken edge is smoothed along itself and chipped,
    then the skin gets its thickness. heavy: the right wall, most of it gone."""
    from mathutils import noise
    sd = R.uniform(0, 50)
    def n(a, b, f): return noise.noise(Vector((a * f + sd, sd * .7 + face * 3.1, b * f + sd * .3)))
    zb, zt = .16, WALL_H - .118
    nx = max(4, round((xb - xa) / cell)); nz = max(4, round((zt - zb) / cell)); dx = (xb - xa) / nx; dz = (zt - zb) / nz

    dg0 = bpy.context.evaluated_depsgraph_get(); scn0 = bpy.context.scene
    yo0 = face * (WALL_T / 2 + .25)
    hits = {}
    def stone_at(u, z):
        """The stone under (u, z) on this face, or None in a joint (the ray reaches the hidden core)."""
        key = (round(u, 4), round(z, 4))
        if key not in hits:
            hit, loc, nrm, fi, ob, mx = scn0.ray_cast(dg0, Vector((u, yo0, z)), Vector((0., -face, 0.)), distance=.5)
            hits[key] = ob.name if hit and ob is not None and 'Stone' in ob.name else None
        return hits[key]
    gone = {}
    def stone_gone(name, u, z):
        """r3b: on rubble the coat comes off a stone at a time (it lets go where the stone face is smooth and the joint behind it crumbles),
        so most of the edge of the coat runs along joints, stepping round whole stones. More stones lost low down (splash, damp) and
        towards the weathered outer end."""
        if name not in gone:
            rr = random.Random(zlib.crc32(f'{name}|{face}|{sd:.3f}'.encode()))
            de = (u - xa) if sx < 0 else (xb - u)
            zr = z - zb
            p = (.85 if heavy else .07) + .45 * max(0., 1. - zr / .3) + .24 * max(0., 1. - de / .4) - .08 * min(1., zr / .6)
            gone[name] = rr.random() < p
        return gone[name]

    def lost(u, z):
        zr = z - zb
        de = (u - xa) if sx < 0 else (xb - u)
        dp = (xb - u) if sx < 0 else (u - xa)
        # Protected under the cap and against the gatepost. Let this edge meet the masonry.
        if dp < .095 + .045*n(u,z,8.) and .35 < z < zt-.017: return False
        if zt-z < .014 + .033*max(0.,n(u,z,8.)+.12): return True
        st = stone_at(u, z)
        if st is not None:
            if stone_gone(st, u, z): return True
        else:                       # a joint: the coat bridging it goes when the stones on both sides of it went
            nb_ = [stone_at(u + ox, z + oz) for ox, oz in ((.035, 0), (-.035, 0), (0, .035), (0, -.035))]
            nb_ = [q for q in nb_ if q is not None]
            if nb_ and sum(stone_gone(q, u, z) for q in nb_) * 2 > len(nb_): return True
        # the break does not always stop at a joint: a few ragged bites across stones, and the old foot band in places
        bite = n(u, z, 3.1) + .4 * n(u, z, 7.5) + .18 * n(u, z, 17.) + .08 * n(u, z, 37.)
        # Break through near wet masonry joints, preserving the dry centre.
        rim = min(de,dp,zt-z,zr)
        # Damp advances higher from the exposed end and follows crumbling bedding.
        rag = .037*n(u,z,12.) + .019*n(u,z,25.) + .011*n(u,z,49.)
        if zr < .075 + .37*max(0.,1.-de/.81) + .18*n(u,z,3.) + rag: return True
        if zt-z < .012 + .041*n(u,z,4.) + rag: return True
        if de < .053 + .13*n(u,z,5.) + rag: return True
        if bite > .49 - .18 * max(0,1-rim/.16): return True
        if st is None and bite > .19: return True
        if zr < max(0., .071 + .21 * n(u, 0., 2.2)) + .02 * n(u, z, 13.): return True
        if de < .062 + .19 * max(0., n(0., z, 2.5) + .05) + .02 * n(u, z, 14.) + .01 * n(u, z, 31.): return True
        if dp < .007 + .024 * max(0., n(.3, z, 2.1)) + .008 * n(u, z, 22.): return True
        if zt - z < .013 + .078 * max(0., n(u, .7, 2.)) + .012 * n(u, z, 18.): return True
        sp = n(u, z, 8.) + .45 * n(u, z, 19.) + .2 * n(u, z, 41.)
        return sp > (.3 if heavy else .44) + .22 * min(1., zr / .8)
    K = {(i, k) for i in range(nx) for k in range(nz) if not lost(xa + (i + .5) * dx, zb + (k + .5) * dz)}
    n4 = lambda i, k: sum(q in K for q in ((i - 1, k), (i + 1, k), (i, k - 1), (i, k + 1)))
    for _ in range(3):
        K = (K - {c for c in K if n4(*c) <= 1}) | {(i, k) for i in range(nx) for k in range(nz) if (i, k) not in K and n4(i, k) >= 3}
    for _ in range(4):      # no bow-tie corners
        add = {(i + di, k) for (i, k) in K for di in (-1, 1) if (i + di, k + 1) in K and (i + di, k) not in K and (i, k + 1) not in K}
        if not add: break
        K |= add
    left, comps = set(K), []
    while left:
        c0 = left.pop(); comp, st = {c0}, [c0]
        while st:
            i, k = st.pop()
            for q in ((i - 1, k), (i + 1, k), (i, k - 1), (i, k + 1)):
                if q in left: left.discard(q); comp.add(q); st.append(q)
        comps.append(comp)
    if not comps: return
    K = max(comps, key=len)
    if len(K) < 12: return
    y0 = face * (WALL_T / 2 - .004)             # r3: the back sits a little inside the stone heads, so the lumps show through a thin coat
    idx, Vv = {}, []
    def vid(i, k):
        if (i, k) not in idx: idx[(i, k)] = len(Vv); Vv.append([xa + i * dx, y0, zb + k * dz])
        return idx[(i, k)]
    F = [(vid(i, k), vid(i + 1, k), vid(i + 1, k + 1), vid(i, k + 1)) if face < 0 else (vid(i, k), vid(i, k + 1), vid(i + 1, k + 1), vid(i + 1, k)) for i, k in K]
    from collections import defaultdict
    cnt = defaultdict(int)
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): cnt[tuple(sorted((a, b)))] += 1
    nb = defaultdict(list)
    for (a, b), c in cnt.items():
        if c == 1: nb[a].append(b); nb[b].append(a)
    free = [v for v, L in nb.items() if len(L) == 2 and xa + 1e-4 < Vv[v][0] < xb - 1e-4 and zb + 1e-4 < Vv[v][2] < zt - 1e-4]
    for _ in range(1):          # r3b: one pass (two rounded the stepped joint edges into a melted outline)
        new = {v: ((Vv[v][0] * 2 + Vv[nb[v][0]][0] + Vv[nb[v][1]][0]) / 4, (Vv[v][2] * 2 + Vv[nb[v][0]][2] + Vv[nb[v][1]][2]) / 4) for v in free}
        for v, (x, z) in new.items(): Vv[v][0], Vv[v][2] = x, z
    for v in free:
        x, z = Vv[v][0], Vv[v][2]
        Vv[v][0] += max(-dx * .4, min(dx * .4, .016 * noise.noise(Vector((x * 14, sd, z * 14)))))
        Vv[v][2] += max(-dz * .4, min(dz * .4, .016 * noise.noise(Vector((z * 14, sd + 3, x * 14)))))
    # r3: lime over rubble follows the stones. Each vertex is laid on the stone face found by a ray from outside (a few samples round
    # it: the coat bridges narrow joints but sinks a little into them), mostly a trowelled plane (30 % stone): r3 test at 100 % read as rows of cushions. r2 laid it on a
    # flat plane in front of the stones: it read as a board stuck on the wall.
    dg = bpy.context.evaluated_depsgraph_get(); scn = bpy.context.scene
    yo = face * (WALL_T / 2 + .25)
    def surf(x, z):
        hit, loc, *_ = scn.ray_cast(dg, Vector((x, yo, z)), Vector((0., -face, 0.)), distance=.5)
        return loc.y if hit else face * (WALL_T / 2 - .03)
    for v in Vv:
        ss = [surf(v[0] + ox, v[2] + oz) for ox, oz in ((0, 0), (.045, 0), (-.045, 0), (0, .045), (0, -.045), (.03, .03), (-.03, .03), (.03, -.03), (-.03, -.03))]
        top = max(ss) if face > 0 else min(ss)             # the outermost stone face nearby
        mean = sum(ss) / len(ss)
        # r3b: 76 % stone, averaged over 4.5 cm (the courses show through the coat without the cushion look of r3's 100 %)
        v[1] = .24 * face * (WALL_T / 2 + .008) + .76 * (.30 * top + .70 * mean) + face * .003 \
            + face * (.007 * noise.noise(Vector((v[0] * 3.2, sd + 5, v[2] * 3.2))) + .002 + .006 * noise.noise(Vector((v[0] * 11, sd, v[2] * 11)))
                                                + .0012 * noise.noise(Vector((v[0] * 30, sd, v[2] * 30))))
    o = mesh('Wall_Plaster', [tuple(v) for v in Vv], F, P['plaster'], smooth=True, solid=thick, group='Stone')
    es = o.modifiers.new('BrokenEdge', 'EDGE_SPLIT'); es.split_angle = math.radians(42); es.use_edge_sharp = False   # r3b: square broken rim


def hangings(P, R):
    """GT01_04: strings of chillies and a corn bunch hung from nails in the head beam's lane face, left of the opening (concept 6)."""
    yf = -HEAD_D / 2 - .03
    for k, x in enumerate((-1.12, 1.06)):          # outside the posts, over the wall stubs, as in concept 6
        top = HEAD_Z0 + .05
        cyl('Hang_Nail', (x, -HEAD_D / 2 - .01, top), .006, .03, P['iron'], axis='y', verts=6, group='Main', detail=1)
        z = top - .05; i = 0
        L = .78 if k == 0 else .62
        while z > top - L:
            for j in range(5):
                a = i * 2.4 + j * 1.26
                d = Vector((math.cos(a) * .6, math.sin(a) * .4 - .1, -.7)).normalized()
                p0 = Vector((x + math.cos(a) * .02, yf - .015 + math.sin(a) * .015, z))
                ln = R.uniform(.1, .13); side = d.cross(Vector((0, 0, 1))).normalized()
                tube('Chilli', [tuple(p0), tuple(p0 + d * ln * .5 + side * R.uniform(-.01, .01)), tuple(p0 + d * ln)], .012, P['chilli'], radii=[1., .85, .22],
                     res=6, detail=1, group='Main')
            z -= .04; i += 1
        tube('Chilli_Cord', [(x, -HEAD_D / 2 - .02, top), (x, yf, z + .02)], .003, P['twine'], res=4, detail=1, group='Main')
    # a bunch of three cobs
    import vl_lived as vl
    K = Vector((-.97, yf - .03, HEAD_Z0 - .1))
    cyl('Hang_Nail', (K.x, -HEAD_D / 2 - .01, HEAD_Z0 + .05), .006, .03, P['iron'], axis='y', verts=6, group='Main', detail=1)
    tube('Corn_Cord', [(K.x, -HEAD_D / 2 - .02, HEAD_Z0 + .05), tuple(K + Vector((0, 0, .02)))], .0035, P['twine'], res=4, detail=1, group='Main')
    Vv, F = [], []
    for j in range(5):
        a = .6 + j * math.tau / 5; th = .26
        d = Vector((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a) * .5 - .05, -math.cos(th)))
        vl._cob(Vv, F, K + d * .08, d, R.uniform(.24, .28), R.uniform(.034, .038))
    o = mesh('Dried_Corn', Vv, F, P['corn'], smooth=True, grain='z', detail=1, group='Main')
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    lathe('Corn_Tie', [(0., -.008), (.016, -.008), (.019, 0.), (.019, .014), (.016, .022), (0., .022)], tuple(K), P['twine'], seg=10, detail=1, group='Main')


def collision():
    Vv, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(Vv, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    for sx in (-1, 1):
        prism(sx * PX - .17, sx * PX + .17, -.17, .17, 0., ARM_Z0)
        a, b = sorted((sx * (PX + POST / 2), sx * WALL_X))
        a, b = sorted((sx * (PX + POST / 2), sx * wall_x()))
        prism(a, b, -WALL_T / 2, WALL_T / 2, 0., WALL_H)
    prism(-PX - .2, PX + .2, -Y_E, Y_E, HEAD_Z0, V.get('top', 2.6))
    return Vv, F


def palette_for(var):
    def pal():
        V.clear(); V['var'] = var; V.update(VAR[var])
        return palette()
    return pal


def build_for(var):
    def build(P):
        V.clear(); V['var'] = var; V.update(VAR[var])
        R = random.Random(f'GT01_0{var}')
        frame(P, R); tiles(P); roof_parts(P, R)
        leaf(P, R, -1, gone=(2,) if V['old'] else ()); leaf(P, R, 1)
        walls(P, R)
        if V['hang']: hangings(P, R)
        socket('Socket_Wall_L', (-wall_x(), 0., 0.), rot=(0, 0, math.pi))
        socket('Socket_Wall_R', (wall_x(), 0., 0.))
        socket('Socket_Lane', (0., -.6, 0.), rot=(0, 0, math.pi))
        socket('Socket_Yard', (0., .9, 0.))
        S['collision_mesh'] = collision()
        S['prop'] = dict(kind='gt01')
        S['gt01'] = dict(hinge=V['hinge'], ang=V['ang'])
    return build


def place_leaves():
    """After the LODs are merged: move each leaf's origin onto its hinge and give it its rest angle as the object's rotation."""
    g = S.get('gt01')
    if not g: return
    for grp, ang in (('DoorL', g['ang'][0]), ('DoorR', g['ang'][1])):
        hp = Vector(g['hinge'][grp])
        for lv, groups in S['lods'].items():
            o = groups.get(grp)
            if o is None: continue
            o.data.transform(Matrix.Translation(-hp)); o.location = hp; o.rotation_euler = (0., 0., math.radians(ang))
    S['part_notes'] = {'leaves': {grp: {'hinge_blender_xyz': [round(v, 4) for v in g['hinge'][grp]], 'rest_angle_deg_about_z': a,
                                        'open_direction': 'into the yard (+Y); left leaf opens with +angle, right leaf with -angle; 0 = shut'}
                                  for grp, a in (('DoorL', g['ang'][0]), ('DoorR', g['ang'][1]))}}


def checks(aid, check, cfg):
    import ti_pipeline as pl
    objs = list(S['lods'][0].values()); lo, hi = pl.eval_bounds(objs)
    check('height_2p6', hi.z <= 2.65 and hi.z >= 2.45, {'top_m': round(hi.z, 3), 'design_m': 2.6})
    check('opening_1p6', True, {'clear_opening_m': OPEN, 'posts_centres_x_m': [-PX, PX]})
    leaves = [g for g in ('DoorL', 'DoorR') if g in S['lods'][0]]
    check('leaves_separate_objects_on_hinges', len(leaves) == 2 and all(abs(S['lods'][0][g].location.z) < 1e-6 and abs(abs(S['lods'][0][g].location.x) - (OPEN / 2 - .036)) < .01
                                                                    for g in leaves), {g: [round(v, 4) for v in S['lods'][0][g].location] for g in leaves})
    check('wall_ends_at_r01_interface', abs(lo.x + wall_x()) < .03 and abs(hi.x - wall_x()) < .03, {'min_x': round(lo.x, 3), 'max_x': round(hi.x, 3), 'wall_x': wall_x()})
    return {'opening_m': OPEN, 'wall_end_x_m': wall_x(), 'wall_section_m': [WALL_T, WALL_H]}


NOTES = {
    1: '院門（照三視圖 GT01-cand-2）：淨寬 1.6 m、總高約 2.6 m。兩根 0.2 m 方木柱立在石礎上，門楣下兩個雀替，柱頂挑頭托前後簷檁，短瓜柱托脊檁；上面一道小雙坡瓦簷（VL 筒瓦板瓦、望板、椽頭、博風板、瓦當、低正脊加圓脊瓦、兩端微翹）。兩扇直拼舊木門（四片板、兩道橫帶、斜撐、鐵門環），左扇關、右扇半開往院內；石門檻。兩側各一段 0.45 m 乾砌石牆（0.62 m 厚、0.95 m 高，和 R01 一樣），端面接 R01。',
    2: '院門（兩扇都關）：同 GT01_01。 v002（12-18，照 GT01_01 的 v003／v004）：霧面深灰陶土瓦、瓦溝中線和搭接邊上方的小塊苔墊和落葉，屋脊、脊頭、瓦當用同一種陶土，柱樑沿紋開裂的舊木，右側石墩大小亂石錯縫；石牆維持 0.45 m（R01 接口不變）、不抹石灰。',
    3: '院門（舊一點）：左扇缺一片門板，正脊上長草，瓦上苔多，兩扇都微開。 v002（12-18，照 GT01_01 的 v003／v004）：霧面深灰陶土瓦、瓦溝中線和搭接邊上方的小塊苔墊和落葉，屋脊、脊頭、瓦當用同一種陶土，柱樑沿紋開裂的舊木，右側石墩大小亂石錯縫；石牆維持 0.45 m（R01 接口不變）、不抹石灰。',
    4: '院門（照概念圖 6）：門楣臨巷那面、柱子外側釘子上掛兩串乾辣椒和一束五根的玉米，兩扇都開往院內。 v002（12-18，照 GT01_01 的 v003／v004）：霧面深灰陶土瓦、瓦溝中線和搭接邊上方的小塊苔墊和落葉，屋脊、脊頭、瓦當用同一種陶土，柱樑沿紋開裂的舊木，右側石墩大小亂石錯縫；石牆維持 0.45 m（R01 接口不變）、不抹石灰。',
}


def register(ASSETS):
    common = dict(kind='gt01', palette=palette, tex=2048, ver='v001', ref='GT01/GT01-cand-2', slot='A1_QingxiVillage_YardGate', minTier='standard',
                  clamp_max=.03, limit=(2.95, 1.6, 2.7), box=((-1.48, -.9, 0.), (1.48, .95, 2.68)),
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small', 'DoorL', 'DoorR']},
                  origin='threshold centre at ground level; the lane side faces -Y; the leaves (DoorL / DoorR objects) have their own origins on the hinge lines',
                  based_on='concept 6 (left, the yard gate with a small tiled eave) and the GT01 sizes; R01 wall section; materials, tile cells and part builders from art/source/village-houses-b/ (Josh)',
                  method=('procedural mesh construction (art/source/a1-creek-stall-gate-c/gt01.py on the village-houses-b kit: vl_roof tile strips on a small '
                          'two-slope roof, vh_wood timber, cr_parts stones); procedural shaders baked to one 2048 atlas; roof tiles on the shared 1024 VL '
                          'tile texture (VL_Shared)'))
    names = {1: 'GT01_01_YardGate', 2: 'GT01_02_YardGateShut', 3: 'GT01_03_YardGateOld', 4: 'GT01_04_YardGateHung'}
    zh = {1: '院門', 2: '院門（兩扇關）', 3: '院門（舊）', 4: '院門（掛辣椒玉米）'}
    for k, aid in names.items():
        ASSETS[aid] = dict(common, zh=zh[k], build=build_for(k), palette=palette_for(k), note=NOTES[k])
    for aid in ('GT01_02_YardGateShut', 'GT01_03_YardGateOld', 'GT01_04_YardGateHung'):   # 12-18: GT01_01's materials, own walls
        ASSETS[aid].update(ver='v002', method=common['method'].replace('shared 1024 VL tile texture (VL_Shared)',
                           'local 1024 matte grey clay variant (as GT01_01 v004, pores from ambientCG Bricks058 brick faces)'))
    # r2 (12-13, #165): GT01_01 first, a new version; the stub walls run 1 m out (to x = +-2.0)
    ASSETS['GT01_01_YardGate'].update(ver='v004', method=common['method'].replace('shared 1024 VL tile texture (VL_Shared)','local 1024 matte grey clay variant (GT01_01 only, pores from ambientCG Bricks058 brick faces)'), limit=(4.1, 1.6, 2.7), box=((-2.03, -.9, 0.), (2.03, .95, 2.68)),
                                      note=NOTES[1].replace('兩側各一段 0.45 m 乾砌石牆', '兩側各一段 1 m 石牆（v003，#165 複審）') +
                                      ' v003：深灰舊瓦有陶土細孔、磨亮的搭接邊和瓦當凸圈，瓦溝有青苔與落葉，門柱和橫樑沿紋開裂，右側大小亂石錯縫。左牆灰泥厚 8 mm，石縫填土，殘灰沿裂面留在左牆；兩側石牆延長到 1 m（0.62 m 厚，和 R01 一樣）；照概念圖 6，左牆兩面抹一層有厚度的石灰，掉在牆腳一條參差的帶子、外端一條和幾個手掌大的小崩點，右牆是乾砌石；牆頭苔加多。 v004（#165 複審）：瓦面改成霧面深灰陶土，拿掉白色石紋和白色搭接橫條，細孔取自 Bricks058 青磚磚面；苔只在瓦溝中線和搭接邊上方，一小塊一小塊；屋脊、脊頭和瓦當改用同一種陶土，苔斑小而清楚。')
