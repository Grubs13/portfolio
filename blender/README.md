# Blender models

The scenes and the character are modelled in Blender by these scripts and loaded by the site as GLBs from `public/models/`.

## Rebuilding

1. Run `npm run models:dump`. It writes the palette to `out/`.
2. Build the scenes without opening Blender's window. Name any of `carseland`, `reformer`, `reliability`, `office` and `calen`:
   ```bash
   blender -b --factory-startup -P blender/headless.py -- carseland reformer reliability office calen
   ```
   On a Mac the program is `/Applications/Blender.app/Contents/MacOS/Blender`. You can also run a scene from Blender's own Python console:
   ```python
   DIR = '/path/to/portfolio/blender'
   exec(open(f'{DIR}/run.py').read(), {'DIR': DIR, 'SCENE': 'carseland'})
   exec(open(f'{DIR}/character.py').read(), {'DIR': DIR})
   ```
3. Run `npm run models:pack`. It compresses `out/*.glb` into `public/models/` with gltfpack at 16-bit positions, so thin ground layers keep their order.
4. Run `npm test`. The tests load the GLBs and check that each stage stays inside its radius and merges to one draw call per material.

## Files

- `build.py`: mesh primitives and the per-paint collector. Each paint becomes one object with a material named `paint_<name>`. The site reads that name back as the palette paint and its surface texture (`SURFACE` in `src/world/art/palette.ts`). Curved surfaces are exported with normals so they shade smoothly. Flat ones are exported without them, which keeps the files small, and the shader works out their normals.
- `plantkit.py`: plant equipment and site furniture, including the crawler and hydraulic cranes, jacketed pipe with mitred elbows, and the turnaround exchanger pieces: an exchanger open, bolted or blinded, its flange face and tubesheet, gored insulated heads, the pulled bundle on its extractor, the channel head hanging or on timber, a chain fall, a stud rack, gaskets and scaffold.
- `kellogg.py`: the primary reformer, massed in metres after the plant's CAD model. `kellogg_reformer` places it at any scale, and its `opening` takes a length of penthouse roof off over the harps. The reformer and Carseland scenes share it.
- `figure.py`: the figure Calen and the workers share. It holds the stick skeleton (`JOINTS`, `PARENT`), forward kinematics for a pose, the clothed body lofted from measured cross-sections and painted by rest position, the head, hands and hard hat, and `rider`, which carries a part on a joint.
- `detail.py`: crews, clutter, pebbles, grass and the `Site` that keeps them clear of placed equipment.
- `carseland.py`, `reformer.py`, `reliability.py` and `office.py`: the scene layouts. `reformer.py` shows the re-harp at 0.46 units per metre. `reliability.py` shows a channel head going back on its exchanger. Calen kneels at the bare shell flange while the crew hold the head on a chain fall, at 0.9 units per metre with `SET_SCALE` 1.6 so the crews match him. Its `YAW` must match the `cast` yaw for `reliability-engineer` in `src/world/art/sceneModel.ts`. `office.py` is the Technical Interests scene. It is a cutaway site office (desk with two monitors, binder shelves, filing cabinets, a whiteboard and a meeting table) with the plant around it, laid out round Calen in the `sit` pose at the desk. Its `YAW` matches the `cast` yaw for `technical-interests`.
- `character.py`: Calen, built like the workers at their proportions (`figure.py`'s body, head, hands and hard hat at their finest detail), with his own clothing, hair, glasses, headlamp and gear. The site shades him with the same shader as the scenes. A stage's `cast` can also give a `scale`, for scenes drawn smaller than he is.

## Character poses

`POSES` in `character.py` names each pose by the joints it turns, as Euler angles in radians. Forward kinematics down `PARENT` gives each joint a rigid transform. The body is painted at rest, then each of its cross-sections turns with its joint, or part way between two joints at a bend, so limbs keep their thickness and the hi-vis bands stay put. Every other part rides one joint and moves with it. Each pose is exported under an empty named `pose_<name>` in one `out/calen.glb`, and `stand` sets his height. `sit` drops the hard hat and shows his hair. The site shows one pose at a time: a stage's `cast` names the pose and the yaw (`src/world/art/kit.ts`), and the loader sizes Calen by `pose_stand`. To add a pose, add it to `POSES` and to `CHARACTER_POSES` in `src/world/art/character.ts`.

## Workers

`person()` in `detail.py` places a site worker built from `figure.py`. Each worker is seven and a half heads tall, with sloped shoulders, sleeves and trousers over work boots, a vest over the coveralls, and a cap-style hard hat with a peak and crown ribs. A worker takes about 3,700 triangles, or about 1,050 with `WORKER_DETAIL` set to `'light'` for the wide shots, which leaves out the nose, ears, glasses, thumbs and ribs. `WORKER_POSES` holds `stand`, `walk`, `carry`, `point`, `crouch`, `kneel` and `climb` in the same joint-turn format as Calen's poses. `figure()` builds each pose once per scene as vertex and face lists per outfit region, and `person()` adds them to the scene's `Paints` at each placement, scaled by `SET_SCALE`. `outfit()` maps regions to paints. Coveralls are navy, `khaki` or `frRed`, with or without reflective bands. The vest is `hiVis`, `tankOrange` or none, and gloves are skin, `glove` or `black`. The hat colour comes from the scene's random stream as before. The rest of the outfit, and whether a crew member drops the vest or kneels instead of crouching, comes from a stream seeded by where the worker stands. That keeps each scene's own stream, and the layout placed after the crews, unchanged. `climb` is for a figure placed on a ladder, so crews never pick it.

## Design notes

These notes come from the reference photos (kept outside the repo) and from plant-design research. Figures marked [est] are estimates.

- **Carseland:** a Kellogg ammonia plant of about 1,500 t/d and a Stamicarbon granular urea plant of about 2,000 t/d. The dry storage building is about 400 m long and holds about 78,000 t. The TC Energy cogen plant sits on site. The cold ammonia tank holds 36,000 t, which is about 50 m in diameter by 35 m [est]. Water comes from the Bow River, and the blowdown and storm water go to ponds.
- **Plot plan:**
  - Blocks run in process order along the main pipe rack: reforming, then shift and CO2 removal, compression, synthesis, then urea and granulation.
  - Racks are 6–10 m wide per bay with 6 m bents and 4–5.5 m to the first tier, with fin-fans on top in older Kellogg plants.
  - Pumps sit in rows under the rack edges, and columns stand 3–6 m off the rack.
  - The cooling tower stands at least 30 m from the process. The ammonia tank and the flare are at the edge, and offices are upwind (west) [est].
- **Reformer:**
  - A box about 30 × 20 m on piers, with the penthouse floor near 13 m and the ridge near 21 m [est, scaled from the CAD views]. Burner boxes line the foot of the long wall, and two walkway levels wrap the gable end and that wall.
  - A corrugated penthouse covers the inlet headers and pigtails.
  - The convection section's coil modules are lifted in and out by crane. The stack is 45–60 m [est].
  - During a re-harp, penthouse roof panels come off and harps are lifted out with a main and a tail crane.
- **Finishes:**
  - Aluminium-jacketed insulation with banded seams, the dominant colour.
  - Galvanized or grey steel, with safety-yellow handrails, caged ladders and stairs.
  - Concrete fireproofing on rack columns, and concrete under equipment with gravel between units.
  - Fire water in red, and rust streaks on uninsulated carbon steel.
