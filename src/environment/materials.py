"""Small deterministic surface textures generated with Panda3D at startup."""

from dataclasses import dataclass
from random import Random

from panda3d.core import PNMImage, Texture as PandaTexture
from ursina.texture import Texture


@dataclass(frozen=True)
class HospitalTextures:
    plaster: Texture
    tile: Texture
    ceiling: Texture
    sublevel: Texture
    paper: Texture
    metal: Texture
    upholstery: Texture
    observation_photo: Texture


def _make_texture(
    name: str,
    base: tuple[float, float, float],
    seed: int,
    *,
    tile_grout: bool = False,
) -> Texture:
    size = 256
    tile_size = size // 4
    rng = Random(seed)
    image = PNMImage(size, size, 3)
    noise_size = 32
    coarse_noise = [
        [rng.uniform(-0.11, 0.07) for _ in range(noise_size)]
        for _ in range(noise_size)
    ]
    stains = [
        (
            rng.uniform(0, size),
            rng.uniform(0, size),
            rng.uniform(8, 32),
            rng.uniform(7, 28),
            rng.uniform(0.08, 0.28),
        )
        for _ in range(24)
    ]
    water_streaks = [
        (
            rng.uniform(0, size),
            rng.uniform(3, 12),
            rng.uniform(size * 0.12, size * 0.9),
            rng.uniform(28, 115),
            rng.uniform(0.04, 0.18),
        )
        for _ in range(14)
    ]
    cracks: set[tuple[int, int]] = set()
    for _ in range(13):
        x = rng.randrange(size)
        y = rng.randrange(size)
        for _ in range(rng.randint(24, 52)):
            cracks.add((x, y))
            if rng.random() < 0.35:
                cracks.add((x + 1, y))
            if rng.random() < 0.12:
                cracks.add((x, y + 1))
            x = max(0, min(size - 1, x + rng.choice((-1, 0, 1))))
            y = max(0, min(size - 1, y + rng.choice((-1, 0, 1))))

    peeled_paint = [
        (
            rng.uniform(0, size),
            rng.uniform(0, size),
            rng.uniform(5, 22),
            rng.uniform(4, 17),
        )
        for _ in range(18)
    ]
    fibers = [
        (
            rng.randrange(size),
            rng.randrange(size),
            rng.uniform(2, 20),
            rng.uniform(-0.025, 0.025),
        )
        for _ in range(120)
    ]
    grime_map = [0.0] * (size * size)
    for center_x, center_y, radius_x, radius_y, amount in stains:
        left = max(0, int(center_x - radius_x))
        right = min(size, int(center_x + radius_x + 1))
        top = max(0, int(center_y - radius_y))
        bottom = min(size, int(center_y + radius_y + 1))
        for y in range(top, bottom):
            dy = (y - center_y) / radius_y
            row = y * size
            for x in range(left, right):
                dx = (x - center_x) / radius_x
                grime_map[row + x] += amount * max(
                    0.0,
                    1.0 - dx * dx - dy * dy,
                )
    for streak_x, streak_width, start_y, length, amount in water_streaks:
        left = max(0, int(streak_x - streak_width))
        right = min(size, int(streak_x + streak_width + 1))
        top = max(0, int(start_y))
        bottom = min(size, int(start_y + length + 1))
        for y in range(top, bottom):
            vertical = (y - start_y) / length
            row = y * size
            for x in range(left, right):
                horizontal = abs(x - streak_x) / streak_width
                if horizontal < 1 and vertical < 1:
                    grime_map[row + x] += (
                        amount * (1 - horizontal) * (1 - vertical) ** 1.5
                    )

    peeled_pixels = bytearray(size * size)
    if not tile_grout:
        for center_x, center_y, radius_x, radius_y in peeled_paint:
            left = max(0, int(center_x - radius_x))
            right = min(size, int(center_x + radius_x + 1))
            top = max(0, int(center_y - radius_y))
            bottom = min(size, int(center_y + radius_y + 1))
            for y in range(top, bottom):
                dy = (y - center_y) / radius_y
                row = y * size
                for x in range(left, right):
                    dx = (x - center_x) / radius_x
                    if (
                        dx * dx + dy * dy < 1.0
                        and (x * 17 + y * 31 + seed) % 7 < 5
                    ):
                        peeled_pixels[row + x] = 1

    fiber_shades: dict[int, float] = {}
    for fiber_x, fiber_y, fiber_length, fiber_shade in fibers:
        row = fiber_y * size
        for x in range(fiber_x, min(size, fiber_x + int(fiber_length))):
            fiber_shades[row + x] = fiber_shade

    if tile_grout:
        for tile_y in range(4):
            for tile_x in range(4):
                if rng.random() < 0.58:
                    x = tile_x * tile_size + rng.randint(8, tile_size - 8)
                    y = tile_y * tile_size + rng.randint(8, tile_size - 8)
                    for _ in range(rng.randint(7, 14)):
                        cracks.add((x, y))
                        x += rng.choice((-1, 0, 1))
                        y += rng.choice((0, 1, 2))

    for y in range(size):
        for x in range(size):
            pixel = y * size + x
            noise_x = x * (noise_size - 1) / (size - 1)
            noise_y = y * (noise_size - 1) / (size - 1)
            cell_x = int(noise_x)
            cell_y = int(noise_y)
            blend_x = noise_x - cell_x
            blend_y = noise_y - cell_y
            next_x = min(cell_x + 1, noise_size - 1)
            next_y = min(cell_y + 1, noise_size - 1)
            upper_noise = (
                coarse_noise[cell_y][cell_x] * (1 - blend_x)
                + coarse_noise[cell_y][next_x] * blend_x
            )
            lower_noise = (
                coarse_noise[next_y][cell_x] * (1 - blend_x)
                + coarse_noise[next_y][next_x] * blend_x
            )
            grain = rng.uniform(-0.025, 0.018)
            grain += upper_noise * (1 - blend_y) + lower_noise * blend_y
            grime = grime_map[pixel]
            peeling = bool(peeled_pixels[pixel])

            grout = tile_grout and (
                x % tile_size in (0, 1) or y % tile_size in (0, 1)
            )
            crack = (x, y) in cracks
            wear = 0.12 if peeling else 0.0
            if tile_grout:
                edge_distance = min(
                    x % tile_size,
                    tile_size - 1 - x % tile_size,
                    y % tile_size,
                    tile_size - 1 - y % tile_size,
                )
                wear += max(0, 3 - edge_distance) * 0.012
            elif name == "aged_case_file_paper":
                edge = min(x, y, size - 1 - x, size - 1 - y) / (size * 0.13)
                grime += max(0.0, 1.0 - edge) * 0.18
                grain += fiber_shades.get(pixel, 0.0)
            shade = (
                0.3
                if grout
                else 0.18
                if crack
                else max(0.43, 1.0 - grime - wear) + grain
            )
            if name == "aged_hospital_metal":
                scratch = ((x * 17 + y * 11 + seed) % 173) == 0
                shade *= 0.53 if scratch else 1.0
            elif name == "worn_hospital_upholstery":
                shade *= 0.94 if (x + y * 3) % 7 < 3 else 1.0
            image.setXel(
                x,
                y,
                max(0.0, min(1.0, base[0] * shade)),
                max(0.0, min(1.0, base[1] * shade)),
                max(0.0, min(1.0, base[2] * shade)),
            )

    texture = PandaTexture(name)
    if not texture.load(image):
        raise RuntimeError(f"Could not build procedural hospital texture: {name}")
    texture.setWrapU(PandaTexture.WM_repeat)
    texture.setWrapV(PandaTexture.WM_repeat)
    texture.generateRamMipmapImages()
    return Texture(texture, filtering="mipmap")


def create_hospital_textures() -> HospitalTextures:
    """Build reusable plaster, worn tile, ceiling, and industrial textures."""
    return HospitalTextures(
        plaster=_make_texture("aged_hospital_plaster", (0.9, 0.91, 0.87), 14),
        tile=_make_texture("cracked_hospital_tile", (0.92, 0.93, 0.9), 27, tile_grout=True),
        ceiling=_make_texture("water_stained_ceiling", (0.86, 0.88, 0.85), 31),
        sublevel=_make_texture("sublevel_stained_concrete", (0.82, 0.85, 0.85), 44),
        paper=_make_texture("aged_case_file_paper", (0.96, 0.94, 0.87), 58),
        metal=_make_texture("aged_hospital_metal", (0.72, 0.76, 0.74), 71),
        upholstery=_make_texture("worn_hospital_upholstery", (0.77, 0.8, 0.75), 83),
        observation_photo=_make_observation_photo(),
    )


def _make_observation_photo() -> Texture:
    width, height = 384, 128
    rng = Random(97)
    image = PNMImage(width, height, 3)
    floor_start = int(height * 0.68)
    for y in range(height):
        for x in range(width):
            shade = 0.31 if y < floor_start else 0.2 + 0.12 * (
                (y - floor_start) / (height - floor_start)
            )
            if 0.56 * width < x < 0.83 * width and 0.13 * height < y < floor_start:
                shade = 0.17
                if int(x) % 24 < 3 or int(y) % 31 < 2:
                    shade = 0.38
                if 0.61 * width < x < 0.64 * width and y > 0.19 * height:
                    shade = 0.46
            if 0.18 * width < x < 0.49 * width and 0.31 * height < y < floor_start:
                shade = 0.21
            if y >= floor_start and int(y) % 13 < 2:
                shade *= 0.72

            bed_top = 0.68 * height
            if 0.12 * width < x < 0.47 * width and bed_top < y < 0.81 * height:
                shade = 0.43 if y < bed_top + 8 else 0.19
            if 0.13 * width < x < 0.48 * width and abs(y - 0.83 * height) < 3:
                shade = 0.09

            patient_head = (
                ((x - 0.34 * width) / (0.028 * width)) ** 2
                + ((y - 0.50 * height) / (0.075 * height)) ** 2
            ) < 1
            patient_body = (
                0.40 * height < y < 0.70 * height
                and abs(x - 0.34 * width) < 0.035 * width
            )
            reflected_head = (
                ((x - 0.72 * width) / (0.018 * width)) ** 2
                + ((y - 0.34 * height) / (0.06 * height)) ** 2
            ) < 1
            reflected_body = (
                0.37 * height < y < 0.60 * height
                and abs(x - 0.72 * width) < 0.022 * width
            )
            if patient_head or patient_body:
                shade = 0.055
            elif reflected_head or reflected_body:
                shade = 0.085

            distance_x = abs(x - width / 2) / (width / 2)
            distance_y = abs(y - height / 2) / (height / 2)
            vignette = max(0.48, 1 - (distance_x**2 + distance_y**2) * 0.29)
            grain = rng.uniform(-0.045, 0.045)
            if (x * 13 + y * 7) % 211 == 0:
                grain -= 0.12
            shade = max(0.015, min(0.72, shade * vignette + grain))
            image.setXel(
                x,
                y,
                shade * 0.98,
                shade * 1.02,
                shade,
            )

    texture = PandaTexture("camera_04_archival_negative")
    if not texture.load(image):
        raise RuntimeError("Could not build the procedural camera 04 photograph.")
    texture.setWrapU(PandaTexture.WM_clamp)
    texture.setWrapV(PandaTexture.WM_clamp)
    texture.generateRamMipmapImages()
    return Texture(texture, filtering="mipmap")
