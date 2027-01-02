"""QN06 / QN07: the empty house (H13 巷6, outside 7 x 6 m, inside 6.3 x 5.3 m), twice from one shell.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn06_layout.py

Writes art/exports/qingxi-interiors-c/QN06/QN06_EmptyHouse/ (the shell and the ruined floor) and
art/exports/qingxi-interiors-c/QN07/QN07_EmptyHouse/ (the same shell, swept): <ID>_Layout.json and <ID>.blend (see
qn_room.py). Every piece carries its group, as the work pack asks:
  Shell           the four QN06_Wall_* pieces, QN01 door and windows, QN06_RoofBroken -- the same in both;
  Debris_Ruined   the littered earth floor, fallen rafters, the tile heap, weeds, ferns, vines, cobwebs, the toppled stool -- QN06 only;
  Debris_Cleaned  the swept earth floor, the tile pile, the broom, the straw mat over the hole, the stool upright -- QN07 only.
Each version brings its own floor (FloorLitter / FloorSwept): QN01_Floor_PackedEarth is not needed under it.
The game loads Shell plus one of the two; the two layout files list the same Shell pieces at the same places.
Room origin: centre of the floor, z = 0 on the floor surface, front (door) toward -Y. The roof hole is the back-right
corner; Light_Hole marks the sun coming through it (not baked into any texture).
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_room as R   # noqa: E402

yf, yb, xl, xr = -2.825, 2.825, -3.325, 3.325
off = lambda a: R.model_info(a).get('mountOffsetZ', 0)   # what reaches below the floor stands with its lowest point on z = 0 in its own file


def shell(room):
    put = room.put
    room.group = 'Shell'
    put('QN06_Wall_Back', 0.0, yb, 0, 0)
    put('QN06_Wall_Right', xr, 0.0, 0, -90)
    put('QN06_Wall_Left', xl, 0.0, 0, 90)
    put('QN06_Wall_Front', 0.0, yf, 0, 180)
    put('QN01_Door_A', 0.0, yf, 0, 0)
    put('QN01_Window_A', -1.5, yf, 1.0, 0)
    put('QN01_Window_A', 1.5, yf, 1.0, 0)
    put('QN01_Window_B', 0.0, yb, 1.0, 180)
    put('QN06_RoofBroken', 0, 0, off('QN06_RoofBroken'), 0)


LIGHTS = {
    'Light_Window_FrontL': (-1.5, -3.0, 1.45), 'Light_Window_FrontR': (1.5, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (0.0, -3.2, 1.05), 'Light_Hole': (2.40, 2.10, 4.20),
}


def walk_common(fps):
    return {
        'door_into_the_room': {'rect_m': [-0.52, -2.65, 0.38, 0.60], 'width_axis': 'x', 'note': 'from the door to the middle of the room'},
        'across_the_front': {'rect_m': [-2.80, -2.30, 1.20, -1.40], 'width_axis': 'y', 'note': 'along the front wall, past the door'},
        'to_the_back_window': {'rect_m': [-0.55, 0.60, 0.35, 2.60], 'width_axis': 'x', 'note': 'from the middle to the back window'},
    }


# ---------------------------------------------------------------- QN06: ruined
r6 = R.Room('QN06_EmptyHouse')
shell(r6)
r6.group = 'Debris_Ruined'
r6.put('QN06_FloorLitter', 0.0, 0.0, 0, 0)                              # the earth floor of this version, its leaves and straw
r6.put('QN06_TileHeap', 2.25, 1.75, off('QN06_TileHeap'), 0)
r6.put('QN06_FallenRafters', 2.30, 1.85, 0, 0)
r6.put('QN06_Stool_Toppled', -1.10, 1.05, 0.01, 28)
for a, x, y, r in (('Weeds_B', 2.45, 2.25, 10), ('Weeds_B', 1.55, 2.32, 200), ('Weeds_B', 2.78, 1.35, 100), ('Weeds_B', 2.02, 2.40, 70),      # where the rain comes in
                   ('Weeds_B', 2.86, 1.95, 310), ('Weeds_B', 1.18, 2.42, 150), ('Weeds_B', 2.90, .85, 250),
                   ('Fern', 2.62, .48, 0), ('Fern', 1.02, 2.20, 130), ('Fern', 2.02, .90, 60), ('Fern', 1.30, 1.62, 220), ('Fern', 2.75, 2.40, 40),
                   ('Weeds_A', -1.6, 2.42, 0), ('Weeds_A', -.5, 2.46, 180), ('Weeds_A', 2.92, -.55, -90), ('Weeds_A', 2.94, -2.0, 90),      # along the feet of the walls
                   ('Weeds_A', -2.92, -1.3, 90), ('Weeds_A', -2.90, 1.5, 90), ('Weeds_A', .55, 2.46, 0), ('Weeds_A', 2.90, .1, 90),
                   ('Weeds_C', 2.66, -1.35, 0), ('Weeds_C', -2.78, 2.25, 70), ('Weeds_C', -2.80, -.2, 200)):
    r6.put('QN06_' + a, x, y, 0, r)
for a, x, y, z, r in (('Vine', 1.75, 1.10, 2.95, 20), ('Vine', 2.55, .95, 3.0, 160), ('Vine', 2.0, 2.42, 1.75, 0), ('Vine', 2.88, 1.55, 1.85, 90),      # over the edge of the hole and the wall tops
                      ('Vine', 1.35, 2.30, 2.45, 0), ('Vine', 2.25, 1.45, 2.75, 80), ('Vine', 2.90, .55, 2.35, 90),
                      ('Vine_B', 2.62, 2.44, .95, 0), ('Vine_B', 2.86, .9, 1.9, 90), ('Vine_B', 1.72, 2.42, 1.05, 0), ('Vine_B', 2.90, 1.95, 1.2, 90)):
    r6.put('QN06_' + a, x, y, z, r)
r6.put('QN06_Cobweb_A', -3.13, 2.62, 2.15, 0)                           # the back left corner under the roof
r6.put('QN06_Cobweb_B', -1.95, .30, 2.75, 0)                            # between the tie beam and the purlin


def walk6(fps):
    w = walk_common(fps)
    w['to_the_heap'] = {'rect_m': [0.50, -1.15, 2.90, -0.20], 'width_axis': 'y', 'note': 'across the room in front of what came down'}
    return w


IGNORE = ('QN06_FloorLitter', 'QN06_Weeds', 'QN06_Fern', 'QN06_Vine', 'QN06_Cobweb')
R.build(r6, LIGHTS, walk6, R.EXP / 'QN06' / 'QN06_EmptyHouse', walk_ignore=IGNORE, extra={
    'name_zh': '半塌的空屋（荒廢版，H13 巷6）', 'house': 'H13 lane 6, outside 7 x 6 m, walls 0.35 m, inside 6.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (door) -Y; floor 0.15 m above the street',
    'groups': {'Shell': 'same in QN07_EmptyHouse', 'Debris_Ruined': 'this version only'},
    'note': 'the roof has fallen in at the back-right corner (QN06_RoofBroken); Light_Hole marks the sun through it. '
            'Litter, weeds and cobwebs never block a walkway (walk_ignore). The cleaned version is QN07_EmptyHouse.',
})

# ---------------------------------------------------------------- QN07: cleaned
r7 = R.Room('QN07_EmptyHouse')
shell(r7)
r7.group = 'Debris_Cleaned'
r7.put('QN07_FloorSwept', 0.0, 0.0, 0, 0)                              # the same earth floor, swept in arcs
r7.put('QN07_TilePile', -2.72, 2.22, off('QN07_TilePile'), 0)
r7.put('QN07_Broom', -1.85, 2.28, 0, 0)
r7.put('QN07_MatCover', 2.10, 1.75, 0, 0)
r7.put('QN07_Stool', -1.0, 1.2, 0.01, -14)


def walk7(fps):
    w = walk_common(fps)
    w['to_the_left_back_corner'] = {'rect_m': [-2.95, -1.20, -2.05, 1.32], 'width_axis': 'x', 'note': 'along the left wall to the swept pile'}
    w['in_front_of_the_mat'] = {'rect_m': [0.50, -0.62, 2.90, 0.30], 'width_axis': 'y',
                                'note': 'across the room in front of the mat (its whole footprint counted, though only the two props stand on the floor)'}
    return w


R.build(r7, dict(LIGHTS, Light_Hole=(2.60, 2.60, 3.45)), walk7, R.EXP / 'QN07' / 'QN07_EmptyHouse', walk_ignore=('QN07_FloorSwept',), extra={
    'name_zh': '空屋打掃過的版本（H13 巷6）', 'house': 'H13 lane 6, outside 7 x 6 m, walls 0.35 m, inside 6.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (door) -Y; floor 0.15 m above the street',
    'groups': {'Shell': 'same in QN06_EmptyHouse', 'Debris_Cleaned': 'this version only'},
    'note': 'same shell as QN06_EmptyHouse; the hole is covered from inside by the straw mat (QN07_MatCover), and '
            'Light_Hole now marks the thin gap between the mat and the back wall top.',
})
