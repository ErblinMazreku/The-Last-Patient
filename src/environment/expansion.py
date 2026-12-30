"""West wing, outdoor escape area, extra hiding places, cells and short clues."""
import json
from pathlib import Path
from random import Random
from ursina import Entity, Vec3, color, destroy, scene
from src.interactions.objects import make_door, make_panel, make_pickup

def box(x, y, z, sx, sy, sz, rgb, solid=True, name="wing_prop"):
    return Entity(model="cube", position=(x, y, z), scale=(sx, sy, sz), color=color.rgb32(*rgb),
                  collider="box" if solid else None, name=name)

WOOD, METAL, CLOTH, WHITE, DARK = (92, 68, 48), (110, 120, 122), (80, 110, 112), (185, 188, 180), (35, 40, 44)

def table(x, z, w=2.0, d=1.0, top=WOOD):
    box(x, .9, z, w, .1, d, top)
    for a in (-1, 1):
        for b in (-1, 1):
            box(x + a * (w / 2 - .08), .425, z + b * (d / 2 - .08), .08, .85, .08, DARK, False)

def bed(x, z):
    table(x, z, 2.3, 1.1, CLOTH)
    box(x - .8, 1.04, z, .5, .18, .8, WHITE, False)
    box(x - 1.18, .8, z, .08, 1.6, 1.1, METAL)

def chair(x, z):
    table(x, z, .6, .6, METAL) if False else None
    box(x, .5, z, .6, .08, .6, METAL)
    box(x, 1.0, z - .27, .6, .9, .07, METAL, False)
    for a in (-.24, .24):
        for b in (-.24, .24):
            box(x + a, .23, z + b, .06, .46, .06, DARK, False)

def shelf(x, z, goods):
    box(x, 1.2, z - .22, 2.4, 2.4, .08, DARK)
    for y in (.3, 1.1, 1.9):
        box(x, y, z, 2.4, .07, .5, METAL)
        for i in range(5):
            box(x - .9 + i * .45, y + .2, z, .26, .32, .28, goods, False)

# id: (x, z, wall colour, light, note title, note text)
ROOMS = {
    "doctors_office": (-28, -14, (112, 92, 74), (.6, .42, .2), "Dr. Vale's Memo", "Recall therapy works. They forget on command. Patient 07 remembers anyway."),
    "waiting_room": (-28, -2, (110, 118, 96), (.5, .5, .3), "Visitor Slip", "Third week waiting. Reception says my daughter was never admitted here."),
    "washroom": (-28, 10, (96, 128, 130), (.3, .55, .65), "Message on a Tile", "DON'T ANSWER IF THE MIRROR SPEAKS FIRST."),
    "changing_room": (-28, 22, (105, 100, 115), (.4, .3, .55), "Nurse's Note", "Night staff badges open nothing now. They locked us in with the patients."),
    "staff_room": (-46, -14, (125, 105, 82), (.65, .45, .22), "Shift Rota", "Eleven patients moved below. Front door release, first half: 41."),
    "equipment_room": (-46, -2, (82, 100, 96), (.2, .5, .4), "Repair Tag", "Recall machine runs hot. It records one memory and plays it into another."),
    "ward_c": (-46, 10, (124, 124, 116), (.5, .55, .6), "Bedside Chart", "Subject 03: no pulse, still walking. Vale calls it the Warden."),
    "records_annex": (-46, 22, (116, 82, 76), (.6, .2, .15), "Intake Card", "Patient 07: your photograph. Signed consent, in your own handwriting."),
    "exam_two": (-46, -23, (118, 128, 122), (.5, .6, .55), "Exam Result", "Patient 07: brain scan shows two sets of memories. One is not his."),
}

SHORT = {
    "security_clue": "Night desk: the security office keypad is 1947, the year St. Agnes opened.",
    "security_log": "Camera 04 showed an empty corridor. The glass showed someone behind me. Do not go below alone.",
    "research_note": "Project Lantern erases trauma. Subjects lose more than that. Power switches: north, west, east.",
    "patient_file": "Patient 07 cannot recall arriving. Draws the west corridor from memory. Name removed by Dr. Vale.",
    "patient_letter": "If you read this, you were here before. Trust the tapes, not your memory. Get outside.",
    "recording_07": "\"My name is... no. Seven. He says if I leave, the Warden forgets me too.\"",
    "ward_photograph": "Back of photo: Ward 2, October 1998. The patient at the window has your face.",
    "final_code_clue": "Sublevel override: 7319. Vale: \"The Warden was our first volunteer. Keep it below.\"",
    "experiment_log": "The Warden is Subject 03, filled with erased memories. It hunts 07 to take back a whole one: yours.",
}

def build_wing(h):
    for e in list(scene.entities):
        if e.name == "west_ward_loop_outer_wall":
            destroy(e)
    edges = [-30, -24.5, -21.5, -15.5, -12.5, -9.5, -6.5, -3.5, -.5, 2.5, 5.5, 8.5, 11.5, 14.5, 17.5, 20.5, 23.5, 34]
    for a, b in zip(edges[::2], edges[1::2]):
        box(-22, 2.2, (a + b) / 2, .3, 4.4, b - a, (90, 96, 90), name="wing_wall")
    for x, z, w, d in [(-37, 1, 6, 51), (-28, -23, 12, 3)] + [(-28, p, 12, 3) for p in (-8, 4, 16)] + [(r[0], r[1], 12, 9) for r in ROOMS.values()]:
        box(x, -.2, z, w, .4, d, (70, 74, 70), name="wing_floor")
        box(x, 4.55, z, w, .3, d, (60, 64, 64), False, "wing_ceiling")
        box(x, 4.36, z, 1.2, .08, .3, (220, 225, 200), False, "fluorescent_diffuser")
    for z in (-21.5,):  # south passage: a second way into the wing
        box(-28, 2.2, z, 12, 4.4, .3, (90, 96, 90))
    box(-34, 2.2, -20, .3, 4.4, 3, (90, 96, 90))
    night_pharmacy(h)
    for z in (-8, 4, 16):
        h.room_lights.append((Vec3(-37, 3.6, z), (.4, .5, .45)))
    for rid, (x, z, wall, light, title, note) in ROOMS.items():
        for dz in (-4.5, 4.5):
            box(x, 2.2, z + dz, 12, 4.4, .3, wall)
        door_x = x + 6 if x > -40 else x + 6
        other = x - 6
        box(other, 2.2, z, .3, 4.4, 9, wall)
        if x < -40:
            for dz in (-3, 3):
                box(door_x, 2.2, z + dz, .3, 4.4, 3, wall)
        h.doors[rid] = make_door(rid, (door_x, 1.65, z), (.22, 3.3, 2.5))
        h.room_lights.append((Vec3(x, 3.6, z), light))
        table(x - 2, z - 3.6)
        h.items[rid] = h._story_document(rid + "_note", (x - 2, .99, z - 3.6), item_id=rid, title=title,
            description=title, category="EVIDENCE", date="1998", author="St. Agnes", document_type="report",
            connection="", document_text=note, tint=color.rgb32(205, 193, 150))
    at = lambda r: ROOMS[r][:2]
    bed(-44, -26.4)
    x, z = at("doctors_office"); chair(x - 2, z - 2.6); shelf(x + 2.5, z - 4, (120, 60, 45))
    x, z = at("waiting_room"); [chair(x + i, z - 3.8) for i in range(0, 5)]
    x, z = at("washroom")
    for i in (0, 1.8, 3.6):
        box(x + i, .3, z - 3.8, .6, .6, .7, WHITE); box(x + i, .85, z - 4.15, .6, .5, .2, WHITE)
        box(x + i, 2.3, z - 4.3, 1, 1.2, .05, (130, 165, 175), False, "glass_mirror")
        box(x + i + .9, 1.2, z - 3.6, .08, 2.4, 1.5, METAL)
    x, z = at("changing_room"); [box(x + i * .9, 1.2, z - 3.95, .85, 2.4, .7, (70, 90, 105)) for i in range(6)]; table(x + 2, z - 2.2, 3, .5)
    x, z = at("staff_room"); table(x + 2.5, z - 2.5, 2.4, 1.4); chair(x + 2.5, z - 3.6); box(x - 5, 1, z - 3.8, 1, 2, .8, WHITE)
    x, z = at("equipment_room"); shelf(x + 1, z - 4, (95, 120, 105)); box(x + 4, .8, z - 3.4, 1.4, 1.6, 1, METAL); box(x + 4, 1.4, z - 2.88, .8, .5, .03, DARK, False)
    x, z = at("ward_c"); bed(x + 2.5, z - 3.6); bed(x + 2.5, z + 3.6)
    x, z = at("records_annex"); shelf(x + 1, z - 4, (170, 150, 110)); shelf(x + 4, z - 4, (130, 115, 85))
    for rid in ("waiting_room", "changing_room", "staff_room", "equipment_room"):
        x, z = at(rid); h._wardrobe(rid, x - 4.3, z + 3.8)
    for i, rid in enumerate(("waiting_room", "changing_room", "equipment_room", "ward_c", "records_annex")):
        x, z = at(rid); h.items[f"battery_wing{i}"] = h._battery_cells(f"battery_wing{i}", (x - 1.3, 1.02, z - 3.6))
    for key, text in SHORT.items():
        if key in h.items:
            h.items[key].document_text = text

def night_pharmacy(h):
    wall = (86, 112, 92)
    for dx in (-2.125, 2.125):
        box(-37 + dx, 2.2, 26.5, 1.75, 4.4, .3, wall)
    box(-37, 3.87, 26.5, 2.5, 1.12, .3, wall)
    for dx in (-4.5, 4.5):
        box(-37 + dx, 2.2, 26.5, 3, 4.4, .3, wall)
    for px in (-43, -31):
        box(px, 2.2, 31, .3, 4.4, 9, wall)
    box(-37, 2.2, 35.5, 12, 4.4, .3, wall)
    box(-37, -.2, 31, 12, .4, 9, (66, 76, 70), name="wing_floor")
    box(-37, 4.55, 31, 12, .3, 9, (60, 64, 64), False, "wing_ceiling")
    h.doors["night_pharmacy"] = make_door("night_pharmacy", (-37, 1.65, 26.5), (2.5, 3.3, .22))
    h.room_lights.append((Vec3(-37, 3.6, 31), (.3, .6, .35)))
    for px in (-40.5, -33.5):
        shelf(px, 34.9, (150, 95, 55))
    table(-37, 33, 3, .8, METAL)
    h.items["night_pharmacy"] = h._story_document("night_pharmacy_note", (-37, .99, 33), item_id="night_pharmacy",
        title="Dispensing Log", description="Dispensing Log", category="MEDICAL", date="1998",
        author="St. Agnes", document_type="medical", connection="", tint=color.rgb32(205, 193, 150),
        document_text="Sedative doses doubled for Patient 07. Note: he keeps waking up remembering.")
    h.items["battery_pharmacy2"] = h._battery_cells("battery_pharmacy2", (-36, 1.02, 33))


def add_fuses(h):
    """Breaker fuses: the reason to explore the west wing before power returns."""
    spots = ((-48.7, -5.6), (-48.7, 6.4), (-38, 33))
    for n, (px, pz) in enumerate(spots, 1):
        h.items[f"fuse_{n}"] = make_pickup(f"fuse_{n}", (px, 1.02, pz), item_id=f"fuse_{n}", title="Breaker Fuse",
            description="A ceramic fuse for the medical lab breaker.", tint=color.rgb32(196, 140, 60),
            scale=(.34, .14, .14))


def build_outside(h):
    h.panels["exit_release"] = make_panel("exit_release", (2.25, 1.5, -31.78), "exit_release")
    box(0, -.2, -46, 34, .4, 28, (42, 44, 48), name="ground_outside")
    for x in (-17, 17):
        box(x, 1.2, -46, .3, 2.4, 28, DARK)
    for x in (-10, 10):
        box(x, 1.2, -60, 14, 2.4, .3, DARK)
        box(x * 1.2, 5.5, -32.1, 9, 6, .3, (75, 70, 66))
        for i in (-2, 0, 2):
            box(x * 1.2 + i * 1.3, 5.5, -32.3, 1, 1.5, .05, (30, 45, 70), False)
    box(0, 6.6, -32.1, 15, 4, .3, (75, 70, 66))
    for x, z, c in ((-9, -40, (90, 35, 30)), (-9, -46, (40, 60, 80)), (9, -43, (120, 120, 110))):
        box(x, .65, z, 4, .8, 2, c); box(x - .3, 1.4, z, 2.2, .7, 1.8, c)
        for a in (-1.4, 1.4):
            for b in (-1, 1):
                box(x + a, .35, z + b, .7, .7, .25, DARK, False)
    for x, z in ((-14, -37), (14, -37), (-14, -54), (14, -54), (-5, -58), (5, -58)):
        box(x, 1.5, z, .4, 3, .4, (55, 42, 30))
        for y, w in ((3.2, 2.4), (4.2, 1.6), (5, .8)):
            box(x, y, z, w, 1, w, (25, 55, 35), False)
    for x, z in ((-4, -40), (4, -50)):
        box(x, 2, z, .14, 4, .14, METAL); box(x, 4, z, .6, .15, .4, (255, 220, 150), False, "fluorescent_diffuser")
        h.room_lights.append((Vec3(x, 3.6, z), (.8, .6, .3)))
    for z in range(-35, -64, -4):
        box(0, .01, z, .2, .02, 2, (190, 170, 80), False)



# id: (side, wall colour, light, note title, note, shelf goods)
SUBLEVEL = {
    "specimen_archive": (-1, (64, 92, 82), (.2, .6, .4), "Specimen Label",
        "Jar 03: memory tissue, Subject 03. Still active. Do not play tapes nearby.", (90, 150, 110)),
    "isolation_cells": (1, (104, 66, 62), (.65, .15, .1), "Scratched Plate",
        "Cell 7. I counted 41 days. Release, second half: 07. My number.", (130, 130, 120)),
}


def build_sublevel(h):
    for e in list(scene.entities):
        if not e.is_empty() and e.name == "sublevel_wall" and abs(abs(e.x) - 8) < .1:
            destroy(e)
    for rid, (side, wall, light, title, note, goods) in SUBLEVEL.items():
        for z, d in ((51.25, 10.5), (61.75, 4.5)):
            box(side * 8, -.8, z, .3, 4.4, d, wall)
        box(side * 8, .9, 58, .3, 1.2, 3, wall)
        x = side * 13
        box(x, -3.2, 58, 10, .4, 10, (55, 62, 64), name="sublevel_floor")
        box(x, 1.55, 58, 10, .3, 10, (30, 34, 38), False, "wing_ceiling")
        box(side * 18, -.8, 58, .3, 4.4, 10, wall)
        for z in (53, 63):
            box(x, -.8, z, 10, 4.4, .3, wall)
        h.doors[rid] = make_door(rid, (side * 8, -1.35, 58), (.22, 3.3, 2.5))
        h.room_lights.append((Vec3(x, .9, 58), light))
        for i in range(5):
            px = x - 3 + i * 1.5
            if side < 0:  # specimen shelving
                box(px, -1.9, 62.4, 1.3, 2.2, .6, DARK)
                box(px, -1.6, 62.05, .35, .55, .1, goods, False, "sublevel_screen")
            else:  # barred cells
                box(px, -.8, 61, .09, 4.4, .09, goods)
                box(px + .4, -.8, 61, .09, 4.4, .09, goods)
        box(x, -2.5, 54.4, 2, 1, .9, METAL)
        h.items[rid] = h._story_document(rid + "_note", (x, -1.96, 54.4), item_id=rid, title=title,
            description=title, category="EVIDENCE", date="1998", author="St. Agnes", document_type="research",
            connection="", document_text=note, tint=color.rgb32(205, 193, 150))


def damage(h):
    """Cracks and hanging cables on walls and ceilings, debris and stains on floors."""
    rng = Random(7)
    for i in range(34):
        z = -29 + i * 1.8
        side = rng.choice((-1, 1))
        wx, lane = rng.choice(((3.84, 0), (-21.84, -19), (-39.84, -37)))
        if min(abs(z - d) for d in (-14, -8, -2, 4, 10, 16, 22, 30)) > 2.2 and -18 < z < 26:
            px = side * wx if lane == 0 else wx
            y = rng.uniform(1.6, 3.6)
            for k in range(4):  # branching crack
                c = box(px, y - k * .22, z + rng.uniform(-.12, .12), .015, .3, .025, DARK, False, "crack")
                c.rotation_x = rng.uniform(-40, 40)
        cx = lane + rng.uniform(-1.3, 1.3)
        if i % 3 == 0:
            length = rng.uniform(.5, 1.2)
            box(cx, 4.35 - length / 2, z, .025, length, .025, (12, 12, 14), False, "cable")
        chip = box(lane + side * rng.uniform(1.5, 2.3), .05, z, rng.uniform(.2, .6), .06, rng.uniform(.15, .4),
                   (105, 108, 100), False, "debris")
        chip.rotation_y = rng.uniform(0, 180)


def add_supports():
    """Rods, brackets and legs baked by tests/floating.py --fix, so nothing hangs in mid air."""
    path = Path(__file__).with_name("supports.json")
    if path.exists():
        for x, y, z, sx, sy, sz in json.loads(path.read_text()):
            box(x, y, z, sx, sy, sz, (58, 62, 64), False, "support")


def stairs_and_offices(h):
    """Staircase to a records office upstairs, a night station, terminals, tapes and damaged doors."""
    wall = (96, 90, 82)
    for i in range(16):  # visible steps; the walking height is set by the game
        box(-37, (i + 1) * .075, -24.75 - i * .5, 6, (i + 1) * .15, .5, (78, 74, 66), False, "stair_step_floor")
    box(-37, 2.25, -36.5, 6, .3, 8, (80, 68, 54), name="loft_floor")
    for x in (-40, -34):
        box(x, 3.4, -32.5, .3, 6.8, 16, wall)
    box(-37, 3.4, -40.5, 6, 6.8, .3, wall)
    box(-37, 6.9, -32.5, 6, .3, 16, (60, 64, 64), False, "wing_ceiling")
    h.room_lights.append((Vec3(-37, 5.5, -36), (.65, .45, .22)))
    table(-37, -39, 2.4, 1)  # floor-height desk, raised to the loft below
    for e in list(scene.entities)[-5:]:
        e.y += 2.4
    shelf(-35.6, -40, (160, 140, 100))
    for e in list(scene.entities)[-19:]:
        e.y += 2.4

    # Night station behind the south passage.
    for dx in (-3.625, 3.625):
        box(-28 + dx, 2.2, -24.5, 4.75, 4.4, .3, wall)
    box(-28, 3.87, -24.5, 2.5, 1.12, .3, wall)
    for x in (-34, -22):
        box(x, 2.2, -28.2, .3, 4.4, 7.4, wall)
    box(-28, 2.2, -31.9, 12, 4.4, .3, wall)
    box(-28, -.2, -28.2, 12, .4, 7.4, (66, 70, 76), name="wing_floor")
    box(-28, 4.55, -28.2, 12, .3, 7.4, (60, 64, 64), False, "wing_ceiling")
    h.doors["night_station"] = make_door("night_station", (-28, 1.65, -24.5), (2.5, 3.3, .22))
    h.room_lights.append((Vec3(-28, 3.6, -28), (.3, .4, .65)))
    table(-28, -30.8, 4, 1, METAL)
    for x in (-29.2, -26.8):
        box(x, 1.3, -31, .8, .7, .15, DARK)
        box(x, 1.3, -30.91, .66, .52, .02, (50, 130, 140), False, "sublevel_screen")
    chair(-31, -30)
    shelf(-24.5, -31.4, (90, 100, 130))

    tape = h.items["recording_07"].audio_clip
    def clue(key, pos, title, kind, text, clip=None):
        h.items[key] = h._story_document(key + "_note", pos, item_id=key, title=title, description=title,
            category="EVIDENCE", date="1998", author="St. Agnes", document_type=kind, connection="",
            document_text=text, tint=color.rgb32(170, 205, 200))
        h.items[key].audio_clip = clip
    clue("terminal_night", (-28, .99, -30.8), "Night Station Terminal", "security",
         "> LOCKDOWN 02:13. Order: seal patients inside. Signed: Dr. Vale.")
    clue("tape_loft", (-37, 3.39, -39), "Tape: Vale", "recording",
         "\"I wiped 07 so no witness would remain. He volunteered first. To save the others.\"", tape)


def seal(h):
    """Wall off every floor edge that opens onto nothing, then back all gaps with floor and roof."""
    S = .5
    def area(e):
        lo, hi = e.getTightBounds(scene)
        return lo, hi
    parts = [(e.name, *area(e)) for e in scene.entities if not e.is_empty() and e.model]
    floors = [(a, b) for n, a, b in parts if ("floor" in n or "ground" in n or "connector" in n) and -.6 < b.y < .2]
    solid = [(a, b) for n, a, b in parts if any(k in n for k in ("wall", "door", "jamb", "frame", "post", "wing_prop"))
             and a.y < 1.5 < b.y]
    inside = lambda boxes, x, z: any(a.x - .05 <= x <= b.x + .05 and a.z - .05 <= z <= b.z + .05 for a, b in boxes)
    cells = {(i, k) for i in range(-110, 76) for k in range(-124, 68) if inside(floors, i * S + .25, k * S + .25)}
    for i, k in cells:
        x, z = i * S + .25, k * S + .25
        if z > 33 or (-40 < x < -34 and z < -24):
            continue
        for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i + di, k + dk) in cells or (i + 2 * di, k + 2 * dk) in cells:
                continue
            ex, ez = x + di * .25, z + dk * .25
            if not any(inside(solid, ex + di * d, ez + dk * d) for d in (-.3, 0, .3)):
                box(ex, 2.2, ez, .12 if di else S, 4.4, S if di else .12, (84, 90, 84), name="seal_wall")
    box(-8, -.14, .9, 88, .2, 65.8, (52, 58, 56), name="seal_floor")
    for x, z, w, d in ((-46, .9, 12, 65.8), (1, .9, 70, 65.8), (-37, 4.65, 6, 58.3)):
        box(x, 4.8, z, w, .1, d, (40, 44, 46), False, "seal_ceiling")
    for z in (-5, 7, 19):
        h._sign((-21.8, 3.1, z), "WEST WING", facing="left")

    # The long crash rails ran straight across the doorways: break them at every opening.
    for e in list(scene.entities):
        if not e.is_empty() and e.name == "service_corridor_crash_rail":
            x, y, colour = e.x, e.y, e.color
            destroy(e)
            doors = (-14, -2, 10, 22) if x > 0 else (-23, -14, -8, -2, 4, 10, 16, 22)
            start = -25.0
            for z in (*doors, 29.6):
                end = min(z - 1.6, 28.0)
                if end - start > .2:
                    Entity(model="cube", position=(x, y, (start + end) / 2), scale=(.1, .14, end - start),
                           color=colour, name="crash_rail_piece")
                start = z + 1.6

    seal_doorways(h)


def seal_doorways(h):
    """Fill any space left between a door and the wall around it."""
    solid = [e.getTightBounds(scene) for e in scene.entities if not e.is_empty() and e.model
             and any(k in e.name for k in ("wall", "jamb", "post", "lintel", "header")) and "rail" not in e.name]
    hit = lambda x, y, z: any(a.x - .02 <= x <= b.x + .02 and a.y - .02 <= y <= b.y + .02
                              and a.z - .02 <= z <= b.z + .02 for a, b in solid)
    for door in list(h.doors.values()):
        x, y, z = door.position
        narrow = door.scale_x < door.scale_z
        half = max(door.scale_x, door.scale_z) / 2
        base = y - door.scale_y / 2
        at = lambda u, height: (x, height, z + u) if narrow else (x + u, height, z)
        for side in (-1, 1):
            gap = next((n * .05 for n in range(61) if hit(*at(side * (half + .03 + n * .05), base + 1.6))), None)
            if gap and gap > .06:
                width, mid = gap + .06, side * (half + gap / 2)
                box(*at(mid, base + 2.2), *((.3, 4.4, width) if narrow else (width, 4.4, .3)),
                    (84, 90, 84), name="door_fill_wall")

    # The reception notice board stuck out across a doorway: hang it flat on the foyer wall.
    for e in scene.entities:
        if not e.is_empty() and e.name in ("reception_notice_board", "pinned_notice", "notice_print"):
            board = e.name == "reception_notice_board"
            spread = 0 if board else e.z + 27
            depth = -22.2 if board else -22.29 if e.name == "notice_print" else -22.27
            e.position = (-8 + spread, e.y, depth)

    clear_doorways(h)


def clear_doorways(h):
    """Move or remove scenery that sat across a door."""
    keypad = h.panels["security_keypad"]
    keypad.rotation_y = 90
    keypad.position = (3.76, keypad.y, 24.3)
    for e in list(scene.entities):
        if e.is_empty():
            continue
        if "elevator" in e.name:
            e.z += 6.5
            continue
        if e.name not in ("", "support", "faded_hospital_poster", "water_runoff_wall_stain") or not e.model:
            continue
        a, b = e.getTightBounds(scene)
        for door in h.doors.values():
            x, y, z = door.position
            narrow = door.scale_x < door.scale_z
            rx, rz = (.6, 1.2) if narrow else (door.scale_x / 2 - .2, .6)
            if a.x < x + rx and b.x > x - rx and a.z < z + rz and b.z > z - rz and a.y < y + 1.2 and b.y > y - 1.4:
                destroy(e)
                break
