#version 450
layout(location = 0) in vec2 a_pos;
layout(push_constant) uniform Frame {
    vec2 viewport;
    vec4 color;
} frame;
void main() {
    gl_Position = vec4(a_pos / frame.viewport * 2.0 - 1.0, 0.0, 1.0);
}
