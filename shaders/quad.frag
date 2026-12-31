#version 450
layout(location = 0) in vec2 v_uv;
layout(location = 1) in vec4 v_color;
layout(location = 2) flat in int v_kind;
layout(set = 0, binding = 0) uniform sampler2D u_atlas;
layout(location = 0) out vec4 o;
void main() {
    if (v_kind == 0) {
        o = vec4(v_color.rgb * v_color.a, v_color.a);
    } else if (v_kind == 1) {
        float a = texture(u_atlas, v_uv).a * v_color.a;
        o = vec4(v_color.rgb * a, a);
    } else {
        o = texture(u_atlas, v_uv) * v_color.a;
    }
}
