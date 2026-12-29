#version 440
// Frosted glass panel: the blurred screen (frost.frag) made milky and finely grained inside a rounded box.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float radius;      // corner radius, logical px
    float pad;         // transparent margin around the box (room for the shadow)
    float tintA;       // tint strength
    float gain;        // brightness of what shines through
    float edge;        // hairline strength
    float grain;       // frost grain strength
    float shadow;      // drop shadow strength
    float hasFrameF;   // 0 = no captured frame: plain tinted glass
    float lumCap;      // highest brightness that shines through (keeps text readable)
    float lightF;      // 1 = light theme: lift dark spots instead of dimming bright ones
    vec2 size;         // item size incl. pad
    vec2 origin;       // item position on the screen
    vec2 screen;       // screen size, logical px
    vec4 tint;
    vec4 accent;
};
layout(binding = 1) uniform sampler2D frame;   // blurred, small

float sdBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - r; }
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }

void main() {
    vec2 p = qt_TexCoord0 * size, c = size * 0.5, hb = c - pad, q = p - c;
    float d = sdBox(q, hb, radius);
    vec2 e = vec2(0.5, 0.0);
    vec2 n = vec2(sdBox(q + e.xy, hb, radius) - sdBox(q - e.xy, hb, radius), sdBox(q + e.yx, hb, radius) - sdBox(q - e.yx, hb, radius));
    n = length(n) > 1e-4 ? normalize(n) : vec2(0.0);

    float aa = fwidth(d), inside = 1.0 - smoothstep(-aa, aa * 0.5, d);
    vec4 col = vec4(0.0);

    if (inside > 0.0) {
        vec3 g = hasFrameF > 0.5 ? texture(frame, (origin + p) / screen).rgb : tint.rgb;
        g *= gain;
        if (lightF > 0.5) g = 1.0 - min(g, 1.0);
        float l = dot(g, vec3(0.2126, 0.7152, 0.0722));
        float cap = lumCap;
        if (l > cap * 0.6) {
            float m = cap * 0.6 + (cap * 0.4) * (1.0 - exp(-(l - cap * 0.6) / (cap * 0.4)));
            g *= m / l;
            // dimmed white would be dead grey: let the theme colour take the place of the light that was cut
            vec3 hue = accent.rgb / max(dot(accent.rgb, vec3(0.2126, 0.7152, 0.0722)), 1e-3);
            g = mix(g, hue * m, 0.55 * clamp((1.0 - m / l) * 1.6, 0.0, 1.0));
        }
        if (lightF > 0.5) g = 1.0 - g;
        g = mix(g, tint.rgb, hasFrameF > 0.5 ? tintA : 0.82);

        float depth = -d;
        float line = 1.0 - smoothstep(0.7, 1.5, depth);                   // even hairline, a touch brighter on top
        g += edge * line * (0.75 - 0.25 * n.y) * (lightF > 0.5 ? -0.6 : 1.0);
        g += accent.rgb * accent.a * 0.25 * line;
        g += (hash(floor(gl_FragCoord.xy)) - 0.5) * grain;                // one grain per screen pixel
        col = vec4(clamp(g, 0.0, 1.0), 1.0) * inside;
    }
    if (shadow > 0.0) {
        float s = sdBox(q - vec2(0.0, pad * 0.22), hb, radius);
        float a = shadow * exp(-pow(max(s, 0.0) / (pad * 0.42), 1.4)) * (1.0 - inside);
        a *= 1.0 - smoothstep(pad * 0.55, pad * 0.98, d);
        col += vec4(0.0, 0.0, 0.0, a);
    }
    fragColor = col * qt_Opacity;
}
