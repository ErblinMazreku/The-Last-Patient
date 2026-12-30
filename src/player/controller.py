"""First-person controller and the player's toggleable flashlight."""

import math

from ursina import (
    Entity,
    Mesh,
    SpotLight,
    Vec2,
    Vec3,
    camera,
    clamp,
    color,
    held_keys,
    mouse,
    raycast,
    scene,
    time,
)
from panda3d.core import PerspectiveLens
from ursina.prefabs.first_person_controller import FirstPersonController
from ursina.shaders import unlit_shader


class SlidingFirstPersonController(FirstPersonController):
    """First-person movement that slides along walls instead of stopping."""

    collision_radius = 0.32

    def update(self) -> None:
        if not self.movement_enabled:
            self._movement_velocity = Vec3.zero
            self._look_velocity = Vec2.zero
            self.direction = Vec3.zero
            self.input_direction = Vec3.zero
            return

        dt = min(time.dt, 0.08)
        # Raw mouse input: no smoothing lag and no cap on fast turns.
        self.rotation_y += mouse.velocity[0] * self.mouse_sensitivity[1] * 1.6
        self.camera_pivot.rotation_x = clamp(
            self.camera_pivot.rotation_x - mouse.velocity[1] * self.mouse_sensitivity[0] * 1.6, -85, 85)

        self.direction = (
            self.forward * (
                held_keys["w"] + held_keys["up arrow"]
                - held_keys["s"] - held_keys["down arrow"]
            )
            + self.right * (
                held_keys["d"] + held_keys["right arrow"]
                - held_keys["a"] - held_keys["left arrow"]
            )
        ).normalized()
        self.input_direction = self.direction
        if getattr(self, "is_hidden", False):
            self._movement_velocity = Vec3.zero
            self._look_velocity = Vec2.zero
            yaw_offset = (self.rotation_y - self.hidden_yaw + 180) % 360 - 180
            self.rotation_y = self.hidden_yaw + clamp(yaw_offset, -24, 24)
            self.camera_pivot.rotation_x = clamp(self.camera_pivot.rotation_x, -16, 16)
            self.direction = Vec3.zero
            self.input_direction = Vec3.zero
            return

        target_velocity = self.direction * self.speed
        response = 8 if self.direction.length() > 0 else 11
        self._movement_velocity += (
            target_velocity - self._movement_velocity
        ) * (1 - math.exp(-dt * response))
        movement = self._movement_velocity * dt
        self._move_axis(movement.x, 0)
        self._move_axis(movement.z, 2)

        # Head bob and a slight widening of view when sprinting.
        pace = min(1.0, self._movement_velocity.length() / 3.7)
        self._bob = getattr(self, "_bob", 0.0) + dt * self._movement_velocity.length() * 2.3
        # Jump raises the view; feet stay on the floor so stairs and collision are unaffected.
        rise = getattr(self, "_rise", 0.0)
        if rise > 0 or getattr(self, "_rise_speed", 0.0) > 0:
            rise = max(0.0, rise + self._rise_speed * dt)
            self._rise_speed = self._rise_speed - 12 * dt if rise > 0 else 0.0
            self._rise = rise
        camera.y = math.sin(self._bob) * 0.022 * pace + rise
        camera.fov += ((96 if self.speed > 4 and pace > 0.5 else 90) - camera.fov) * min(1.0, dt * 6)

        if self.gravity:
            floor_ray = raycast(
                self.world_position + Vec3(0, self.height, 0),
                self.down,
                traverse_target=self.traverse_target,
                ignore=self.ignore_list,
            )
            if floor_ray.distance <= self.height + 0.1:
                if not self.grounded:
                    self.land()
                self.grounded = True
                if floor_ray.world_normal.y > 0.7 and floor_ray.world_point.y - self.world_y < 0.5:
                    self.y = floor_ray.world_point.y
                return

            self.grounded = False
            self.y -= min(self.air_time, floor_ray.distance - 0.05) * dt * 100
            self.air_time += dt * 0.25 * self.gravity

    def jump(self) -> None:
        if self.movement_enabled and not self.is_hidden and not self.is_crouching \
                and getattr(self, "_rise", 0.0) == 0:
            self._rise_speed = 3.2

    def _move_axis(self, distance: float, axis: int) -> None:
        if abs(distance) < 1e-6:
            return

        sign = 1 if distance > 0 else -1
        direction = Vec3(sign, 0, 0) if axis == 0 else Vec3(0, 0, sign)
        lateral_axis = Vec3(0, 0, 1) if axis == 0 else Vec3(1, 0, 0)
        check_distance = abs(distance) + self.collision_radius
        # The stair ramp is a floor to walk on, never a wall to stop against.
        if not hasattr(self, "_walk_surfaces"):
            self._walk_surfaces = [e for e in scene.entities if e.name == "sublevel_stair_ramp"]
        ignore = list(self.ignore_list) + self._walk_surfaces

        offsets = (
            -self.collision_radius * 0.85,
            0,
            self.collision_radius * 0.85,
        )
        heights = (0.24, min(0.88, self.height * 0.55), self.height - 0.15)
        for offset in offsets:
            for height in heights:
                origin = self.position + Vec3(0, height, 0) + lateral_axis * offset
                if raycast(
                    origin,
                    direction,
                    traverse_target=self.traverse_target,
                    ignore=ignore,
                    distance=check_distance,
                    debug=False,
                ).hit:
                    return

        position = self.position
        position[axis] += distance
        self.position = position


def _make_flashlight_beam_mesh() -> Mesh:
    segment_count = 24
    rings = ((0.18, 0.018), (1.5, 0.15), (6, 0.72), (16, 2.9))
    vertices = [
        Vec3(
            math.cos(math.tau * segment / segment_count) * radius,
            math.sin(math.tau * segment / segment_count) * radius,
            distance,
        )
        for distance, radius in rings
        for segment in range(segment_count)
    ]
    triangles = []
    for ring_index in range(len(rings) - 1):
        near_ring = ring_index * segment_count
        far_ring = (ring_index + 1) * segment_count
        for segment in range(segment_count):
            next_segment = (segment + 1) % segment_count
            near = near_ring + segment
            near_next = near_ring + next_segment
            far = far_ring + segment
            far_next = far_ring + next_segment
            triangles.extend(
                (
                    (near, far_next, near_next),
                    (near, near_next, far_next),
                    (near, far, far_next),
                    (near, far_next, far),
                )
            )
    return Mesh(vertices=vertices, triangles=triangles, static=True)


def create_player(
    position=(0, 0, -27),
) -> tuple[FirstPersonController, SpotLight, Entity]:
    player = SlidingFirstPersonController(
        position=position,
        speed=3.5,
        height=1.8,
        mouse_sensitivity=(35, 35),
    )
    player.gravity = 1
    player.jump_height = 0
    player.cursor.enabled = False
    player.camera_pivot.y = 1.62
    player.collider = "box"
    player.mouse_sensitivity = Vec2(25, 25)
    player.movement_enabled = True
    player.is_crouching = False
    player.is_hidden = False
    player.hidden_yaw = 0
    player._movement_velocity = Vec3.zero
    player._look_velocity = Vec2.zero
    flashlight = SpotLight(
        parent=camera,
        position=(0, -0.02, 0.12),
        color=color.rgb32(210, 225, 255),
    )
    beam_lens = PerspectiveLens()
    beam_lens.setFov(36)
    beam_lens.setNearFar(0.08, 28)
    flashlight._light.setLens(beam_lens)
    flashlight._light.setExponent(24)
    flashlight._light.setMaxDistance(28)
    flashlight._light.setAttenuation(Vec3(1, 0.025, 0.003))
    flashlight.enabled = True
    flashlight_beam = Entity(
        parent=camera,
        model=_make_flashlight_beam_mesh(),
        position=(0, -0.02, 0.12),
        color=color.rgba32(174, 197, 223, 12),
        transparency=True,
        shader=unlit_shader,
        name="flashlight_beam",
        enabled=False,
    )
    Entity(
        parent=camera,
        model="cylinder",
        position=(0.23, -0.2, 0.46),
        rotation_x=90,
        scale=(0.075, 0.3, 0.075),
        color=color.rgb32(28, 34, 38),
    )
    Entity(
        parent=camera,
        model="cylinder",
        position=(0.23, -0.2, 0.62),
        rotation_x=90,
        scale=(0.105, 0.06, 0.105),
        color=color.rgb32(59, 67, 68),
    )
    Entity(
        parent=camera,
        model="sphere",
        position=(0.23, -0.2, 0.66),
        scale=(0.075, 0.075, 0.025),
        color=color.rgb32(160, 184, 190),
    )
    return player, flashlight, flashlight_beam
