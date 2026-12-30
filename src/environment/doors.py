"""Smooth hinged doors. Game logic only flips door.is_open; this animates it."""
import math
from ursina import Entity, Vec3, destroy, scene, time


class DoorAnimator(Entity):
    def __init__(self, game):
        super().__init__(name="door_animator")
        self.game = game
        self.seen = set()
        self.state = {d: [Vec3(*d.position), d.scale_x < d.scale_z, max(d.scale_x, d.scale_z), 0.0, 1]
                      for d in game.hospital.doors.values()}
        self._gather_details(self.game.hospital.doors.values())

    def _announce(self, player):
        """One notice per area, and a new objective once the front doors are open."""
        area = ("UNDERGROUND LABORATORY" if player.y < -2 else
                "RECORDS OFFICE  /  UPSTAIRS" if player.y > 2 else
                "OUTSIDE" if player.z < -33 and abs(player.x) < 18 else
                "WEST WING  /  RESTRICTED" if player.x < -23 else None)
        if area and area not in self.seen:
            self.seen.add(area)
            self.game.ui.notify("ENTERING: " + area)
        if self.game.truth_revealed and "code" not in self.seen:
            self.seen.add("code")
            self.game.ui.notify("Front doors sealed. Release code: Staff Room and Isolation Cells.", duration=6)
        if self.game.hospital.doors["main_exit"].is_open and "exit" not in self.seen:
            self.seen.add("exit")
            self.game.objective = "Get outside and follow the road away from St. Agnes."
            self.game.ui.set_objective(self.game.objective)

    def _gather_details(self, doors):
        """Loose pieces lying on a door leaf must swing with it, not hang in the doorway."""
        frame = ("post", "lintel", "frame", "jamb", "header", "wall", "floor", "ceiling", "sign")
        loose = [e for e in scene.entities if not e.is_empty() and e.model and e not in doors
                 and not any(k in e.name for k in frame if e.name != "water_runoff_wall_stain")]
        for door in doors:
            lo, hi = door.getTightBounds(scene)
            for e in list(loose):
                a, b = e.getTightBounds(scene)
                if all(a[i] >= lo[i] - .25 and b[i] <= hi[i] + .25 for i in range(3)) and not e.has_ancestor(door):
                    loose.remove(e)
                    if e.name == "support":
                        destroy(e)
                    elif not e.collider:
                        e.world_parent = door

    def _rewards(self):
        game = self.game
        for key, label in (("staff_key", "KEY FOUND: staff doors unlocked"),
                           ("lab_access_card", "ACCESS CARD FOUND"), ("power_restored", "PUZZLE SOLVED: power restored"),
                           ("exit_release", "PUZZLE SOLVED: front doors released")):
            have = key in game.inventory or key in game.completed_puzzles
            if have and key not in self.seen:
                self.seen.add(key)
                game.ui.notify(label)

    def update(self):
        player = self.game.player
        if self.game.gameplay_active:
            self._announce(player)
            self._rewards()
        # The game only ends once the player has walked out to the road.
        if self.game.gameplay_active and self.game.truth_revealed and player.z < -55:
            self.game.gameplay_active = False
            player.movement_enabled = False
            self.game._finish_game()
        for door, s in self.state.items():
            home, narrow, width, t, sign = s
            target = 1.0 if door.is_open else 0.0
            if t == target == 0:
                continue
            if t == 0:  # swing away from whoever is opening it
                sign = (-1 if player.x > home.x else 1) if narrow else (1 if player.z > home.z else -1)
            step = min(time.dt, .05) * 1.8
            t = min(target, t + step) if target > t else max(target, t - step)
            s[3], s[4] = t, sign
            angle = sign * 93 * t * t * (3 - 2 * t)
            a, half = math.radians(angle), width / 2
            if narrow:
                offset = Vec3(half * math.sin(a), 0, half * (math.cos(a) - 1))
            else:
                offset = Vec3(half * (math.cos(a) - 1), 0, -half * math.sin(a))
            door.position = home + offset
            door.rotation_y = angle
