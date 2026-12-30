"""Factory helpers for objects the player can interact with."""

from ursina import Entity, color


def make_interactable(
    name: str,
    position: tuple[float, float, float],
    scale: tuple[float, float, float],
    tint,
    kind: str,
    *,
    model: str = "cube",
    collider: str | None = "box",
    **properties,
) -> Entity:
    entity = Entity(
        name=name,
        model=model,
        position=position,
        scale=scale,
        color=tint,
        collider=collider,
    )
    entity.interaction_kind = kind
    for key, value in properties.items():
        setattr(entity, key, value)
    return entity


def make_door(
    name: str,
    position: tuple[float, float, float],
    scale: tuple[float, float, float],
    *,
    locked_by: str | None = None,
) -> Entity:
    door = make_interactable(
        name,
        position,
        scale,
        color.rgb32(70, 82, 91),
        "door",
        locked_by=locked_by,
        is_open=False,
    )
    narrow_x = scale[0] < scale[2]
    for side in (-1, 1):
        if narrow_x:
            panel_position = (side * 0.53, 0, 0)
            panel_scale = (0.035, 0.84, 0.86)
            kick_position = (side * 0.54, -0.39, 0)
            kick_scale = (0.025, 0.16, 0.78)
            handle_position = (side * 0.55, 0.02, -0.28)
            handle_scale = (0.035, 0.1, 0.045)
            hinge_positions = (
                (side * 0.53, 0.35, -0.42),
                (side * 0.53, -0.35, -0.42),
            )
            hinge_scale = (0.045, 0.055, 0.11)
        else:
            panel_position = (0, 0, side * 0.53)
            panel_scale = (0.86, 0.84, 0.035)
            kick_position = (0, -0.39, side * 0.54)
            kick_scale = (0.78, 0.16, 0.025)
            handle_position = (-0.28, 0.02, side * 0.55)
            handle_scale = (0.045, 0.1, 0.035)
            hinge_positions = (
                (-0.42, 0.35, side * 0.53),
                (-0.42, -0.35, side * 0.53),
            )
            hinge_scale = (0.11, 0.055, 0.045)
        Entity(
            parent=door,
            model="cube",
            position=panel_position,
            scale=panel_scale,
            color=color.rgb32(79, 91, 95),
            name="door_recessed_panel",
        )
        Entity(
            parent=door,
            model="cube",
            position=kick_position,
            scale=kick_scale,
            color=color.rgb32(65, 74, 75),
            name="scuffed_door_kick_plate",
        )
        Entity(
            parent=door,
            model="cube",
            position=handle_position,
            scale=handle_scale,
            color=color.rgb32(157, 153, 129),
            name="worn_door_handle",
        )
        for hinge_position in hinge_positions:
            Entity(
                parent=door,
                model="cube",
                position=hinge_position,
                scale=hinge_scale,
                color=color.rgb32(68, 76, 75),
                name="door_hinge",
            )
    return door


def make_pickup(
    name: str,
    position: tuple[float, float, float],
    *,
    item_id: str,
    title: str,
    description: str,
    document_text: str = "",
    tint=color.rgb32(205, 193, 150),
    scale: tuple[float, float, float] = (0.34, 0.08, 0.46),
    document_category: str = "EVIDENCE",
    document_date: str = "UNDATED",
    document_author: str = "Unknown",
    document_type: str = "report",
    audio_clip: str | None = None,
    connection: str = "",
) -> Entity:
    pickup = make_interactable(
        name,
        position,
        scale,
        tint,
        "pickup",
        collider="box",
        item_id=item_id,
        title=title,
        description=description,
        document_text=document_text,
        is_document=bool(document_text),
        document_category=document_category,
        document_date=document_date,
        document_author=document_author,
        document_type=document_type,
        audio_clip=audio_clip,
        connection=connection,
    )
    pickup.interaction_base_color = tint
    pickup.interaction_highlight_color = color.rgb32(
        int((tint.r + (1 - tint.r) * 0.35) * 255),
        int((tint.g + (1 - tint.g) * 0.35) * 255),
        int((tint.b + (1 - tint.b) * 0.35) * 255),
    )
    return pickup


def make_panel(name: str, position: tuple[float, float, float], panel_id: str) -> Entity:
    return make_interactable(
        name,
        position,
        (0.5, 0.75, 0.13),
        color.rgb32(42, 75, 83),
        "panel",
        panel_id=panel_id,
    )


def make_switch(name: str, position: tuple[float, float, float], switch_id: str) -> Entity:
    return make_interactable(
        name,
        position,
        (0.22, 0.42, 0.16),
        color.rgb32(162, 111, 55),
        "power_switch",
        switch_id=switch_id,
    )
