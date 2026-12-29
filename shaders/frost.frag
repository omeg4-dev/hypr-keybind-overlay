#version 440
// Heavy blur of the captured screen. Drawn once per opening into a small texture; both pieces of glass only look it up.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float blur;        // blur radius, logical px
    float sat;         // colour strength
    vec2 screen;       // screen size, logical px
};
layout(binding = 1) uniform sampler2D frame;

void main() {
    vec2 p = qt_TexCoord0 * screen;
    vec3 c = vec3(0.0); float w = 0.0, lod = max(0.0, log2(blur * 0.42));
    for (int i = 0; i < 48; i++) {                       // golden-angle disc on mip levels, gaussian weights
        float f = (float(i) + 0.5) / 48.0, a = float(i) * 2.39996, k = exp(-2.2 * f);
        c += textureLod(frame, clamp((p + blur * sqrt(f) * vec2(cos(a), sin(a))) / screen, vec2(0.001), vec2(0.999)), lod).rgb * k; w += k;
    }
    c /= w;
    fragColor = vec4(clamp(mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, sat), 0.0, 1.0), 1.0);
}
