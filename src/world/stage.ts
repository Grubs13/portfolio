import {
  BufferGeometry,
  DepthTexture,
  Float32BufferAttribute,
  LinearSRGBColorSpace,
  Matrix4,
  MeshBasicMaterial,
  Mesh,
  NearestFilter,
  OrthographicCamera,
  Scene as ThreeScene,
  Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import type { Scene } from '../content/scenes';
import type { TimelineState } from '../lib/timeline';
import { stageFor } from './art';
import type { Character } from './art/character';
import type { Cast, StageBuilder } from './art/kit';
import { litUniforms, screenMaterial, SUN } from './art/materials';
import type { WorldLayout } from './layout';

/** Where on screen the subject is framed, as fractions of width and of height from the top. */
export interface Focus {
  x: number;
  y: number;
}

export interface Stage {
  /** Resolves once shaders are compiled, so the first render does not block on them. */
  ready: Promise<unknown>;
  /** `focuses[i]` is where scene i frames its subject. */
  resize(width: number, height: number, focuses: readonly Focus[]): void;
  render(state: TimelineState): void;
}

const ISO_DIRECTION = new Vector3(1, 1, 1).normalize();
const CAMERA_DISTANCE = 100;
/** World units that must fit across the free part of the screen, for a stage that does not set its own. */
const FRAME = 22;
/** A three-quarter view: turned from the camera, which looks from +x +z, so one side shows. */
const IDLE_YAW = Math.PI / 4 + 0.5;
/** How the character stands in a scene whose stage does not cast it. */
const IDLE_CAST: Cast = { pose: 'stand', yaw: IDLE_YAW };
/** CSS pixels per art pixel, before rounding to whole screen pixels: small enough for bolts and grating to read, large enough to stay pixel art. */
const PIXEL_SIZE = 1.5;
const NEAR = 0.1;
const FAR = CAMERA_DISTANCE * 5;
/** How far contact shade spreads from a crease, in world units. */
const CONTACT_REACH = 0.7;
/** Half the width of ground the shadow map covers around the character, and its resolution. */
const SHADOW_REACH = 44;
const SHADOW_SIZE = 2048;
const SHADOW_DEPTH = 300;
/** The scene buffer grows in steps of this many art pixels, so small viewport changes do not reallocate it. */
const BUFFER_STEP = 64;
/** Maps clip space to texture space, so the shader can look up the shadow map. */
const TO_TEXTURE = new Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);

const right = new Vector3();
const up = new Vector3();

/** Points `camera` at `target` from `distance` along `direction`, shifted to the nearest multiple of `unit` across its view. */
function aimSnapped(camera: OrthographicCamera, target: Vector3, direction: Vector3, distance: number, unit: number) {
  camera.position.copy(target).addScaledVector(direction, distance);
  camera.lookAt(target);
  camera.updateMatrixWorld();
  right.setFromMatrixColumn(camera.matrixWorld, 0);
  up.setFromMatrixColumn(camera.matrixWorld, 1);
  const r = camera.position.dot(right);
  const u = camera.position.dot(up);
  camera.position.addScaledVector(right, Math.round(r / unit) * unit - r).addScaledVector(up, Math.round(u / unit) * unit - u);
  camera.updateMatrixWorld();
}

export function createStage(
  canvas: HTMLCanvasElement,
  scenes: readonly Scene[],
  layout: WorldLayout,
  character: Character,
  /** Stages loaded from scene models, keyed by scene id. */
  loaded: Partial<Record<string, StageBuilder>> = {},
): Stage {
  // Scenes render at art-pixel resolution into one buffer that holds two of them,
  // one in each half; the screen pass inks them, wipes from one to the other and
  // writes that same resolution to the canvas, and CSS scales the canvas up with
  // hard pixel edges. Nothing in a scene moves, so each half is kept until another
  // scene needs it and scrolling costs only the screen pass. The buffer grows in steps and never
  // shrinks, because phones resize the viewport on almost every frame of a
  // scroll as their toolbars slide away, and reallocating it each time is slow.
  const renderer = new WebGLRenderer({ canvas, alpha: true, antialias: false, powerPreference: 'low-power' });
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = LinearSRGBColorSpace;
  const buffer = new WebGLRenderTarget(1, 1, {
    minFilter: NearestFilter,
    magFilter: NearestFilter,
    depthTexture: new DepthTexture(1, 1),
  });
  buffer.scissorTest = true;
  /** Width of each half of the buffer, and its height, in art pixels. */
  let half = 1;
  let bufferHeight = 1;

  const world = new ThreeScene();
  const looks: Vector3[] = [];
  const casts: (Cast | null)[] = [];
  const frames: number[] = [];
  scenes.forEach((scene, i) => {
    const anchor = layout.anchors[i]!;
    const { object: stageObject, look, cast = IDLE_CAST, frame = FRAME } = stageFor(scene, loaded)();
    looks.push(new Vector3(...look));
    casts.push(cast);
    frames.push(frame);
    stageObject.position.set(anchor.x, anchor.y, anchor.z);
    world.add(stageObject);
  });
  world.add(character.root);
  const characterScale = character.root.scale.x;

  // Sunlight shadows come from a depth map rendered from the sun, centered on the character.
  const sunCamera = new OrthographicCamera(-SHADOW_REACH, SHADOW_REACH, SHADOW_REACH, -SHADOW_REACH, 1, SHADOW_DEPTH);
  const shadowTarget = new WebGLRenderTarget(SHADOW_SIZE, SHADOW_SIZE, { depthTexture: new DepthTexture(SHADOW_SIZE, SHADOW_SIZE) });
  const depthOnly = new MeshBasicMaterial({ colorWrite: false });
  litUniforms.tShadow.value = shadowTarget.depthTexture;
  litUniforms.shadowTexel.value = 1 / SHADOW_SIZE;
  litUniforms.shadowBias.value = (2.5 * (2 * SHADOW_REACH)) / SHADOW_SIZE / (SHADOW_DEPTH - 1);

  const post = new ThreeScene();
  const triangle = new BufferGeometry();
  triangle.setAttribute('position', new Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const screen = new Mesh(triangle, screenMaterial);
  screen.frustumCulled = false;
  post.add(screen);
  const uniforms = screenMaterial.uniforms;
  uniforms.tColor!.value = buffer.texture;
  uniforms.tDepth!.value = buffer.depthTexture;

  const camera = new OrthographicCamera(-1, 1, 1, -1, NEAR, FAR);
  const look = new Vector3();
  let aspect = 1;
  let columns = 1;
  let rows = 1;
  let focuses: readonly Focus[] = [];
  /** The scene each half of the buffer holds, or null once its picture is out of date. */
  const held: [number | null, number | null] = [null, null];
  const forget = () => held.fill(null);
  canvas.addEventListener('webglcontextrestored', forget);

  /** Sets the camera's view for `size` world units framed at `focus`, and returns world units per art pixel. */
  function frame({ x, y }: Focus, size: number): number {
    // The free part of the screen is the largest band centered on the focus along each axis.
    const freeX = Math.max(0.2, 2 * Math.min(x, 1 - x));
    const freeY = Math.max(0.2, 2 * Math.min(y, 1 - y));
    const viewHeight = Math.max(size / freeY, size / (aspect * freeX));
    const viewWidth = viewHeight * aspect;
    camera.left = -x * viewWidth;
    camera.right = (1 - x) * viewWidth;
    camera.top = y * viewHeight;
    camera.bottom = -(1 - y) * viewHeight;
    camera.updateProjectionMatrix();
    return viewHeight / rows;
  }

  /** Renders scene `i` into half `side` of the buffer (0 left, 1 right), the character cast at its anchor, unless that half already holds it. */
  function draw(i: number, side: 0 | 1) {
    if (held[side] === i) return;
    held[side] = i;
    const unit = frame(focuses[i] ?? { x: 0.5, y: 0.5 }, frames[i]!);
    const anchor = layout.anchors[i]!;
    const cast = casts[i] ?? null;
    character.root.visible = cast !== null;
    character.root.position.set(anchor.x, anchor.y, anchor.z);
    if (cast) {
      character.root.rotation.y = cast.yaw;
      character.root.scale.setScalar(characterScale * (cast.scale ?? 1));
      character.pose(cast.pose);
    }
    look.set(anchor.x, anchor.y, anchor.z).add(looks[i]!);
    // Snapped to whole art pixels and whole shadow texels, so the picture is the same every time the scene is shown.
    aimSnapped(camera, look, ISO_DIRECTION, CAMERA_DISTANCE, unit);
    aimSnapped(sunCamera, look, SUN, SHADOW_DEPTH / 2, (2 * SHADOW_REACH) / SHADOW_SIZE);
    litUniforms.pixel.value = unit;
    litUniforms.shadowMatrix.value.copy(TO_TEXTURE).multiply(sunCamera.projectionMatrix).multiply(sunCamera.matrixWorldInverse);

    world.overrideMaterial = depthOnly;
    renderer.setRenderTarget(shadowTarget);
    renderer.render(world, sunCamera);
    world.overrideMaterial = null;
    buffer.viewport.set(side * half, 0, columns, rows);
    buffer.scissor.set(side * half, 0, columns, rows);
    renderer.setRenderTarget(buffer);
    renderer.render(world, camera);
    // Each half gets its own scale, since the two scenes in a wipe can be framed differently.
    uniforms.unit!.value.setComponent(side, unit / (FAR - NEAR));
    uniforms.reach!.value.setComponent(side, CONTACT_REACH / unit);
  }

  return {
    ready: Promise.all([renderer.compileAsync(world, camera), renderer.compileAsync(post, camera)]),

    resize(width, height, nextFocuses) {
      // A whole number of screen pixels per art pixel, so every art pixel comes out the same size.
      const size = Math.max(1, Math.round(PIXEL_SIZE * devicePixelRatio)) / devicePixelRatio;
      columns = Math.max(1, Math.round(width / size));
      rows = Math.max(1, Math.round(height / size));
      renderer.setPixelRatio(1);
      renderer.setSize(columns, rows, false);
      const step = (n: number) => Math.ceil(n / BUFFER_STEP) * BUFFER_STEP;
      if (columns > half || rows > bufferHeight) {
        half = Math.max(half, step(columns));
        bufferHeight = Math.max(bufferHeight, step(rows));
        buffer.setSize(2 * half, bufferHeight);
      }
      uniforms.texel!.value.set(1 / (2 * half), 1 / bufferHeight);
      uniforms.extent!.value.set(columns / (2 * half), rows / bufferHeight);
      aspect = width / height;
      focuses = nextFocuses;
      forget();
    },

    render(state) {
      const wiping = state.phase !== 'dwell';
      const from = wiping ? state.from : state.scene;
      // The outgoing scene goes in whichever half already holds it, or opposite the incoming one.
      const first = held[1] === from || (wiping && held[0] === state.to) ? 1 : 0;
      draw(from, first);
      if (wiping) draw(state.to, first ? 0 : 1);
      uniforms.first!.value = first;
      uniforms.progress!.value = wiping ? state.t : 0;
      renderer.setRenderTarget(null);
      renderer.render(post, camera);
    },
  };
}
