"""QN03a: the tea house shell (H06, outside 9 x 6 m, inside 8.3 x 5.3 m) put together from the QN01 kit and the QN03a
plank front, with the QN03b-d furniture and tea things placed in it.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03a_layout.py

Writes art/exports/qingxi-interiors-c/QN03a/QN03a_TeaHouse/QN03a_TeaHouse_Layout.json and QN03a_TeaHouse.blend
(see qn_room.py). Room origin: centre of the floor, z = 0 on the floor surface, front (the plank front) toward -Y.
Packed-earth floor; walls on their centre lines (front/back y = +-2.825, sides x = +-4.325); the 9 x 6 roof frame on the
wall top at 3.2 m. Front: corner, solid, window, the 3 m plank front, window, solid, corner. Back: three solids each side
of a centred window. The stove stands in the back-right corner, three tables (one against the back wall under
the window), a waiting bench on the left wall; the small things drop
onto the tables, trays and stove top.
"""
from pathlib import Path
import math
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_room as R   # noqa: E402

ID = 'QN03a_TeaHouse'
OUT = R.EXP / 'QN03a' / ID
room = R.Room(ID)
put, drop = room.put, room.drop

yf, yb, xl, xr = -2.825, 2.825, -4.325, 4.325
put('QN01_Wall_Corner_Old', -4.0, -2.5, 0, 0)
put('QN01_Wall_Corner_Old', 4.0, -2.5, 0, 90)
put('QN01_Wall_Corner_Soot', 4.0, 2.5, 0, 180)          # r5: soot from the stove below
put('QN01_Wall_Corner_New', -4.0, 2.5, 0, 270)
for x, a in ((-3.0, 'QN01_Wall_Solid_Old'), (-2.0, 'QN01_Wall_Window_Old'), (0.0, 'QN03a_PlankBay'),
             (2.0, 'QN01_Wall_Window_Old'), (3.0, 'QN01_Wall_Solid_Old')):
    put(a, x, yf, 0, 0)
for x in (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0):
    turn = 180 if int(x+3.5)%2 else 0
    soot = {2.0: 'QN01_Wall_Solid_SootL', 3.0: 'QN01_Wall_Solid_SootR'}.get(x)   # r5 (12-18): the two bays behind the stove
    put(soot or 'QN01_Wall_Solid_New', x, yb, 0, turn)
put('QN01_Wall_Window_New', 0.0, yb, 0, 180)
for y in (-1.5, -0.5, 0.5, 1.5):
    turn = 90 if y in (-1.5,.5) else 270
    put('QN01_Wall_Solid_Old', xl, y, 0, turn)
    put('QN01_Wall_Solid_Old', xr, y, 0, 360-turn)
put('QN01_Window_A', -2.0, yf, 1.0, 0)
put('QN01_Window_A', 2.0, yf, 1.0, 0)
put('QN01_Window_B', 0.0, yb, 1.0, 180)
for x in (-4, -2, 0, 2, 4):
    for y in (-2, 0, 2):
        put('QN01_Floor_PackedEarth', x, y, -0.15, 0)
if any(R.EXP.glob('*/QN03a_FloorGrit/model_info.json')):   # r3: the room's own grit (qn_grit.py reads this layout)
    put('QN03a_FloorGrit', 0, 0, 0, 0)
put('QN01_Roof_9x6', 0, 0, 3.2, 0)

# --- furniture on the floor ---
put('QN03d_Stove', 3.10, 2.26, 0, 0)                 # back-right corner, firewood bundle on its -X side
# r3 (12-16): the three tables were too alike - same grid, same angle, all with benches both sides.
# Table B now stands against the back wall under the window with seats on one side only (the window seat),
# table A and C sit at their own angles, and the fourth bench waits along the left wall by the door.
# r5 (12-18): the user, "the round table you meant to add": table A and its two benches give way to the QN03o round
# tea table and four round stools, one on each side between the table's legs
RT = (-2.08, 0.85)   # 4 cm right of table A's spot, so the way past its left end stays 0.9 m
put('QN03o_RoundTable', RT[0], RT[1], 0, -10)
STOOLS = [(round(RT[0] + 0.56 * math.cos(math.radians(a)), 2), round(RT[1] + 0.56 * math.sin(math.radians(a)), 2), r)
          for a, r in ((-10, 20), (80, 75), (170, 160), (260, 250))]
for sx, sy, r in STOOLS:
    put('QN03o_Stool', sx, sy, 0, r)
put('QN03b_Table_B', 0.00, 2.17, 0, 0)               # against the back wall, under the window
put('QN03b_Bench_C', 0.00, 1.47, 0, 2)
put('QN03b_Bench_A', -3.99, -1.25, 0, 90)            # waiting bench along the left wall
# r4 (12-16): table C moved toward the front-right window to make room for the counter and the tea shelf
put('QN03b_Table_C', 2.30, -1.78, 0, -6)            # turned less than before, so bench D stays clear of the front wall
put('QN03b_Bench_D', 2.231, -2.436, 0, -6)
put('QN03b_Bench_B', 2.369, -1.124, 0, 174)

# --- r4 (12-16): the serving side, from the old teahouse photos and drama stills the user asked for ---
# r5 (12-17): the brick counter faces the door (the user: a shop needs a counter that reads as one), its front (-Y local)
# toward the customers, the server between it and the stove; in through the 0.95 m gap at its left end; the tea shelf
# against the right wall closes its right end
CX, CY, SX, SY = 2.485, 0.344, 3.92, 0.70
put('QN03l_Counter', CX, CY, 0, 0)
put('QN03e_TeaShelf', SX, SY, 0, 270)
put('QN03h_PriceBoard', 4.148, SY, 2.087, 270)        # on the right wall above the shelf
put('QN03k_Vat', 1.30, 2.25, 0, 20)                    # the water corner, left of the counter's back end
put('QN03k_Bucket', 0.72, 2.38, 0, -35)
put('QN03g_PegRail', -4.148, 0.85, 0.80, 90)          # left wall (rail at 1.70 m): rain cape, hat, basket, rope, bag on pegs
put('QN03g_Sieve', -4.148, 2.15, 1.05, 90)
put('QN03j_BlindRoll', 0.0, -2.58, 1.963, 0)           # rolled up under the plank front's lintel

drop('QN03c_Tray_A', -2.17, 0.88, -10)
drop('QN03c_Teapot_B', -2.18, 0.90, 20)
drop('QN03c_Bowl_A', -1.84, 0.60)
drop('QN03c_Bowl_B', -2.42, 0.70)
drop('QN03c_Bowl_C', -1.97, 1.14)
drop('QN03c_Tray_B', 0.05, 2.25, 0)
drop('QN03c_Teapot_C', -0.05, 2.26, -20)
drop('QN03c_Bowl_C', 0.26, 1.98)
drop('QN03c_Bowl_B', -0.22, 1.95)
drop('QN03c_Bowl_D', 2.17, -1.64)   # r4: table C moved to (2.30, -1.78)
drop('QN03c_Bowl_A', 2.08, -1.97)
drop('QN03c_Teapot_A', 2.44, -1.91, 140)
drop('QN03c_Kettle', 3.10 + 0.25, 2.26 + 0.02, 90, z_from=1.6)   # on the grate over the small opening
# r4: two more big kettles on the stove top (the big opening has no grate - a wok goes there): the copper one on the
# brickwork between the two openings, its spout over the big one, the iron one at the right end; the tin one waits
# on the server's side of the counter top; the gongfu set and a bowl stack on the counter top
drop('QN03m_Kettle_Copper', 3.10 - 0.03, 2.26 + 0.08, 0, z_from=1.6)
drop('QN03m_Kettle_Iron', 3.10 + 0.55, 2.26 - 0.10, 100, z_from=1.6)
drop('QN03m_Kettle_Tin', CX + 0.58, CY + 0.12, 200, z_from=1.6)   # on the server's side of the counter top, right end
drop('QN03n_Gongfu', CX - 0.30, CY - 0.05, 0, z_from=1.5)   # the customer's half, left of centre
drop('QN03f_BowlStack', CX + 0.18, CY - 0.13, 0, z_from=1.5)
drop('QN03f_SaucerStack', CX + 0.36, CY - 0.15, 0, z_from=1.5)
# r5: what makes it the shop's counter - the abacus on the server's side, the account book, brush and ink stone at the left end
drop('QN04e_Abacus', CX + 0.24, CY + 0.17, 4, z_from=1.5)
drop('QN04e_Ledger', CX - 0.80, CY + 0.12, 92, z_from=1.5)
# the tea shelf, bay by bay (bay centres along the wall: y = SY + 0.77 / SY / SY - 0.77), level by level
LV = (0.12, 0.52, 0.92, 1.32, 1.70)
SHELF = [   # (level, y offset, asset, rot)
    (0, 0.95, 'QN03f_Jar_Cloth', 10), (0, 0.60, 'QN03f_Jar_B', 40),
    (0, 0.10, 'QN03f_BowlStack', 0), (0, -0.16, 'QN03f_SaucerStack', 0),
    (0, -0.60, 'QN03f_Basket', 30), (0, -0.90, 'QN03f_Tin_B', 60),
    (1, 1.00, 'QN03f_Jar_A', 15), (1, 0.62, 'QN03f_Jar_B', 160),
    (1, 0.20, 'QN03f_Tin_A', 0), (1, 0.00, 'QN03f_Tin_B', 25),
    (1, -0.62, 'QN03f_Jar_A', 220),
    (2, 0.98, 'QN03f_Tin_A', 70), (2, 0.72, 'QN03f_Basket', 0),
    (2, 0.05, 'QN03f_Jar_A', 300),
    (2, -0.55, 'QN03f_BowlStack', 0), (2, -0.86, 'QN03f_Tin_B', 140),
    (3, 0.95, 'QN03f_Jar_Cloth', 200),
    (3, 0.12, 'QN03f_SaucerStack', 0), (3, -0.14, 'QN03f_Tin_A', 300),
    (3, -0.70, 'QN03f_Jar_B', 80),
    (4, 0.85, 'QN03f_Basket', 60), (4, 0.00, 'QN03f_Tin_B', 0), (4, -0.30, 'QN03f_SaucerStack', 0),
]
for lv, dy, a, r in SHELF:
    drop(a, SX - 0.01, SY + dy, r, z_from=LV[lv] + 0.22)   # below the next board up (the top bay is only 0.28 m)
# the tall things stand on the shelf's top board (the bamboo tea tubes are too tall for a 0.37 m bay once the boards sag)
for dy, a, r in ((0.95, 'QN03f_Tube', 0), (0.80, 'QN03f_Tube', 40), (0.20, 'QN03f_Jar_B', 120), (-0.75, 'QN03f_Jar_A', 30)):
    drop(a, SX - 0.01, SY + dy, r, z_from=2.6)
# the two paper lanterns over tables A and C go in last, so nothing dropped onto those tables lands on them
put('QN03i_HangLamp', RT[0], RT[1], 1.85, 0)          # r5: over the round table
put('QN03i_HangLamp', 2.30, -1.78, 1.85, 30)

LIGHTS = {
    'Light_Window_FrontL': (-2.0, -3.0, 1.45), 'Light_Window_FrontR': (2.0, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (0.0, -3.3, 1.3), 'Light_Lamp_TableA': (-2.08, 0.85, 2.0), 'Light_Lamp_TableC': (2.30, -1.78, 2.0),
    'Light_Fire_Stove': (3.10 - 0.33, 2.26 - 0.30, 0.20),
}


def walkways(fps):
    tB, tC = fps['QN03b_Table_B@0.0,2.17'], fps['QN03b_Table_C@2.3,-1.78']
    bC, bD = fps['QN03b_Bench_C@0.0,1.47'], fps['QN03b_Bench_D@2.231,-2.436']
    # the round table with its stools, as one block (it stands where table A and benches A, B stood)
    rt = [fps[f'QN03o_RoundTable@{RT[0]},{RT[1]}']] + [fps[f'QN03o_Stool@{x},{y}'] for x, y, _ in STOOLS]
    tA = [min(f[0] for f in rt), min(f[1] for f in rt), max(f[2] for f in rt), max(f[3] for f in rt)]
    rear = fps['QN03b_Bench_B@2.369,-1.124']
    wait = fps['QN03b_Bench_A@-3.99,-1.25']
    aisle_x = max(tB[2], bC[2]) + .01
    st = fps['QN03d_Stove@3.1,2.26']
    ct, sh = fps[f'QN03l_Counter@{CX},{CY}'], fps[f'QN03e_TeaShelf@{SX},{SY}']
    vat = fps['QN03k_Vat@1.3,2.25']
    return {
        'front_in_from_the_plank_front': {'rect_m': [-0.45, -2.65, 0.45, bC[1] - 0.01], 'width_axis': 'x',
                                          'note': 'from the open plank front straight in to the window table'},
        'to_the_round_table': {'rect_m': [tA[2] + 0.01, tA[1], -0.45, bC[1] - 0.01], 'width_axis': 'y',
                               'note': 'across from the front aisle to the round table and its stools'},
        'to_the_counter_front': {'rect_m': [0.45, rear[3] + 0.01, ct[2], ct[1] - 0.01],
                                 'width_axis': 'y', 'note': 'customers in front of the counter, between it and table C'},
        'to_table_C': {'rect_m': [0.45, -2.40, min(tC[0], bD[0], rear[0]) - 0.02, -0.95], 'width_axis': 'x', 'note': 'from the front aisle to table C and its benches'},
        'into_the_serving_aisle': {'rect_m': [aisle_x, ct[1], ct[0] - 0.01, min(st[1], vat[1]) - 0.01], 'width_axis': 'x',
                                   'note': 'past the counter\'s left end, between it and the back table, to the server\'s side'},
        'serving_aisle_to_the_stove': {'rect_m': [ct[0], ct[3] + 0.01, sh[0] - 0.01, min(st[1], vat[1]) - 0.01], 'width_axis': 'y',
                                       'note': 'behind the counter, from its left end to the tea shelf, back to the stove front'},
        'behind_the_round_table': {'rect_m': [wait[2] + 0.01, tA[1], tA[0] - 0.01, tA[3]], 'width_axis': 'x',
                                   'note': 'past the left end of the round table to the back'},
        'past_the_waiting_bench': {'rect_m': [wait[2] + 0.01, -2.40, -1.60, tA[1] - 0.01], 'width_axis': 'y',
                                   'note': 'from the front left in front of the waiting bench'},
    }


R.build(room, LIGHTS, walkways, OUT, extra={
    'name_zh': '茶屋室內（H06）', 'house': 'H06, outside 9 x 6 m, walls 0.35 m, inside 8.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (plank front) -Y; floor 0.15 m above the street',
    'note': 'the 3 m plank front replaces three 1 m wall segments in the middle of the front; three boards stand in its '
            'groove, five lean inside; the stove sits in the back-right corner with its firewood toward the room',
})
