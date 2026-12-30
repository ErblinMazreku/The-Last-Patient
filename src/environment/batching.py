"""Merge static scenery into a few meshes so the game draws far less each frame."""
from ursina import Entity, scene


def batch(candidates, shader):
    groups = {}
    for entity, glow, gloss in candidates:
        key = (glow, gloss, int(entity.world_x // 14), int(entity.world_z // 14), int(entity.world_y < -.6))
        groups.setdefault(key, []).append(entity)
    for (glow, gloss, *_), entities in groups.items():
        holder = Entity(name="static_batch", shader=shader)
        holder.set_shader_input("glow", glow)
        holder.set_shader_input("gloss", gloss)
        holder.set_shader_input("grime", 1.0)
        merged = holder.attachNewNode("merged")
        for entity in entities:
            piece = entity.model.copyTo(merged)
            piece.setTransform(entity.model.getTransform(scene))
            piece.clearShader()
            piece.setColorScale(entity.color)
            if entity.texture:
                piece.setTexture(entity.texture._texture, 1)
            entity.model.hide()  # the entity and its collider stay exactly as they were
        merged.flattenStrong()
    return len(candidates), len(groups)
