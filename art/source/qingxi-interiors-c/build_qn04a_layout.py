"""QN04a: the pottery shop, ground floor (H07, outside 8 x 6 m, inside 7.3 x 5.3 m) put together from the QN01 kit, with
the QN04a stair and upper floor, the QN04b shelves and the QN04c pottery placed in it.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn04a_layout.py

Writes art/exports/qingxi-interiors-c/QN04a/QN04a_PotteryShop/QN04a_PotteryShop_Layout.json and QN04a_PotteryShop.blend
(see qn_room.py). Room origin: centre of the floor, z = 0 on the floor surface, front (door) toward -Y. Packed-earth
floor; the same shell as the pharmacy (front door with a window each side, back window centred between two half
segments); instead of the roof frame the upper floor bears on the wall tops, with its stair opening in the back-left
corner over the stair. Shelves along the back, right and left walls; vats and jars on the floor; bowls, plates, lamps
and small jars dropped onto the shelf boards (they sag, the drop finds each board where it is).
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_room as R   # noqa: E402

ID = 'QN04a_PotteryShop'
OUT = R.EXP / 'QN04a' / ID
room = R.Room(ID)
put, drop = room.put, room.drop

yf, yb, xl, xr = -2.825, 2.825, -3.825, 3.825
put('QN01_Wall_Corner_Old', -3.5, -2.5, 0, 0)
put('QN01_Wall_Corner_Old', 3.5, -2.5, 0, 90)
put('QN01_Wall_Corner_New', 3.5, 2.5, 0, 180)
put('QN01_Wall_Corner_New', -3.5, 2.5, 0, 270)
for x, a in ((-2.5, 'QN01_Wall_Solid_Old'), (-1.5, 'QN01_Wall_Window_Old'), (0.0, 'QN01_Wall_Door_Old'),
             (1.5, 'QN01_Wall_Window_Old'), (2.5, 'QN01_Wall_Solid_Old')):
    put(a, x, yf, 0, 0)
for x in (-2.5, -1.5, 1.5, 2.5):
    put('QN01_Wall_Solid_New', x, yb, 0, 180 if int(x+3.5)%2 else 0)
for x in (-0.75, 0.75):
    put('QN01_Wall_Half_New', x, yb, 0, 180)
put('QN01_Wall_Window_New', 0.0, yb, 0, 180)
for y in (-1.5, -0.5, 0.5, 1.5):
    turn = 90 if y in (-1.5,.5) else 270
    put('QN01_Wall_Solid_Old', xl, y, 0, turn)
    put('QN01_Wall_Solid_Old', xr, y, 0, 360-turn)
put('QN01_Door_A', 0.0, yf, 0, 0)
put('QN01_Window_A', -1.5, yf, 1.0, 0)
put('QN01_Window_A', 1.5, yf, 1.0, 0)
put('QN01_Window_B', 0.0, yb, 1.0, 180)
for x in (-3, -1, 1, 3):
    for y in (-2, 0, 2):
        put('QN01_Floor_PackedEarth', x, y, -0.15, 0)
if any(R.EXP.glob('*/QN04a_FloorGrit/model_info.json')):   # r3: the room's own grit (qn_grit.py reads this layout)
    put('QN04a_FloorGrit', 0, 0, 0, 0)
put('QN04a_UpperFloor', 0, 0, 3.17, 0)               # joists on the wall tops (3.2 m); its z = 0 is the deep header's underside
put('QN04a_Stair', -3.09, 1.50, 0, 0)                 # foot at y = 0.40, climbing +Y into the opening in the back-left corner

# --- shelves along the walls, big pots on the floor ---
put('QN04b_Shelf_A', 1.60, 2.40, 0, 0)                # back wall, right of the window
put('QN04b_Shelf_B', 3.36, -0.25, 0, -90)             # right wall, front (-Y) turned to face -X
put('QN04b_Shelf_C', -3.40, -1.64, 0, 90)             # left wall, front turned to face +X, clear of the stair landing
put('QN04b_Shelf_B', -1.60, 2.36)             # second deep rack beside the stair
put('QN04c_Vat_A', 2.85, 1.55, 0, 20)
put('QN04c_Vat_B', -1.94, 1.53, 0, 200)               # its chipped rim toward the room
put('QN04c_Jar_A', -1.23, 1.59, 0, 10)
put('QN04c_Jar_B', -1.70, -1.45, 0, 40)               # r4: moved out from behind the new counter
put('QN04c_Jar_C', -0.85, -1.62, 0, -30)            # r4: out of the customers' way to the new counter
# --- r4 (12-17): the user, "neither shop has a counter": a shopkeeper's counter right of the door, its front (-Y local)
# toward the aisle in from the door (-X), the shopkeeper between it and shelf B; the things that make it a shop on it; the
# packing corner (straw, jars in straw-rope nets, tied bowls) on the left; the breakage behind the counter ---
KX, KY = 1.70, -1.65
put('QN04d_Counter', KX, KY, 0, 270)
put('QN04e_Steelyard', 3.50, -2.05, 1.25, 270)        # on the right wall beside the counter, from an iron hook
put('QN04h_BrokenJar', 3.10, -2.20, 0, 75)            # the breakage in the corner behind the counter
put('QN04h_ShardPile', 2.55, -2.35, 0, 20)
put('QN04g_StrawPile', -1.98, 0.62, 0, 15)            # r5: the user, "move it to the corner with the bundle": between the bundle (by the stair) and vat B, out of the walk
put('QN04g_StrawBundle', -2.45, 0.72, 0, 0)
put('QN04f_StrawJar_A', -0.82, -0.02, 0, 30)          # packed, waiting to be carried off
put('QN04f_StrawJar_B', -1.80, -0.10, 0, 80)
put('QN04f_BowlBundle', -0.95, -1.05, 0, 10)
put('QN04i_PoleBaskets', -1.35, -2.65, 0, 180)        # against the front wall left of the door, the pole on the wall

# --- the broken-bowl stack is placed by hand; everything else on the shelves is filled below ---
drop('QN04c_Stack_A', -3.40, -1.64 + 0.36, 0, z_from=0.65)   # Shelf_C, second board: the green bowls and the broken one

# --- fill the shelves (the work pack: shelves full, one board higher than the next); the layout places the same
# exported pieces again, each dropped onto its board. Each shelf: (x, y, rotation, [board heights], along-axis)
import math
import random as _r
_rng = _r.Random(7)
SMALL = ['QN04c_Stack_B', 'QN04c_Stack_C', 'QN04c_Pot_A', 'QN04c_Pot_B', 'QN04c_Pot_C', 'QN04c_Lamp_A', 'QN04c_Lamp_B',
         'QN04c_Stack_B2', 'QN04c_Stack_C2', 'QN04c_Pot_A2', 'QN04c_Pot_B2', 'QN04c_Pot_C2']   # round: any turn fits
TALL = ['QN04c_Jar_A', 'QN04c_Jar_B', 'QN04c_Jar_C', 'QN04c_Jar_B2']
POTS = ['QN04c_Pot_A', 'QN04c_Pot_B', 'QN04c_Pot_C', 'QN04c_Pot_A2', 'QN04c_Pot_B2', 'QN04c_Pot_C2']
SHELVES = {'A': (1.60, 2.40, 'x', (0.10, 0.48, 0.80, 1.36, 1.93)),
           'B': (3.36, -0.25, 'y', (0.25, 0.70, 1.22, 1.93)),
           'D': (-1.60, 2.36, 'x', (0.25, 0.70, 1.22, 1.93)),
           'C': (-3.40, -1.64, 'y', (0.14, 0.42, 0.70, 1.02, 1.32, 1.93))}
SHELF_ASSET = {'A': 'QN04b_Shelf_A', 'B': 'QN04b_Shelf_B', 'C': 'QN04b_Shelf_C', 'D': 'QN04b_Shelf_B'}
KEEP_CLEAR = {('C', 1): (0.18, 0.62)}   # the broken-bowl stack placed by hand on shelf C's second board
dims = lambda a: R.model_info(a)['dimensions_m']
# r3 (12-16, review: "the shelves are too tidy, rows of copies"): a shop that sells, not a showroom. Gaps where
# something sold (0.10-0.24 m now and then), the first and second firing of a piece never side by side, a few pots
# pulled forward to the board's edge as if just looked at, and a small pot stood on top of a stack of plates.
twin = lambda a: a[:-1] if a.endswith('2') else a + '2'
for key, (sx, sy, along, levels) in SHELVES.items():
    depth = dims(SHELF_ASSET[key])[1]
    for b in range(len(levels)):
        gap = levels[b + 1] - levels[b] if b+1 < len(levels) else .75
        z_from = levels[b] + min(gap * 0.6, 0.45)
        t = -0.82
        prev = None
        while True:
            # Heavy jars and grouped stacks low, small pots on top.
            roomy = [v for v in TALL if dims(v)[2] <= gap-.112]
            pool = roomy if roomy and b+1<len(levels) and _rng.random()<.76 else SMALL
            pool = [p for p in pool if prev is None or p not in (prev, twin(prev))] or pool
            pick = _rng.choice(pool)
            if b+1 == len(levels) and key in 'BD' and t<.1:
                pick = _rng.choice(TALL)
            w = max(dims(pick)[:2])
            c = t + w / 2
            if c + w / 2 > 0.82:
                pick = 'QN04c_Pot_C' if prev != 'QN04c_Pot_C' else 'QN04c_Pot_C2'
                w = max(dims(pick)[:2])
                c = t + w/2
                if c + w/2 > .82:
                    break
            lo, hi = KEEP_CLEAR.get((key, b), (9, 9))
            if c + w / 2 > lo and c - w / 2 < hi:
                t = hi + 0.02
                continue
            x, y = (sx + c, sy) if along == 'x' else (sx, sy + c)
            # Keep stock forward of the cross braces, within the shelf depth; now and then a pot pulled to the edge.
            inset = .016 if w>.28 else .056 + .028*math.sin(14*c+b)
            if w < .2 and _rng.random() < .16:
                inset = max(inset, depth / 2 - w / 2 - .045)   # its front at the board's edge, clear of the frame
            if along=='x': y -= inset
            else: x += inset if key=='C' else -inset
            drop(pick, x, y, _rng.uniform(0, 360), z_from=z_from)
            # a small pot stood on a stack of plates, where the board above leaves room
            if 'Stack' in pick and b+1 < len(levels) and _rng.random() < .35:
                small = [p for p in POTS if dims(pick)[2] + dims(p)[2] < gap - .085]
                if small:
                    # 2.5 cm off the stack's axis: the revolved plates are open at the very centre and a ray there
                    # falls through to the board
                    drop(_rng.choice(small), x + .025, y + .012, _rng.uniform(0, 360), z_from=levels[b] + gap - .065)
            prev = pick
            t += w + (_rng.uniform(0.10, 0.24) if _rng.random() < .14 else _rng.uniform(0.021, 0.056))

# the counter top (rot 270: local +X along -Y... the counter's length runs along Y here, its front toward -X)
drop('QN04e_Abacus', KX - 0.05, KY + 0.10, 265, z_from=1.4)
drop('QN04e_Ledger', KX + 0.12, KY - 0.55, 260, z_from=1.4)     # the shopkeeper's half, toward the front wall
drop('QN04e_CashBox', KX + 0.14, KY + 0.62, 275, z_from=1.4)
drop('QN04f_BowlBundle', KX - 0.12, KY - 0.18, 0, z_from=1.4)   # a bundle tied for a customer

LIGHTS = {
    'Light_Window_FrontL': (-1.5, -3.0, 1.45), 'Light_Window_FrontR': (1.5, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (0.0, -3.2, 1.05), 'Light_Lamp_Shop': (0.3, 0.2, 2.6), 'Light_Upstairs_Opening': (-3.09, 1.50, 3.3),
}


def walkways(fps):
    vA, vB = fps['QN04c_Vat_A@2.85,1.55'], fps['QN04c_Vat_B@-1.94,1.53']
    sh_b, sh_c = fps['QN04b_Shelf_B@3.36,-0.25'], fps['QN04b_Shelf_C@-3.4,-1.64']
    stair, jC = fps['QN04a_Stair@-3.09,1.5'], fps['QN04c_Jar_C@-0.85,-1.62']
    ct = fps[f'QN04d_Counter@{KX},{KY}']
    return {
        'door_into_the_shop': {'rect_m': [-0.45, -2.65, 0.45, 1.20], 'width_axis': 'x', 'note': 'from the door to the middle of the shop'},
        'to_the_stair_foot': {'rect_m': [-3.62, stair[1] - 0.88, -2.67, stair[1] - 0.02], 'width_axis': 'x',
                              'note': 'the landing in front of the first tread'},
        'along_the_right_shelves': {'rect_m': [sh_b[0] - 0.95, -1.40, sh_b[0], 0.80], 'width_axis': 'x', 'note': 'in front of shelf B'},
        'along_the_left_shelves': {'rect_m': [sh_c[2], -2.40, sh_c[2] + 0.95, -0.60], 'width_axis': 'x', 'note': 'in front of shelf C'},
        'to_the_back_shelf': {'rect_m': [0.45, 0.80, vA[0] - 0.02, 1.95], 'width_axis': 'y', 'note': 'in front of shelf A, past vat A'},
        'to_the_counter_front': {'rect_m': [0.45, ct[1], ct[0] - 0.01, ct[3]], 'width_axis': 'x',
                                 'note': 'customers between the door aisle and the counter front'},
        'behind_the_counter': {'rect_m': [ct[2] + 0.01, -1.85, sh_b[0], -0.75], 'width_axis': 'x',
                               'note': 'the shopkeeper between the counter and shelf B, clear of the breakage in the corner'},
    }


R.build(room, LIGHTS, walkways, OUT, extra={
    'name_zh': '陶器店一樓室內（H07）', 'house': 'H07 ground floor, outside 8 x 6 m, walls 0.35 m, inside 7.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (door) -Y; floor 0.15 m above the street',
    'note': 'the upper floor replaces the roof frame; its stair opening (1.0 x 2.25 m) is over the stair in the back-left '
            'corner; the back window is centred with a half segment each side as in the pharmacy',
})
