# Greenfield campus rendering

The editable master is Greenfield-Dehradun.blend. The original homepage photograph stays in place. The campus tour uses a separate Cycles preview and loads the interactive scene on request. All browser module names below are relative to frontend/src/modules/landing/components.

## Repository assessment

The existing viewer uses Three.js 0.186.1 directly. The app also has React 18.3.1, Fiber 8.18.0 and Drei 9.122.0. This pass adds no app packages or Blender add-ons. The linked upstream files explain the techniques considered. No repository was vendored.

| Reference and licence | Reuse and compatibility | Changes and CPU trade-offs |
| --- | --- | --- |
| [React Three Fiber render loop](https://github.com/pmndrs/react-three-fiber/blob/master/packages/fiber/src/core/loop.ts) · MIT | Fiber 8 fits React 18. Apply its demand-driven redraw pattern within the current viewer. | campusViewer.js combines frame requests and stops drawing when idle. Avoids a second canvas and render loop. |
| [Drei Detailed](https://github.com/pmndrs/drei/blob/master/src/core/Detailed.tsx) · MIT | Use distance bands and hysteresis with Three.js instancing. | New campusLOD.js switches distant vegetation to simpler shapes, reducing geometry at the cost of some visible transitions. |
| [React Postprocessing](https://github.com/pmndrs/react-postprocessing/blob/master/src/EffectComposer.tsx) · MIT | Current wrapper targets React 19 and Fiber 9. Defer the composer and fullscreen effects. | New hero.py handles grading and denoising offline. campusViewer.js keeps browser tone mapping inexpensive. |
| [React Three Rapier](https://github.com/pmndrs/react-three-rapier/blob/main/packages/react-three-rapier/src/components/Physics.tsx) · MIT | Current wrapper targets React 19 and Fiber 9. Adapt the small simulation step approach without adding WASM. | campusWalk.js limits each movement step to 6 cm and normalizes diagonal speed. Static walk zones cover mapped rooms and furniture only. |
| [Three.js GLTFLoader](https://github.com/mrdoob/three.js/blob/dev/examples/jsm/loaders/GLTFLoader.js) · MIT | Use the installed release’s loader, Meshopt decoder, instancing and HDR environment support. | campusViewer.js and CampusTour.jsx handle loading, preview, retry and disposal. New campusMaterials.js applies surface maps and glass settings. Cached 1024 px shadows and a 1,024,000 pixel budget limit redraw cost. |
| [MOSAIQ](https://github.com/TUMFTM/MOSAIQ-OpenStreetMap-to-Blender-Add-On) · Apache 2.0 | Reviewed road and sidewalk materials. The add-on reports Blender 4.4 testing and requires osmium. Compatibility with this Blender 5.2.2 LTS setup was not established. | Keep existing Dehradun roads and surrounding footprints. campusMaterials.js and textures.mjs add asphalt and paving detail without generating duplicate streets. |
| [Bene Proggen Maps](https://github.com/Beneking102/bene-proggen-maps) · GPLv3 | Reviewed city generation and glTF export separation. Upstream reports Blender 5.2 testing. No generator or add-on code imported. | New prepare_web.py and pack.mjs isolate web export from the editable scene. Grouping and compression reduce transfer size and drawing overhead. |

## Asset provenance

- [Poly Haven](https://polyhaven.com/license) supplies CC0 surface textures, the sky and tree source. See [asset links and credits](../../frontend/public/landscape/credits.txt). Seven colour textures at 768 px and seven OpenGL normal maps at 512 px total about 0.89 MB as WebP. The HDR environment is separate.
- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) supply the surrounding district only. Keep the attribution, credits and adapted dehradun.json together under ODbL 1.0. Street widths, footprints and terrain are approximate. Greenfield is fictional.
- [ambientCG](https://docs.ambientcg.com/license/) offers CC0 alternatives. Existing surfaces already had matching maps. No assets were imported from [BlenderKit](https://www.blenderkit.com/docs/licenses/) or [Sketchfab](https://sketchfab.com/licenses), where individual redistribution terms need checking before public GLB delivery.

## Reproduce the exports

Back up frontend/src, frontend/public, package files and the Blender master before replacing exports. The scripts depend on this scene’s collection numbers, material names and cameras. Always start each branch from its own fresh master copy.

1. In Blender 5.2.2 LTS run hero.py once on the first copy. Save as Greenfield-Hero-HQ.blend and render the Hero camera to Greenfield-HQ/Hero.png in the SCH workspace. Cycles uses CPU adaptive sampling with a 48 sample ceiling, denoising and AgX. The copy retains all 8,164 scene objects.
2. Run prepare_web.py in a second disposable copy. Export the whole scene as .cache/tour-joined.glb with GPU instancing enabled and cameras and lights disabled. Discard this scene without saving. It deliberately converts objects and joins meshes.
3. The offline Node tools use @gltf-transform/core, extensions and functions 4.5.1 (MIT), meshoptimizer 0.24.0 (MIT) and sharp 0.34.5 (Apache 2.0). This workspace already has these under .cache/tour-test. Copy the two .mjs scripts there for module resolution. For each asset name in textures.mjs, use its existing landscape JPG and place the corresponding Poly Haven 1K nor_gl JPG in SCH/.cache as <asset>_nor.jpg. These source files are only needed to regenerate textures.
4. From SCH/.cache/tour-test run the following commands. They overwrite the web assets.

```sh
node pack.mjs ../tour-joined.glb ../../school-management-system/frontend/public
node textures.mjs ../../school-management-system/frontend/public ../..
```

## Dehradun district export

The site is fictional. The district covers roughly 890 m across, centred at 30.3375 N, 78.059 E. The local OSM extract supplies 99 clipped street sections and 131 filtered footprints. The additional 600 buildings, 1,822 tree groups, roof treatments, junctions at the school and shadows are generated. See [data credits](../../frontend/public/landscape/credits.txt) and [adapted ODbL data](../../frontend/public/landscape/district-osm.json).

1. Place the OSM XML extract from the credits bounding box at SCH/.cache/dehradun.osm. Run `python district.py` from this directory with Shapely 2.1, GEOS 3.10 or later, NumPy and Pillow. Keep district.webp with the matching district-joined.glb. Ground shadows are baked for the existing directional light.
2. Open a disposable copy of the original Blender master in SCH. Run city_blender.py once and save as Greenfield-City.blend **before** running prepare_web.py. This replaces old district placeholders, retaining the school and perimeter road. The city file contains a packed JPEG atlas.
3. Run prepare_web.py on that disposable session. Export the scene as SCH/.cache/district-joined.glb with GPU instances and active vertex colours enabled, cameras and lights disabled. Close without saving the joined meshes.
4. Copy the current pack.mjs to SCH/.cache/tour-test and run `node pack.mjs ../district-joined.glb ../../school-management-system/frontend/public --district` there. This writes the campus and district GLBs separately. Keep the existing classroom and reception files. The original master export instructions above produce the earlier version without the district.

The viewer loads the district after the exterior and hides it for indoor views. campusCity.js places the outer tree belt on the valley mesh at load time. No external tile service or per-frame map downloads are needed. The Dehradun preset frames the neighbourhood. The 515 m zoom limit keeps the edge of the model near the horizon in oblique views. The district boundary can still be seen from overhead.

## Street detail

The Street preset looks along the west approach. The detail model also appears in Overview and Dehradun. It uses the existing Poly Haven asphalt and paving textures. All car placements, building finishes, balconies, frontage planting, lamps and lane markings are illustrative. Street is an orbit view. Walking remains limited to the school tour.

To reproduce the street layer from SCH with the same district source data, use the following steps.

1. Run district.py as above to produce .cache/district-lines.json and .cache/district.json. Keep those in sync with the city file.
2. Run `python school-management-system/tools/campus/streets.py`. This constructs road surfaces and curbs from buffered centre lines, leaves the school entrances open and fits trim around the existing window bays.
3. From a fresh Greenfield-City.blend session, run street_export.py once. It saves Greenfield-Avenue.blend and exports just the new collection to .cache/streets.glb. Back up any hand edits in the destination first.
4. Copy street_pack.mjs to .cache/tour-test. From SCH run `node .cache/tour-test/street_pack.mjs .cache/streets.glb school-management-system/frontend/public/greenfield-streets.glb`. No new runtime packages are required.

The detail export covers 119 building facades and 24 parked vehicles. The distant district keeps its simpler meshes. The street layer contains eight mesh batches and uses the existing shadow map, repositioned for the street camera. Keep the .glb files separate to preserve loading on demand.

The 14 cars along the school perimeter are exported with the exterior. The 24 parked cars are exported with the street layer. Both use vehicles.py. After generating the street geometry, run road_wear.py with Pillow and Shapely to create wear.webp and avenue.json. The road mask covers 576 m centred on the school. Parked cars are stationary and the weathering is illustrative.

For the exterior, open a disposable Greenfield-Avenue.blend session. Exclude the objects in collection 33 whose names do not start with "Street Campus " before running prepare_web.py. Export as described under Dehradun, pack to a staging directory and copy only greenfield-campus.glb to the public directory. Use the existing district export. Use a fresh Avenue file for the landscape step.

## Landscape

The terrain is a procedural interpretation of wooded foothills. The city and campus stay in their existing positions. The browser loads the landscape after the exterior. Original terrain and trees remain available as fallbacks if a landscape file fails to load.

- Run `python school-management-system/tools/campus/foothills.py` from SCH after district.py with NumPy and SciPy. The binary contains 74 rows of 1,024 little-endian signed 16-bit heights. Both viewers divide the samples by 89 to get the final elevation in metres. Radii span 515 to 1,250 m. The generated groves.json retains the district planting coordinates.
- The three CC0 Poly Haven diffuse maps are 1K JPGs converted to WebP at quality 81. Use the links in the [credits](../../frontend/public/landscape/credits.txt). The filename stems are grass_ground, aerial_grass_rock and rock_face_03.
- Use Blender 5.2 in a disposable factory session for canopy.py. It resets that session and reads the full Poly Haven tree_small_02 glTF at SCH/.cache/tree/oak.gltf with its original .bin and textures directory. Encode .cache/crown0.png as frontend/public/landscape/canopy.webp at quality 91 with transparency. Encode crown1.png as canopy-side.webp at quality 89 for a second tree silhouette.
- Run nature_blender.py in a fresh copy of Greenfield-Avenue.blend. It saves Greenfield-Realism.blend beside the original and packs the landscape maps and wear mask. The browser uses its own shaders, additional grass tufts and tree detail levels. Rendered colours and foliage will differ between engines.

## Architectural detail and city viewpoints

Market looks across the west commercial frontage. Skyline looks over the district from above the buildings. Both are exterior orbit cameras. Shops are fictional, with display windows and no walkable interiors. The extra storeys, pitched roofs, tanks, awnings, condensers and signs are illustrative additions to the existing footprint model. They do not describe actual Dehradun businesses or measured building heights.

To reproduce the layer from SCH, keep .cache/district.json and .cache/district-lines.json paired with the existing city export.

1. Run `python school-management-system/tools/campus/city_detail.py` with Shapely 2.1 and Pillow. The lettering uses the installed Windows Arial, Arial Bold and Georgia typefaces. Only rasterized lettering is included in the export.
2. Run city_export.py in a fresh Greenfield-Realism.blend session. It saves Greenfield-Cityscape.blend separately, packs the retail texture and writes .cache/architecture.glb from collection 35. Back up any hand edits to that destination first.
3. Copy street_pack.mjs into .cache/tour-test as architect.mjs. From SCH run `node .cache/tour-test/architect.mjs .cache/architecture.glb school-management-system/frontend/public/greenfield-architecture.glb`. Preserve UVs on the retail material.

The viewer loads the new asset after the street layer. Five mesh batches share a single retail texture atlas. The original district remains available if the detail download fails. Building wall shading reuses the existing concrete texture. No second renderer or continuous render loop is required.

## Detailed tree export

From the SCH workspace root, place the Tree Small 02 1K diffuse JPGs
(`tree_small_02_diff_1k.jpg` and `tree_small_02_leaves_diff_1k.jpg`) in
`.cache/tree/textures/`. Use Blender 5.2 and the same glTF Transform
dependencies as street_pack.mjs. Back up Greenfield-Trees.blend and
the generated browser assets before repeating this export.

```sh
blender -b --factory-startup --python-exit-code 1 -P school-management-system/tools/campus/botanical.py
blender -b Greenfield-Cityscape.blend --python-exit-code 1 -P school-management-system/tools/campus/tree_models.py
node school-management-system/tools/campus/street_pack.mjs .cache/trees.glb school-management-system/frontend/public/greenfield-trees.glb
node school-management-system/tools/campus/street_pack.mjs .cache/sprig.glb school-management-system/frontend/public/greenfield-sprig.glb
```

Keep both GLBs and landscape/tree-forks.json together. The first script builds
individual leaves and renders the transparent twig. The second exports three
tree forms and saves a separate Greenfield-Trees.blend with linked meshes.
The browser renders detailed tips on at most four trees within 23 metres.
Branch meshes enter at 68 metres and switch back to distant trees beyond
78 metres. Check Market, Street, Courtyard and the zoomed-out map.

### Distant trees and street infrastructure

Run `blender -b --factory-startup --python-exit-code 1 -P school-management-system/tools/campus/canopy_atlas.py`
after the detailed tree export. Convert .cache/woodland.png to
frontend/public/landscape/canopy-atlas.webp (WebP quality 92, alpha quality 95).
The bottom, middle and top rows represent 0°, 37° and 75° respectively.
Keep the full transparent border for mipmaps. The viewer uses one quad per
distant tree and retains the original crossed planes for shrubs and fallback.

The infrastructure pass needs the existing district.json and district-lines.json
under .cache, Shapely 2.1, Pillow and the Arial Bold font on Windows. From SCH,
back up any previous infrastructure outputs and run

```sh
python school-management-system/tools/campus/infrastructure.py
blender -b Greenfield-Trees.blend --python-exit-code 1 -P school-management-system/tools/campus/city_export.py -- --infrastructure
node school-management-system/tools/campus/street_pack.mjs .cache/infrastructure.glb school-management-system/frontend/public/greenfield-infrastructure.glb
```

The separate Greenfield-Infrastructure.blend includes the original campus.
The GLB contains just four batches of street details. Junction, Parking,
Market, Street and Skyline load this asset on demand. Dehradun hides it.
The street fixtures, routes, timetables and shop signs are illustrative.
Signals and lights are static. The drainage detail represents surface fittings.

### Street finish

This pass supersedes the infrastructure-only GLB. Keep Greenfield-Infrastructure.blend
and back up the earlier GLB. Use Blender 5.2 in background mode and the existing
street_pack.mjs environment. Place Khronos [Car Concept](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept)
in .cache/CarConcept.glb and retain the Tree Small 02 normal map, the
clean_asphalt and rectangular_paving normal JPGs, the street and retail JSON
files and the landscape assets from the previous passes. Keep credits.txt
with any distribution. From the workspace root run

```sh
python school-management-system/tools/campus/streets.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P school-management-system/tools/campus/coupe.py
blender -b Greenfield-Infrastructure.blend --python-exit-code 1 -P school-management-system/tools/campus/market_finish.py
node school-management-system/tools/campus/street_pack.mjs .cache/finish.glb school-management-system/frontend/public/greenfield-infrastructure.glb
```

The browser's bark-normal.webp is the 512 px WebP version of
tree_small_02_nor_gl_1k.jpg. The Blender output Greenfield-Street-Finish.blend
keeps editable profile curves, modifiers and full vehicle materials. The
interactive export uses a lower mesh resolution and strips concealed cabin
geometry. The supplemental market-trees.json coordinates are in Blender metres.
Verify Street, Market, Parking and Junction before switching to Dehradun.

### Doon Valley and pond

Use the original 2021 Copernicus GLO-30 Cloud Optimized GeoTIFFs for
N30E077 and N30E078 from https://registry.opendata.aws/copernicus-dem/.
Keep the source attribution in landscape/credits.txt. The Python reader uses
the 1024 px tiles, deflate and floating point predictor of these two files.
Download each tile from https://copernicus-dem-30m.s3.amazonaws.com/KEY/KEY.tif
where KEY is Copernicus_DSM_COG_10_N30_00_E077_00_DEM or
Copernicus_DSM_COG_10_N30_00_E078_00_DEM. Store the files in .cache with
the original filenames or as valley77.tif and valley78.tif. The local build
uses only tile rows 1–3, columns 2–3 west and 0–1 east, indexed from zero.

From SCH, with NumPy, SciPy, tifffile and Pillow installed, run

```sh
python school-management-system/tools/campus/valley.py
blender -b Greenfield-Street-Finish.blend --python-exit-code 1 -P school-management-system/tools/campus/valley_blender.py
node school-management-system/tools/campus/street_pack.mjs .cache/margins.glb school-management-system/frontend/public/greenfield-margins.glb
```

The new scene is Greenfield-Doon-Valley.blend. The browser reads 85 little-endian
float32 radii then 85 × 1024 int16 heights in decimetres from doon.bin.
Angles increase from east toward north. The centre uses the project scale
of 96000 m per longitude degree and 111100 m per latitude degree, with the
median elevation in a 180 m square as the vertical datum. The 620–1520 m
transition protects the fictional district. Relief, planting and haze are
visual approximations. Use the existing twig.png at 256 px in WebP format
for hedge.webp. The probe is five 512 px views of the local scene. With Vite
running, use pond_probe.cjs in a Node environment with sharp, playwright-core
and Chrome, passing the local site URL. Rebuild the capture after changing
buildings around the pond. No full-scene reflection pass runs on the client.

## Market facades and district occlusion

From SCH, preserve any edits to Greenfield-City-Buildings.blend and the
architecture GLB before regenerating. Keep the district, streets and architecture
JSON caches and retail.png from the earlier passes.

1. Put the Poly Haven worn_cracked_plaster and large_sandstone_blocks JPEGs
   in .cache with suffixes _Diffuse.jpg and _nor_gl.jpg. Run market_atlas.cjs
   using the pond probe Node environment with Chrome and a Devanagari font.
2. Run facades.py then block_ao.py with Pillow, NumPy, Shapely 2.1 and SciPy.
   Rebuild the 900 m occlusion map whenever building footprints or heights change.
   Red stores ground sky visibility, green stores roof visibility and blue stores
   contact shading. Sample it as linear data.
3. Run facades_blender.py on Greenfield-Doon-Valley.blend in background mode.
   This saves a new packed scene before simplifying materials for web export.
4. Run the architecture packing command above with .cache/facades.glb as input.
   Keep UVs for the shop and room atlases. The rooms are simulated views behind
   glass. They have no collision or navigation geometry.

## Living city in the interactive viewer

Open the IST clock to switch between live solar time and previews for local
solar noon, nine minutes before geometric sunset, and 22:00. The live mode
uses the device clock and the [NOAA solar approximation](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)
at the terrain origin, with north along negative Z. Auto weather evolves
locally without an API. Pause motion freezes the crowds, traffic and weather,
leaving the clock active. Reduced-motion preferences start the scene paused.

After changing the street mesh, run `python school-management-system/tools/campus/motion.py`
from SCH to regenerate traffic.json from vehicles.py and the lamp positions in
.cache/street-mesh.json. Keep the route control points in campusMotion.js in
sync with any changes to the ring road or market. The browser animates these
paths independently of Blender. The routes do not model right of way.

Run `node --test tests/campusWalk.test.mjs tests/doonSun.test.mjs` from
frontend. The earlier idle measurements below predate the animation scheduler.

## Verification before the district pass

From school-management-system/frontend run `node --test tests/campusWalk.test.mjs` and `npm run build`. Six movement tests passed. Vite warned about the main and lazy viewer chunks exceeding 500 kB.

Chrome software WebGL checks covered desktop and a 375 × 812 mobile viewport. Before opening the tour there were no viewer or GLB requests. Opening it fetched the 6.78 MB exterior. Admissions fetched the 0.12 MB reception group and science fetched the 0.96 MB classroom group. Switching rooms reuses the loaded group until close. The settled courtyard recorded zero WebGL draw calls over 600 ms. This is an idle check, not a frame-rate measurement. Recheck on physical hardware before raising the render budget.

The offline render and browser are intentionally different quality levels. The browser uses simplified foliage, people and distant ridges. Room layouts and the small crest details are artistic reconstructions. A surveyed floor plan and a high-resolution matching crest would be needed to validate those details.
