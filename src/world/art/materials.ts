import { Matrix4, ShaderMaterial, Vector2, Vector3 } from 'three';

/** Where sunlight comes from. The lit shader and the shadow camera share it. */
export const SUN = new Vector3(-0.4, 0.82, 0.48).normalize();

// A 4x4 ordered-dither threshold for the current art pixel, in (0, 1).
const BAYER = /* glsl */ `
const float BAYER[16] = float[16](0., 8., 2., 10., 12., 4., 14., 6., 3., 11., 1., 9., 15., 7., 13., 5.);
float bayer(vec2 at) {
  ivec2 p = ivec2(mod(at, 4.));
  return (BAYER[p.x + p.y * 4] + 0.5) / 16.;
}
`;

const NOISE = /* glsl */ `
float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float blotches(vec2 p) {
  vec2 i = floor(p);
  vec2 f = smoothstep(0., 1., fract(p));
  return mix(mix(hash(i), hash(i + vec2(1., 0.)), f.x), mix(hash(i + vec2(0., 1.)), hash(i + 1.), f.x), f.y);
}
float mottle(vec2 p) { return blotches(p) * 0.6 + blotches(p * 2.7 + 11.) * 0.4; }
`;

const vertexShader = /* glsl */ `
uniform mat4 shadowMatrix;
attribute float surface;
varying float vSurface;
varying vec3 vColor;
varying vec3 vWorld;
varying vec3 vShadow;
varying vec3 vNormal;
void main() {
  vColor = color;
  vSurface = surface;
  vNormal = mat3(modelMatrix) * normal;
  vec4 world = modelMatrix * vec4(position, 1.);
  vWorld = world.xyz;
  vShadow = (shadowMatrix * world).xyz;
  gl_Position = projectionMatrix * viewMatrix * world;
}
`;

// Light is one number from deep shade to highlight. Texture, sheen and cast
// shadow all move that number, and only then does it pick a tone from the
// paint's own ramp, dithering between neighboring steps. That keeps a whole
// scene inside one family of muted tones, as a pixel artist's palette would.
// Patterns are fixed in world space, at least an art pixel wide, and dropped
// once they would be too fine for the framing.
const litFragment = /* glsl */ `
uniform vec3 sun;
uniform sampler2D tShadow;
uniform float shadowBias;
uniform float shadowTexel;
uniform float pixel;
varying float vSurface;
varying vec3 vColor;
varying vec3 vWorld;
varying vec3 vShadow;
varying vec3 vNormal;
const float TONES = 12.;
${BAYER}
${NOISE}
// 1 on a line repeating every period along a coordinate.
float seam(float at, float period, float width) {
  if (period < pixel * 3.5) return 0.;
  return step(fract(at / period) * period, max(width, pixel));
}
// Blades of grass drawn standing up the screen on flat ground: 1 for a dark blade, 2 for its lit tip.
float blades(vec2 p, float density) {
  vec2 s = vec2(p.x - p.y, -p.x - p.y) * 0.7071;
  vec2 size = vec2(0.17, 0.62);
  float col = floor(s.x / size.x);
  s.y += hash(vec2(col, 3.)) * size.y;
  vec2 cell = vec2(col, floor(s.y / size.y));
  if (hash(cell + 19.) > density) return 0.;
  vec2 f = fract(s / size);
  float tall = 0.35 + 0.6 * hash(cell + 7.);
  if (f.y > tall || abs(f.x - 0.5) * size.x > max(0.022, pixel * 0.5)) return 0.;
  return f.y > tall - 0.2 ? 2. : 1.;
}
float sunlit() {
  if (any(lessThan(vShadow, vec3(0.))) || any(greaterThan(vShadow, vec3(1.)))) return 1.;
  float s = 0.;
  for (int i = 0; i < 9; i++) {
    vec2 o = vec2(float(i % 3), float(i / 3)) - 1.;
    s += vShadow.z - shadowBias > texture2D(tShadow, vShadow.xy + o * shadowTexel * 1.2).r ? 0. : 1.;
  }
  return s / 9.;
}
vec3 tone(vec3 c, float l) {
  vec3 deep = c * vec3(0.2, 0.25, 0.31);
  vec3 shade = c * vec3(0.47, 0.54, 0.61);
  vec3 high = min(c * 1.13 + vec3(0.075, 0.065, 0.025), 1.);
  if (l < 0.36) return mix(deep, shade, l / 0.36);
  if (l < 0.76) return mix(shade, c, (l - 0.36) / 0.4);
  return mix(c, high, (l - 0.76) / 0.24);
}
void main() {
  vec3 n = normalize(dot(vNormal, vNormal) > 0.01 ? vNormal : cross(dFdx(vWorld), dFdy(vWorld)));
  if (!gl_FrontFacing) n = -n;
  int kind = int(vSurface + 0.5);
  vec3 c = vColor;
  float lit = sunlit();
  // Sun, sky from above, and light bounced off the ground into the camera's right-hand faces.
  float l = 0.31 + 0.1 * n.y + 0.17 * max(dot(n, vec3(0.92, 0.1, -0.2)), 0.) + 0.62 * max(dot(n, sun), 0.) * lit;

  bool metal = kind == 9;
  if (metal) {
    vec3 eye = vec3(0.57735);
    float up = reflect(-eye, n).y;
    l += 0.05 * smoothstep(0.1, 0.7, up) - 0.13 * smoothstep(0., -0.5, up);
    l += 0.42 * pow(max(dot(n, normalize(sun + eye)), 0.), 26.) * (0.25 + 0.75 * lit);
  }

  if (n.y > 0.9) {
    vec2 p = vWorld.xz;
    if (kind == 8) {
      // Grating: bearing bars with the dark showing through.
      l -= 0.2 * (1. - seam(p.x + p.y * 0., 0.16, 0.05)) * step(pixel * 3.5, 0.16) + 0.12 * seam(p.y, 0.5, 0.03);
    } else if (kind == 4) {
      // Gravel: worn paths and damp patches, then clusters of stones.
      l += (mottle(p * 0.16) - 0.5) * 0.26 + (blotches(p * 0.9) - 0.5) * 0.08;
      c = mix(c, c * vec3(0.86, 0.92, 0.84), smoothstep(0.5, 0.75, mottle(p * 0.11 + 40.)));
      vec2 q = p * (pixel > 0.075 ? 4.5 : 8.);
      float stone = hash(floor(q + blotches(p * 3.)));
      float clustered = smoothstep(0.42, 0.72, blotches(p * 0.55 + 5.));
      if (stone > 0.985 - 0.09 * clustered) l += hash(floor(q) + 3.) > 0.45 ? -0.17 : 0.15;
      float weed = blades(p, 0.2 * smoothstep(0.7, 0.86, mottle(p * 0.2 + 70.)));
      if (weed > 0.) { c = vec3(0.40, 0.47, 0.27); l += weed > 1.5 ? 0. : -0.24; }
    } else if (kind == 5) {
      // Grass and crop: drifts of dry and green, with blades in clumps.
      float drift = mottle(p * 0.13);
      c = mix(c, c * vec3(1.16, 1.03, 0.86), smoothstep(0.42, 0.7, drift));
      l += (mottle(p * 0.4 + 9.) - 0.5) * 0.24;
      float blade = blades(p, 0.1 + 0.5 * smoothstep(0.4, 0.75, blotches(p * 0.45)));
      if (blade > 0.) l += blade > 1.5 ? 0.12 : -0.24;
    } else if (kind == 6) {
      float ripple = fract(p.y * 1.1 + p.x * 0.35 + mottle(p * 0.5) * 1.6);
      l += (mottle(p * 0.12) - 0.5) * 0.3;
      if (ripple < 0.08 && blotches(p * 0.8) > 0.45) l += 0.2;
    } else if (kind == 7) {
      l -= 0.13 * max(seam(p.x, 4., 0.04), seam(p.y, 4., 0.04));
      l += (mottle(p * 0.35 + 3.) - 0.5) * 0.22;
      if (blotches(p * 0.8 + 20.) > 0.74) l -= 0.08;
    } else {
      l += (blotches(p * 0.8) - 0.5) * 0.07;
    }
  } else if (n.y > 0.25) {
    if (kind == 1) {
      // Standing-seam roof sheets run down the slope.
      float across = abs(n.x) > abs(n.z) ? vWorld.z : vWorld.x;
      l -= 0.13 * seam(across, 0.42, 0.04);
      l += (blotches(vec2(across * 1.6, vWorld.y * 1.3)) - 0.5) * 0.14;
    }
  } else if (abs(n.y) < 0.35) {
    // Walls: u runs along the wall, v up it.
    vec2 along = normalize(vec2(-n.z, n.x));
    float u = dot(vWorld.xz, along);
    float v = vWorld.y;
    float grime = mottle(vec2(u * 2.4, v * 0.35));
    if (kind == 1) {
      l -= 0.1 * seam(u, pixel > 0.075 ? 0.42 : 0.26, 0.05) + 0.1 * seam(v, 3.6, 0.03);
      l += (grime - 0.5) * 0.16;
    } else if (kind == 2) {
      // Fired steel casing: rust blooming in the panels and running down from their seams.
      float bloom = mottle(vec2(u * 0.9, v * 0.8) + 3.);
      float rust = smoothstep(0.52, 0.7, bloom) + 0.5 * smoothstep(0.55, 0.75, grime);
      if (rust > bayer(gl_FragCoord.xy) * 0.9 + 0.15) c = mix(c, vec3(0.47, 0.25, 0.16), 0.55);
      l += (grime - 0.5) * 0.24;
    } else if (kind == 3) {
      float course = floor(v / 1.5);
      l -= 0.12 * seam(v, 1.5, 0.04) + 0.08 * seam(u + course * 1.1, 2.2, 0.03);
      l += (grime - 0.5) * 0.16;
    } else if (kind == 9) {
      l += (grime - 0.5) * 0.12;
    } else if (kind == 7) {
      l += (grime - 0.5) * 0.24;
    }
  }
  l = clamp(l, 0., 1.);
  l = floor(l * TONES + bayer(gl_FragCoord.xy)) / TONES;
  gl_FragColor = vec4(tone(c, min(l, 1.)), 1.);
}
`;

const glowFragment = /* glsl */ `
varying vec3 vColor;
void main() { gl_FragColor = vec4(vColor, 1.); }
`;

/** Shared by every lit surface; the stage updates them for each scene it draws. */
export const litUniforms = {
  sun: { value: SUN },
  tShadow: { value: null as unknown },
  shadowMatrix: { value: new Matrix4() },
  shadowBias: { value: 0 },
  shadowTexel: { value: 0 },
  /** World units per art pixel, which sets the finest pattern worth drawing. */
  pixel: { value: 0.05 },
};

export const litMaterial = new ShaderMaterial({
  uniforms: litUniforms,
  vertexShader,
  fragmentShader: litFragment,
  vertexColors: true,
});
export const glowMaterial = new ShaderMaterial({
  uniforms: { shadowMatrix: litUniforms.shadowMatrix },
  vertexShader,
  fragmentShader: glowFragment,
  vertexColors: true,
});

/**
 * Draws the frame to the screen from one buffer that holds a scene in each half:
 * scene A in half `first` (0 left, 1 right) and scene B in the other. Each scene is finished first from its depth:
 * creases and the ground around things darken, an edge that stands proud catches
 * a line of light, and a silhouette is drawn in a dark tone of its own color.
 * `unit` is one art pixel in depth (x for the left half, y for the right, since the two
 * can be framed at different scales), and `reach` is how far contact shade spreads
 * in art pixels. While `progress` is above zero, scene B wipes in over scene A
 * behind a slanted edge that breaks up into chunky dither, rising with the scroll.
 * `extent` is the part of each half a scene fills, since the buffer is
 * allocated a little larger than the screen so it need not reallocate as the
 * screen resizes.
 */
export const screenMaterial = new ShaderMaterial({
  uniforms: {
    tColor: { value: null },
    tDepth: { value: null },
    texel: { value: new Vector2() },
    extent: { value: new Vector2(0.5, 1) },
    unit: { value: new Vector2(1, 1) },
    reach: { value: new Vector2(8, 8) },
    first: { value: 0 },
    progress: { value: 0 },
  },
  vertexShader: /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = position.xy * 0.5 + 0.5;
  gl_Position = vec4(position.xy, 0., 1.);
}
`,
  fragmentShader: /* glsl */ `
uniform sampler2D tColor;
uniform sampler2D tDepth;
uniform vec2 texel;
uniform vec2 extent;
uniform vec2 unit;
uniform vec2 reach;
uniform float first;
uniform float progress;
varying vec2 vUv;
// A depth step of this many art pixels is a silhouette rather than a surface's slope.
const float OUTLINE = 3.;
${BAYER}
// Depth at a neighbor, kept inside the scene's own region so the halves never ink each other's edges.
float depthAt(vec2 uv, vec2 lo, vec2 hi) {
  return texture2D(tDepth, clamp(uv, lo, hi)).r;
}
// The scene in the left (side 0) or right (side 1) half at a screen position, finished.
vec4 inked(float side, vec2 screen) {
  vec2 origin = vec2(side * 0.5, 0.);
  vec2 lo = origin + texel * 0.5;
  vec2 hi = origin + extent - texel * 0.5;
  vec2 uv = origin + screen * extent;
  float one = side < 0.5 ? unit.x : unit.y;
  float spread = side < 0.5 ? reach.x : reach.y;
  vec4 c = texture2D(tColor, uv);
  float d = texture2D(tDepth, uv).r;
  if (d >= 1.) return c;

  float e = depthAt(uv + vec2(texel.x, 0.), lo, hi) - d;
  float w = depthAt(uv - vec2(texel.x, 0.), lo, hi) - d;
  float n = depthAt(uv + vec2(0., texel.y), lo, hi) - d;
  float s = depthAt(uv - vec2(0., texel.y), lo, hi) - d;
  float farthest = max(max(e, w), max(n, s)) / one;
  float nearest = min(min(e, w), min(n, s)) / one;

  // Contact shade: how far this point sits behind the middle of opposite neighbors, which is zero on any flat plane.
  float occlusion = 0.;
  float turn = fract(52.9829 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715))));
  for (int i = 0; i < 6; i++) {
    // Turned and scaled by noise, so a post's shade scatters instead of repeating as copies of the post.
    float a = (float(i) + turn) * 0.5236;
    vec2 o = vec2(cos(a), sin(a)) * texel * spread * (i % 2 == 0 ? 0.25 + 0.35 * turn : 0.6 + 0.4 * turn);
    float gap = (d - 0.5 * (depthAt(uv + o, lo, hi) + depthAt(uv - o, lo, hi))) / one / spread;
    occlusion += smoothstep(0.06, 0.5, gap) * (1. - smoothstep(1.4, 3., gap));
  }
  occlusion = floor(occlusion / 6. * 5. + bayer(gl_FragCoord.xy)) / 5.;
  c.rgb *= mix(vec3(1.), vec3(0.42, 0.48, 0.55), min(occlusion * 1.1, 1.));

  float ridge = max(e + w, n + s) * 0.5 / one;
  // A rail or cable one pixel wide has open air on both sides, and inking it would only blot it out.
  bool thin = min(e, w) / one > OUTLINE || min(n, s) / one > OUTLINE;
  if (thin) return c;
  if (farthest > OUTLINE) c.rgb = c.rgb * vec3(0.3, 0.33, 0.37) + vec3(0.012, 0.022, 0.03);
  else if (ridge > 0.42 && nearest > -OUTLINE) c.rgb = min(c.rgb * 1.2 + 0.035, 1.);
  return c;
}
void main() {
  if (progress <= 0.) {
    gl_FragColor = inked(first, vUv);
    return;
  }
  float dither = bayer(floor(gl_FragCoord.xy / 3.));
  float along = vUv.y + (vUv.x - 0.5) * 0.3;
  float edge = progress * 1.54 - 0.22 + (dither - 0.5) * 0.14;
  gl_FragColor = along < edge ? inked(1. - first, vUv) : inked(first, vUv);
}
`,
  depthTest: false,
  depthWrite: false,
});
