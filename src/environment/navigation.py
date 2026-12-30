"""Engine-independent waypoint graph for the hospital's walkable routes."""

import heapq
import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass


Position = tuple[float, float]


@dataclass(frozen=True)
class NavigationEdge:
    start: str
    end: str
    door_id: str | None = None


class HospitalNavigation:
    def __init__(
        self,
        nodes: Mapping[str, Position],
        edges: Iterable[NavigationEdge],
    ) -> None:
        self.nodes = dict(nodes)
        self._edges: dict[str, list[tuple[str, str | None]]] = {
            node_id: [] for node_id in self.nodes
        }
        for edge in edges:
            if edge.start not in self.nodes or edge.end not in self.nodes:
                raise ValueError(f"Navigation edge references an unknown node: {edge}")
            self._edges[edge.start].append((edge.end, edge.door_id))
            self._edges[edge.end].append((edge.start, edge.door_id))

    def route(
        self,
        start: Position,
        goal: Position,
        *,
        can_traverse_door: Callable[[str], bool] | None = None,
    ) -> list[Position]:
        """Return a shortest walkable route, omitting edges behind locked doors."""
        if not self.nodes:
            return []

        start_node = min(self.nodes, key=lambda key: self._distance(start, self.nodes[key]))
        goal_node = min(self.nodes, key=lambda key: self._distance(goal, self.nodes[key]))
        frontier = [(0.0, start_node)]
        distances = {start_node: 0.0}
        previous: dict[str, str] = {}

        while frontier:
            cost, node_id = heapq.heappop(frontier)
            if node_id == goal_node:
                break
            if cost != distances[node_id]:
                continue

            for neighbor, door_id in self._edges[node_id]:
                if door_id is not None and can_traverse_door is not None:
                    if not can_traverse_door(door_id):
                        continue
                next_cost = cost + self._distance(
                    self.nodes[node_id],
                    self.nodes[neighbor],
                )
                if next_cost < distances.get(neighbor, float("inf")):
                    distances[neighbor] = next_cost
                    previous[neighbor] = node_id
                    heapq.heappush(frontier, (next_cost, neighbor))

        if goal_node not in distances:
            return []

        path = [goal_node]
        while path[-1] != start_node:
            path.append(previous[path[-1]])
        path.reverse()
        return [self.nodes[node_id] for node_id in path]

    @staticmethod
    def _distance(first: Position, second: Position) -> float:
        return math.hypot(first[0] - second[0], first[1] - second[1])


def build_hospital_navigation() -> HospitalNavigation:
    """Create the route graph that matches the interconnected hospital layout."""
    nodes: dict[str, Position] = {
        "reception": (0, -27),
        "main_approach": (0, -20),
        "main_patient_01": (0, -14),
        "main_cross_01": (0, -8),
        "main_nurses": (0, -2),
        "main_cross_02": (0, 4),
        "main_icu": (0, 10),
        "main_cross_03": (0, 16),
        "main_storage": (0, 22),
        "central_lobby": (0, 30),
        "stairs_top": (0, 33),
        "stairs_middle": (0, 43),
        "stairs_bottom": (0, 53),
        "lab_center": (0, 58),
    }
    main_route = (
        "reception",
        "main_approach",
        "main_patient_01",
        "main_cross_01",
        "main_nurses",
        "main_cross_02",
        "main_icu",
        "main_cross_03",
        "main_storage",
        "central_lobby",
        "stairs_top",
    )
    edges = [
        NavigationEdge(
            first,
            second,
            "underground_lab" if first == "central_lobby" else None,
        )
        for first, second in zip(main_route, main_route[1:])
    ]
    edges.extend((
        NavigationEdge("stairs_top", "stairs_middle"),
        NavigationEdge("stairs_middle", "stairs_bottom"),
        NavigationEdge("stairs_bottom", "lab_center"),
    ))

    west_lane = (
        ("west_reception", (-19, -27)),
        ("west_patient_01", (-19, -14)),
        ("west_cross_01", (-19, -8)),
        ("west_patient_02", (-19, -2)),
        ("west_cross_02", (-19, 4)),
        ("west_icu", (-19, 10)),
        ("west_cross_03", (-19, 16)),
        ("west_storage", (-19, 22)),
        ("west_lobby", (-19, 30)),
    )
    east_lane = (
        ("east_reception", (19, -27)),
        ("east_nurses", (19, -14)),
        ("east_cross_01", (19, -8)),
        ("east_medical", (19, -2)),
        ("east_cross_02", (19, 4)),
        ("east_operating", (19, 10)),
        ("east_cross_03", (19, 16)),
        ("east_security", (19, 22)),
        ("east_lobby", (19, 30)),
    )
    for lane, entry_door in (
        (west_lane, "west_service_entry"),
        (east_lane, "east_service_entry"),
    ):
        nodes.update(dict(lane))
        edges.append(NavigationEdge("reception", lane[0][0], entry_door))
        edges.extend(
            NavigationEdge(first[0], second[0])
            for first, second in zip(lane, lane[1:])
        )
        edges.append(NavigationEdge(lane[-1][0], "central_lobby"))

    for main_id, side_id in (
        ("main_cross_01", "west_cross_01"),
        ("main_cross_02", "west_cross_02"),
        ("main_cross_03", "west_cross_03"),
        ("main_cross_01", "east_cross_01"),
        ("main_cross_02", "east_cross_02"),
        ("main_cross_03", "east_cross_03"),
    ):
        edges.append(NavigationEdge(main_id, side_id))

    room_links = (
        ("patient_01", "patient_01_room", (-10, -14), "main_patient_01",
         "west_patient_01", "patient_01_service"),
        ("patient_02", "patient_02_room", (-10, -2), "main_nurses",
         "west_patient_02", "hidden_passage"),
        ("nurses_station", "nurses_room", (10, -14), "main_patient_01",
         "east_nurses", "nurses_station_service"),
        ("medical_lab", "medical_lab_room", (10, -2), "main_nurses",
         "east_medical", "medical_lab_service"),
        ("icu", "icu_room", (-10, 10), "main_icu", "west_icu", "icu_service"),
        ("operating_room", "operating_room_room", (10, 10), "main_icu",
         "east_operating", "operating_room_service"),
        ("storage", "storage_room", (-10, 22), "main_storage",
         "west_storage", "storage_service"),
        ("security_office", "security_room", (10, 22), "main_storage",
         "east_security", "security_office_service"),
    )
    for main_door, room_node, position, main_node, service_node, service_door in room_links:
        nodes[room_node] = position
        edges.append(NavigationEdge(main_node, room_node, main_door))
        edges.append(NavigationEdge(service_node, room_node, service_door))

    for room_id, position, lane_node in (
        ("pharmacy", (29, -14), "east_nurses"),
        ("administration", (29, -2), "east_medical"),
        ("examination", (29, 10), "east_operating"),
        ("restricted_wing", (29, 22), "east_security"),
    ):
        nodes[f"{room_id}_room"] = position
        edges.append(NavigationEdge(lane_node, f"{room_id}_room", room_id))

    # West wing: a far corridor reached by three passages.
    spine = [(f"wing_{z}", (-37, z)) for z in (-14, -8, -2, 4, 10, 16, 22)]
    nodes.update(spine)
    edges.extend(NavigationEdge(a[0], b[0]) for a, b in zip(spine, spine[1:]))
    for z, lane_node in ((-8, "west_cross_01"), (4, "west_cross_02"), (16, "west_cross_03")):
        edges.append(NavigationEdge(lane_node, f"wing_{z}"))
    for z, lane_node, near, far in (
        (-14, "west_patient_01", "doctors_office", "staff_room"),
        (-2, "west_patient_02", "waiting_room", "equipment_room"),
        (10, "west_icu", "washroom", "ward_c"),
        (22, "west_storage", "changing_room", "records_annex"),
    ):
        nodes[near], nodes[far] = (-28, z), (-46, z)
        edges.append(NavigationEdge(lane_node, near, near))
        edges.append(NavigationEdge(f"wing_{z}", far, far))
    for room_id, x in (("specimen_archive", -13), ("isolation_cells", 13)):
        nodes[room_id] = (x, 58)
        edges.append(NavigationEdge("lab_center", room_id, room_id))

    nodes.update({"west_south": (-19, -23), "wing_south": (-37, -23),
                  "pharmacy_door": (-37, 24.5), "night_pharmacy": (-37, 30)})
    edges.extend((
        NavigationEdge("west_reception", "west_south"), NavigationEdge("west_south", "west_patient_01"),
        NavigationEdge("west_south", "wing_south"), NavigationEdge("wing_south", "wing_-14"),
        NavigationEdge("wing_22", "pharmacy_door"),
        NavigationEdge("pharmacy_door", "night_pharmacy", "night_pharmacy"),
    ))
    nodes.update({"passage": (-28, -23), "night_station": (-28, -28), "exam_two": (-46, -23)})
    edges.extend((
        NavigationEdge("west_south", "passage"), NavigationEdge("passage", "wing_south"),
        NavigationEdge("passage", "night_station", "night_station"),
        NavigationEdge("wing_south", "exam_two", "exam_two"),
    ))
    nodes["loft"] = (-37, -36)
    edges.append(NavigationEdge("wing_south", "loft"))
    return HospitalNavigation(nodes, edges)
