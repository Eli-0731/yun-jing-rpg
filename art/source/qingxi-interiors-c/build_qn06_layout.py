"""QN06 / QN07: the empty house (H13 巷6, outside 7 x 6 m, inside 6.3 x 5.3 m), twice from one shell.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn06_layout.py

Writes art/exports/qingxi-interiors-c/QN06/QN06_EmptyHouse/ (the shell and the ruined floor) and
art/exports/qingxi-interiors-c/QN07/QN07_EmptyHouse/ (the same shell, swept): <ID>_Layout.json and <ID>.blend (see
qn_room.py). Every piece carries its group, as the work pack asks:
  Shell           QN01 walls (old), packed-earth floor, door and windows, QN06_RoofBroken -- the same in both;
  Debris_Ruined   fallen rafters, the tile heap, litter, weeds, cobwebs, the toppled stool -- QN06 only;
  Debris_Cleaned  the swept tile pile, the broom, the straw mat over the hole, the stool set upright -- QN07 only.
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

P6 = {'FallenRafters': (2.30, 1.85), 'TileHeap': (2.25, 1.75), 'FloorLitter': (0.0, 0.0)}   # = build_qn06.PIVOT
P7 = {'TilePile': (-2.72, 2.22), 'Broom': (-2.02, 2.30), 'MatCover': (2.10, 1.75)}          # = build_qn07.PIVOT
yf, yb, xl, xr = -2.825, 2.825, -3.325, 3.325
BEAM_BOTTOM = 3.20   # tie-beam underside (the roof mounts at 3.2, its tie beams' bottoms are its z = 0)


def shell(room):
    put = room.put
    room.group = 'Shell'
    put('QN01_Wall_Corner_Old', -3.0, -2.5, 0, 0)
    put('QN01_Wall_Corner_Old', 3.0, -2.5, 0, 90)
    put('QN01_Wall_Corner_Old', 3.0, 2.5, 0, 180)
    put('QN01_Wall_Corner_Old', -3.0, 2.5, 0, 270)
    for x, a in ((-2.25, 'QN01_Wall_Half_Old'), (-1.5, 'QN01_Wall_Window_Old'), (0.0, 'QN01_Wall_Door_Old'),
                 (1.5, 'QN01_Wall_Window_Old'), (2.25, 'QN01_Wall_Half_Old')):
        put(a, x, yf, 0, 0)
    for x in (-2.0, -1.0, 1.0, 2.0):
        put('QN01_Wall_Solid_Old', x, yb, 0, 180)
    put('QN01_Wall_Window_Old', 0.0, yb, 0, 180)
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
    put('QN06_RoofBroken', 0, 0, 3.2, 0)


LIGHTS = {
    'Light_Window_FrontL': (-1.5, -3.0, 1.45), 'Light_Window_FrontR': (1.5, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (0.0, -3.2, 1.05), 'Light_Hole': (2.40, 2.10, 4.20),
}


def walk_common(fps):
    return {
        'door_into_the_room': {'rect_m': [-0.45, -2.65, 0.45, 0.60], 'width_axis': 'x', 'note': 'from the door to the middle of the room'},
        'across_the_front': {'rect_m': [-2.80, -2.30, 1.20, -1.40], 'width_axis': 'y', 'note': 'along the front wall, past the door'},
        'to_the_back_window': {'rect_m': [-0.45, 0.60, 0.45, 2.60], 'width_axis': 'x', 'note': 'from the middle to the back window'},
    }


# ---------------------------------------------------------------- QN06: ruined
r6 = R.Room('QN06_EmptyHouse')
shell(r6)
r6.group = 'Debris_Ruined'
r6.put('QN06_FloorLitter', *P6['FloorLitter'], 0, 0)
r6.put('QN06_TileHeap', *P6['TileHeap'], 0, 0)
r6.put('QN06_FallenRafters', *P6['FallenRafters'], 0, 0)
r6.put('QN06_Weeds_B', 2.80, 2.30, 0, 20)         # under the hole, behind the heap
r6.put('QN06_Weeds_A', -2.25, 2.40, 0, 0)         # back wall, left
r6.put('QN06_Weeds_A', -2.94, -1.30, 0, 90)       # left wall, front (+Y of the clump to the wall: -X)
r6.put('QN06_Weeds_A', 2.92, -1.95, 0, -90)       # right wall by the front corner
r6.put('QN06_Cobweb_A', -3.15, 2.65, 2.45, -90)   # back-left corner
r6.put('QN06_Cobweb_A', 3.15, -2.65, 2.52, 90)    # front-right corner
r6.put('QN06_Cobweb_B', -1.05, 1.90, round(BEAM_BOTTOM - R.model_info('QN06_Cobweb_B')['dimensions_m'][2] - 0.001, 4), 90)   # its top silk under the left tie beam
r6.put('QN06_Stool_Toppled', -0.95, -0.35, 0, 28)


def walk6(fps):
    w = walk_common(fps)
    heap = fps[f"QN06_TileHeap@{P6['TileHeap'][0]},{P6['TileHeap'][1]}"]
    w['to_the_heap'] = {'rect_m': [0.50, -0.20, heap[0] - 0.02, 0.75], 'width_axis': 'y', 'note': 'from the middle to the heap under the hole'}
    return w


IGNORE = ('QN06_FloorLitter', 'QN06_Weeds', 'QN06_Cobweb')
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
r7.put('QN07_TilePile', *P7['TilePile'], 0, 0)
r7.put('QN07_Broom', *P7['Broom'], 0, 0)
r7.put('QN07_MatCover', *P7['MatCover'], 0, 0)
r7.put('QN06_Stool', -1.25, 2.40, 0, 0)          # set upright against the back wall


def walk7(fps):
    w = walk_common(fps)
    w['to_the_left_back_corner'] = {'rect_m': [-2.95, -1.20, -2.05, 1.70], 'width_axis': 'x', 'note': 'along the left wall to the swept pile'}
    w['in_front_of_the_mat'] = {'rect_m': [0.50, -0.08, 2.90, 0.83], 'width_axis': 'y',
                                'note': 'across the room in front of the mat (its whole footprint counted, though only the two props stand on the floor)'}
    return w


R.build(r7, dict(LIGHTS, Light_Hole=(2.60, 2.60, 3.45)), walk7, R.EXP / 'QN07' / 'QN07_EmptyHouse', extra={
    'name_zh': '空屋打掃過的版本（H13 巷6）', 'house': 'H13 lane 6, outside 7 x 6 m, walls 0.35 m, inside 6.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (door) -Y; floor 0.15 m above the street',
    'groups': {'Shell': 'same in QN06_EmptyHouse', 'Debris_Cleaned': 'this version only'},
    'note': 'same shell as QN06_EmptyHouse; the hole is covered from inside by the straw mat (QN07_MatCover), and '
            'Light_Hole now marks the thin gap between the mat and the back wall top.',
})
