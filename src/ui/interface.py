"""Screen-space interface for menus, prompts, inventory, and story text."""

import math
import textwrap
from functools import lru_cache
from random import Random
from collections.abc import Mapping

from panda3d.core import PNMImage, Texture as PandaTexture
from ursina.texture import Texture
from ursina import Button, Entity, Text, camera, color, destroy, mouse, window

from src.inventory.journal import (
    JOURNAL_CATEGORIES,
    TOTAL_STORY_DOCUMENTS,
    journal_entries,
)


@lru_cache(maxsize=1)
def _paper_texture() -> Texture:
    """Clean aged paper: soft fibres and darkened edges that never fight the text."""
    rng, size = Random(5), 256
    image = PNMImage(size, size, 3)
    for y in range(size):
        for x in range(size):
            edge = min(x, y, size - 1 - x, size - 1 - y)
            shade = 1 - max(0, 22 - edge) * 0.011 + rng.uniform(-0.022, 0.015)
            image.setXel(x, y, 0.89 * shade, 0.845 * shade, 0.73 * shade)
    texture = PandaTexture("note_paper")
    texture.load(image)
    return Texture(texture)


class GameUI:
    def __init__(self, game) -> None:
        self.game = game
        self._screen_entities = []
        self.message_time = 0.0
        self.inventory_open = False
        self._screen_clock = 0.0
        self._menu_accent = None
        self._animate_menu_accent = False
        self._last_battery_state = None
        self._journal_category = "ALL"
        self._journal_selected: str | None = None
        self._document_record: Mapping[str, object] | None = None
        self._document_page = 0
        self._document_is_new = False
        self.objective = Text(
            parent=camera.ui,
            text="",
            position=(-0.48, 0.46),
            origin=(-0.5, 0.5),
            scale=0.72,
            color=color.rgb32(205, 215, 215),
        )
        self.location = Text(
            parent=camera.ui,
            text="",
            position=(0.48, 0.46),
            origin=(0.5, 0.5),
            scale=0.65,
            color=color.rgb32(143, 166, 171),
        )
        self.crosshair = Text(
            parent=camera.ui,
            text="+",
            position=(0, 0),
            origin=(0, 0),
            scale=0.9,
            color=color.rgb32(203, 213, 213),
        )
        self.prompt = Text(
            parent=camera.ui,
            text="",
            position=(0, -0.36),
            origin=(0, 0),
            scale=0.82,
            color=color.rgb32(228, 229, 219),
        )
        self.message_text = Text(
            parent=camera.ui,
            text="",
            position=(0, -0.43),
            origin=(0, 0),
            scale=0.75,
            color=color.rgb32(213, 183, 136),
        )
        self.battery_label = Text(
            parent=camera.ui,
            text="FLASHLIGHT  080%  /  CELLS  0",
            position=(-0.48, 0.365),
            origin=(-0.5, 0.5),
            scale=0.55,
            color=color.rgb32(150, 173, 174),
        )
        self.battery_track = Entity(
            parent=camera.ui,
            model="quad",
            position=(-0.395, 0.33),
            scale=(0.17, 0.008),
            color=color.rgb32(31, 42, 45),
        )
        self.battery_fill = Entity(
            parent=camera.ui,
            model="quad",
            position=(-0.395, 0.33),
            scale=(0.17, 0.008),
            color=color.rgb32(113, 145, 136),
        )
        backings = [
            Entity(parent=camera.ui, model="quad", position=position, scale=size, z=0.5,
                   color=color.rgba32(0, 0, 0, 150))
            for position, size in (((-0.19, 0.425), (0.62, 0.095)),)
        ]
        self._hud = [
            *backings,
            self.objective,
            self.location,
            self.crosshair,
            self.prompt,
            self.message_text,
            self.battery_label,
            self.battery_track,
            self.battery_fill,
        ]

    def update(self, dt: float) -> None:
        self._screen_clock += dt
        if self._animate_menu_accent and self._menu_accent is not None:
            self._menu_accent.scale_x = 0.17 + 0.015 * (
                0.5 + 0.5 * math.sin(self._screen_clock * 1.3)
            )
        self.message_time = max(0.0, self.message_time - dt)
        if self.message_time == 0:
            self.message_text.text = ""

    def set_objective(self, text: str) -> None:
        self.objective.text = self._wrap("OBJECTIVE  /  " + text, width=58)

    def set_location(self, text: str) -> None:
        self.location.text = text

    def set_prompt(self, text: str) -> None:
        self.prompt.text = text

    def notify(self, text: str, duration: float = 3.0) -> None:
        self.message_text.text = text
        self.message_time = duration

    def set_flashlight_battery(
        self,
        charge: float,
        spares: int,
        *,
        enabled: bool = True,
    ) -> None:
        percent = int(max(0, min(100, charge)))
        state = (percent, spares, enabled)
        if state == self._last_battery_state:
            return
        self._last_battery_state = state
        state_label = "ON" if enabled else "OFF"
        self.battery_label.text = (
            f"FLASHLIGHT {state_label}  {percent:03d}%  /  CELLS  {spares}"
        )
        width = 0.17 * percent / 100
        self.battery_fill.scale_x = max(width, 0.001)
        self.battery_fill.x = -0.48 + self.battery_fill.scale_x / 2
        self.battery_fill.color = (
            color.rgb32(83, 90, 88)
            if not enabled
            else color.rgb32(151, 76, 58)
            if percent <= 20
            else color.rgb32(113, 145, 136)
        )

    def _clear_screen(self) -> None:
        for entity in self._screen_entities:
            destroy(entity)
        self._screen_entities.clear()
        self._menu_accent = None
        self._animate_menu_accent = False

    def _set_hud_visible(self, visible: bool) -> None:
        for entity in self._hud:
            entity.enabled = visible

    def _panel(self, title: str, subtitle: str = "") -> None:
        self._clear_screen()
        self._set_hud_visible(False)
        self._screen_entities.append(
            Entity(
                parent=camera.ui,
                model="quad",
                scale=(float(window.aspect_ratio) * 2, 2),
                z=0.2,
                color=color.rgba32(5, 10, 15, 205),
                transparency=True,
            )
        )
        self._menu_accent = Entity(
            parent=camera.ui,
            model="quad",
            position=(0, 0.19),
            scale=(0.18, 0.006),
            z=0.1,
            color=color.rgb32(151, 64, 55),
        )
        self._screen_entities.append(self._menu_accent)
        heading = Text(
            parent=camera.ui,
            text=title,
            position=(0, 0.34),
            origin=(0, 0),
            scale=1.85,
            color=color.rgb32(229, 234, 231),
        )
        self._screen_entities.append(heading)
        if subtitle:
            caption = Text(
                parent=camera.ui,
                text=subtitle,
                position=(0, 0.25),
                origin=(0, 0),
                scale=0.75,
                color=color.rgb32(136, 158, 163),
            )
            self._screen_entities.append(caption)

    def _text(self, text: str, position, *, scale=0.75, color_value=None, origin=(0, 0)):
        label = Text(
            parent=camera.ui,
            text=text,
            position=position,
            origin=origin,
            scale=scale,
            color=color_value or color.rgb32(192, 204, 204),
        )
        self._screen_entities.append(label)
        return label

    @staticmethod
    def _wrap(text: str, width: int) -> str:
        return "\n".join(
            textwrap.fill(line, width=width) if line.strip() else ""
            for line in text.splitlines()
        )

    def _button(
        self,
        text: str,
        position,
        callback,
        *,
        enabled=True,
        scale=(0.46, 0.064),
        color_value=None,
    ):
        button = Button(
            parent=camera.ui,
            text=text,
            position=position,
            scale=scale,
            color=color_value or color.rgb32(20, 32, 39),
            highlight_color=color.rgb32(78, 43, 40),
            pressed_color=color.rgb32(123, 58, 49),
            text_color=color.rgb32(215, 224, 220),
            on_click=callback,
            enabled=enabled,
        )
        self._screen_entities.append(button)
        return button

    def show_main_menu(self, has_save: bool) -> None:
        self.game.suspend_controls()
        self._panel("THE LAST PATIENT", "ST. AGNES HOSPITAL  /  NIGHT SHIFT")
        self._animate_menu_accent = True
        self._button("NEW GAME", (0, 0.08), self.game.new_game)
        self._button("CONTINUE", (0, -0.01), self.game.continue_game, enabled=has_save)
        self._button("SETTINGS", (0, -0.10), self.show_settings)
        self._button("CONTROLS", (0, -0.19), self.show_controls)
        self._button("QUIT", (0, -0.28), self.game.quit_game)
        self._text("An abandoned hospital. One patient never left.", (0, -0.39), scale=0.68)
        self._text("WASD / ARROWS  MOVE     MOUSE  LOOK     E  INTERACT",
                   (0, -0.45), scale=0.55, color_value=color.rgb32(126, 145, 149))
        self._text("J  EVIDENCE JOURNAL", (0, -0.50), scale=0.5,
                   color_value=color.rgb32(126, 145, 149))

    def show_pause(self) -> None:
        self.game.suspend_controls()
        self._panel("PAUSED", "Progress is saved automatically at key moments.")
        self._button("RESUME", (0, 0.11), self.game.resume)
        self._button("SAVE GAME", (0, 0.02), self.game.save_game)
        self._button("SETTINGS", (0, -0.07), self.show_settings)
        self._button("CONTROLS", (0, -0.16), self.show_controls)
        self._button("MAIN MENU", (0, -0.25), self.game.return_to_menu)

    def show_settings(self) -> None:
        self.game.suspend_controls()
        sensitivity = int(self.game.mouse_sensitivity)
        self._panel("SETTINGS", "Difficulty changes enemy behavior and save with your progress.")
        self._button(
            f"MOUSE SENSITIVITY  /  {sensitivity}",
            (0, 0.14),
            self.game.cycle_sensitivity,
        )
        self._button(
            f"FLASHLIGHT BRIGHTNESS  /  {int(self.game.flashlight_brightness * 100)}%",
            (0, 0.04),
            self.game.cycle_flashlight_brightness,
        )
        self._button(
            f"DIFFICULTY  /  {self.game.difficulty.upper()}",
            (0, -0.06),
            self.game.cycle_difficulty,
        )
        self._button("BACK", (0, -0.16), self.game.return_from_settings)

    def show_controls(self) -> None:
        self.game.suspend_controls()
        self._panel("CONTROLS", "Survival depends on patience, not speed.")
        self._text(
            "W A S D / ARROWS     Move\n"
            "MOUSE       Look\n"
            "SHIFT       Run (louder)\n"
            "CTRL        Crouch (quieter)\n"
            "E           Interact / read\n"
            "E           Hide / leave a hiding place\n"
            "F           Flashlight / battery cells\n"
            "I           Inventory\n"
            "J           Evidence journal\n"
            "ESC         Pause\n"
            "NUMBER KEYS + ENTER   Keypad code",
            (0, 0.02),
            scale=0.9,
        )
        self._button("BACK", (0, -0.25), self.game.return_from_settings)

    def show_inventory(self) -> None:
        self.inventory_open = True
        self.game.suspend_controls()
        inventory = self.game.inventory
        self._panel("CARRIED ITEMS", "I OR ESC TO CLOSE  /  J OPENS THE EVIDENCE JOURNAL")
        if not inventory:
            self._text("No evidence collected yet.", (0, 0.06))
        else:
            lines = []
            for item in inventory.values():
                marker = "DOCUMENT" if item.get("document") else "ITEM"
                lines.append(f"{marker}  /  {item['title']}\n    {item['description']}")
            self._text("\n\n".join(lines), (0, 0.04), scale=min(0.68, 8.0 / max(1, len(lines) * 2.6) * 0.68 + 0.2))
        self._button("CLOSE", (0, -0.34), self.game.close_inventory)

    def show_journal(self, category: str | None = None) -> None:
        if category is not None:
            self._journal_category = category
        catalog = {
            item_id: {
                "title": item.title,
                "description": item.description,
                "document": item.is_document,
                "text": item.document_text,
                "category": item.document_category,
                "date": item.document_date,
                "author": item.document_author,
                "document_type": item.document_type,
                "audio_clip": item.audio_clip or "",
                "connection": item.connection,
            }
            for item_id, item in self.game.hospital.items.items()
            if item.is_document
        }
        all_documents = journal_entries(self.game.inventory, catalog)
        documents = journal_entries(
            self.game.inventory,
            catalog,
            self._journal_category,
        )
        document_ids = [
            item_id for item_id, _, discovered in documents if discovered
        ]
        if self._journal_selected not in document_ids:
            self._journal_selected = document_ids[0] if document_ids else None

        self.game.suspend_controls()
        self._clear_screen()
        self._set_hud_visible(False)
        aspect = float(window.aspect_ratio)
        frame_width = aspect * 0.92
        self._screen_entities.append(
            Entity(
                parent=camera.ui,
                model="quad",
                scale=(aspect * 2, 2),
                z=0.2,
                color=color.rgb32(3, 7, 10),
            )
        )
        self._screen_entities.append(
            Entity(
                parent=camera.ui,
                model="quad",
                scale=(frame_width, 0.94),
                z=0.1,
                color=color.rgb32(16, 24, 27),
            )
        )
        left_x = -frame_width / 2 + 0.07
        self._text(
            "INVESTIGATION JOURNAL",
            (left_x, 0.405),
            scale=0.88,
            origin=(-0.5, 0.5),
            color_value=color.rgb32(220, 226, 219),
        )
        self._text(
            "ST. AGNES HOSPITAL  /  CASE FILE 07",
            (left_x, 0.345),
            scale=0.48,
            origin=(-0.5, 0.5),
            color_value=color.rgb32(126, 148, 151),
        )
        self._text(
            f"RECOVERED  {sum(discovered for _, _, discovered in all_documents):02d} "
            f"/ {TOTAL_STORY_DOCUMENTS:02d}",
            (-left_x, 0.39),
            scale=0.53,
            origin=(0.5, 0.5),
            color_value=color.rgb32(177, 187, 174),
        )
        self._text(
            "Dark entries mark evidence still hidden in the hospital.",
            (left_x, 0.29),
            scale=0.48,
            origin=(-0.5, 0.5),
            color_value=color.rgb32(149, 159, 154),
        )

        tab_spacing = frame_width * 0.14
        for index, tab in enumerate(JOURNAL_CATEGORIES):
            label = {
                "RECORDING": "AUDIO",
                "PHOTOGRAPH": "PHOTO",
            }.get(tab, tab)
            self._button(
                label,
                (-(len(JOURNAL_CATEGORIES) - 1) * tab_spacing / 2
                 + index * tab_spacing, 0.215),
                lambda selected=tab: self.show_journal(selected),
                scale=(min(0.21, tab_spacing * 0.93), 0.046),
                color_value=(
                    color.rgb32(104, 50, 43)
                    if tab == self._journal_category
                    else color.rgb32(26, 38, 42)
                ),
            )

        self._screen_entities.extend((
            Entity(
                parent=camera.ui,
                model="quad",
                position=(-0.48, -0.07),
                scale=(0.5, 0.55),
                z=0.06,
                color=color.rgb32(21, 30, 33),
            ),
            Entity(
                parent=camera.ui,
                model="quad",
                position=(0.245, -0.07),
                scale=(0.9, 0.55),
                z=0.05,
                color=color.rgb32(174, 170, 151),
            ),
        ))
        self._text(
            "EVIDENCE CATALOG",
            (-0.69, 0.17),
            scale=0.5,
            origin=(-0.5, 0.5),
            color_value=color.rgb32(151, 170, 165),
        )
        if documents:
            for index, (item_id, record, discovered) in enumerate(documents):
                title = (
                    str(record.get("title", item_id))
                    if discovered
                    else "UNDISCOVERED RECORD"
                )
                category_name = str(record.get("category", "ARCHIVE")).upper()
                self._button(
                    f"{category_name[:4]}  /  {title[:20]}",
                    (-0.48, 0.105 - index * 0.055),
                    lambda selected=item_id: self._open_journal_document(selected),
                    enabled=discovered,
                    scale=(0.46, 0.047),
                    color_value=(
                        color.rgb32(74, 50, 43)
                        if discovered and item_id == self._journal_selected
                        else color.rgb32(23, 30, 32)
                        if not discovered
                        else color.rgb32(31, 42, 43)
                    ),
                )
        else:
            self._text(
                "No files in this category yet.",
                (-0.68, 0.08),
                scale=0.55,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(176, 178, 163),
            )

        selected_record: Mapping[str, object] | None = next(
            (
                record
                for item_id, record, discovered in documents
                if discovered and item_id == self._journal_selected
            ),
            None,
        )
        if selected_record is None:
            self._text(
                "FILES NOT YET RECOVERED",
                (0.24, -0.04),
                scale=0.7,
                color_value=color.rgb32(73, 83, 79),
            )
        else:
            self._text(
                str(selected_record.get("category", "EVIDENCE")).upper(),
                (-0.15, 0.16),
                scale=0.48,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(107, 69, 51),
            )
            self._text(
                self._wrap(str(selected_record.get("title", "Untitled")), width=36),
                (-0.15, 0.09),
                scale=0.78,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(38, 44, 42),
            )
            self._text(
                f"{selected_record.get('date', 'UNDATED')}   /   "
                f"{selected_record.get('author', 'Unknown')}",
                (-0.15, -0.015),
                scale=0.46,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(83, 89, 80),
            )
            self._text(
                "FILE SUMMARY",
                (-0.15, -0.09),
                scale=0.48,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(107, 69, 51),
            )
            self._text(
                self._wrap(str(selected_record.get("description", "")), width=50),
                (-0.15, -0.15),
                scale=0.58,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(67, 75, 70),
            )
            self._text(
                "STORY CONNECTION",
                (-0.15, -0.24),
                scale=0.48,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(113, 67, 51),
            )
            self._text(
                self._wrap(
                    str(selected_record.get("connection", "This evidence has no known connection yet.")),
                    width=54,
                ),
                (-0.15, -0.29),
                scale=0.52,
                origin=(-0.5, 0.5),
                color_value=color.rgb32(67, 75, 70),
            )
            if self._journal_selected is not None:
                self._button(
                    "OPEN FULL DOCUMENT",
                    (0.24, -0.40),
                    lambda selected=self._journal_selected: self._open_journal_document(selected),
                    scale=(0.42, 0.05),
                    color_value=color.rgb32(92, 52, 42),
                )

        self._text(
            "J / ESC  CLOSE     I  CARRIED ITEMS",
            (0, -0.465),
            scale=0.48,
            color_value=color.rgb32(132, 151, 151),
        )
        mouse.locked = False
        mouse.visible = True

    def _open_journal_document(self, item_id: str) -> None:
        self._journal_selected = item_id
        self.game.open_journal_document(item_id)

    @staticmethod
    def _document_frame_size(aspect_ratio: float) -> tuple[float, float]:
        if not math.isfinite(aspect_ratio) or aspect_ratio <= 0:
            raise ValueError("Screen aspect ratio must be a positive finite number.")
        return aspect_ratio * 0.88, 0.9

    @staticmethod
    def _document_text_layout(
        record: Mapping[str, object],
        aspect_ratio: float,
    ) -> tuple[int, int, list[str]]:
        page_width, _ = GameUI._document_frame_size(aspect_ratio)
        wrap_width = max(36, int((page_width - 0.18) * 44))
        document_type = str(record.get("document_type", "report")).lower()
        lines_per_page = 2 if document_type == "photograph" else 8
        pages = GameUI._document_pages(
            str(record.get("text", "")),
            width=wrap_width,
            lines_per_page=lines_per_page,
        )
        return wrap_width, lines_per_page, pages

    @staticmethod
    def _document_pages(text: str, *, width: int = 66, lines_per_page: int = 8) -> list[str]:
        lines = []
        for paragraph in text.splitlines():
            if paragraph.strip():
                lines.extend(textwrap.wrap(paragraph, width=width))
            else:
                lines.append("")
        if not lines:
            lines.append("No readable text was recovered.")
        return [
            "\n".join(lines[start : start + lines_per_page])
            for start in range(0, len(lines), lines_per_page)
        ]

    def show_document(
        self,
        record: Mapping[str, object],
        *,
        new_evidence: bool = False,
    ) -> None:
        self._document_record = record
        self._document_page = 0
        self._document_is_new = new_evidence
        self._render_document()

    def scroll_document(self, direction: int) -> None:
        if self._document_record is None:
            return
        page = max(0, min(self._page_count - 1, self._document_page + direction))
        if page != self._document_page:
            self._document_page = page
            self._render_document()

    def _quad(self, position, size, z, tint, **extra):
        entity = Entity(parent=camera.ui, model="quad", position=position, scale=size,
                        z=z, color=tint, **extra)
        self._screen_entities.append(entity)
        return entity

    def _render_document(self) -> None:
        record = self._document_record
        if record is None:
            return
        self.game.suspend_controls()
        self._clear_screen()
        self._set_hud_visible(False)
        kind = str(record.get("document_type", "report")).lower()
        heading, accent = {
            "medical": ("Confidential patient record", (52, 98, 84)),
            "research": ("Project Lantern, internal research", (48, 88, 100)),
            "security": ("St. Agnes security report", (130, 45, 35)),
            "personal": ("Private letter, never sent", (125, 70, 40)),
            "recording": ("Cassette transcript", (130, 45, 35)),
            "photograph": ("Security archive photograph", (90, 60, 45)),
        }.get(kind, ("Recovered evidence", (100, 65, 45)))
        accent, ink = color.rgb32(*accent), color.rgb32(28, 24, 20)
        typed = kind in ("security", "research", "recording")
        width = min(1.1, float(window.aspect_ratio) * 0.64)
        left = -width / 2 + 0.07

        pages = self._document_pages(
            str(record.get("text", "")),
            width=int((width - 0.14) / (0.0168 if typed else 0.0138)),
            lines_per_page=3 if kind == "photograph" else 6 if kind == "recording" else 8,
        )
        self._page_count = len(pages)
        self._document_page = min(self._document_page, len(pages) - 1)

        self._quad((0, 0), (4, 2), 0.4, color.rgba32(4, 5, 7, 190))
        self._quad((0.014, -0.016), (width, 0.68), 0.3, color.rgb32(0, 0, 0))
        self._quad((0, 0), (width, 0.68), 0.2, color.white, texture=_paper_texture())
        self._quad((0, 0.12), (width - 0.14, 0.004), 0.1, accent)

        def write(text, y, scale, tint=ink, x=left, origin=(-0.5, 0.5), font=None):
            label = self._text(text, (x, y), scale=scale, origin=origin, color_value=tint)
            if font:
                label.font = font
            label.line_height = 1.3
            return label

        new = "  (new evidence)" if self._document_is_new else ""
        write(heading + new, 0.31, 0.95, accent)
        write(self._wrap(str(record.get("title", "Recovered document")), 36), 0.265, 1.65)
        write(f"{record.get('date', 'Undated')}   |   {record.get('author', 'Unknown')}",
              0.16, 0.85, color.rgb32(85, 74, 62))
        body_y = 0.09
        if kind == "photograph":
            size = (min(width - 0.2, 0.6), 0.18)
            self._quad((0, 0.0), (size[0] + 0.03, size[1] + 0.03), 0.1, color.rgb32(235, 232, 220))
            self._quad((0, 0.0), size, 0.05, color.white,
                       texture=self.game.hospital.textures.observation_photo)
            body_y = -0.11
        clip = record.get("audio_clip")
        if kind == "recording" and clip:
            self._button("Play recording", (-0.17, 0.085), lambda: self.game.audio.play(clip, volume=0.4),
                         scale=(0.3, 0.05), color_value=accent)
            self._button("Stop", (0.17, 0.085), lambda: self.game.audio.stop(clip),
                         scale=(0.3, 0.05), color_value=accent)
            body_y = 0.04
        write(pages[self._document_page], body_y, 1.1, font="VeraMono.ttf" if typed else None)
        write(f"Page {self._document_page + 1} of {len(pages)}", -0.245, 0.85, x=0, origin=(0, 0))
        if self._document_page > 0:
            self._button("Previous", (-0.3, -0.245), lambda: self.scroll_document(-1),
                         scale=(0.22, 0.05), color_value=accent)
        if self._document_page < len(pages) - 1:
            self._button("Next page", (0.3, -0.245), lambda: self.scroll_document(1),
                         scale=(0.22, 0.05), color_value=accent)
        self._button("Close (E or Esc)", (0, -0.3), lambda: self.game.input("escape"),
                     scale=(0.32, 0.045), color_value=color.rgb32(60, 40, 34))

    def show_code_entry(self, label: str) -> None:
        self.game.suspend_controls()
        self._panel("KEYPAD", label)
        self.code_label = self._text("", (0, 0.04), scale=1.2)
        self._text("Type the code, then press ENTER. BACKSPACE edits; ESC cancels.", (0, -0.1), scale=0.67)
        self.update_code_entry("")

    def update_code_entry(self, code: str) -> None:
        if hasattr(self, "code_label") and self.code_label:
            self.code_label.text = "  ".join(code) if code else "_  _  _  _"

    def show_terminal(self, title: str, text: str) -> None:
        self.game.suspend_controls()
        self._panel(title.upper(), "E OR ENTER TO CLOSE")
        self._text(text, (0, 0.04), scale=0.78)

    def show_ending(self, victory: bool) -> None:
        self.game.suspend_controls()
        if victory:
            self._panel("YOU MADE IT OUT", "THE LAST PATIENT  /  END")
            self._text(
                "Cold air. An open road. Patient 07 walks out of St. Agnes.\n"
                "Behind you, one window lights up. Someone is wearing your name.",
                (0, 0.08),
                scale=0.83,
            )
        else:
            self._panel("THE WARDEN FOUND YOU", "THE HOSPITAL HAS NOT FINISHED WITH YOU")
            self._text("The corridor lights flicker once. Then there is only breathing.", (0, 0.07))
        self._button("MAIN MENU", (0, -0.2), self.game.return_to_menu)

    def close_modal(self) -> None:
        self._clear_screen()
        self.code_label = None
        self.inventory_open = False
        self.game.resume()
