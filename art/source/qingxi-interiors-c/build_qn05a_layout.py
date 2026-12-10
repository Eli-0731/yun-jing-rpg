"""QN05a: the grocery (H15, outside 9 x 6 m, inside 8.3 x 5.3 m) put together from the QN01 kit, the QN05a frontage
(half plank door, half counter window) and the QN05b goods.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn05a_layout.py

Writes art/exports/qingxi-interiors-c/QN05a/QN05a_Grocery/QN05a_Grocery_Layout.json and QN05a_Grocery.blend (see
qn_room.py). Room origin: centre of the floor, z = 0 on the floor surface, front toward -Y. Old flagstone floor; the
4 m frontage in the middle of the front wall with a window each side; the back window centred. Tall bamboo shelves in
the two back corners, the low wide ones along the side walls, the two rice barrels in the back middle with the hanging
pole over them (hung under the two middle tie beams: rope, sandals, hats on its hooks, out of everybody's way), small
goods dropped onto the shelf boards and the counter.
"""
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_room as R   # noqa: E402

ID = 'QN05a_Grocery'
OUT = R.EXP / 'QN05a' / ID
room = R.Room(ID)
put, drop = room.put, room.drop

yf, yb, xl, xr = -2.825, 2.825, -4.325, 4.325
put('QN01_Wall_Corner_Old', -4.0, -2.5, 0, 0)
put('QN01_Wall_Corner_Old', 4.0, -2.5, 0, 90)
put('QN01_Wall_Corner_New', 4.0, 2.5, 0, 180)
put('QN01_Wall_Corner_New', -4.0, 2.5, 0, 270)
for x, a in ((-3.0, 'QN01_Wall_Window_Old'), (-2.25, 'QN01_Wall_Half_Old'), (2.25, 'QN01_Wall_Half_Old'), (3.0, 'QN01_Wall_Window_Old')):
    put(a, x, yf, 0, 0)
put('QN05a_Frontage', 0.0, yf, 0, 0)
for x in (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0):
    put('QN01_Wall_Solid_New', x, yb, 0, 180)
put('QN01_Wall_Window_New', 0.0, yb, 0, 180)
for y in (-1.5, -0.5, 0.5, 1.5):
    put('QN01_Wall_Solid_Old', xl, y, 0, 270)
    put('QN01_Wall_Solid_Old', xr, y, 0, 90)
put('QN01_Window_A', -3.0, yf, 1.0, 0)
put('QN01_Window_A', 3.0, yf, 1.0, 0)
put('QN01_Window_B', 0.0, yb, 1.0, 180)
for x in (-4, -2, 0, 2, 4):
    for y in (-2, 0, 2):
        put('QN01_Floor_Flagstone', x, y, -0.15, 0)
put('QN01_Roof_9x6', 0, 0, 3.2, 0)

# --- furniture ---
SH = {'A_L': ('QN05b_Shelf_A', -3.20, 2.405, 0), 'A_R': ('QN05b_Shelf_A', 3.20, 2.405, 0),
      'B_R': ('QN05b_Shelf_B', 3.88, 0.00, -90), 'B_L': ('QN05b_Shelf_B', -3.88, -0.20, 90)}
for a, x, y, r in SH.values():
    put(a, x, y, 0, r)
put('QN05b_RiceVat_A', -0.95, 2.32, 0, 90)     # lid pushed back toward the wall
put('QN05b_RiceVat_B', -0.25, 2.40, 0, 0)

# --- the hanging pole under the tie beams at x = -2.075 and 0, over the rice barrels; the goods on its hooks ---
pole = R.model_info('QN05b_HangPole')
PX, PY = -1.0375, 2.10
pz = 3.20 - pole['dimensions_m'][2]
put('QN05b_HangPole', PX, PY, round(pz, 4), 0)
HOOK_X, SEAT = (-0.80, -0.40, 0.0, 0.40, 0.80), 0.018
for hx, a in zip(HOOK_X, ('QN05b_Rope', 'QN05b_Sandals', 'QN05b_Hats', 'QN05b_Sandals', 'QN05b_Rope')):
    h = R.model_info(a)['dimensions_m'][2]
    put(a, PX + hx + 0.025, PY, round(pz + SEAT + 0.006 - h, 4), 0)

# --- small goods: on the counter, and filling the shelf boards ---
for x, a, r in ((0.45, 'QN05b_Candles', 15), (0.95, 'QN05b_SaltJar', -20), (1.50, 'QN05b_Incense', 80)):
    drop(a, x, -2.80, r, z_from=1.45)
rng = random.Random(15)
# the grocery's own goods, and the pottery shop's small pots, bowl stacks and lamps it sells on (same exported pieces again)
SMALL = ['QN05b_Incense', 'QN05b_Candles', 'QN05b_SaltJar', 'QN05b_Candles', 'QN04c_Pot_A', 'QN04c_Pot_B', 'QN04c_Pot_C',
         'QN04c_Stack_B', 'QN04c_Stack_C', 'QN04c_Lamp_A', 'QN04c_Lamp_B']
TALL = ['QN05b_OilPot', 'QN04c_Jar_C']
LEVELS = {'QN05b_Shelf_A': (0.16, 0.72, 1.30, 1.90, 2.28), 'QN05b_Shelf_B': (0.12, 0.55, 0.96, 1.17)}   # A's last gap: goods on its top board
HALF = {'QN05b_Shelf_A': 0.74, 'QN05b_Shelf_B': 0.84}
for key, (a, sx, sy, r) in SH.items():
    levels = LEVELS[a]
    along = 'x' if r == 0 else 'y'
    for b in range(len(levels) - 1):
        gap = levels[b + 1] - levels[b]
        z_from = levels[b] + min(gap * 0.6, 0.45)
        t = -HALF[a]
        while True:
            pick = rng.choice(TALL) if gap > 0.46 and rng.random() < 0.3 else rng.choice(SMALL)
            if R.model_info(pick)['dimensions_m'][2] > gap - 0.05:
                pick = rng.choice(['QN04c_Pot_C', 'QN04c_Stack_B', 'QN05b_Candles'])
            w = min(R.model_info(pick)['dimensions_m'][:2])   # turned with its narrow side along the board
            c = t + w / 2
            if c + w / 2 > HALF[a]:
                break
            off = 0.053 + 0.004 * rng.random()   # off the centre line toward the front: the middle of a board is a gap between two slats
            x, y = (sx + c, sy - off) if along == 'x' else (sx + (off if r > 0 else -off), sy + c)
            dims = R.model_info(pick)['dimensions_m']
            rot = (0 if dims[0] <= dims[1] else 90) + (r if along == 'x' else r + 90) + rng.uniform(-12, 12)
            drop(pick, x, y, rot, z_from=z_from)
            t += w + rng.uniform(0.01, 0.04)

LIGHTS = {
    'Light_Window_FrontL': (-3.0, -3.0, 1.45), 'Light_Window_FrontR': (3.0, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (-1.0, -3.2, 1.05), 'Light_Counter_Front': (1.0, -3.2, 1.6), 'Light_Lamp_Shop': (0.3, 0.2, 2.6),
}


def walkways(fps):
    va = fps['QN05b_RiceVat_A@-0.95,2.32']
    return {
        'door_into_the_shop': {'rect_m': [-1.55, -2.60, -0.60, 0.90], 'width_axis': 'x', 'note': 'from the plank door to the middle of the shop'},
        'behind_the_counter': {'rect_m': [0.15, -2.50, 1.85, -1.55], 'width_axis': 'y', 'note': 'where the shopkeeper stands at the counter window'},
        'along_the_back': {'rect_m': [-2.35, 0.90, 2.35, va[1] - 0.02], 'width_axis': 'y', 'note': 'in front of the barrels and both back shelves'},
        'to_the_right_shelf': {'rect_m': [2.62, -0.90, 3.55, 0.90], 'width_axis': 'x', 'note': 'in front of the low shelf on the right wall'},
        'to_the_left_shelf': {'rect_m': [-3.55, -1.10, -2.62, 0.70], 'width_axis': 'x', 'note': 'in front of the low shelf on the left wall'},
    }


R.build(room, LIGHTS, walkways, OUT, extra={
    'name_zh': '雜貨鋪室內（H15）', 'house': 'H15, outside 9 x 6 m, walls 0.35 m, inside 8.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front -Y; floor 0.15 m above the street',
    'note': 'the 4 m frontage (QN05a_Frontage: plank door left, counter window right) replaces the front door and its '
            'windows; a window each side of it. The hanging pole hangs from the two middle tie beams over the rice barrels; '
            'its goods sit on its hooks (pole origin z + hook seat 0.018 m = the top of each hung thing).',
})
