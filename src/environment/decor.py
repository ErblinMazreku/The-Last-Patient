"""Per-room palette, light and equipment. Keeps the walkway between doors clear."""
from ursina import Entity, Vec3, color, scene

STEEL, DARK, WHITE, RUST, RED = (120, 130, 128), (30, 34, 36), (190, 190, 175), (112, 70, 45), (95, 22, 18)
GLOW, GREEN = (170, 215, 225), (60, 190, 110)


def row(n, dx, y, dz, step, w, h, d, rgb):
    return [(dx + i * step, y, dz, w, h, d, rgb) for i in range(n)]


# door id: (x, z, wall tint, light tint, parts as (dx, y, dz, w, h, d, rgb))
ROOMS = {
    "patient_01": (-10, -14, (116, 122, 100), (.55, .42, .22),
        row(9, -3.5, 2.3, -4.28, .22, .04, .5, .02, DARK) + row(4, .5, 2.1, -4.28, 1.1, .7, .9, .02, WHITE)
        + [(-4.8, .03, -3, 1.5, .02, 1, RED)]),
    "patient_02": (-10, -2, (98, 112, 126), (.25, .35, .6),
        [(0, 2.6, -4.28, 2.6, 1.6, .04, (90, 115, 160))] + row(6, -1.1, 2.6, -4.22, .44, .07, 1.7, .05, DARK)),
    "nurses_station": (10, -14, (128, 118, 98), (.65, .5, .28),
        row(6, -4, 2.4, -4.2, .62, .5, .7, .25, RUST) + row(6, -4, 1.6, -4.2, .62, .5, .7, .25, STEEL)
        + [(2.5, 2.4, -4.27, 2.2, 1.3, .03, WHITE), (2.5, 2.4, -4.24, .12, .8, .02, RED),
           (2.5, 2.4, -4.24, .8, .12, .02, RED)]),
    "medical_lab": (10, -2, (92, 120, 108), (.2, .55, .35),
        row(8, -4.5, 2.2, -4.15, .5, .22, .45, .22, GREEN) + [(-2.7, 1.9, -4.15, 4.2, .08, .4, STEEL),
           (3.5, 1.6, 4.0, 2.6, 3.2, .7, STEEL), (3.5, 2.2, 3.62, 2.2, 1.2, .05, DARK)]),
    "icu": (-10, 10, (130, 136, 134), (.55, .65, .7),
        row(3, -3.5, 2.6, -4.2, 2.6, 1.1, .8, .12, DARK) + row(3, -3.5, 2.6, -4.12, 2.6, .9, .03, .02, GREEN)
        + row(5, -3.5, 1.4, -4.22, 1.3, .12, 1.4, .1, STEEL) + [(2, .03, 3, 2.4, .02, 1.4, RED)]),
    "operating_room": (10, 10, (78, 126, 116), (.75, .85, .8),
        [(-2, 2.5, -4.24, 3.4, 1.4, .08, GLOW)] + row(3, -3, 2.5, -4.18, 1, .08, 1, .02, DARK)
        + [(3.8, .9, -3.6, 1.6, .1, .9, STEEL)] + row(5, 3.2, 1.0, -3.6, .3, .06, .04, .6, WHITE)
        + [(0, .03, 0, 3.6, .02, 5, RED)]),
    "storage": (-10, 22, (112, 100, 82), (.5, .34, .16),
        row(5, -4.5, .5, -3.8, 1.2, 1, 1, .9, RUST) + row(4, -3.9, 1.45, -3.8, 1.2, .9, .8, .8, (125, 104, 70))),
    "security_office": (10, 22, (82, 88, 108), (.22, .3, .55),
        row(4, -4.2, 3.2, -4.2, 1.3, 1.1, .7, .2, DARK) + row(4, -4.2, 3.2, -4.08, 1.3, .9, .52, .02, (70, 110, 130))
        + row(4, 2.2, 1.1, 3.95, .85, .8, 2.2, .7, (55, 62, 70))),
    "pharmacy": (29, -14, (104, 126, 104), (.3, .6, .4),
        row(3, -4, 2.2, -4.15, 2.8, 2.6, .06, .45, WHITE) + row(12, -5, 2.35, -4.15, .65, .25, .4, .25, (130, 80, 50))),
    "administration": (29, -2, (126, 102, 82), (.6, .45, .25),
        row(7, -5, 1.0, -3.95, .9, .8, 2, .65, (86, 70, 52)) + row(5, -3.5, 3.0, -4.27, 1.6, .7, .9, .03, DARK)
        + row(6, -2, .03, -2.8, .8, .5, .02, .35, WHITE)),
    "examination": (29, 10, (128, 128, 112), (.6, .62, .5),
        [(-3, 2.4, -4.26, 1.4, 1.8, .03, WHITE)] + row(5, -3, 3.0, -4.22, 0, 1, .08, .02, DARK)
        + [(-.5, 2.3, -4.26, 1.8, 1.2, .05, GLOW), (2, .55, -3.7, 2.2, .3, 1, (70, 110, 105))]),
    "restricted_wing": (29, 22, (116, 76, 72), (.75, .1, .06),
        row(4, -5, 1.6, -3.9, 1.5, 1.1, 2.6, .7, (60, 105, 95)) + row(4, -5, .15, -3.9, 1.5, 1.2, .3, .9, DARK)
        + row(4, -5, 3.05, -3.9, 1.5, 1.2, .3, .9, DARK) + row(7, -3, .02, 2.2, .9, .4, .02, .7, (140, 110, 30))),
}


def box(x, y, z, sx, sy, sz, rgb, name="room_decor", solid=False):
    return Entity(model="cube", position=(x, y, z), scale=(sx, sy, sz), name=name,
                  color=color.rgb32(*rgb), collider="box" if solid else None)


def decorate(hospital):
    lights = []
    walls = ("_wall", "_door_frame", "wainscot", "wall_panel")
    for room, (x, z, wall, light, parts) in ROOMS.items():
        for entity in list(scene.entities):
            if entity.name.startswith(room + "_") and any(k in entity.name for k in walls):
                shade = .65 if "panel" in entity.name else 1
                entity.color = color.rgb32(*(int(c * shade) for c in wall))
        for dx, y, dz, sx, sy, sz, rgb in parts:
            box(x + dx, y, z + dz, sx, sy, sz, rgb, "sublevel_screen" if rgb == GLOW else "room_decor")
        lights.append((Vec3(x, 2.8, z - 2), light))
    return lights


def frame_doors(hospital):
    """Close the see-through gaps beside and above every doorway."""
    for door in hospital.doors.values():
        if door.scale_x < door.scale_z and door.y > 0:
            x, _, z = door.position
            box(x, 3.87, z, .3, 1.12, 3, (84, 90, 84), "door_lintel")
            for side in (-1, 1):
                box(x, 1.65, z + side * 1.38, .3, 3.3, .24, (84, 90, 84), "door_post", True)


def build_exit():
    """Green marker and frame around the front doors."""
    box(0, 3.98, -31.8, 1.4, .18, .08, GREEN, "sublevel_screen")
    for x in (-1.85, 1.85):
        box(x, 1.75, -31.8, .2, 3.5, .14, (150, 160, 150), "exit_frame")
