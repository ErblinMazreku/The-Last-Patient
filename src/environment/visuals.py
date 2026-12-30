"""Rendering layer: per-pixel lighting, fog, film grade and dust. No gameplay logic."""
import math
import random

from panda3d.core import PTA_LVecBase4f, LVecBase4f
from src.environment.bevel import soften
from src.environment.batching import batch
from ursina import window, Entity, Mesh, Shader, Text, Vec3, camera, color, scene, time

MAX_LIGHTS = 10

WORLD = Shader(language=Shader.GLSL, vertex="""#version 140
uniform mat4 p3d_ModelViewProjectionMatrix, p3d_ModelMatrix;
in vec4 p3d_Vertex, p3d_Color;
out vec3 wp; out vec4 vc;
void main(){
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    wp = (p3d_ModelMatrix * p3d_Vertex).xyz; vc = p3d_Color;
}""", fragment="""#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
uniform vec4 lpos[10], lcol[10];
uniform vec3 eye, look;
uniform float torch, gloss, glow, grime;
in vec3 wp; in vec4 vc; out vec4 frag;
float hash(vec3 p){ return fract(sin(dot(p, vec3(12.9,78.2,37.7))) * 43758.5); }
float noise(vec3 p){
    vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x), mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x), mix(hash(i+vec3(0,1,1)),hash(i+vec3(1)),f.x),f.y),f.z);
}
void main(){
    vec3 V = normalize(eye - wp);
    vec3 N = normalize(cross(dFdx(wp), dFdy(wp)));
    if(dot(N,V) < 0.) N = -N;
    vec3 a = abs(N);
    vec2 uv = a.y > .6 ? wp.xz : (a.x > a.z ? wp.zy : wp.xy);   // world-space: no stretching
    vec3 tex = texture(p3d_Texture0, uv * .42).rgb;
    float blotch = noise(wp*1.3)*.65 + noise(wp*5.)*.35;
    vec3 base = (p3d_ColorScale * vc).rgb * tex;
    base *= mix(1., .45 + .85*blotch, grime);
    float wall = 1. - step(.6, a.y);
    float drip = smoothstep(.55,.85, noise(vec3(uv.x*4., uv.y*.35, 1.)));
    base *= 1. - wall*grime*drip*.45*smoothstep(1.,4.2,wp.y);
    // contact darkening where walls meet floor and ceiling (upper storey only)
    if(wp.y > -.3) base *= 1. - wall*.55*(1.-smoothstep(0.,.8,wp.y)) - wall*.35*smoothstep(3.5,4.4,wp.y);
    // surface relief from the texture
    float h = dot(tex, vec3(.33));
    N = normalize(N - (dFdx(h)*normalize(dFdx(wp)) + dFdy(h)*normalize(dFdy(wp))) * grime*.8);
    float wet = gloss * (.35 + smoothstep(.45,.75, noise(wp*.7)));
    vec3 light = vec3(.06,.075,.092), spec = vec3(0);
    for(int i=0;i<10;i++){
        vec3 d = lpos[i].xyz - wp; float dist = length(d); vec3 L = d/dist;
        float att = pow(clamp(1. - dist/lpos[i].w, 0., 1.), 2.);
        light += lcol[i].rgb * att * max(dot(N,L), .06);
        spec += lcol[i].rgb * att * pow(max(dot(N, normalize(L+V)),0.), 60.);
    }
    float outside = step(wp.z, -32.2) * step(-18., wp.x);
    light += vec3(.16,.21,.34) * outside * (.6 + .4*N.y);   // moonlight
    vec3 d = wp - eye; float dist = length(d); vec3 L = d/dist;
    float c = dot(L, look);
    float cone = smoothstep(.86,.97,c)*.75 + smoothstep(.975,.995,c)*.35 + smoothstep(.6,.95,c)*.07;
    float beam = torch * cone / (1. + .025*dist*dist) * mix(.28, 1., smoothstep(.4, 4., dist));  // no close-range glare
    light += vec3(1.,.95,.84) * beam * max(dot(N,-L), 0.) * 2.7;
    spec += vec3(1.,.95,.84) * beam * pow(max(dot(N,V),0.), 80.);
    vec3 col = base*light + spec*wet;
    col /= 1. + max(col - .5, 0.)*1.4;   // roll off glare on nearby walls
    col = mix(col, (p3d_ColorScale*vc).rgb*1.35, glow);
    float fog = 1. - exp(-pow(dist*.052, 1.6));
    fog *= 1. - .45*outside;
    fog *= .85 + .3*noise(wp*.35 + vec3(0,0,eye.z*.02));
    col = mix(col, vec3(.012,.018,.023), clamp(fog,0.,1.) * (1.-glow*.7));
    frag = vec4(col, 1.);
}""")

FILM = Shader(language=Shader.GLSL, fragment="""#version 140
uniform sampler2D tex;
uniform float clock, danger;
in vec2 uv; out vec4 frag;
void main(){
    vec2 c = uv - .5; float r = dot(c,c);
    vec2 off = c * r * (.010 + danger*.035);
    vec3 col = vec3(texture(tex, uv+off).r, texture(tex, uv).g, texture(tex, uv-off).b);
    vec3 bloom = vec3(0);
    for(int i=0;i<12;i++){
        float a = float(i)*2.399, d = .004 + .0016*float(i);
        bloom += max(texture(tex, uv + vec2(cos(a), sin(a)*1.7)*d).rgb - .6, 0.);
    }
    col += bloom * .16;
    col = col*(1.+col*.25)/(1.+col*.3);
    float lum = dot(col, vec3(.3,.59,.11));
    col = mix(vec3(lum), col, .82) * mix(vec3(.9,1.02,1.08), vec3(1.06,1.,.94), smoothstep(.05,.6,lum));
    col *= 1. - smoothstep(.08,.55,r)*.85;
    col += vec3(.22,0,0) * danger * r * (1.4 + sin(clock*7.));
    col += (fract(sin(dot(uv*vec2(913.,527.) + fract(clock), vec2(12.99,78.23)))*43758.5) - .5) * .045;
    frag = vec4(col, 1.);
}""")

GLOWING = ("flickering_light", "fluorescent_diffuser", "warden_eye", "monitor_recording_light",
           "broken_monitor_signal_trace", "sublevel_screen", "containment_status_bar", "radio_display")


class Atmosphere(Entity):
    def __init__(self, game):
        super().__init__(name="atmosphere")
        self.game = game
        window.color = color.black
        self.clock = 0.0
        hospital = game.hospital
        # (position, colour, radius, lamp entity or None). Lamp colour drives flicker.
        self.lights = []
        for lamp, base, _, _ in hospital.flicker_lamps:
            red = base.r > base.g * 1.5
            tint = (.85, .12, .08) if red else (.55, .68, .62)
            self.lights.append((lamp.world_position - Vec3(0, .45, 0), tint, 8.5, lamp, base))

        for position, tint in hospital.room_lights:
            steady = Entity(color=color.white)
            self.lights.append((position, tint, 7.5, steady, color.white))

        print("softened objects:", soften(game.enemy))
        static = []
        doors = set(hospital.doors.values())
        lamps = {entry[0] for entry in hospital.flicker_lamps}
        for entity in list(scene.entities):
            if entity.is_empty() or entity.model is None or isinstance(entity, Text) or entity.has_ancestor(camera) \
                    or entity.has_ancestor(camera.ui) or entity in (camera, camera.ui):
                continue
            name = entity.name
            item = str(getattr(entity, "item_id", ""))
            glow = 1.0 if name in GLOWING else .55 if item.startswith(("battery", "fuse")) else 0.0
            gloss = .9 if "floor" in name else .5 if any(
                k in name for k in ("metal", "sink", "rail", "iv_", "bed", "gurney", "glass")) else .08
            entity.shader = WORLD
            entity.set_shader_input("glow", glow)
            entity.set_shader_input("gloss", gloss)
            entity.set_shader_input("grime", 0.0 if entity.has_ancestor(game.enemy) else 1.0)
            # Anything that moves, flickers, vanishes or can be used stays separate.
            if entity not in lamps and not entity.has_ancestor(game.enemy) \
                    and not getattr(entity, "interaction_kind", None) \
                    and not any(entity == d or entity.has_ancestor(d) for d in doors):
                static.append((entity, glow, gloss))
        print("batched %d objects into %d groups" % batch(static, WORLD))

        # The shader now draws the beam; hide the old flat cone and tidy the lens.
        game.flashlight_beam.hide()
        for part in camera.children:
            if isinstance(part, Entity) and part.model and part != game.flashlight_beam and part.z > .6:
                if part.scale_z < .03:
                    part.hide()  # floated alone: the torch body model does not load

        self._upload()
        camera.shader = FILM
        camera.set_shader_input("clock", 0.0)
        camera.set_shader_input("danger", 0.0)

        points = [Vec3(random.uniform(-4, 4), random.uniform(-2, 2), random.uniform(-4, 4))
                  for _ in range(220)]
        self.dust = Entity(model=Mesh(vertices=points, mode="point", thickness=.012),
                           color=color.rgba32(190, 200, 190, 55))

    def _upload(self):
        eye = camera.world_position
        near = sorted(self.lights, key=lambda l: (l[0] - eye).length_squared())[:MAX_LIGHTS]
        pos, col = PTA_LVecBase4f(), PTA_LVecBase4f()
        for i in range(MAX_LIGHTS):
            if i < len(near):
                p, tint, radius, lamp, base = near[i]
                level = (lamp.color.g + lamp.color.r) / max(.01, base.g + base.r)
                level = level if level > .9 else .1
                pos.push_back(LVecBase4f(p.x, p.y, p.z, radius))
                col.push_back(LVecBase4f(*(c * level for c in tint), 1))
            else:
                pos.push_back(LVecBase4f(0, -999, 0, 1))
                col.push_back(LVecBase4f(0, 0, 0, 0))
        look = camera.forward
        scene.set_shader_input("lpos", pos)
        scene.set_shader_input("lcol", col)
        scene.set_shader_input("eye", Vec3(*eye))
        scene.set_shader_input("look", Vec3(*look))
        game = self.game
        torch = game.flashlight_level * game.flashlight_brightness
        if 0 < game.flashlight_charge < 15 and random.random() < .06:
            torch *= .3
        scene.set_shader_input("torch", float(torch))

    def update(self):
        self.clock += time.dt
        self._upload()
        danger = 0.0
        if self.game.gameplay_active:
            distance = (self.game.enemy.position - self.game.player.position).length()
            danger = max(0.0, 1 - distance / 12)
        camera.set_shader_input("clock", self.clock % 100)
        camera.set_shader_input("danger", danger)
        eye = camera.world_position
        self.dust.position = eye + Vec3(math.sin(self.clock * .17) * .25,
                                        math.sin(self.clock * .11) * .2,
                                        math.cos(self.clock * .13) * .25)
