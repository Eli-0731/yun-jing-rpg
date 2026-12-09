"""QN03a: the tea house shell (H06, outside 9 x 6 m, inside 8.3 x 5.3 m) put together from the QN01 kit and the QN03a
plank front, with the QN03b-d furniture and tea things placed in it.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03a_layout.py

Writes art/exports/qingxi-interiors-c/QN03a/QN03a_TeaHouse/QN03a_TeaHouse_Layout.json and QN03a_TeaHouse.blend
(see qn_room.py). Room origin: centre of the floor, z = 0 on the floor surface, front (the plank front) toward -Y.
Packed-earth floor; walls on their centre lines (front/back y = +-2.825, sides x = +-4.325); the 9 x 6 roof frame on the
wall top at 3.2 m. Front: corner, solid, window, the 3 m plank front, window, solid, corner. Back: three solids each side
of a centred window. The stove stands in the back-right corner, three tables with their benches; the small things drop
onto the tables, trays and stove top.
"""
from pathlib import Path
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
put('QN01_Wall_Corner_New', 4.0, 2.5, 0, 180)
put('QN01_Wall_Corner_New', -4.0, 2.5, 0, 270)
for x, a in ((-3.0, 'QN01_Wall_Solid_Old'), (-2.0, 'QN01_Wall_Window_Old'), (0.0, 'QN03a_PlankBay'),
             (2.0, 'QN01_Wall_Window_Old'), (3.0, 'QN01_Wall_Solid_Old')):
    put(a, x, yf, 0, 0)
for x in (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0):
    put('QN01_Wall_Solid_New', x, yb, 0, 180)
put('QN01_Wall_Window_New', 0.0, yb, 0, 180)
for y in (-1.5, -0.5, 0.5, 1.5):
    put('QN01_Wall_Solid_Old', xl, y, 0, 270)
    put('QN01_Wall_Solid_Old', xr, y, 0, 90)
put('QN01_Window_A', -2.0, yf, 1.0, 0)
put('QN01_Window_A', 2.0, yf, 1.0, 0)
put('QN01_Window_B', 0.0, yb, 1.0, 180)
for x in (-4, -2, 0, 2, 4):
    for y in (-2, 0, 2):
        put('QN01_Floor_PackedEarth', x, y, -0.15, 0)
put('QN01_Roof_9x6', 0, 0, 3.2, 0)

# --- furniture on the floor ---
put('QN03d_Stove', 3.10, 2.26, 0, 0)                 # back-right corner, firewood bundle on its -X side
put('QN03b_Table_A', -2.60, 0.85, 0, 0)
put('QN03b_Bench_A', -2.60, 0.16, 0, 0)
put('QN03b_Bench_B', -2.60, 1.54, 0, 180)
put('QN03b_Table_B', 0.25, 1.25, 0, 6)
put('QN03b_Bench_C', 0.20, 0.55, 0, 6)
put('QN03b_Table_C', 2.45, -0.75, 0, -5)
put('QN03b_Bench_D', 2.50, -1.45, 0, -5)
# --- things dropped onto tables, trays and the stove top ---
drop('QN03c_Tray_A', -2.65, 0.88, 0)
drop('QN03c_Teapot_B', -2.66, 0.90, 30)
drop('QN03c_Bowl_A', -2.30, 0.62, 0)
drop('QN03c_Bowl_B', -2.98, 0.66, 0)
drop('QN03c_Tray_B', 0.28, 1.30, 6)
drop('QN03c_Teapot_C', 0.20, 1.31, -20)
drop('QN03c_Bowl_C', 0.62, 1.05, 0)
drop('QN03c_Bowl_D', 2.30, -0.60, 0)
drop('QN03c_Teapot_A', 2.60, -0.95, 150)
drop('QN03c_Kettle', 3.10 - 0.02, 2.26 - 0.17, 90, z_from=1.6)   # on the stove top between the two pot holes

LIGHTS = {
    'Light_Window_FrontL': (-2.0, -3.0, 1.45), 'Light_Window_FrontR': (2.0, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (0.0, -3.3, 1.3), 'Light_Lamp_TableA': (-2.6, 0.85, 2.3), 'Light_Lamp_TableC': (2.45, -0.75, 2.3),
    'Light_Fire_Stove': (3.10 - 0.33, 2.26 - 0.30, 0.20),
}


def walkways(fps):
    tA, tB, tC = fps['QN03b_Table_A@-2.6,0.85'], fps['QN03b_Table_B@0.25,1.25'], fps['QN03b_Table_C@2.45,-0.75']
    bA, bC, bD = fps['QN03b_Bench_A@-2.6,0.16'], fps['QN03b_Bench_C@0.2,0.55'], fps['QN03b_Bench_D@2.5,-1.45']
    st = fps['QN03d_Stove@3.1,2.26']
    return {
        'front_in_from_the_plank_front': {'rect_m': [-0.45, -2.65, 0.45, bC[1]], 'width_axis': 'x',
                                          'note': 'from the open plank front straight into the room'},
        'to_table_A': {'rect_m': [bA[2], -0.30, -0.45, 0.60], 'width_axis': 'y', 'note': 'across from the front aisle to bench A'},
        'to_table_C': {'rect_m': [0.45, -2.00, min(tC[0], bD[0]) - 0.02, -0.30], 'width_axis': 'x', 'note': 'from the front aisle to table C and bench D'},
        'to_the_stove': {'rect_m': [tB[2] + 0.02, max(tC[3], bC[3]) + 0.02, st[0] + 0.15, st[1] - 0.01], 'width_axis': 'y',
                         'note': 'from table B round to the stove front'},
        'behind_table_A': {'rect_m': [-4.15, bA[1] - 0.0, bA[0], tA[3]], 'width_axis': 'x', 'note': 'past the left end of table A to the back'},
    }


R.build(room, LIGHTS, walkways, OUT, extra={
    'name_zh': '茶屋室內（H06）', 'house': 'H06, outside 9 x 6 m, walls 0.35 m, inside 8.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (plank front) -Y; floor 0.15 m above the street',
    'note': 'the 3 m plank front replaces three 1 m wall segments in the middle of the front; three boards stand in its '
            'groove, five lean inside; the stove sits in the back-right corner with its firewood toward the room',
})
