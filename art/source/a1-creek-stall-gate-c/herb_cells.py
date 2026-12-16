"""MS04_01 shared botanical cells. Keep them inside the one 2048 atlas."""
import bpy
import numpy as np
import photo_tex as pt

WIDTH = 128
HEIGHT = 2048
STEP = 256


def leaf_maps():
    # Blender images start at bottom left. Follow the midrib of Leaf001
    # from petiole to tip, keeping the black background out of the cells.
    source, _ = pt._image('Leaf001', 'Color')
    w,h = source.size
    data = np.empty((h,w,4),np.float32)
    source.pixels.foreach_get(data.ravel())
    y,x = np.mgrid[:STEP,:WIDTH]
    t = np.clip((y-10)/236,0,1)
    q = np.clip((x-64)/54,-1,1)
    rib = np.interp(t,[0,.32,.58,.8,1],[.248,.251,.233,.228,.263])
    radius = np.interp(t,[0,.17,.34,.55,.75,1],[.029,.15,.18,.16,.104,.009])
    raw = data[((.224+t*.657)*h).astype(int),((rib+q*radius)*w).astype(int),1]
    veins = np.clip((raw-np.mean(raw))/(np.std(raw)+.0001),-1.4,2.3)
    mid = np.exp(-(q/.071)**2)
    side = np.exp(-((np.sin((t-.144*abs(q)-.048*q*q)*18.8))/.19)**2)
    side *= (1-abs(q))**.62
    dry = np.clip((abs(q)-.65)*2.65+.15*veins+.45*t**5,0,1)
    light = (.86+.23*veins+.54*side+.12*q)*(.60+.40*np.minimum(1,t*4))
    height = .08*veins+.16*side+.42*mid
    for tint in ((.32,.36,.135),(.53,.39,.16),(.47,.26,.097)):
        c = light[:,:,None]*tint
        c = blend(c,(.48,.252,.083),dry*.64)
        c = blend(c,(.79,.63,.28),mid*.85)
        yield c,height,.71+.15*dry


def blend(a,b,mask):
    return a+(np.asarray(b)-a)*mask[:,:,None]


def maps():
    cells = list(leaf_maps())
    cells += list(bud_maps())
    out = np.zeros((HEIGHT,WIDTH,4),np.float32)
    out[:,:,3] = 1.
    atlas = {k:out.copy() for k in ('Albedo','Normal','ORM','MaskURP')}
    for i,(color,height,rough) in enumerate(cells):
        rows = slice(i*STEP,(i+1)*STEP)
        # Values written to Blender's float albedo buffer are linear.
        atlas['Albedo'][rows,:,:3] = np.clip(color,.02,.98)**2.2
        dy,dx = np.gradient(height)
        normal = np.dstack((-dx*1.75,-dy*1.75,np.ones_like(dx)))
        atlas['Normal'][rows,:,:3] = .5+.5*normal/np.linalg.norm(normal,axis=2,keepdims=True)
        atlas['ORM'][rows,:,0] = atlas['MaskURP'][rows,:,1] = .91
        atlas['ORM'][rows,:,1] = rough
        atlas['MaskURP'][rows,:,3] = 1.-rough
    return atlas


def apply_cells(objs, files):
    # Collapse repeated leaf and bud surfaces to authored UVs after baking.
    # Solidified rims have no projected area, so keep those on the main bake.
    for o in objs:
        me = o.data
        attr = me.attributes.get('herb_cell')
        if not attr: continue
        uv = me.uv_layers.active.data
        for poly in me.polygons:
            pts = [attr.data[v].vector for v in poly.vertices]
            if pts[0].z < .5: continue
            area = sum(a.x*b.y-b.x*a.y for a,b in zip(pts,pts[1:]+pts[:1]))
            if abs(area)<.00001: continue
            for i,p in zip(poly.loop_indices,pts):
                uv[i].uv = ((HEIGHT-WIDTH+64+54*p.x)/HEIGHT,((p.z-1)*STEP+10+236*p.y)/HEIGHT)
    for key,cell in maps().items():
        im = bpy.data.images.load(str(files[key]),check_existing=True)
        im.colorspace_settings.name = 'sRGB' if key=='Albedo' else 'Non-Color'
        assert tuple(im.size)==(HEIGHT,HEIGHT)
        pixels = np.empty((HEIGHT,HEIGHT,4),np.float32)
        im.pixels.foreach_get(pixels.ravel())
        if key == 'Albedo' and not im.is_float:
            cell[:,:,:3] **= (1./2.2)
        pixels[:,-WIDTH:] = cell
        im.pixels.foreach_set(pixels.ravel())
        im.save()


def bake(original, tex_dir, size, objs, prefix):
    for o in objs:
        uv = o.data.uv_layers.active.data
        a = np.empty((len(uv),2),np.float32)
        uv.foreach_get('uv',a.ravel())
        a[:,0] *= (size-WIDTH-6)/size
        uv.foreach_set('uv',a.ravel())
    files = original(tex_dir,size,objs=objs,prefix=prefix)
    apply_cells(objs,files)
    return files


def bud_maps():
    # CC0 Lavender Flower Closeup 2.jpg, Wikimedia Commons. Landmarks
    # below use a 560 x 840 reference, from calyx towards the fuzzy tip.
    im = bpy.data.images.load(str(pt.PHOTO_DIR/'Lavender_Flower_Closeup_2.jpg'),check_existing=False)
    im.colorspace_settings.name = 'Non-Color'
    im.scale(2240,3360)
    rgb = np.empty((3360,2240,4),np.float32)
    im.pixels.foreach_get(rgb.ravel())
    bpy.data.images.remove(im)
    y,x = np.mgrid[:STEP,:WIDTH]
    t = np.clip((y-10)/236,0,1)
    q = np.clip((x-64)/54,-1,1)
    for x0,y0,x1,y1,r in [(310,398,336,363,8),(313,255,342,226,7),
                            (285,392,264,355,10),(279,260,259,225,10),(301,535,281,499,8)]:
        dx,dy = x1-x0,y1-y0
        offset = q*r*(.35+.65*np.sin(t*np.pi)**.45)/np.hypot(dx,dy)
        sx,sy = x0+t*dx-offset*dy,y0+t*dy+offset*dx
        sample = rgb[3359-(sy*4).astype(int),(sx*4).astype(int),:3]
        luma = sample.mean(axis=2)
        fuzz = np.clip(.85+1.6*(luma-luma.mean())+.13*t,.45,1.4)
        c = .38*sample+.62*fuzz[:,:,None]*(.54,.359,.68)
        c = blend(c,(.265,.224,.139),np.clip(1.15-4*t,0,1))
        yield c,luma,.83-.08*luma
