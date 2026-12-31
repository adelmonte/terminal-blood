#version 450
layout(push_constant) uniform Frame {
    vec2 viewport;
    vec4 color;
} frame;
layout(location = 0) out vec4 o;
void main() {
    o = vec4(frame.color.rgb * frame.color.a, frame.color.a);
}
