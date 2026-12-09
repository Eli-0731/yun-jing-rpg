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
    put('QN01_Wall_Solid_New', x, yb, 0, 180)
for x in (-0.75, 0.75):
    put('QN01_Wall_Half_New', x, yb, 0, 180)
put('QN01_Wall_Window_New', 0.0, yb, 0, 180)
for y in (-1.5, -0.5, 0.5, 1.5):
    put('QN01_Wall_Solid_Old', xl, y, 0, 270)
    put('QN01_Wall_Solid_Old', xr, y, 0, 90)
put('QN01_Door_A', 0.0, yf, 0, 0)
put('QN01_Window_A', -1.5, yf, 1.0, 0)
put('QN01_Window_A', 1.5, yf, 1.0, 0)
put('QN01_Window_B', 0.0, yb, 1.0, 180)
for x in (-3, -1, 1, 3):
    for y in (-2, 0, 2):
        put('QN01_Floor_PackedEarth', x, y, -0.15, 0)
put('QN04a_UpperFloor', 0, 0, 3.17, 0)               # joists on the wall tops (3.2 m); its z = 0 is the deep header's underside
put('QN04a_Stair', -3.09, 1.50, 0, 0)                 # foot at y = 0.40, climbing +Y into the opening in the back-left corner

# --- shelves along the walls, big pots on the floor ---
put('QN04b_Shelf_A', 1.60, 2.40, 0, 0)                # back wall, right of the window
put('QN04b_Shelf_B', 3.36, -0.25, 0, -90)             # right wall, front (-Y) turned to face -X
put('QN04b_Shelf_C', -3.40, -1.64, 0, 90)             # left wall, front turned to face +X, clear of the stair landing
put('QN04c_Vat_A', 2.85, 1.55, 0, 20)
put('QN04c_Vat_B', -1.62, 2.20, 0, 200)               # its chipped rim toward the room
put('QN04c_Jar_A', -0.85, 2.32, 0, 10)
put('QN04c_Jar_B', 2.55, -1.95, 0, 40)
put('QN04c_Jar_C', 1.05, -2.20, 0, -30)
# --- the broken-bowl stack is placed by hand; everything else on the shelves is filled below ---
drop('QN04c_Stack_A', -3.40, -1.64 + 0.36, 0, z_from=0.65)   # Shelf_C, second board: the green bowls and the broken one

# --- fill the shelves (the work pack: shelves full, one board higher than the next); the layout places the same
# exported pieces again, each dropped onto its board. Each shelf: (x, y, rotation, [board heights], along-axis)
import random as _r
_rng = _r.Random(7)
SMALL = ['QN04c_Stack_B', 'QN04c_Stack_C', 'QN04c_Pot_A', 'QN04c_Pot_B', 'QN04c_Pot_C', 'QN04c_Lamp_A']   # round: any turn fits
TALL = ['QN04c_Jar_A', 'QN04c_Jar_B', 'QN04c_Jar_C']
SHELVES = {'A': (1.60, 2.40, 'x', (0.10, 0.48, 0.80, 1.36, 1.93)),
           'B': (3.36, -0.25, 'y', (0.25, 0.70, 1.22, 1.93)),
           'C': (-3.40, -1.64, 'y', (0.14, 0.42, 0.70, 1.02, 1.32, 1.93))}
KEEP_CLEAR = {('C', 1): (0.18, 0.62)}   # the broken-bowl stack placed by hand on shelf C's second board
for key, (sx, sy, along, levels) in SHELVES.items():
    for b in range(len(levels) - 1):
        gap = levels[b + 1] - levels[b]
        z_from = levels[b] + min(gap * 0.6, 0.45)
        t = -0.80
        while True:
            pick = _rng.choice(TALL) if gap > 0.5 and _rng.random() < 0.35 else _rng.choice(SMALL)
            w = max(R.model_info(pick)['dimensions_m'][:2])
            c = t + w / 2
            if c + w / 2 > 0.82:
                break
            lo, hi = KEEP_CLEAR.get((key, b), (9, 9))
            if c + w / 2 > lo and c - w / 2 < hi:
                t = hi + 0.02
                continue
            x, y = (sx + c, sy) if along == 'x' else (sx, sy + c)
            drop(pick, x, y, _rng.uniform(0, 360), z_from=z_from)
            t += w + _rng.uniform(0.03, 0.12)

LIGHTS = {
    'Light_Window_FrontL': (-1.5, -3.0, 1.45), 'Light_Window_FrontR': (1.5, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (0.0, -3.2, 1.05), 'Light_Lamp_Shop': (0.3, 0.2, 2.6), 'Light_Upstairs_Opening': (-3.09, 1.50, 3.3),
}


def walkways(fps):
    vA, vB = fps['QN04c_Vat_A@2.85,1.55'], fps['QN04c_Vat_B@-1.62,2.2']
    sh_b, sh_c = fps['QN04b_Shelf_B@3.36,-0.25'], fps['QN04b_Shelf_C@-3.4,-1.64']
    stair, jC = fps['QN04a_Stair@-3.09,1.5'], fps['QN04c_Jar_C@1.05,-2.2']
    return {
        'door_into_the_shop': {'rect_m': [-0.45, -2.65, 0.45, 1.20], 'width_axis': 'x', 'note': 'from the door to the middle of the shop'},
        'to_the_stair_foot': {'rect_m': [-3.62, stair[1] - 0.88, -2.67, stair[1] - 0.02], 'width_axis': 'x',
                              'note': 'the landing in front of the first tread'},
        'along_the_right_shelves': {'rect_m': [sh_b[0] - 0.95, -1.40, sh_b[0], 0.80], 'width_axis': 'x', 'note': 'in front of shelf B'},
        'along_the_left_shelves': {'rect_m': [sh_c[2], -2.40, sh_c[2] + 0.95, -0.60], 'width_axis': 'x', 'note': 'in front of shelf C'},
        'to_the_back_shelf': {'rect_m': [0.45, 0.80, vA[0] - 0.02, 1.95], 'width_axis': 'y', 'note': 'in front of shelf A, past vat A'},
    }


R.build(room, LIGHTS, walkways, OUT, extra={
    'name_zh': '陶器店一樓室內（H07）', 'house': 'H07 ground floor, outside 8 x 6 m, walls 0.35 m, inside 7.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (door) -Y; floor 0.15 m above the street',
    'note': 'the upper floor replaces the roof frame; its stair opening (1.0 x 2.25 m) is over the stair in the back-left '
            'corner; the back window is centred with a half segment each side as in the pharmacy',
})
