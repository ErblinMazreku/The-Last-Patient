"""A connected, detailed hospital assembled from built-in Ursina primitives."""

import random

from ursina import (
    AmbientLight,
    DirectionalLight,
    Entity,
    PointLight,
    Text,
    Vec3,
    color,
    scene,
    window,
)
from panda3d.core import Fog
from ursina.texture import Texture

from src.environment.decor import build_exit, decorate, frame_doors
from src.environment.expansion import seal, stairs_and_offices, add_fuses, add_supports, build_outside, build_sublevel, build_wing, damage
from src.interactions.objects import (
    make_door,
    make_interactable,
    make_panel,
    make_pickup,
    make_switch,
)
from src.environment.materials import HospitalTextures, create_hospital_textures
from src.environment.navigation import HospitalNavigation, build_hospital_navigation


WALL = color.rgb32(112, 116, 108)
FLOOR = color.rgb32(78, 83, 82)
CEILING = color.rgb32(52, 59, 62)
METAL = color.rgb32(105, 113, 111)
LINEN = color.rgb32(190, 187, 170)
TRIM = color.rgb32(139, 145, 136)
LAB_WALL = color.rgb32(83, 89, 85)
LAB_FLOOR = color.rgb32(47, 54, 55)


def _box(
    position,
    scale,
    tint,
    *,
    collider=None,
    name="prop",
    parent=scene,
    texture: Texture | None = None,
    texture_scale=(1, 1),
):
    options = {}
    if texture is not None:
        options = {"texture": texture, "texture_scale": texture_scale}
    return Entity(
        parent=parent,
        name=name,
        model="cube",
        position=position,
        scale=scale,
        color=tint,
        collider=collider,
        **options,
    )


class Hospital:
    """Builds and retains the hospital geometry and flickering practicals."""

    def __init__(self) -> None:
        self.doors = {}
        self.items = {}
        self.panels = {}
        self.switches = {}
        self.hiding_spots = {}
        self.flicker_lamps = []
        self.flicker_clock = 0.0
        self.textures: HospitalTextures = create_hospital_textures()
        self._build_lighting()
        self._build_entrance_and_corridor()
        self._build_rooms()
        self._build_story_objects()
        self._build_abandoned_details()
        self._build_architectural_wear()
        self.room_lights = decorate(self)
        build_wing(self)
        build_outside(self)
        build_sublevel(self)
        damage(self)
        add_fuses(self)
        stairs_and_offices(self)
        add_supports()
        seal(self)
        frame_doors(self)
        build_exit()
        self.navigation = self._build_navigation_graph()

    def _build_lighting(self) -> None:
        AmbientLight(color=color.rgb32(59, 68, 72))
        DirectionalLight(
            rotation=(38, -27, 0),
            color=color.rgb32(92, 99, 96),
            shadows=False,  # the lighting shader never samples this shadow map
        )
        self.fog = Fog("st_agnes_atmosphere")
        self.fog.setColor(0.045, 0.052, 0.054)
        self.fog.setExpDensity(0.0027)
        scene.setFog(self.fog)
        window.color = color.rgb32(8, 12, 18)
        for z in (-18, -8, 2, 12, 22, 30):
            self._ceiling_lamp(
                (0, 4.1, z),
                red=(z in (22, 30)),
                emits_light=True,
            )
        for x, z in (
            (-10, -14), (10, -14), (-10, -2), (10, -2),
            (-10, 10), (10, 10), (-10, 22), (10, 22),
            (-19, -24), (-19, -14), (-19, -2), (-19, 10), (-19, 22), (-19, 28),
            (19, -24), (19, -14), (19, -2), (19, 10), (19, 22), (19, 28),
            (29, -14), (29, -2), (29, 10), (29, 22),
        ):
            self._ceiling_lamp(
                (x, 4.1, z),
                red=(x == 29 and z == 22) or (x == -10 and z == 10),
                emits_light=(x, z) in (
                    (-10, -14), (10, -2), (-10, 10), (0, 22),
                    (-19, -14), (19, -14), (-19, -2), (19, 10),
                    (19, 22), (29, 10), (29, 22),
                ),
            )
        self._point_light((0, 3.5, -27), color.rgb32(119, 139, 142))
        self._point_light((0, 3.6, 30), color.rgb32(103, 121, 120))
        self._point_light((29, 3.2, -14), color.rgb32(105, 127, 108))
        self._point_light((0, 0.6, 55), color.rgb32(94, 117, 132))
        self._point_light((10, 2.8, 22), color.rgb32(119, 65, 55))
        self._point_light((-10, 2.8, 10), color.rgb32(112, 58, 50))
        self._point_light((10, 3.1, -14), color.rgb32(97, 116, 97))
        self._point_light((0, -0.8, 59), color.rgb32(89, 102, 97))

    @staticmethod
    def _point_light(position, tint) -> PointLight:
        light = PointLight(position=position, color=tint)
        light._light.setAttenuation(Vec3(1, 0.08, 0.025))
        return light

    def _ceiling_lamp(self, position, *, red=False, emits_light=False) -> None:
        tint = color.rgb32(137, 55, 45) if red else color.rgb32(196, 207, 194)
        lens_tint = color.rgb32(115, 47, 40) if red else color.rgb32(215, 217, 195)
        _box(
            (position[0], position[1] - 0.12, position[2]),
            (2.0, 0.08, 0.58),
            color.rgb32(30, 37, 39),
            name="fluorescent_fixture_housing",
            texture=self.textures.metal,
        )
        lamp = _box(
            position,
            (1.74, 0.045, 0.4),
            tint,
            name="flickering_light",
        )
        diffuser = _box(
            (position[0], position[1] + 0.027, position[2]),
            (1.54, 0.012, 0.28),
            lens_tint,
            name="fluorescent_diffuser",
        )
        for end in (-1, 1):
            _box(
                (position[0] + end * 0.83, position[1] - 0.03, position[2]),
                (0.12, 0.09, 0.52),
                color.rgb32(47, 51, 49),
                name="fluorescent_end_cap",
            )
        local_light = (
            self._point_light(
                (position[0], position[1] - 0.65, position[2]),
                color.rgb32(131, 148, 143) if not red else color.rgb32(109, 52, 44),
            )
            if emits_light
            else None
        )
        self.flicker_lamps.append((lamp, tint, local_light, diffuser))

    def _build_entrance_and_corridor(self) -> None:
        _box((0, -0.2, -27), (24, 0.4, 10), FLOOR, collider="box",
             name="reception_floor", texture=self.textures.tile, texture_scale=(8, 4))
        _box((0, 4.5, -27), (24, 0.3, 10), CEILING, name="reception_ceiling",
             texture=self.textures.ceiling, texture_scale=(8, 3))
        for side, service_id in ((-1, "west_service_entry"), (1, "east_service_entry")):
            x = side * 12
            for wall_z in (-30.125, -23.875):
                _box((x, 2.2, wall_z), (0.3, 4.4, 3.75), WALL, collider="box",
                     name="foyer_wall", texture=self.textures.plaster, texture_scale=(3, 2))
            service_door = make_door(
                service_id,
                (x, 1.65, -27),
                (0.22, 3.3, 2.5),
            )
            self.doors[service_id] = service_door
            connector_x = side * 14
            _box((connector_x, -0.2, -27), (4, 0.4, 4.2), FLOOR, collider="box",
                 name="reception_service_connector", texture=self.textures.tile)
            _box((connector_x, 4.5, -27), (4, 0.3, 4.2), CEILING,
                 name="reception_service_connector_ceiling")
            for connector_z in (-29.1, -24.9):
                _box((connector_x, 2.2, connector_z), (4, 4.4, 0.3), WALL,
                     collider="box", name="service_connector_wall",
                     texture=self.textures.plaster)
        for x, y, width, height in ((-6.85, 2.2, 10.3, 4.4), (6.85, 2.2, 10.3, 4.4), (0, 3.95, 3.4, 0.9)):
            _box((x, y, -32), (width, height, 0.3), WALL, collider="box",
                 name="entrance_wall", texture=self.textures.plaster)
        for x, width in ((-8, 8), (8, 8)):
            _box((x, 2.2, -22), (width, 4.4, 0.3), WALL, collider="box",
                 name="foyer_wall", texture=self.textures.plaster, texture_scale=(4, 2))
        entrance = make_door(
            "main_exit",
            (0, 1.7, -32),
            (3.4, 3.4, 0.22),
            locked_by="story",
        )
        self.doors["main_exit"] = entrance
        self._sign((0, 3.55, -31.78), "EMERGENCY EXIT", facing="south")

        _box((0, -0.2, 5.5), (8, 0.4, 55), FLOOR, collider="box",
             name="main_corridor_floor", texture=self.textures.tile, texture_scale=(8, 16))
        _box((0, 4.5, 5.5), (8, 0.3, 55), CEILING, name="main_corridor_ceiling",
             texture=self.textures.ceiling, texture_scale=(5, 12))
        for x in (-3.72, 3.72):
            _box((x, 0.008, 5.5), (0.025, 0.016, 54),
                 color.rgb32(76, 87, 90), name="corridor_floor_inlay")
        for z in range(-20, 34, 4):
            _box((0, 0.008, z), (7.8, 0.016, 0.025),
                 color.rgb32(39, 48, 54), name="corridor_tile_seam")
        room_centers = (-14, -2, 10, 22)
        intersections = (-8, 4, 16)
        openings = sorted(
            [(center - 1.5, center + 1.5) for center in room_centers]
            + [(center - 1.5, center + 1.5) for center in intersections]
        )
        for side in (-1, 1):
            edges = [-22] + [value for opening in openings for value in opening] + [33]
            for index in range(0, len(edges) - 1, 2):
                start, end = edges[index], edges[index + 1]
                if end > start:
                    _box((side * 4, 2.2, (start + end) / 2),
                         (0.3, 4.4, end - start), WALL, collider="box",
                         name="corridor_wall", texture=self.textures.plaster, texture_scale=(3, 2))
        for z in (-17, -7, 3, 13, 23, 31):
            _box((0, 3.85, z), (0.12, 0.03, 0.12), color.rgb32(34, 40, 45), name="ceiling_detail")
        self._build_service_corridors()
        for z in intersections:
            self._build_cross_corridor(z)
        self._build_central_lobby()
        self._reception_furniture()

    def _build_service_corridors(self) -> None:
        for side, label in ((-1, "WEST WARD LOOP"), (1, "EAST SERVICE CORRIDOR")):
            x = side * 19
            _box((x, -0.2, 2), (6, 0.4, 64), FLOOR, collider="box",
                 name=f"{label.lower().replace(' ', '_')}_floor",
                 texture=self.textures.tile, texture_scale=(6, 16))
            _box((x, 4.5, 2), (6, 0.3, 64), CEILING,
                 name=f"{label.lower().replace(' ', '_')}_ceiling",
                 texture=self.textures.ceiling, texture_scale=(5, 12))
            if side < 0:  # the east side is the annex wall with doorways
                _box((side * 22, 2.2, 2), (0.3, 4.4, 64), WALL, collider="box",
                     name=f"{label.lower().replace(' ', '_')}_outer_wall",
                     texture=self.textures.plaster, texture_scale=(3, 12))
            _box((x, 2.2, -30), (6, 4.4, 0.3), WALL, collider="box",
                 name=f"{label.lower().replace(' ', '_')}_end_wall",
                 texture=self.textures.plaster)

        annex_door_openings = sorted(
            [(center - 1.5, center + 1.5) for center in (-14, -2, 10, 22)]
        )
        edges = [-30] + [value for opening in annex_door_openings for value in opening] + [34]
        for index in range(0, len(edges) - 1, 2):
            start, end = edges[index], edges[index + 1]
            if end > start:
                _box((22, 2.2, (start + end) / 2), (0.3, 4.4, end - start),
                     WALL, collider="box", name="east_annex_entry_wall",
                     texture=self.textures.plaster)

        self._wall_poster((-21.82, 2.3, -17), "WARD LOOP", "ROOMS 017 - 021", 90)
        self._wall_poster((21.82, 2.3, 8), "EAST WING", "PHARMACY / ADMIN", -90)
        _box((21.76, 1.55, 24), (0.08, 3, 2.5), color.rgb32(42, 51, 55),
             name="out_of_service_elevator")
        for z in (23.43, 24.57):
            _box((21.69, 1.55, z), (0.08, 2.8, 1.1),
                 color.rgb32(69, 78, 80), name="elevator_leaf")
        self._wall_poster((21.74, 3.78, 24), "LIFT  /  OUT OF SERVICE", "DO NOT USE", -90)

    def _build_cross_corridor(self, z: float) -> None:
        _box((0, -0.2, z), (44, 0.4, 3), FLOOR, collider="box",
             name=f"cross_corridor_{int(z)}_floor",
             texture=self.textures.tile, texture_scale=(20, 2))
        _box((0, 4.5, z), (44, 0.3, 3), CEILING,
             name=f"cross_corridor_{int(z)}_ceiling",
             texture=self.textures.ceiling, texture_scale=(20, 2))
        _box((0, 0.012, z), (44, 0.018, 0.035),
             color.rgb32(80, 91, 91), name="cross_corridor_floor_inlay")

    def _build_central_lobby(self) -> None:
        _box((0, -0.2, 30), (44, 0.4, 8), FLOOR, collider="box",
             name="central_lobby_floor",
             texture=self.textures.tile, texture_scale=(18, 4))
        _box((0, 4.5, 30), (44, 0.3, 8), CEILING,
             name="central_lobby_ceiling",
             texture=self.textures.ceiling, texture_scale=(18, 4))
        for x in (-10, 10):
            for z in (28.1, 31.9):
                _box((x, 2.15, z), (0.42, 4.3, 0.42), METAL,
                     collider="box", name="lobby_support_column")
        self._sign((0, 3.85, 27.35), "CENTRAL LOBBY  /  WARD  -  EAST WING  -  STAIRS",
                   facing="north")
        for x in (-8.2, 8.2):
            _box((x, 0.55, 31), (2.2, 1.1, 0.8), color.rgb32(65, 75, 75),
                 collider="box", name="lobby_waiting_bench")
            _box((x, 1.18, 31), (2.25, 0.12, 0.82), color.rgb32(91, 101, 98),
                 name="lobby_waiting_bench_top")

    def _build_navigation_graph(self) -> HospitalNavigation:
        return build_hospital_navigation()

    def _build_rooms(self) -> None:
        rooms = (
            ("PATIENT ROOM 01", -10, -14, "left", "patient_01", None, "patient"),
            ("NURSES' STATION", 10, -14, "right", "nurses_station", None, "nurses"),
            ("PATIENT ROOM 02", -10, -2, "left", "patient_02", None, "patient"),
            ("MEDICAL LAB", 10, -2, "right", "medical_lab", None, "laboratory"),
            ("INTENSIVE CARE", -10, 10, "left", "icu", "staff_key", "icu"),
            ("OPERATING ROOM", 10, 10, "right", "operating_room", "power_restored", "operating"),
            ("STORAGE", -10, 22, "left", "storage", None, "storage"),
            ("SECURITY OFFICE", 10, 22, "right", "security_office", "security_code", "security"),
        )
        for label, x, z, side, door_id, locked_by, furnishing in rooms:
            self._room(label, x, z, side, door_id, locked_by)
            self._furnish_room(furnishing, x, z)
            self._dress_room(furnishing, x, z)

        annex_rooms = (
            ("PHARMACY  /  MEDICAL SUPPLIES", 29, -14, "pharmacy", None, "pharmacy"),
            ("ADMINISTRATION", 29, -2, "administration", "security_code", "administration"),
            ("EXAMINATION 02", 29, 10, "examination", "staff_key", "examination"),
            ("RESTRICTED WING", 29, 22, "restricted_wing", "lab_access_card", "restricted"),
        )
        for label, x, z, door_id, locked_by, furnishing in annex_rooms:
            self._annex_room(label, x, z, door_id, locked_by, furnishing)

        for spot_id, x, z in (
            ("patient_01_wardrobe", -5.5, -16.2),
            ("patient_02_wardrobe", -7.6, 1),
            ("storage_wardrobe", -5.3, 25),
            ("pharmacy_wardrobe", 24, -16.2),
        ):
            self._wardrobe(spot_id, x, z)

        self._dress_security_room()
        self._dress_patient_rooms()
        self._dress_sublevel()
        self._build_experimental_lab()

    def _room(self, label, x, z, side, door_id, locked_by) -> None:
        width, depth, height = 12, 9, 4.4
        _box((x, -0.2, z), (width, 0.4, depth), FLOOR, collider="box",
             name=f"{door_id}_floor", texture=self.textures.tile, texture_scale=(6, 5))
        for offset in (-3, 0, 3):
            _box((x + offset, 0.008, z), (0.018, 0.016, depth - 0.2),
                 color.rgb32(43, 51, 55), name=f"{door_id}_tile_grout")
            _box((x, 0.008, z + offset), (width - 0.2, 0.016, 0.018),
                 color.rgb32(43, 51, 55), name=f"{door_id}_tile_grout")
        _box((x, height + 0.1, z), (width, 0.3, depth), CEILING,
             name=f"{door_id}_ceiling", texture=self.textures.ceiling, texture_scale=(5, 4))
        _box((x, height / 2, z - depth / 2), (width, height, 0.3), WALL,
             collider="box", name=f"{door_id}_back_wall",
             texture=self.textures.plaster, texture_scale=(5, 3))
        _box((x, height / 2, z + depth / 2), (width, height, 0.3), WALL,
             collider="box", name=f"{door_id}_end_wall",
             texture=self.textures.plaster, texture_scale=(5, 3))
        outer_x = x + (-width / 2 if side == "left" else width / 2)
        for wall_z in (z - 3, z + 3):
            _box((outer_x, height / 2, wall_z), (0.3, height, 3), WALL,
                 collider="box", name=f"{door_id}_outer_wall",
                 texture=self.textures.plaster, texture_scale=(4, 2))
            panel_x = outer_x + (0.16 if side == "left" else -0.16)
            _box((panel_x, 0.54, wall_z), (0.025, 0.92, 2.72),
                 color.rgb32(59, 70, 71), name=f"{door_id}_worn_wall_panel",
                 texture=self.textures.plaster, texture_scale=(2, 1))
        for wall_z in (z - depth / 2, z + depth / 2):
            panel_z = wall_z + (0.16 if wall_z < z else -0.16)
            _box((x, 0.54, panel_z), (width - 0.36, 0.92, 0.025),
                 color.rgb32(59, 70, 71), name=f"{door_id}_worn_wall_panel",
                 texture=self.textures.plaster, texture_scale=(5, 1))
        corridor_x = -4 if side == "left" else 4
        for wall_z in (z - 3.25, z + 3.25):
            _box((corridor_x, height / 2, wall_z), (0.3, height, 3.5), WALL,
                 collider="box", name=f"{door_id}_door_frame")
        door = make_door(
            door_id,
            (corridor_x, 1.65, z),
            (0.22, 3.3, 2.5),
            locked_by=locked_by,
        )
        self.doors[door_id] = door
        frame_x = corridor_x + (0.18 if side == "left" else -0.18)
        for frame_z in (z - 1.34, z + 1.34):
            _box((frame_x, 1.65, frame_z), (0.08, 3.35, 0.12), TRIM,
                 name=f"{door_id}_door_jamb")
        _box((frame_x, 3.32, z), (0.08, 0.14, 2.8), TRIM,
             name=f"{door_id}_door_header")
        window_side = 0.52 if side == "left" else -0.52
        Entity(
            parent=door,
            model="cube",
            position=(window_side, 0.21, 0),
            scale=(0.045, 0.21, 0.34),
            color=color.rgb32(74, 82, 79),
            name=f"{door_id}_viewing_window_frame",
        )
        Entity(
            parent=door,
            model="cube",
            position=(window_side * 1.08, 0.21, 0),
            scale=(0.05, 0.16, 0.26),
            color=color.rgb32(61, 82, 82),
            name=f"{door_id}_viewing_window",
        )
        sign_x = corridor_x + (0.18 if side == "left" else -0.18)
        self._sign((sign_x, 3.45, z - 1.65), label, facing=side)
        service_door_id = "hidden_passage" if door_id == "patient_02" else f"{door_id}_service"
        service_name = "ward_wall_panel" if door_id == "patient_02" else service_door_id
        service_door = make_door(
            service_name,
            (outer_x, 1.65, z),
            (0.22, 3.3, 2.5),
            locked_by=locked_by,
        )
        if door_id == "patient_02":
            service_door.color = color.rgb32(83, 91, 89)
            Entity(
                parent=service_door,
                model="cube",
                position=(0.18, 0, 0.38),
                scale=(0.05, 0.2, 0.04),
                color=color.rgb32(132, 127, 107),
                name="concealed_panel_handle",
            )
        self.doors[service_door_id] = service_door
        service_frame_x = outer_x + (-0.18 if side == "left" else 0.18)
        for frame_z in (z - 1.34, z + 1.34):
            _box((service_frame_x, 1.65, frame_z), (0.08, 3.35, 0.12), TRIM,
                 name=f"{service_door_id}_jamb")
        _box((service_frame_x, 3.32, z), (0.08, 0.14, 2.8), TRIM,
             name=f"{service_door_id}_header")
        self._finish_room_surfaces(
            x,
            z,
            width,
            depth,
            outer_x,
            side,
            service_door=True,
        )

    def _sign(self, position, label: str, *, facing: str) -> None:
        yaw = {"left": -90, "right": 90, "south": 180, "north": 0}[facing]
        label = label.replace("  /  ", "\n")
        longest = max(len(line) for line in label.split("\n"))
        sideways = facing in ("left", "right")
        size = (0.06, 0.62, 2.5) if sideways else (2.5, 0.62, 0.06)
        _box(position, size, color.rgb32(22, 48, 42), name="room_sign")
        offset = {-90: (0.05, 0, 0), 90: (-0.05, 0, 0), 180: (0, 0, 0.05), 0: (0, 0, -0.05)}[yaw]
        Text(
            parent=scene,  # Text defaults to the screen layer, which left signs blank
            text=label,
            origin=(0, 0),
            position=Vec3(*position) + Vec3(*offset),
            rotation_y=yaw,
            scale=min(7, 2.2 / (0.0125 * longest)),
            color=color.rgb32(150, 176, 160),
        )

    def _annex_room(
        self,
        label: str,
        x: float,
        z: float,
        door_id: str,
        locked_by: str | None,
        furnishing: str,
    ) -> None:
        width, depth, height = 14, 9, 4.4
        inner_x = x - width / 2
        outer_x = x + width / 2
        _box((x, -0.2, z), (width, 0.4, depth), FLOOR, collider="box",
             name=f"{door_id}_floor", texture=self.textures.tile, texture_scale=(7, 5))
        _box((x, height + 0.1, z), (width, 0.3, depth), CEILING,
             name=f"{door_id}_ceiling", texture=self.textures.ceiling, texture_scale=(6, 4))
        for wall_z, wall_name in (
            (z - depth / 2, "back"),
            (z + depth / 2, "front"),
        ):
            _box((x, height / 2, wall_z), (width, height, 0.3), WALL,
                 collider="box", name=f"{door_id}_{wall_name}_wall",
                 texture=self.textures.plaster, texture_scale=(6, 3))
        _box((outer_x + 0.15, height / 2, z), (0.3, height, depth), WALL,
             collider="box", name=f"{door_id}_outer_wall",
             texture=self.textures.plaster, texture_scale=(4, 3))
        door = make_door(
            door_id,
            (inner_x, 1.65, z),
            (0.22, 3.3, 2.5),
            locked_by=locked_by,
        )
        self.doors[door_id] = door
        frame_x = inner_x - 0.18
        for frame_z in (z - 1.34, z + 1.34):
            _box((frame_x, 1.65, frame_z), (0.08, 3.35, 0.12), TRIM,
                 name=f"{door_id}_jamb")
        _box((frame_x, 3.32, z), (0.08, 0.14, 2.8), TRIM,
             name=f"{door_id}_header")
        self._sign((frame_x, 3.45, z - 1.65), label, facing="left")

        if furnishing == "pharmacy":
            self._desk(x + 4, z + 2.2, width=4.2)
            self._filing_shelf(x + 4.3, z - 2.1)
            self._filing_shelf(x + 5.7, z + 1.8)
            for index in range(3):
                self._bottle(x + 2.6 + index * 0.9, 1.0, z + 2.2,
                             color.rgb32(86, 116, 105))
        elif furnishing == "administration":
            self._desk(x + 3.2, z + 2.1, width=4.4)
            self._monitor((x + 3.2, 1.38, z + 2.1))
            self._filing_shelf(x + 5.8, z - 2)
            self._chair(x + 2.2, z + 3.2)
        elif furnishing == "examination":
            self._bed(x + 4.8, z + 0.7)
            self._bedside_table(x + 1.8, z - 2.5)
            self._monitor((x + 1.8, 1.35, z - 2.5))
            _box((x + 2.5, 1.45, z + 3.45), (0.1, 2.7, 2.4),
                 color.rgb32(74, 91, 88), name="examination_privacy_screen")
        else:
            self._desk(x + 3.8, z + 2, width=4.5)
            self._medical_stand(x + 4.8, z - 2.2)
            self._cabinet(x + 2, z - 2.5)
            _box((x + 5.5, 1.05, z + 2), (1.1, 0.72, 0.8),
                 color.rgb32(48, 67, 70), collider="box",
                 name="restricted_specimen_case")
        self._wall_poster((outer_x - 0.16, 2.25, z), label, "AUTHORIZED STAFF ONLY", -90)
        self._finish_room_surfaces(x, z, width, depth, outer_x, "right")
        self._dress_room(furnishing, x, z)

    def _finish_room_surfaces(
        self,
        x: float,
        z: float,
        width: float,
        depth: float,
        outer_x: float,
        side: str,
        *,
        service_door: bool = False,
    ) -> None:
        """Layer protective wall panels, handrails, and ceiling grid into each room."""
        panel = color.rgb32(75, 88, 83)
        for wall_z in (z - depth / 2, z + depth / 2):
            inside_z = wall_z + (0.19 if wall_z < z else -0.19)
            _box(
                (x, 0.78, inside_z),
                (width - 0.38, 1.38, 0.035),
                panel,
                name="aged_clinical_wainscot",
                texture=self.textures.plaster,
                texture_scale=(5, 1),
            )
            rail_z = inside_z + (0.04 if wall_z < z else -0.04)
            _box(
                (x, 1.5, rail_z),
                (width - 0.42, 0.11, 0.07),
                color.rgb32(105, 113, 104),
                name="worn_wall_guard_rail",
                texture=self.textures.metal,
                texture_scale=(4, 1),
            )
            _box(
                (x, 0.13, rail_z),
                (width - 0.42, 0.22, 0.07),
                color.rgb32(56, 66, 64),
                name="scuffed_room_baseboard",
                texture=self.textures.metal,
                texture_scale=(4, 1),
            )

        inside_x = outer_x + (0.19 if side == "left" else -0.19)
        segments = (
            ((z - depth / 2, z - 1.55), (z + 1.55, z + depth / 2))
            if service_door
            else ((z - depth / 2, z + depth / 2),)
        )
        for start, end in segments:
            segment_depth = end - start
            if segment_depth <= 0:
                continue
            segment_z = (start + end) / 2
            _box(
                (inside_x, 0.78, segment_z),
                (0.035, 1.38, segment_depth),
                panel,
                name="aged_clinical_wainscot",
                texture=self.textures.plaster,
                texture_scale=(1, 2),
            )
            rail_x = inside_x + (0.04 if side == "left" else -0.04)
            for y, height, rail_height in (
                (1.5, 0.11, 0.07),
                (0.13, 0.22, 0.07),
            ):
                _box(
                    (rail_x, y, segment_z),
                    (rail_height, height, segment_depth - 0.08),
                    color.rgb32(105, 113, 104) if y > 1 else color.rgb32(56, 66, 64),
                    name="worn_room_wall_rail",
                    texture=self.textures.metal,
                    texture_scale=(1, 2),
                )

        for offset_x in (-width / 3, 0, width / 3):
            _box(
                (x + offset_x, 4.26, z),
                (0.045, 0.065, depth - 0.12),
                color.rgb32(55, 64, 64),
                name="suspended_ceiling_grid",
                texture=self.textures.metal,
                texture_scale=(1, 2),
            )
        for offset_z in (-depth / 3, depth / 3):
            _box(
                (x, 4.26, z + offset_z),
                (width - 0.12, 0.065, 0.045),
                color.rgb32(55, 64, 64),
                name="suspended_ceiling_grid",
                texture=self.textures.metal,
                texture_scale=(2, 1),
            )

    def _dress_room(self, style: str, x: float, z: float) -> None:
        if style in ("patient", "icu", "examination"):
            self._iv_stand(x + 3.6, z - 2.6)
            curtain = _box(
                (x + 3.1, 2.05, z + 0.55),
                (0.035, 2.55, 2.45),
                color.rgb32(78, 103, 99),
                name="neglected_privacy_curtain",
                texture=self.textures.upholstery,
                texture_scale=(1, 2),
            )
            curtain.rotation_y = -4
            _box(
                (x + 3.1, 3.38, z + 0.55),
                (0.06, 0.06, 2.8),
                color.rgb32(66, 76, 75),
                name="privacy_curtain_track",
                texture=self.textures.metal,
            )
        elif style == "nurses":
            self._wall_sink(x + 4.7, z - 3.65)
            self._clip_board(x - 3.9, 2.25, z - 3.9)
        elif style == "laboratory":
            self._wall_sink(x + 4.7, z - 3.65)
            for offset in (-1, 0, 1):
                self._bottle(
                    x + 1.3 + offset * 0.62,
                    1.08,
                    z + 1.2,
                    color.rgb32(73 + offset * 5, 111, 107),
                )
        elif style == "operating":
            self._operating_light(x, z)
            self._wall_sink(x + 4.8, z - 3.6)
        elif style == "security":
            self._clip_board(x - 3.4, 2.1, z - 3.75)
            self._loose_cable((x + 4.9, 2.9, z + 1.9), length=1.2)
        elif style == "storage":
            self._open_supply_crate(x + 4.2, z - 2.6)
        elif style == "pharmacy":
            self._wall_sink(x + 5.7, z - 3.7)
            self._open_supply_crate(x + 5.5, z + 2.7)
        elif style == "administration":
            self._clip_board(x + 5.7, 2.3, z - 3.7)
            self._open_supply_crate(x + 1.4, z + 1.7)
        elif style == "restricted":
            self._iv_stand(x + 5.8, z - 2.7)
            self._loose_cable((x + 5.2, 2.7, z - 1.3), length=0.8)

        paper = _box(
            (x + 0.25, 0.91, z - 1.7),
            (0.47, 0.016, 0.32),
            color.rgb32(150, 144, 123),
            name="room_abandoned_form",
            texture=self.textures.paper,
        )
        paper.rotation_y = (int(abs(x * 13 + z * 7)) % 29) - 14

    def _iv_stand(self, x: float, z: float) -> None:
        steel = color.rgb32(111, 119, 114)
        _box((x, 1.04, z), (0.045, 1.95, 0.045), steel, name="iv_pole",
             texture=self.textures.metal)
        _box((x, 1.94, z), (0.46, 0.045, 0.045), steel, name="iv_hook_arm",
             texture=self.textures.metal)
        for side in (-1, 1):
            _box((x + side * 0.2, 1.9, z), (0.035, 0.12, 0.035), steel,
                 name="iv_hook", texture=self.textures.metal)
        _box((x, 0.12, z), (0.54, 0.06, 0.54), steel, name="iv_stand_base",
             texture=self.textures.metal)
        _box((x - 0.02, 1.55, z - 0.11), (0.19, 0.36, 0.13),
             color.rgb32(108, 133, 126), name="cloudy_iv_bag",
             texture=self.textures.upholstery)
        for offset in (-0.2, 0.2):
            _box((x + offset, 0.065, z), (0.09, 0.1, 0.12), color.rgb32(31, 37, 39),
                 name="iv_stand_caster")

    def _wall_sink(self, x: float, z: float) -> None:
        _box((x, 1.28, z), (1.28, 0.16, 0.78), color.rgb32(115, 126, 122),
             name="stainless_clinical_sink", texture=self.textures.metal,
             texture_scale=(2, 1))
        _box((x, 1.36, z + 0.03), (0.84, 0.045, 0.45),
             color.rgb32(49, 58, 57), name="sink_basin")
        _box((x, 1.56, z - 0.25), (0.06, 0.34, 0.06),
             color.rgb32(101, 111, 107), name="sink_faucet")
        _box((x, 1.72, z - 0.13), (0.06, 0.06, 0.22),
             color.rgb32(101, 111, 107), name="sink_faucet_spout")
        _box((x, 0.65, z + 0.05), (0.1, 1.15, 0.1),
             color.rgb32(61, 72, 72), name="exposed_sink_pipe")

    def _clip_board(self, x: float, y: float, z: float) -> None:
        _box((x, y, z), (0.76, 0.96, 0.08), color.rgb32(88, 78, 62),
             name="wall_clipboard", texture=self.textures.metal)
        _box((x, y, z + 0.055), (0.63, 0.8, 0.018),
             color.rgb32(173, 164, 137), name="clipboard_patient_chart",
             texture=self.textures.paper)
        _box((x, y + 0.34, z + 0.07), (0.15, 0.055, 0.02),
             color.rgb32(73, 80, 76), name="clipboard_clip")
        for row in range(5):
            _box(
                (x - 0.1, y + 0.18 - row * 0.105, z + 0.07),
                (0.32 + (row % 2) * 0.11, 0.012, 0.008),
                color.rgb32(90, 91, 79),
                name="clipboard_handwritten_line",
            )

    def _operating_light(self, x: float, z: float) -> None:
        _box((x, 3.83, z), (0.16, 0.72, 0.16), color.rgb32(53, 63, 63),
             name="surgical_light_drop")
        _box((x, 3.45, z), (1.38, 0.15, 1.12), color.rgb32(73, 85, 83),
             name="surgical_light_housing", texture=self.textures.metal)
        for offset_x, offset_z in (
            (0, 0),
            (-0.37, -0.28),
            (0.37, -0.28),
            (-0.37, 0.28),
            (0.37, 0.28),
        ):
            Entity(
                model="sphere",
                position=(x + offset_x, 3.35, z + offset_z),
                scale=(0.16, 0.045, 0.16),
                color=color.rgb32(181, 193, 177),
                name="surgical_light_bulb",
            )

    def _loose_cable(self, position, *, length: float) -> None:
        x, y, z = position
        for index in range(4):
            segment = _box(
                (x + index * 0.08, y - index * 0.16, z + index * 0.035),
                (0.035, length / 4, 0.035),
                color.rgb32(28, 32, 32),
                name="hanging_exposed_wire",
            )
            segment.rotation_z = (-1 if index % 2 else 1) * (8 + index * 5)

    def _open_supply_crate(self, x: float, z: float) -> None:
        crate_color = color.rgb32(76, 81, 72)
        _box((x, 0.34, z), (0.92, 0.12, 0.72), crate_color,
             name="open_medical_supply_crate", texture=self.textures.metal)
        for side in (-1, 1):
            _box((x + side * 0.42, 0.58, z), (0.08, 0.42, 0.72),
                 crate_color, name="crate_side", texture=self.textures.metal)
        for side in (-1, 1):
            _box((x, 0.58, z + side * 0.32), (0.84, 0.42, 0.08),
                 crate_color, name="crate_end", texture=self.textures.metal)
        lid = _box((x + 0.44, 0.82, z + 0.22), (0.92, 0.08, 0.72),
                   color.rgb32(94, 90, 71), name="dislodged_crate_lid",
                   texture=self.textures.metal)
        lid.rotation_z = 24
        for index, tint in enumerate((
            color.rgb32(107, 129, 116),
            color.rgb32(126, 119, 92),
            color.rgb32(83, 108, 112),
        )):
            self._bottle(x - 0.2 + index * 0.2, 0.65, z, tint)

    def _wardrobe(self, spot_id: str, x: float, z: float) -> None:
        shell = color.rgb32(62, 71, 73)
        _box((x, 1.4, z + 0.34), (1.42, 2.8, 0.12), shell,
             collider="box", name=f"{spot_id}_back")
        for side in (-1, 1):
            _box((x + side * 0.66, 1.4, z), (0.12, 2.8, 0.8), shell,
                 collider="box", name=f"{spot_id}_side")
        _box((x, 2.78, z), (1.42, 0.12, 0.8), shell,
             collider="box", name=f"{spot_id}_top")
        _box((x, 0.08, z), (1.42, 0.16, 0.8), shell,
             collider="box", name=f"{spot_id}_base")
        panel = make_interactable(
            f"wardrobe_{spot_id}",
            (x, 1.4, z - 0.39),
            (1.26, 2.62, 0.08),
            color.rgb32(75, 82, 79),
            "hiding_spot",
            collider="box",
            hide_id=spot_id,
            hide_position=(x, 0, z + 0.03),
            exit_position=(x, 0, z - 1.35),
            hidden_yaw=180,
            is_open=False,
        )
        self.hiding_spots[spot_id] = panel
        _box((x - 0.42, 1.42, z - 0.455), (0.035, 2.3, 0.025),
             color.rgb32(43, 50, 49), name=f"{spot_id}_door_seam")
        _box((x + 0.48, 1.45, z - 0.47), (0.045, 0.32, 0.04),
             color.rgb32(139, 128, 98), name=f"{spot_id}_handle")

    def _reception_furniture(self) -> None:
        _box((-4, 0.62, -27), (5.4, 1.2, 1.25), color.rgb32(71, 83, 86),
             collider="box", name="reception_counter")
        _box((-4, 1.27, -27), (5.5, 0.12, 1.35), color.rgb32(105, 113, 110),
             name="reception_counter_top")
        self._monitor((-4, 1.42, -27.15))
        for x in (1.2, 4.2):
            self._chair(x, -28.5)
        _box((4, 0.56, -26), (2.1, 1.1, 0.85), color.rgb32(70, 78, 80),
             collider="box", name="waiting_bench")
        _box((0, 3.65, -23.2), (5.6, 0.12, 0.5), color.rgb32(39, 57, 63),
             name="reception_sign")
        Text(text="ST. AGNES  /  RECEPTION", position=(-2.0, 3.7, -23.0),
             scale=1.2, color=color.rgb32(165, 190, 192), billboard=True)

    def _furnish_room(self, style: str, x: float, z: float) -> None:
        if style in ("patient", "icu"):
            self._bed(x + (-1 if x < 0 else 1), z + 0.5)
            self._bedside_table(x + (2 if x < 0 else -2), z - 1.7)
            self._cabinet(x + (4.2 if x < 0 else -4.2), z + 2.3)
            self._monitor((x + (2 if x < 0 else -2), 1.35, z - 1.7))
            if style == "icu":
                self._medical_stand(x + 3, z - 2)
                self._medical_stand(x - 3, z + 3)
            else:
                self._chair(x + 3, z - 3)
        elif style == "nurses":
            self._desk(x + 1.4, z - 1.7)
            self._monitor((x + 1.4, 1.25, z - 1.7))
            self._filing_shelf(x - 3.7, z + 2)
            self._chair(x - 0.7, z - 2.8)
            _box((x - 3.7, 0.45, z - 2), (1.1, 0.9, 0.8), color.rgb32(90, 93, 85),
                 collider="box", name="linen_cart")
        elif style == "laboratory":
            self._desk(x - 1.2, z + 1.2, width=5)
            for index in range(3):
                self._bottle(x - 2.7 + index * 1.3, 1.0, z + 1.2,
                             color.rgb32(67, 121, 127))
            self._filing_shelf(x + 4, z - 2)
            self._medical_stand(x - 3.6, z - 2)
            _box((x + 0.6, 1.55, z - 2.5), (2.1, 0.2, 1.1), color.rgb32(43, 61, 66),
                 collider="box", name="specimen_tray")
        elif style == "operating":
            _box((x, 0.7, z), (2.5, 0.45, 4), METAL, collider="box", name="operating_table")
            _box((x, 1.02, z), (2.1, 0.18, 3.3), LINEN, name="operating_pad")
            _box((x, 3.15, z), (1.7, 0.18, 1.7), color.rgb32(121, 145, 151),
                 name="surgical_light")
            self._medical_stand(x - 3.5, z - 2)
            self._medical_stand(x + 3.5, z + 2)
            self._cabinet(x - 4.1, z + 2)
        elif style == "security":
            self._desk(x - 0.7, z + 1.8, width=5)
            for monitor_index in range(3):
                self._monitor((x - 2.2 + monitor_index * 1.5, 1.42, z + 1.8))
            self._filing_shelf(x + 4, z - 2.2)
            self._chair(x - 0.6, z - 0.1)
            _box((x - 3.5, 1.8, z - 3.1), (3.5, 1.4, 0.12), color.rgb32(28, 43, 48),
                 name="surveillance_screen")
        elif style == "storage":
            self._filing_shelf(x - 3.4, z - 1.8)
            self._filing_shelf(x + 3.5, z + 1.7)
            for offset in (-1.6, 0, 1.6):
                _box((x + offset, 0.48, z + 2), (1.1, 0.95, 0.9),
                     color.rgb32(84, 91, 89), collider="box", name="storage_crate")

    def _bed(self, x: float, z: float) -> None:
        _box(
            (x, 0.52, z),
            (2.3, 0.25, 4.1),
            METAL,
            collider="box",
            name="hospital_bed_frame",
            texture=self.textures.metal,
            texture_scale=(2, 4),
        )
        _box(
            (x, 0.73, z),
            (2.15, 0.22, 3.9),
            LINEN,
            name="yellowed_bed_mattress",
            texture=self.textures.upholstery,
            texture_scale=(2, 4),
        )
        _box(
            (x, 0.88, z - 1.35),
            (1.7, 0.14, 1),
            color.rgb32(105, 119, 115),
            name="rumpled_stained_blanket",
            texture=self.textures.upholstery,
            texture_scale=(2, 2),
        )
        _box(
            (x, 0.9, z + 1.45),
            (1.2, 0.15, 0.68),
            color.rgb32(183, 184, 170),
            name="flattened_hospital_pillow",
            texture=self.textures.upholstery,
        )
        for px in (x - 0.92, x + 0.92):
            for pz in (z - 1.7, z + 1.7):
                _box((px, 0.25, pz), (0.14, 0.5, 0.14), METAL,
                     collider="box", name="bed_leg", texture=self.textures.metal)
                Entity(
                    model="sphere",
                    position=(px, 0.12, pz),
                    scale=(0.16, 0.16, 0.16),
                    color=color.rgb32(33, 40, 40),
                    name="bed_caster",
                )
        for side in (-1, 1):
            for pz in (z - 1.15, z + 1.15):
                _box((x + side * 1.03, 0.97, pz), (0.07, 0.62, 0.07),
                     METAL, name="bed_rail_post", texture=self.textures.metal)
            rail = _box(
                (x + side * 1.03, 1.26, z),
                (0.075, 0.08, 2.36),
                color.rgb32(100, 109, 106),
                name="bent_bed_guard_rail",
                texture=self.textures.metal,
                texture_scale=(1, 3),
            )
            if side == 1:
                rail.rotation_x = 2
        _box(
            (x, 1.35, z + 2.12),
            (2.3, 1.2, 0.14),
            METAL,
            collider="box",
            name="scuffed_bed_headboard",
            texture=self.textures.metal,
        )

    def _bedside_table(self, x: float, z: float) -> None:
        _box((x, 0.62, z), (1.1, 1.2, 0.9), color.rgb32(85, 96, 98),
             collider="box", name="bedside_cabinet")
        _box((x, 1.25, z), (1.2, 0.12, 1), TRIM, name="bedside_top")
        for y in (0.48, 0.82):
            _box((x, y, z - 0.47), (0.55, 0.06, 0.035), color.rgb32(34, 43, 46),
                 name="drawer_handle")

    def _cabinet(self, x: float, z: float) -> None:
        _box((x, 1.25, z), (1.2, 2.5, 0.9), color.rgb32(73, 87, 93),
             collider="box", name="medical_cabinet", texture=self.textures.metal)
        _box((x, 1.25, z - 0.48), (0.035, 2.25, 0.04), color.rgb32(35, 48, 53),
             name="cabinet_seam")
        for y in (0.62, 1.25, 1.88):
            _box((x, y, z - 0.53), (0.15, 0.045, 0.04), TRIM, name="cabinet_handle")
        _box((x + 0.38, 1.25, z - 0.51), (0.38, 2.22, 0.025),
             color.rgb32(91, 102, 99), name="dented_cabinet_door",
             texture=self.textures.metal)
        _box((x + 0.42, 2.12, z - 0.535), (0.18, 0.045, 0.025),
             color.rgb32(44, 52, 51), name="cabinet_vent")

    def _desk(self, x: float, z: float, *, width: float = 3.4) -> None:
        _box((x, 0.82, z), (width, 0.14, 1.4), color.rgb32(83, 94, 95),
             collider="box", name="worn_clinical_workbench",
             texture=self.textures.metal, texture_scale=(3, 2))
        for px in (x - width / 2 + 0.12, x + width / 2 - 0.12):
            _box((px, 0.4, z), (0.14, 0.8, 1.25), METAL,
                 collider="box", name="desk_leg", texture=self.textures.metal)
        _box((x - width * 0.28, 0.52, z - 0.72), (width * 0.26, 0.4, 0.52),
             color.rgb32(58, 68, 66), name="desk_drawer_pedestal",
             texture=self.textures.metal)
        _box((x - width * 0.28, 0.64, z - 1.0), (width * 0.21, 0.045, 0.035),
             color.rgb32(114, 117, 105), name="desk_drawer_handle")

    def _monitor(self, position) -> None:
        _box(position, (0.95, 0.68, 0.16), color.rgb32(31, 45, 52),
             collider="box", name="medical_monitor",
             texture=self.textures.metal)
        screen_z = position[2] - 0.09
        _box((position[0], position[1], screen_z),
             (0.78, 0.48, 0.025), color.rgb32(26, 43, 43), name="failing_monitor_screen")
        for row in range(5):
            _box(
                (position[0] - 0.08 + (row % 2) * 0.16,
                 position[1] - 0.13 + row * 0.058, screen_z - 0.014),
                (0.39 + (row % 3) * 0.08, 0.009, 0.008),
                color.rgb32(68, 100, 93),
                name="broken_monitor_signal_trace",
            )
        _box((position[0] + 0.13, position[1] - 0.06, screen_z - 0.018),
             (0.012, 0.3, 0.008), color.rgb32(9, 16, 17),
             name="cracked_monitor_glass")
        _box((position[0] + 0.16, position[1] + 0.12, screen_z - 0.02),
             (0.16, 0.018, 0.008), color.rgb32(10, 18, 19),
             name="monitor_signal_glitch")
        _box(
            (position[0] + 0.3, position[1] + 0.16, screen_z - 0.016),
            (0.045, 0.045, 0.01),
            color.rgb32(126, 48, 41),
            name="monitor_recording_light",
        )
        _box((position[0], position[1] - 0.48, position[2]),
             (0.12, 0.3, 0.13), METAL, name="monitor_stand",
             texture=self.textures.metal)

    def _chair(self, x: float, z: float) -> None:
        _box((x, 0.55, z), (0.85, 0.15, 0.8), color.rgb32(57, 68, 72),
             collider="box", name="worn_vinyl_chair_seat",
             texture=self.textures.upholstery)
        _box((x, 1.15, z + 0.34), (0.85, 1.1, 0.14), color.rgb32(57, 68, 72),
             collider="box", name="worn_vinyl_chair_back",
             texture=self.textures.upholstery)
        _box((x, 0.28, z), (0.12, 0.55, 0.12), METAL, name="chair_pedestal",
             texture=self.textures.metal)

    def _filing_shelf(self, x: float, z: float) -> None:
        _box((x, 1.65, z), (1.35, 3.3, 0.65), color.rgb32(70, 81, 86),
             collider="box", name="storage_shelf")
        for y in (0.5, 1.4, 2.3, 3.1):
            _box((x, y, z - 0.36), (1.28, 0.08, 0.08), TRIM, name="shelf_edge")
        for offset, tint in ((-0.35, color.rgb32(118, 98, 76)), (0.1, color.rgb32(76, 105, 112))):
            _box((x + offset, 0.88, z - 0.42), (0.36, 0.62, 0.12), tint,
                 name="file_box")

    def _medical_stand(self, x: float, z: float) -> None:
        _box((x, 1.05, z), (0.62, 0.8, 0.62), color.rgb32(109, 125, 126),
             collider="box", name="medical_equipment", texture=self.textures.metal)
        _box((x, 1.5, z), (0.7, 0.12, 0.7), METAL, name="equipment_top",
             texture=self.textures.metal)
        _box((x, 0.28, z), (0.09, 0.58, 0.09), METAL, name="equipment_stand",
             texture=self.textures.metal)
        _box((x, 0.1, z), (0.55, 0.08, 0.55), METAL, name="equipment_base",
             texture=self.textures.metal)

    def _bottle(self, x: float, y: float, z: float, tint) -> None:
        Entity(model="sphere", position=(x, y, z), scale=(0.2, 0.38, 0.2),
               color=tint, collider="box", name="specimen_bottle")

    def _build_story_objects(self) -> None:
        self.items["security_clue"] = self._story_document(
            "reception_incident_report", (-2.7, 1.35, -27.15),
            item_id="security_clue", title="Shift Incident Report",
            description="A hand-written security code is circled in the margin.",
            category="SECURITY",
            date="14 OCTOBER 1998  /  02:13",
            author="Officer Elias Hale",
            document_type="security",
            connection=(
                "The circled 1947 code opens the security office, where the research "
                "note and camera reports are kept."
            ),
            document_text=(
                "NIGHT SHIFT INCIDENT REPORT 7-C\n\n"
                "At 02:13, camera 04 recorded movement in the east corridor during a complete "
                "power loss. The guard station was empty, yet the camera microphone captured "
                "Hale's name spoken from the sealed ward. Dr. Vale ordered the tape removed "
                "before the morning inspection.\n\n"
                "Security keypad: 1947. Do not post the code where the staff can see it."
            ),
            tint=color.rgb32(152, 146, 126),
        )
        self.items["security_clue"].rotation_y = -8
        self.items["battery_reception"] = self._battery_cells(
            "battery_reception", (-1.9, 1.4, -27.15)
        )
        self.items["battery_nurses"] = self._battery_cells(
            "battery_nurses", (12.35, 0.98, -15.7)
        )
        self.items["battery_storage"] = self._battery_cells(
            "battery_storage", (-14.5, 0.08, 25.1)
        )
        self.items["battery_sublevel"] = self._battery_cells(
            "battery_sublevel", (5, -2.03, 51)
        )
        self.items["patient_file"] = self._story_document(
            "patient_07_file", (-8, 1.36, -15.7),
            item_id="patient_file", title="Patient Record 017",
            description="A clinical chart connects Patient 07's memory gaps to the night recordings.",
            category="MEDICAL",
            date="28 OCTOBER 1998",
            author="Dr. Mireya Sato  /  Neurology",
            document_type="medical",
            connection=(
                "The patient's memory gaps and extra footsteps are echoed by the "
                "recordings and the camera-04 photograph."
            ),
            document_text=(
                "INPATIENT OBSERVATION  /  FILE 017\n"
                "SUBJECT: PATIENT 07     STATUS: RESTRICTED\n\n"
                "The patient cannot recall arriving at St. Agnes, but sketches the west corridor "
                "without prompting. During playback of the ward recording, the patient answers "
                "questions before they are asked. A second set of footsteps appears on every "
                "tape, including sessions in which the patient is alone.\n\n"
                "Dr. Vale has requested that the subject's legal name be removed from the chart."
            ),
            tint=color.rgb32(173, 169, 149),
        )
        self.items["research_note"] = self._story_document(
            "research_note", (10.7, 0.99, -0.8),
            item_id="research_note", title="Lantern Research Note 12",
            description="A technical note describes the recall trials and gives the power sequence.",
            category="RESEARCH",
            date="19 OCTOBER 1998",
            author="Dr. Adrian Vale  /  Project Lantern",
            document_type="research",
            connection=(
                "Supplies the NORTH → WEST → EAST sequence that restores power "
                "and enables access to the restricted wing."
            ),
            document_text=(
                "PHASE-LOCK TRIALS  /  INTERNAL COPY\n\n"
                "The acoustic stimulus is intended to retrieve a suppressed memory, not create "
                "one. In four subjects, the response continued after the tone stopped. Staff "
                "reported hearing their own voices from the empty observation room. Do not run "
                "another trial without auxiliary power and a second observer.\n\n"
                "AUXILIARY SWITCHES: NORTH first, WEST second, EAST last."
            ),
            tint=color.rgb32(164, 170, 160),
        )
        self.items["patient_letter"] = self._story_document(
            "nurse_letter", (-8, 1.36, -3.7),
            item_id="patient_letter", title="Mara's Unsent Letter",
            description="A nurse's private letter explains why the ward was kept quiet.",
            category="PERSONAL",
            date="31 OCTOBER 1998",
            author="Mara Venn  /  Night Nurse",
            document_type="personal",
            connection=(
                "Mara explains why evidence was hidden and warns that the hospital "
                "is taking patients below."
            ),
            document_text=(
                "Lena,\n\n"
                "They say Lantern will give the hospital a way to take pain out of memory. "
                "The board needs the contract money; Vale needs a result before winter. But they "
                "have stopped asking the patients what they hear. After each session, the staff "
                "describe the same footsteps in the hall, always one more than the people present.\n\n"
                "I am leaving the copies where someone outside this wing can find them. If I come "
                "back for my coat, do not let them take me downstairs."
            ),
            tint=color.rgb32(184, 170, 139),
        )
        self.items["ward_photograph"] = self._story_document(
            "ward_photograph", (-11, 0.91, -1.4),
            item_id="ward_photograph", title="Observation Room Photograph",
            description="A faded exposure shows one patient and a second shadow in the glass.",
            category="PHOTOGRAPH",
            date="02 NOVEMBER 1998  /  02:13",
            author="Security Camera 04",
            document_type="photograph",
            connection=(
                "The second reflection supports the patient record and security "
                "reports: something appears only in recordings and glass."
            ),
            document_text=(
                "The camera index lists a single occupant in Observation Room 04. "
                "A second silhouette appears in the dark glass behind Patient 07. "
                "The incident report says the room was locked from the outside."
            ),
            tint=color.rgb32(137, 142, 137),
        )
        self.items["security_log"] = self._story_document(
            "security_log", (8.1, 0.99, 22.6),
            item_id="security_log", title="Security Log 14-B",
            description="The night watchman's final report references a missing camera frame.",
            category="SECURITY",
            date="03 NOVEMBER 1998  /  02:13",
            author="Officer Elias Hale",
            document_type="security",
            connection=(
                "Confirms the camera-04 figure and points toward the powered "
                "sublevel and its missing footage."
            ),
            document_text=(
                "CAMERA 04  /  INCIDENT 14-B\n\n"
                "The monitor showed an empty corridor, but the glass in Room 04 reflected a "
                "figure standing behind the camera operator. I checked the room; it was locked "
                "and empty. The same voice used my name from the speaker after I disconnected it.\n\n"
                "Dr. Vale requested the reel. I have kept this copy. If the power fails again, "
                "do not go below the operating theatre alone."
            ),
            tint=color.rgb32(149, 155, 153),
        )
        self.items["recording_07"] = self._recording_pickup(
            "voice_recorder_07", (10.3, 0.98, 23.1)
        )
        self.items["staff_key"] = make_pickup(
            "staff_key", (10.9, 0.96, 24.1),
            item_id="staff_key", title="ICU Staff Key",
            description="A brass key marked ICU.",
            tint=color.rgb32(189, 148, 65),
        )
        self.items["lab_access_card"] = make_pickup(
            "lab_access_card", (-9.2, 1.05, 10.0),
            item_id="lab_access_card", title="Sublevel Access Card",
            description="A black access card stamped SUBLEVEL.",
            tint=color.rgb32(67, 134, 151),
        )
        self.items["final_code_clue"] = self._story_document(
            "procedure_sheet", (32.8, 0.99, 24.0),
            item_id="final_code_clue", title="Procedure Sheet 7319",
            description="A torn authorization sheet exposes the final sublevel override.",
            category="RESEARCH",
            date="04 NOVEMBER 1998",
            author="Dr. Adrian Vale  /  Director",
            document_type="research",
            connection=(
                "The 7319 override opens the sublevel; its containment warning "
                "foreshadows the final experiment log."
            ),
            document_text=(
                "PROJECT LANTERN  /  OVERRIDE AUTHORIZATION\n"
                "SUBJECT 07     CLEARANCE: DIRECTOR ONLY\n\n"
                "Sublevel override: 7319.\n\n"
                "If the subject wakes during the recall cycle, terminate the recording and keep "
                "the east containment door closed. No further staff are to enter the chamber."
            ),
            tint=color.rgb32(177, 170, 147),
        )
        self.items["experiment_log"] = self._story_document(
            "experiment_log", (4.1, -2.09, 51.4),
            item_id="experiment_log", title="Project Lantern: Final Log",
            description="The last research entry explains the entity and Patient 07.",
            category="RESEARCH",
            date="05 NOVEMBER 1998  /  04:40",
            author="Dr. Adrian Vale  /  Director",
            document_type="research",
            connection=(
                "Confirms the presence is tied to the recall trials and reveals "
                "Patient 07 is the person reading the file."
            ),
            document_text=(
                "PROJECT LANTERN  /  TERMINAL TRANSCRIPT\n"
                "FINAL ENTRY  /  SUBJECT 07\n\n"
                "The figure is not an outside organism. Every patient described the same presence "
                "after exposure to the recall tones. It appears in reflections and on recordings, "
                "never in the room itself. The witnesses began sharing details they could not have "
                "heard from one another.\n\n"
                "Patient 07 remained conscious through the final trial and remembered the staff "
                "before the staff remembered themselves. Vale ordered the subject sedated, the name "
                "removed, and the discharge record falsified. If these notes have reached the "
                "subject, the missing memory was never the only thing taken."
            ),
            tint=color.rgb32(150, 159, 157),
        )
        self.panels["security_keypad"] = make_panel(
            "security_keypad", (3.38, 1.6, 22.6), "security_keypad"
        )
        self.panels["lab_keypad"] = make_panel(
            "lab_keypad", (1.95, 1.6, 32.6), "lab_keypad"
        )
        self.switches["north"] = make_switch("north_switch", (8.2, 1.55, -3.5), "north")
        self.switches["west"] = make_switch("west_switch", (8.2, 1.55, -2), "west")
        self.switches["east"] = make_switch("east_switch", (8.2, 1.55, -0.5), "east")
        self.panels["story_terminal"] = make_panel(
            "story_terminal", (1.4, -1.7, 53.2), "story_terminal"
        )

    def _story_document(
        self,
        name: str,
        position,
        *,
        item_id: str,
        title: str,
        description: str,
        category: str,
        date: str,
        author: str,
        document_type: str,
        document_text: str,
        connection: str,
        tint,
    ) -> Entity:
        item = make_pickup(
            name,
            position,
            item_id=item_id,
            title=title,
            description=description,
            document_text=document_text,
            tint=tint,
            scale=(0.68, 0.04, 0.48),
            document_category=category,
            document_date=date,
            document_author=author,
            document_type=document_type,
            connection=connection,
        )
        backing_color = (
            color.rgb32(92, 70, 53)
            if document_type == "personal"
            else color.rgb32(87, 77, 62)
        )
        Entity(
            parent=item,
            model="cube",
            position=(0, -0.7, 0),
            scale=(1.06, 0.5, 1.04),
            color=backing_color,
            name="document_folder",
        )
        if document_type == "photograph":
            Entity(
                parent=item,
                model="cube",
                position=(0, 0.62, 0),
                scale=(0.88, 0.12, 0.68),
                color=color.rgb32(47, 56, 57),
                name="photograph_exposure",
            )
            Entity(
                parent=item,
                model="sphere",
                position=(-0.08, 0.8, 0),
                scale=(0.24, 0.12, 0.58),
                color=color.rgb32(25, 32, 34),
                name="photograph_patient_silhouette",
            )
            Entity(
                parent=item,
                model="sphere",
                position=(0.17, 0.8, -0.14),
                scale=(0.14, 0.1, 0.32),
                color=color.rgb32(63, 67, 63),
                name="photograph_reflected_shadow",
            )
        else:
            Entity(
                parent=item,
                model="cube",
                position=(0, 0.56, 0),
                scale=(0.94, 0.12, 0.94),
                color=color.rgb32(196, 187, 163),
                name="document_sheet",
            )
            for row in range(3):
                Entity(
                    parent=item,
                    model="cube",
                    position=(-0.12, 0.78, -0.13 + row * 0.1),
                    scale=(0.56, 0.07, 0.018),
                    color=color.rgb32(97, 98, 87),
                    name="document_ink_line",
                )
            Entity(
                parent=item,
                model="cube",
                position=(0.37, 0.79, -0.25),
                scale=(0.2, 0.12, 0.18),
                color=color.rgb32(121, 59, 47),
                name="document_stamp",
            )
        return item

    def _recording_pickup(self, name: str, position) -> Entity:
        item = make_pickup(
            name,
            position,
            item_id="recording_07",
            title="Recorder  /  Patient 07",
            description="A recovered recorder. Its final minute plays on inspection and remains transcribed in the journal.",
            tint=color.rgb32(35, 41, 42),
            scale=(0.48, 0.16, 0.32),
            document_text=(
                "TRANSCRIPT  /  RECOVERED CASSETTE 07\n"
                "RECORDED 04 NOVEMBER 1998  /  02:13\n"
                "VOICE: NURSE MARA VENN\n\n"
                "[Background: the recall tone stops. A door latch moves.]\n\n"
                "MARA: There are two of us in the room. The meter says three heartbeats. "
                "Patient Seven, if you can hear this, do not answer the voice in the hall. "
                "It repeats what we say, but it is always a few seconds ahead.\n\n"
                "[Three knocks. A fourth is heard from inside the recorder.]\n\n"
                "MARA: The lights are going. I can see it behind the glass—"
            ),
            document_category="RECORDING",
            document_date="04 NOVEMBER 1998  /  02:13",
            document_author="Nurse Mara Venn  /  Cassette 07",
            document_type="recording",
            audio_clip="patient_recording",
            connection=(
                "Mara's warning corroborates her letter and describes how the "
                "presence imitates the people in the ward."
            ),
        )
        Entity(
            parent=item,
            model="cube",
            position=(0, 0.58, -0.05),
            scale=(0.6, 0.08, 0.35),
            color=color.rgb32(70, 104, 95),
            name="recorder_display",
        )
        Entity(
            parent=item,
            model="sphere",
            position=(0.38, 0.56, 0.27),
            scale=(0.12, 0.12, 0.12),
            color=color.rgb32(138, 54, 44),
            name="recorder_record_button",
        )
        return item

    def _battery_cells(self, item_id: str, position) -> Entity:
        pack = make_interactable(
            item_id,
            position,
            (0.34, 0.14, 0.18),
            color.rgb32(83, 88, 80),
            "pickup",
            collider="box",
            item_id=item_id,
            title="Emergency Cell Pack",
            description="A sealed pair of flashlight cells. Adds one spare charge.",
            document_text="",
            is_document=False,
        )
        for end in (-0.34, 0.34):
            Entity(
                parent=pack,
                model="cube",
                position=(end, 0, 0),
                scale=(0.12, 0.82, 0.94),
                color=color.rgb32(134, 126, 96),
            )
        return pack

    def _build_abandoned_details(self) -> None:
        for side, z, y, width, height in (
            (-1, -9, 1.6, 1.2, 0.75),
            (1, 6.5, 2.5, 0.85, 1.1),
            (-1, 17.9, 2.0, 0.75, 0.65),
        ):
            _box(
                (side * 3.836, y, z),
                (0.035, height, width),
                color.rgb32(66, 72, 70),
                name="water_damaged_wall",
            )
            _box(
                (side * 3.818, y - height * 0.3, z + width * 0.12),
                (0.012, height * 0.34, 0.025),
                color.rgb32(48, 55, 54),
                name="wall_crack",
            )

        self._wall_poster((-3.82, 2.15, -9), "PATIENT SAFETY", "KEEP THE WARD QUIET", 90)
        self._wall_poster((3.82, 2.15, 17), "RESTRICTED AREA", "STAFF ACCESS ONLY", -90)
        self._wall_poster((-2.55, 2.4, 27.58), "PROJECT LANTERN", "AUTHORIZED PERSONNEL", 180)

        self._notice_board((-11.78, 2.35, -27), rotation_y=90)
        self._overturned_chair((2.6, 0, -29))
        self._exposed_cables()
        self._abandoned_papers()
        self._open_filing_drawer()

        _box(
            (-2.2, 4.31, 8.5),
            (1.8, 0.04, 1.2),
            color.rgb32(24, 29, 32),
            name="broken_ceiling_opening",
        )
        _box(
            (-2.6, 4.22, 8.25),
            (1.05, 0.12, 0.68),
            color.rgb32(69, 76, 75),
            name="hanging_ceiling_panel",
        )
        for position, rotation in (
            ((2.7, 0.01, -29.4), -14),
            ((1.4, 0.01, -24.9), 21),
            ((-8.2, 0.01, -15.8), -8),
        ):
            paper = _box(
                position,
                (0.4, 0.018, 0.28),
                color.rgb32(143, 141, 125),
                name="scattered_patient_paper",
            )
            paper.rotation_y = rotation

        Entity(
            model="sphere",
            position=(13, 0.006, 12),
            scale=(1.1, 0.01, 0.42),
            color=color.rgb32(48, 37, 38),
            name="old_floor_stain",
        )
        Entity(
            model="sphere",
            position=(13.45, 0.008, 12.22),
            scale=(0.62, 0.012, 0.13),
            color=color.rgb32(37, 31, 31),
            name="dried_drag_mark",
        )
        self._wheelchair(-14.1, 24.5)

    def _build_architectural_wear(self) -> None:
        for side in (-1, 1):
            x = side * 21.78
            _box(
                (x, 1.12, 1.5),
                (0.07, 0.15, 53),
                color.rgb32(80, 91, 86),
                name="service_corridor_crash_rail",
                texture=self.textures.metal,
                texture_scale=(1, 18),
            )
            _box(
                (side * 20.9, 4.0, 1.5),
                (0.12, 0.12, 53),
                color.rgb32(72, 75, 67),
                name="exposed_utility_pipe",
                texture=self.textures.metal,
                texture_scale=(1, 16),
            )
            for z in (-20, -8, 4, 16, 28):
                _box(
                    (side * 20.9, 3.89, z),
                    (0.35, 0.045, 0.12),
                    color.rgb32(57, 63, 60),
                    name="pipe_support_bracket",
                    texture=self.textures.metal,
                )
                _box(
                    (x - side * 0.035, 2.25, z),
                    (0.045, 0.88, 0.62),
                    color.rgb32(43, 53, 52),
                    name="wall_mounted_call_station",
                    texture=self.textures.metal,
                )
                _box(
                    (x - side * 0.064, 2.46, z),
                    (0.018, 0.12, 0.12),
                    color.rgb32(141, 58, 46),
                    name="emergency_call_button",
                )
                _box(
                    (x - side * 0.064, 2.12, z),
                    (0.018, 0.04, 0.3),
                    color.rgb32(106, 116, 105),
                    name="call_station_speaker_grille",
                )

        for x in (-3.42, 3.42):
            _box(
                (x, 4.02, 2),
                (0.08, 0.08, 54),
                color.rgb32(46, 54, 54),
                name="main_corridor_ceiling_conduit",
                texture=self.textures.metal,
                texture_scale=(1, 18),
            )
            for z in range(-20, 31, 8):
                _box(
                    (x, 4.08, z),
                    (0.22, 0.04, 0.12),
                    color.rgb32(63, 69, 66),
                    name="ceiling_conduit_clamp",
                    texture=self.textures.metal,
                )

        for side, z in ((-1, -20), (1, -7), (-1, 7), (1, 19)):
            x = side * 3.81
            _box(
                (x, 1.95, z),
                (0.06, 0.9, 0.85),
                color.rgb32(40, 49, 48),
                name="recessed_fire_equipment_cabinet",
                texture=self.textures.metal,
            )
            _box(
                (x - side * 0.035, 1.95, z),
                (0.025, 0.73, 0.65),
                color.rgb32(91, 55, 45),
                name="fire_cabinet_frosted_glass",
            )
            _box(
                (x - side * 0.06, 1.96, z),
                (0.018, 0.39, 0.045),
                color.rgb32(148, 132, 104),
                name="fire_cabinet_handle",
            )

        for position, size in (
            ((3.83, 1.3, -17), (0.025, 1.2, 1.1)),
            ((-3.83, 2.0, -3), (0.025, 1.8, 0.8)),
            ((3.83, 1.65, 14), (0.025, 1.25, 1.35)),
            ((-21.82, 1.2, 14), (0.025, 1.4, 0.9)),
            ((21.82, 2.2, -25), (0.025, 1.3, 0.8)),
        ):
            _box(
                position,
                size,
                color.rgb32(70, 72, 64),
                name="water_runoff_wall_stain",
                texture=self.textures.plaster,
                texture_scale=(2, 3),
            )

        for position, rotation, scale in (
            ((2.95, 0.012, -5.4), 17, (0.72, 0.012, 0.18)),
            ((-2.8, 0.014, 8.2), -11, (0.56, 0.014, 0.12)),
            ((16.1, 0.014, 3.6), 23, (0.82, 0.012, 0.17)),
            ((-18.5, 0.014, 18.2), -19, (0.67, 0.012, 0.14)),
        ):
            scuff = _box(
                position,
                scale,
                color.rgb32(49, 52, 49),
                name="dried_floor_drag_scuff",
            )
            scuff.rotation_y = rotation

        _box(
            (-2.7, 4.26, 8.7),
            (1.28, 0.025, 0.62),
            color.rgb32(75, 76, 67),
            name="dislodged_ceiling_tile",
            texture=self.textures.ceiling,
        ).rotation_z = -9
        self._loose_cable((-2.9, 3.91, 8.5), length=1.1)
        self._loose_cable((1.1, 4.1, 48), length=0.7)
        self._wall_poster((21.8, 2.4, -2), "OXYGEN SHUT-OFF", "STAFF ONLY", -90)
        self._wall_poster((-21.8, 2.35, 2), "WARD  /  017-021", "NIGHT OBSERVATION", 90)
        self._gurney(-2.45, 19.0)

    def _gurney(self, x: float, z: float) -> None:
        frame = color.rgb32(94, 105, 101)
        _box(
            (x, 0.62, z),
            (1.12, 0.18, 2.75),
            frame,
            collider="box",
            name="corridor_gurney_frame",
            texture=self.textures.metal,
            texture_scale=(2, 4),
        )
        _box(
            (x, 0.79, z),
            (1.04, 0.2, 2.63),
            color.rgb32(150, 151, 134),
            name="abandoned_gurney_mattress",
            texture=self.textures.upholstery,
            texture_scale=(2, 4),
        )
        _box(
            (x, 0.93, z + 0.72),
            (0.9, 0.09, 1.0),
            color.rgb32(109, 121, 112),
            name="gurney_sheet",
            texture=self.textures.upholstery,
        )
        for side in (-1, 1):
            for offset_z in (-0.92, 0.92):
                _box(
                    (x + side * 0.47, 0.28, z + offset_z),
                    (0.08, 0.66, 0.08),
                    frame,
                    name="gurney_leg",
                    texture=self.textures.metal,
                )
                Entity(
                    model="sphere",
                    position=(x + side * 0.47, 0.1, z + offset_z),
                    scale=(0.18, 0.16, 0.16),
                    color=color.rgb32(30, 36, 37),
                    name="gurney_caster",
                )
            _box(
                (x + side * 0.5, 1.12, z),
                (0.055, 0.06, 2.0),
                frame,
                name="gurney_side_rail",
                texture=self.textures.metal,
            )

    def _abandoned_papers(self) -> None:
        for position, rotation, scale in (
            ((-3.5, 1.39, -27.15), -13, (0.48, 0.012, 0.34)),
            ((-4.0, 1.40, -26.9), 8, (0.42, 0.012, 0.31)),
            ((10.3, 0.91, -15.3), 17, (0.43, 0.012, 0.3)),
            ((9.65, 0.91, -15.55), -9, (0.39, 0.012, 0.28)),
            ((6.8, 0.01, -12.8), 24, (0.46, 0.014, 0.33)),
            ((-8.1, 0.01, -15.8), -8, (0.4, 0.014, 0.3)),
        ):
            paper = _box(
                position,
                scale,
                color.rgb32(139, 137, 119),
                name="abandoned_case_paper",
                texture=self.textures.paper,
            )
            paper.rotation_y = rotation

        for index in range(3):
            _box(
                (10.75 + index * 0.26, 0.94, -15.45 + index * 0.04),
                (0.2, 0.018, 0.015),
                color.rgb32(75, 77, 69),
                name="paper_handwritten_line",
            )

    def _open_filing_drawer(self) -> None:
        drawer = _box(
            (6.3, 1.72, -12.86),
            (0.78, 0.48, 0.5),
            color.rgb32(48, 57, 59),
            name="abandoned_open_drawer",
        )
        drawer.rotation_x = -3
        _box(
            (6.3, 1.72, -13.13),
            (0.76, 0.44, 0.035),
            color.rgb32(83, 91, 88),
            name="open_drawer_front",
        )
        _box(
            (6.3, 1.72, -13.16),
            (0.16, 0.035, 0.035),
            color.rgb32(117, 112, 94),
            name="open_drawer_handle",
        )

    def _notice_board(self, position, *, rotation_y: float) -> None:
        board = _box(
            position,
            (0.12, 1.25, 2.3),
            color.rgb32(56, 61, 57),
            name="reception_notice_board",
        )
        board.rotation_y = rotation_y
        for index, tint in enumerate((
            color.rgb32(155, 148, 122),
            color.rgb32(117, 132, 127),
            color.rgb32(164, 157, 132),
        )):
            sheet = _box(
                (position[0] + 0.08, position[1] + 0.3 - index * 0.28,
                 position[2] - 0.55 + index * 0.52),
                (0.025, 0.34, 0.42),
                tint,
                name="pinned_notice",
            )
            sheet.rotation_y = rotation_y
            _box(
                (sheet.x + 0.02, sheet.y + 0.09, sheet.z),
                (0.015, 0.025, 0.26),
                color.rgb32(66, 70, 66),
                name="notice_print",
            ).rotation_y = rotation_y

    def _overturned_chair(self, position) -> None:
        x, _, z = position
        seat = _box(
            (x, 0.31, z),
            (0.82, 0.16, 0.8),
            color.rgb32(51, 61, 63),
            collider="box",
            name="overturned_chair_seat",
        )
        seat.rotation_z = -24
        back = _box(
            (x + 0.28, 0.49, z - 0.22),
            (0.82, 0.94, 0.14),
            color.rgb32(45, 54, 57),
            collider="box",
            name="overturned_chair_back",
        )
        back.rotation_z = 58
        for offset in (-0.27, 0.27):
            leg = _box(
                (x + offset, 0.16, z + 0.25),
                (0.07, 0.56, 0.07),
                METAL,
                name="overturned_chair_leg",
            )
            leg.rotation_z = -18

    def _exposed_cables(self) -> None:
        for index, (x, z, lean) in enumerate((
            (-2.45, 8.5, -18),
            (-1.95, 8.35, 14),
            (-2.85, 8.4, 31),
        )):
            cable = _box(
                position=(x, 4.02, z),
                scale=(0.025, 0.72, 0.025),
                tint=color.rgb32(29 + index * 8, 32, 34),
                name="exposed_ceiling_cable",
            )
            cable.rotation_z = lean

    def _dress_security_room(self) -> None:
        self._wall_poster((15.78, 2.2, 20), "CAMERA 04", "LAST FRAME  /  02:13", -90)
        for x in (8.2, 9.7, 11.2):
            _box((x, 2.62, 23.02), (0.9, 0.035, 0.025),
                 color.rgb32(110, 68, 55), name="surveillance_desk_clutter")
        for index, screen_x in enumerate((5.55, 6.5, 7.45)):
            _box((screen_x, 1.82, 18.83), (0.94, 0.76, 0.035),
                 color.rgb32(9, 15, 17), name="cctv_monitor_frame")
            for stripe_y in (1.62, 1.78, 1.94):
                _box((screen_x, stripe_y, 18.79), (0.78, 0.018, 0.018),
                     color.rgb32(31 + index * 3, 44 + index * 3, 46 + index * 3),
                     name="cctv_signal_scanline")
            Text(
                text=f"CAM 0{index * 2 + 2}",
                position=(screen_x - 0.39, 2.08, 18.78),
                scale=0.14,
                color=color.rgb32(111, 138, 134),
            )
        _box((6.5, 1.77, 18.75), (0.1, 0.31, 0.025),
             color.rgb32(8, 10, 12), name="camera_04_entity_silhouette")
        Entity(
            model="sphere",
            position=(6.5, 1.98, 18.75),
            scale=(0.15, 0.17, 0.025),
            color=color.rgb32(7, 9, 11),
            name="camera_04_entity_head",
        )
        _box((6.5, 1.45, 18.77), (0.72, 0.018, 0.02),
             color.rgb32(91, 43, 37), name="camera_04_recording_marker")
        _box((12.9, 1.02, 23.0), (0.8, 0.24, 0.64),
             color.rgb32(34, 42, 43), collider="box", name="security_radio")
        _box((12.9, 1.15, 22.68), (0.46, 0.045, 0.18),
             color.rgb32(82, 112, 105), name="radio_display")

    def _dress_patient_rooms(self) -> None:
        for room_x, room_z, label in ((-10, -14, "017"), (-10, -2, "021")):
            self._wall_poster(
                (room_x - 5.78, 2.55, room_z - 1.6),
                f"PATIENT {label}",
                "OBSERVATION CONTINUES",
                90,
            )
        for x, z in ((-11, -13.25), (-9, -1.3)):
            _box((x, 0.93, z), (0.54, 0.08, 0.48),
                 color.rgb32(101, 91, 79), name="abandoned_belongings")
            _box((x + 0.12, 1.0, z + 0.08), (0.12, 0.06, 0.1),
                 color.rgb32(129, 111, 83), name="patient_effects")

    def _dress_sublevel(self) -> None:
        for x in (-7.6, 7.6):
            _box((x, -0.8, 55), (0.18, 3.9, 0.18), METAL,
                 collider="box", name="containment_pod_support")
        _box((0, -2.42, 57), (3.7, 0.035, 0.06),
             color.rgb32(103, 151, 154), name="containment_status_bar")
        for stripe in (-1.05, -0.35, 0.35, 1.05):
            hazard = _box(
                (stripe, -2.88, 57),
                (0.34, 0.018, 0.09),
                color.rgb32(126, 104, 64),
                name="containment_floor_warning",
            )
            hazard.rotation_y = -24
        self._wall_poster((7.78, -0.35, 60), "SUBJECT 07", "DO NOT INITIATE RECALL", -90)

    def _wall_poster(self, position, title: str, subtitle: str, rotation_y: float) -> None:
        board = Entity(
            model="quad",
            position=position,
            scale=(0.9, 1.08),
            rotation_y=rotation_y + 180,
            color=color.rgb32(74, 82, 79),
            name="faded_hospital_poster",
        )
        Entity(
            parent=board,
            model="quad",
            position=(0, 0, -0.012),
            scale=(0.86, 0.94),
            color=color.rgb32(130, 132, 119),
        )
        Text(
            parent=board,
            text=title,
            position=(0, 0.19, -0.025),
            origin=(0, 0),
            scale=min(3.0, 0.75 / (0.0125 * len(title))),
            color=color.rgb32(48, 55, 52),
        )
        Text(
            parent=board,
            text=subtitle,
            position=(0, -0.08, -0.025),
            origin=(0, 0),
            scale=min(2.0, 0.75 / (0.0125 * len(subtitle))),
            color=color.rgb32(67, 73, 68),
        )

    def _wheelchair(self, x: float, z: float) -> None:
        _box(
            (x, 0.58, z),
            (0.72, 0.14, 0.8),
            color.rgb32(63, 71, 72),
            collider="box",
            name="wheelchair_seat",
        )
        _box(
            (x, 0.99, z + 0.3),
            (0.72, 0.75, 0.12),
            color.rgb32(58, 66, 67),
            collider="box",
            name="wheelchair_back",
        )
        for side in (-1, 1):
            Entity(
                model="sphere",
                position=(x + side * 0.43, 0.45, z),
                scale=(0.1, 0.82, 0.82),
                color=color.rgb32(31, 37, 38),
                name="wheelchair_wheel",
            )
            _box(
                (x + side * 0.48, 0.47, z),
                (0.07, 0.46, 0.07),
                METAL,
                name="wheelchair_axle",
            )
            _box(
                (x + side * 0.37, 0.98, z - 0.05),
                (0.08, 0.09, 0.8),
                METAL,
                name="wheelchair_armrest",
            )
        _box(
            (x, 0.24, z - 0.48),
            (0.7, 0.08, 0.3),
            METAL,
            name="wheelchair_footrest",
        )

    def _build_experimental_lab(self) -> None:
        x, z, width, depth, height = 0, 55, 16, 18, 4.4
        _box((x, -3.2, z), (width, 0.4, depth), LAB_FLOOR,
             collider="box", name="sublevel_floor",
             texture=self.textures.sublevel, texture_scale=(8, 8))
        for offset in (-4, 0, 4):
            _box((x + offset, -2.992, z), (0.02, 0.016, depth - 0.2),
                 color.rgb32(24, 31, 34), name="sublevel_tile_grout")
            _box((x, -2.992, z + offset), (width - 0.2, 0.016, 0.02),
                 color.rgb32(24, 31, 34), name="sublevel_tile_grout")
        _box((x, 1.55, z), (width, 0.3, depth), color.rgb32(27, 32, 36),
             name="sublevel_ceiling", texture=self.textures.ceiling, texture_scale=(8, 8))
        _box((-8, -0.8, z), (0.3, height, depth), LAB_WALL,
             collider="box", name="sublevel_wall",
             texture=self.textures.sublevel, texture_scale=(6, 4))
        _box((8, -0.8, z), (0.3, height, depth), LAB_WALL,
             collider="box", name="sublevel_wall",
             texture=self.textures.sublevel, texture_scale=(6, 4))
        _box((0, -0.8, 64), (width, height, 0.3), LAB_WALL,
             collider="box", name="sublevel_wall",
             texture=self.textures.sublevel, texture_scale=(6, 4))
        for x_pos in (-5, 5):
            _box((x_pos, -2.18, 51), (3.1, 0.14, 1.4), color.rgb32(83, 94, 95),
                 collider="box", name="sublevel_workbench")
            for leg_x in (x_pos - 1.35, x_pos + 1.35):
                _box((leg_x, -2.6, 51), (0.14, 0.8, 1.25), METAL,
                     collider="box", name="sublevel_desk_leg")
            _box((x_pos, -1.55, 51), (0.95, 0.68, 0.16), color.rgb32(31, 45, 52),
                 collider="box", name="sublevel_monitor")
            _box((x_pos, -1.55, 50.91), (0.78, 0.48, 0.025),
                 color.rgb32(45, 111, 117), name="sublevel_screen")
        _box((0, -2.45, 57), (4.2, 1.1, 2.2), color.rgb32(69, 81, 85),
             collider="box", name="containment_pod")
        _box((0, -1.86, 57), (3.5, 0.12, 1.8), color.rgb32(74, 123, 135),
             name="pod_glass")
        self._ceiling_lamp((0, 1.05, 54), red=True, emits_light=True)
        self.doors["underground_lab"] = make_door(
            "underground_lab",
            (0, 1.65, 33.8),
            (3.2, 3.3, 0.22),
            locked_by="lab_access",
        )
        _box((-11.8, 2.2, 33.8), (20.4, 4.4, 0.3), WALL,
             collider="box", name="sublevel_entry_frame")
        _box((11.8, 2.2, 33.8), (20.4, 4.4, 0.3), WALL,
             collider="box", name="sublevel_entry_frame")
        _box((0, 3.85, 33.8), (3.2, 1.1, 0.3), WALL, name="sublevel_entry_header")
        ramp = _box((0, -1.5, 43.8), (3.2, 0.35, 20), color.rgb32(43, 53, 59),
                    collider="box", name="sublevel_stair_ramp")
        ramp.rotation_x = 8.5
        ceiling = _box((0, 2.9, 43.8), (3.8, 0.3, 20), CEILING,
                       name="sublevel_ramp_ceiling")
        ceiling.rotation_x = 8.5
        for side in (-1, 1):
            ramp_wall = _box((side * 1.85, 0.7, 43.8), (0.3, 4.4, 20), WALL,
                             collider="box", name="sublevel_ramp_wall")
            ramp_wall.rotation_x = 8.5
        for step in range(1, 20):
            step_z = 33.8 + step
            step_y = (33.8 - step_z) * 0.15 + 0.06
            _box((0, step_y, step_z), (3.05, 0.07, 0.09),
                 color.rgb32(77, 86, 89), name="stair_tread")

    def update(self, dt: float) -> bool:
        self.flicker_clock -= dt
        if self.flicker_clock > 0:
            return False
        self.flicker_clock = random.uniform(0.08, 0.35)
        lamp, base_color, local_light, diffuser = random.choice(self.flicker_lamps)
        flicker = random.random() < 0.025
        current_color = color.rgb32(72, 79, 81) if flicker else base_color
        lamp.color = current_color
        diffuser.color = current_color
        if local_light is not None:
            local_light.color = current_color
        return flicker

    def room_at(self, position: Vec3) -> str:
        x, z = position.x, position.z
        if z < -22:
            return "RECEPTION"
        if z > 53.8 or (z >= 46 and abs(x) > 1.6):
            return "UNDERGROUND LABORATORY"
        if z > 33:
            return "SUBLEVEL STAIRWELL"
        if z >= 26:
            return "CENTRAL LOBBY"
        if x < -22:
            return "WEST WARD LOOP"
        if x > 36:
            return "RESTRICTED WING"
        if x > 22:
            return "PHARMACY" if z < -8 else "ADMINISTRATION" if z < 4 else \
                "EXAMINATION 02" if z < 16 else "RESTRICTED WING"
        if 16 < x <= 22:
            return "EAST SERVICE CORRIDOR"
        if -22 <= x < -16:
            return "WEST WARD LOOP"
        if x < -4:
            return "PATIENT WARD" if z < -8 else "INTENSIVE CARE" if z < 16 else "STORAGE"
        if x > 4:
            return "NURSES' STATION" if z < -8 else "MEDICAL LAB" if z < 4 else \
                "OPERATING ROOM" if z < 16 else "SECURITY OFFICE"
        if -4 <= x <= 4 and z > 26:
            return "CENTRAL LOBBY"
        return "MAIN CORRIDOR"
