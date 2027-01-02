"""QN05a: the grocery (H15, outside 9 x 6 m, inside 8.3 x 5.3 m), laid out after art/references/QN05a/shop-inside-r5-cand-2.png.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn05a_layout.py

Writes art/exports/qingxi-interiors-c/QN05a/QN05a_Grocery/QN05a_Grocery_Layout.json and QN05a_Grocery.blend (see qn_room.py).
Room origin: centre of the floor, z = 0 on the floor surface, front toward -Y.
Back wall: two tall shelves, the two rice tubs under the window, a lower shelf. Right wall: the grain bin with open sacks before it. Left wall:
sieves on pegs, rolled mats, brooms, a back basket. Middle: a trestle with four trays of dried goods. Over it all two rows of bamboo poles hung from
the tie beams, full of rope, sandals, hats, incense, candles, baskets, gourds, chillies and garlic.
"""
from pathlib import Path
import math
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
room.settle = .030                                            # bamboo boards sag and bulge, and a wide tray stands on the front and back rails
mi = R.model_info
off = lambda a: mi(a).get('mountOffsetZ', 0)

# --- the house ---
yf, yb, xl, xr = -2.825, 2.825, -4.325, 4.325
put('QN05a_Floor', 0, 0, off('QN05a_Floor'), 0)
put('QN05a_Wall_Back', 0, yb, 0, 0)
put('QN05a_Wall_Right', xr, 0, 0, -90)
put('QN05a_Wall_Left', xl, 0, 0, 90)
put('QN05a_Wall_FrontL', -3.075, yf, 0, 180)
put('QN05a_Wall_FrontR', 3.075, yf, 0, 180)
put('QN05a_Frontage', 0, yf, 0, 0)
put('QN05a_Roof', 0, 0, off('QN05a_Roof'), 0)
put('QN01_Window_A', -3.0, yf, 1.0, 0)
put('QN01_Window_A', 3.0, yf, 1.0, 0)
put('QN01_Window_B', 0.0, yb, 1.0, 180)

# --- standing on the floor ---
SA, SB, SC = (-3.20, 2.36), (-1.70, 2.38), (1.68, 2.36)
put('QN05b_Shelf_A', *SA, 0, 0)
put('QN05b_Shelf_A', *SB, 0, 0)
put('QN05b_Shelf_B', *SC, 0, 0)
put('QN05b_RiceVat_A', -.46, 2.22, 0, 15)
put('QN05b_RiceVat_B', .40, 2.28, 0, 0)
BIN = (3.72, .62)
put('QN05f_GrainBin', *BIN, 0, -90)
put('QN05d_Sacks', 3.02, .98, 0, -94)
put('QN05d_Sacks_B', 3.04, .08, 0, -86)
put('QN05d_SacksTied', 3.50, -1.35, 0, -90)
put('QN05e_MatRolls', 2.72, 2.640, 0, 0)
put('QN05b_WineJar', 3.34, 2.26, 0, 150)
put('QN05b_WineJar', 3.84, 1.86, 0, 40)
put('QN05e_MatRolls', -4.145, 1.62, 0, 90)
put('QN05e_Brooms', -4.145, .92, 0, 90)
put('QN05e_BackBasket', -3.86, .20, 0, 100)
put('QN05e_TrayStack', -3.74, -.42, 0, 30)
put('QN05e_WallTrays', -4.112, .22, 1.30, 90)
put('QN05b_WineJar', -3.70, -1.02, 0, -60)
put('QN05b_OilPot', -3.86, -1.58, 0, 60)
put('QN05b_SaltJar', -3.42, -1.62, 0, 200)
put('QN05e_TallBasket', -2.25, -2.28, 0, 20)
if any(R.EXP.glob('*/QN05h_Trestle/model_info.json')):
    TR = (1.02, -.42)
    put('QN05h_Trestle', *TR, 0, 0)
    for a, x, y, r in (('Mushrooms', -.38, -.13, 10), ('Peanuts', -.13, .15, 70), ('Dates', .12, -.14, 200), ('Garlic', .42, .11, 120)):
        drop(f'QN05g_Tray_{a}', TR[0] + x, TR[1] + y, r, z_from=1.3)
    put('QN05e_TallBasket', TR[0] - .16, TR[1] + .02, 0, 75)

# --- on the shelves: every row set out by the real width of its goods, left to right ---
A_Z, B_Z = (.16, .495, .82, 1.14, 1.455), (.32, .645, .965)
G = 'QN05g_'
ROUND = ('Jug', 'Tray', 'ChopTube')


def row(at, z, half, goods, z_from):
    half += .025 * goods[0][0].startswith('Tray')             # round, and clear of the posts
    ws = []
    for a, r in goods:
        lo, hi = mi(G + a)['bounds_min_m'], mi(G + a)['bounds_max_m']
        c, q = abs(math.cos(math.radians(r))), abs(math.sin(math.radians(r)))
        w, d = 2 * max(-lo[0], hi[0]), 2 * max(-lo[1], hi[1])
        ws.append(max(w, d) if a.startswith(ROUND) else w * c + d * q)
    gap = (2 * half - sum(ws)) / len(ws)
    assert gap > .006, (z, goods, round(gap, 3))
    x, rng = -half, random.Random(int(z * 1000) + int(at[0] * 100))
    for (a, r), w in zip(goods, ws):
        x += gap / 2 + w / 2
        # a tray is wider than the board: it stands on the rails, its rim over the front
        drop(G + a, at[0] + x, at[1] + (-.048 if a.startswith('Tray') else rng.uniform(-.014, .002)), r, z_from=z_from)
        x += w / 2 + gap / 2


def shelf(at, zs, half, rows, gap):
    for z, goods in zip(zs, rows):
        row(at, z, half, goods, z + (gap if z != zs[-1] else .55))


shelf(SA, A_Z, .572, [
    [('Parcels_B', 2), ('Jug_C', 0), ('Boxes', -2)],
    [('Tray_Mushrooms', 0), ('Tray_Peanuts', 90), ('Tray_Chillies', 20)],
    [('Cloth', 2), ('Paper', -3), ('RopeCoil', 4)],
    [('Jug_A', 0), ('Jug_A', 70), ('Jug_B', 20), ('Sugar', 3), ('Jug_B', 200)],
    [('Parcels', 5), ('Boxes', 3), ('ChopTube', 0), ('Parcels', -4)]], .29)
shelf(SB, A_Z, .572, [
    [('Boxes', 2), ('Cloth', -2), ('Sugar', 5)],
    [('Tray_Dates', 40), ('Paper', 2), ('Tray_Garlic', 0)],
    [('Jug_C', 90), ('Jug_A', 30), ('Jug_B', 300), ('Parcels_B', -2)],
    [('Parcels_B', -2), ('Jug_A', 0), ('Cloth', 3)],
    [('Brushes', 0), ('Parcels', -3), ('Jug_C', 0), ('Boxes', -2)]], .29)
shelf(SC, B_Z, .490, [
    [('Parcels_B', 2), ('Jug_A', 0), ('Jug_A', 120)],
    [('Tray_Peanuts', 0), ('Cloth', 2), ('Jug_C', 200)],
    [('ChopTube', 40), ('Jug_A', 0), ('Jug_C', 90), ('Boxes', 0)]], .28)

# --- on the counter, and beside it ---
drop('QN04e_Abacus', .50, -2.73, 2, z_from=1.6)
drop('QN04e_Ledger', .98, -2.73, 86, z_from=1.6)
drop(G + 'ChopTube', 1.66, -2.70, 0, z_from=1.6)
drop(G + 'Jug_A', 1.48, -2.72, 40, z_from=1.6)
drop(G + 'Parcels', .32, -3.10, 4, z_from=1.45)
drop(G + 'Tray_Dates', .72, -3.08, 0, z_from=1.45)
drop(G + 'Sugar', 1.16, -3.08, -4, z_from=1.45)
put('QN04e_Steelyard', 3.80, -2.49, 1.30, 180)

# --- hanging from the tie beams (x = -2.075 / 0 / 2.075, undersides at 3.20) ---
POLE = mi('QN05b_HangPole')
PZ = 3.215 - POLE['dimensions_m'][2]


def pole(px, py, goods):
    put('QN05b_HangPole', px, py, round(PZ, 4), 0)
    for a, dx, r in goods:
        axis = PZ + POLE['hang_m'] + .006 * (dx + 1.275) / 2.55 - .018 * (1 - (dx / 1.275) ** 2)
        put(a, px + dx, py, round(axis + .027 - mi(a)['hang_m'], 4), r)


H = 'QN05b_'
pole(-1.0375, .42, [(H + 'RopeTrio', -1.08, 0), (H + 'Sandals', -.72, 0), (H + 'Hats', -.28, 0), (H + 'Chillies', .36, 180), (H + 'Garlic', .84, 180), (H + 'Rope', 1.10, 180)])
pole(1.0375, .30, [(H + 'Garlic', -1.13, 0), (H + 'Incense', -.53, 0), (H + 'Candles', .07, 0), (H + 'HangBaskets', .46, 0), (H + 'Garlic', .78, 180), (H + 'RopeTrio', 1.13, 180)])
pole(-1.0375, 1.72, [(H + 'HangBaskets', -1.13, 180), (H + 'HatOne', -.66, 0), (H + 'Sandals', -.20, 0), (H + 'RopeTrio', .17, 0), (H + 'HangBaskets', .58, 0), (H + 'Rope', .96, 0)])
pole(1.0375, 1.62, [(H + 'Rope', -1.13, 0), (H + 'Gourds', -.50, 0), (H + 'Chillies', .32, 180), (H + 'Garlic', .82, 0), (H + 'HatOne', 1.20, 180)])

LIGHTS = {
    'Light_Window_FrontL': (-3.0, -3.0, 1.45), 'Light_Window_FrontR': (3.0, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (-.53, -3.2, 1.05), 'Light_Counter_Front': (1.0, -3.2, 1.6), 'Light_Lamp_Shop': (0.0, -1.20, 2.35),
}


def walkways(fps):
    return {
        'door_into_the_shop': {'rect_m': [-.96, -2.60, -.06, .80], 'width_axis': 'x', 'note': 'from the plank door to the middle of the shop'},
        'behind_the_counter': {'rect_m': [.10, -2.50, 1.85, -1.55], 'width_axis': 'y', 'note': 'where the shopkeeper stands at the counter window'},
        'along_the_back': {'rect_m': [-3.40, .80, 2.55, 1.72], 'width_axis': 'y', 'note': 'in front of the shelves and the rice tubs, under the hanging goods'},
        'to_the_grain_bin': {'rect_m': [1.82, -.55, 2.72, 1.20], 'width_axis': 'x', 'note': 'in front of the sacks and the grain bin on the right wall'},
        'to_the_left_wall': {'rect_m': [-3.30, -1.20, -2.35, .84], 'width_axis': 'x', 'note': 'along the sieves, mats, brooms and the jars'},
    }


if __name__ == '__main__':
    R.build(room, LIGHTS, walkways, OUT, extra={
        'name_zh': '雜貨鋪室內（H15）', 'house': 'H15, outside 9 x 6 m, walls 0.35 m, inside 8.3 x 5.3 m',
        'origin': 'room floor centre, z = 0 on the floor surface, front -Y; floor 0.15 m above the street',
        'note': 'own walls, roof, flagstone floor and 4 m frontage (QN05a_Wall_*, QN05a_Roof, QN05a_Floor, QN05a_Frontage: plank door left, counter '
                'window right). Hung goods: pole axis + 0.027 m = hang_m of each piece. Shelf goods were dropped onto the boards (rests_on).',
    })
