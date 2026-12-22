import { Scene, WebGLRenderer, PerspectiveCamera, HemisphereLight, DirectionalLight, PointLight, FogExp2, PCFShadowMap } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EquirectangularReflectionMapping, ACESFilmicToneMapping } from 'three';
import { walkingControls } from './campusWalk';
import { detailMaterial, landscapeTextures } from './campusMaterials';
import { campusLOD } from './campusLOD';
import { finishDistrict, finishArchitecture } from './campusCity';
import { natureLayer } from './campusNature';
import { atmosphere } from './campusAtmosphere';
import { cityMotion } from './campusMotion';

// Coordinates in metres after Blender's Z-up to glTF Y-up conversion.
const views = {
  Courtyard: [[0, 15.6, 65], [0, 3.1, 0]],
  'Bus plaza': [[53, 4.6, 23], [73, 2.5, 7]],
  Hills: [[-16, 54, 118], [0, 30, -45]],
  Pond: [[6.8, 2.35, 20.8], [3.5, .68, 11.3]],
  'Admissions court': [[61, 10, 93], [65, 3.3, 49]],
  Dehradun: [[110, 330, 294], [0, 0, -12]],
  Street: [[-154, 3.1, -27], [-185, 2.1, -2]],
  Market: [[-177, 2.9, -14], [-166, 2.85, -6]],
  Junction: [[-141.7, 2.35, -5.6], [-146, 2.9, -22]],
  Parking: [[-140.7, 2.45, -52.9], [-149.3, 1.27, -58.8]],
  Skyline: [[-134, 45, -64], [-241, 11, 42]],
  Overview: [[-10, 145, 172], [-12, 0, 0]],
  Arrival: [[75, 3, 15], [79, 5.2, -4]],
  Entrance: [[19, 5, 31], [25, 6, 10]],
  Track: [[-34, 25, 63], [-65, 0, 13]],
};

export function createViewer(canvas, setStatus, onRoomStatus, onClock) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
  // Software WebGL is fill-rate limited, especially on high-DPI screens.
  const maxPixels = 1280 * 800;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.13;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const scene = new Scene();
  scene.fog = new FogExp2(0xcad8df, 0.00076);
  const camera = new PerspectiveCamera(46, 1, 0.15, 34000);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = 7;
  controls.maxDistance = 515;
  controls.maxPolarAngle = Math.PI / 2 - 0.04;
  controls.enablePan = false;
  const sun = new DirectionalLight(0xffdb9e, 3.35);
  sun.position.set(-103, 54, 49);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, { left: -108, right: 108, top: 108, bottom: -108, near: 1, far: 260 });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias = 0.085;
  sun.shadow.bias = -0.00094;
  const fill = new HemisphereLight(0xfff9ef, 0xd4cabb, 1.2);
  scene.add(sun, sun.target, fill);

  const roomLight = new PointLight(0xfff6e7, 17, 9);
  scene.add(roomLight);
  let disposed = false, frame = 0, updateLOD;
  let district, districtRequest, exterior, nature;
  let streetRequest, streetLayer, streetView = false;
  let architectureRequest;
  const closeDetails = [];
  let infrastructureRequest, infrastructure;
  const aerialTraffic = [];
  const campusCars = [];
  const skyCycle = atmosphere(scene, renderer, camera, sun, fill, draw);
  skyCycle.onClock = onClock;
  let motion;
  const isTraffic = mat => mat.name === 'Street Bodywork' || mat.name === 'Street Auto glass';
  function showInfrastructure() {
    if (!infrastructure) return;
    infrastructure.visible = streetView;
    for (const mesh of aerialTraffic) mesh.visible = !streetView;
  }
  function loadInfrastructure() {
    if (!streetView || !streetLayer || disposed || infrastructureRequest) return;
    infrastructureRequest = loader.loadAsync('/greenfield-infrastructure.glb').then(({scene: fittings}) => {
      if (disposed) return release(fittings);
      fittings.traverse(mesh => {
        if (!mesh.isMesh) return;
        const mat = mesh.material;
        mesh.castShadow = mat.name === 'City Fixtures' || mat.name.startsWith('Coupe ') ||
          mat.name === 'Bronze canopy' || mat.name === 'Street Bodywork';
        mesh.receiveShadow = true;
        if (mat.name.startsWith('Coupe ')) {
          mat.envMapIntensity = mat.name === 'Coupe Glass' ? 1.85 : 1.24;
        }
        if (['Dressed kerbstone','Limestone window ledges','Street wearing course'].includes(mat.name)) textures.apply(mat);
        if (mat.name === 'City Pavement') {
          // Ground the tyres even when the shadow camera moves to another block.
          mat.onBeforeCompile = shader => {
            const header = 'varying vec3 lotPosition;\n';
            shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>',
              '#include <project_vertex>\nlotPosition=(modelMatrix*vec4(transformed,1.)).xyz;');
            shader.fragmentShader = header + shader.fragmentShader.replace('#include <color_fragment>', `
              #include <color_fragment>
              float y = abs(lotPosition.z + 61.5)<7. ? lotPosition.z+61.5 : lotPosition.z-20.7;
              float across = min(abs(y-5.44),min(abs(y),abs(y+2.72)));
              vec2 q = vec2(abs(lotPosition.x+149.4),across)/vec2(2.38,1.19);
              diffuseColor.rgb *= .39+.61*smoothstep(.52,1.,length(q*q));
            `);
          };
        }
        if (mat.name === 'City Wayfinding') {
          mat.map.anisotropy = 4;
          mat.emissiveMap = mat.map;
          mat.emissive.setScalar(.22);
        }
        if (mat.name === 'City Lamps') {
          mat.toneMapped = false;
          mat.onBeforeCompile = shader => {
            shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>',
              'outgoingLight = diffuseColor.rgb;\n#include <opaque_fragment>');
          };
        }
      });
      infrastructure = fittings;
      showInfrastructure();
      streetLayer.add(fittings);
      renderer.shadowMap.needsUpdate = true;
      draw();
    }).catch(error => {
      infrastructureRequest = null;
      console.warn('Street fixtures unavailable. Select Junction to retry.', error);
    });
  }
  function loadArchitecture() {
    if (architectureRequest || !streetLayer || disposed) return;
    architectureRequest = loader.loadAsync('/greenfield-architecture.glb').then(({scene: buildings}) => {
      if (disposed) return release(buildings);
      finishArchitecture(buildings, skyCycle.night);
      buildings.traverse(mesh => {
        if (mesh.material?.name.startsWith('Doon ')) closeDetails.push(mesh);
      });
      streetLayer.add(buildings);
      renderer.shadowMap.needsUpdate = true;
      draw();
    }).catch(error => {
      architectureRequest = null;
      console.warn('City buildings unavailable. Select Market to retry.', error);
    });
  }
  function loadStreets() {
    if (streetRequest || disposed || !district) return;
    streetRequest = loader.loadAsync('/greenfield-streets.glb').then(({scene: detail}) => {
      if (disposed) return release(detail);
      detail.traverse(mesh => {
        if (!mesh.isMesh) return;
        if (isTraffic(mesh.material)) aerialTraffic.push(mesh);
        textures.apply(mesh.material);
        if (mesh.material.name === 'Street Trim') {
          // Thin painted lines and gutter edges sit just above the asphalt.
          mesh.material.polygonOffset = true;
          mesh.material.polygonOffsetFactor = -1;
          mesh.material.polygonOffsetUnits = -1;
        }
        if (mesh.material.name === 'Street Glazing') {
          mesh.material.color.setRGB(1.55,1.63,1.66);
          mesh.material.envMapIntensity = 2.15;
          mesh.material.roughness = .19;
          mesh.material.metalness = .28;
          // Use the facade orientation to shift the view behind each pane.
          mesh.material.onBeforeCompile = shader => {
            shader.uniforms.night=skyCycle.night;
            const header='uniform float night; varying vec3 paneWorld;\n';
            shader.vertexShader=header+shader.vertexShader.replace('#include <project_vertex>',`
              #include <project_vertex>
              paneWorld=(modelMatrix*vec4(transformed,1.)).xyz;`);
            shader.fragmentShader = header + shader.fragmentShader.replace('#include <opaque_fragment>', `
              vec3 reflected = inverseTransformDirection(reflect(-normalize(vViewPosition), normal), viewMatrix);
              vec3 direction=normalize(paneWorld-cameraPosition);
              vec3 surfaceNormal=inverseTransformDirection(normal,viewMatrix);
              vec2 tangent=normalize(vec2(surfaceNormal.z,-surfaceNormal.x));
              float offset=dot(direction.xz,tangent);
              float lateral=dot(paneWorld.xz+direction.xz*.42,tangent);
              float level=mod(paneWorld.y+.28*direction.y,3.1);
              float drape=smoothstep(.62,.79,sin(lateral*1.75+floor(paneWorld.y/3.1)*7.4));
              float fabric=.72+.28*sin(lateral*55.);
              float sky=smoothstep(-.13,.43,reflected.y);
              float horizon=smoothstep(-.24,.07,reflected.y+.06*sin(13.*reflected.x));
              outgoingLight*=.53+.32*smoothstep(.8,2.2,level);
              outgoingLight+=vec3(.13,.102,.078)*drape*fabric*(1.-sky*.75);
              outgoingLight+=vec3(.082,.137,.18)*sky+vec3(.018,.028,.035)*horizon;
              outgoingLight*=.89+.11*abs(offset);
              float occupied=step(.46,fract(sin(dot(floor(paneWorld/vec3(3.,3.1,3.)),vec3(9.37,24.7,1.98)))*952.));
              outgoingLight=mix(outgoingLight,outgoingLight*.16+vec3(.59,.304,.109)*occupied*(.68+.32*fabric),night);
              #include <opaque_fragment>
            `);
          };
        }
        mesh.castShadow = /Details|Bodywork|Cladding/.test(mesh.material.name);
        mesh.receiveShadow = true;
      });
      streetLayer = detail;
      district.add(detail);
      loadInfrastructure();
      loadArchitecture();
      renderer.shadowMap.needsUpdate = true;
      draw();
    }).catch(error => {
      streetRequest = null;
      console.warn('Street detail unavailable. Select Street to retry.', error);
    });
  }
  function loadDistrict() {
    if (!exterior || districtRequest || disposed) return;
    districtRequest = loader.loadAsync('/greenfield-district.glb').then(({scene: city}) => {
      if (disposed) return release(city);
      finishDistrict(city, exterior, textures);
      nature.connect(city);
      city.traverse(mesh => {
        if (mesh.material?.name === 'District buildings') {
          mesh.castShadow = mesh.receiveShadow = true;
        }
      });
      district = city;
      scene.add(city);
      if (streetView || controls.getDistance() > 130) loadStreets();
      renderer.shadowMap.needsUpdate = true;
      draw();
    }).catch(error => {
      districtRequest = null;
      console.warn('District unavailable. Reopen Dehradun to retry.', error);
    });
  }
  function draw() {
    if (!disposed && !frame) frame = requestAnimationFrame(render);
  }
  function render(t) {
    frame = 0;
    nature?.distance(camera);
    if (nature?.update) {
      if (nature.update(camera)) renderer.shadowMap.needsUpdate = true;
    } else updateLOD?.(camera);
    if (district) district.visible = controls.enabled;
    const nearStreet = streetView || controls.getDistance() > 105;
    if (controls.enabled && nearStreet) loadStreets();
    if (streetLayer) streetLayer.visible = nearStreet;
    skyCycle.update(t,!controls.enabled,streetView||controls.getDistance()>105,elapsed=>{
      motion?.update(elapsed,streetView && controls.getDistance()<130);
      for (const car of campusCars) car.visible=!motion?.ready();
    });
    for (const mesh of closeDetails) mesh.visible = controls.getDistance() < 195;
    const { x, z } = camera.position;
    const near = controls.enabled ? Math.max(0.3, controls.getDistance() / 85) : 0.09;
    if (camera.near !== near) {
      camera.near = near;
      camera.updateProjectionMatrix();
    }
    roomLight.visible = !controls.enabled && (z < -3.8 || z > 45 && z < 55);
    if (roomLight.visible) {
      roomLight.position.set(z < -8 ? 61 + Math.round((x - 61) / 10) * 10 : x, 4.6, z < -8 ? -13 : -6);
      if (z > 45) roomLight.position.set(x < 65 ? 49 : 81, 4.6, 50);
    }
    renderer.render(scene, camera);
  }
  const walk = walkingControls(canvas, camera, draw);
  const resize = () => {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    const scale = Math.min(window.devicePixelRatio, 1.25, Math.sqrt(maxPixels / (w * h)));
    const width = Math.round(w * scale), height = Math.round(h * scale);
    if (canvas.width !== width || canvas.height !== height) renderer.setSize(width, height, false);
    camera.aspect = w / h;
    const heroFov = 2 * Math.atan(0.75 / camera.aspect) * 180 / Math.PI;
    camera.fov = controls.enabled ? Math.min(78, Math.max(45.4, heroFov)) : (camera.aspect < 1 ? 89 : 69);
    camera.updateProjectionMatrix();
    draw();
  };
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const rooms = new Map();
  let requested;
  function prepare(root) {
    root.traverse(o => {
      if (!o.isMesh) return;
      detailMaterial(o.material, textures);
      o.castShadow = !o.material.transparent;
      o.receiveShadow = true;
    });
  }
  function loadDetails(name) {
    const key = views[name] ? null :
      ['Admissions', 'Counselling'].includes(name) ? 'reception' : 'classrooms';
    requested = key;
    if (!key) {
      onRoomStatus(null);
      return;
    }
    if (!rooms.has(key)) {
      const loading = loader.loadAsync('/greenfield-' + key + '.glb').then(({ scene: detail }) => {
        if (disposed) return release(detail);
        prepare(detail);
        scene.add(detail);
        renderer.shadowMap.needsUpdate = true;
        draw();
      }).catch(error => {
        rooms.delete(key);
        throw error;
      });
      rooms.set(key, loading);
    }
    onRoomStatus('loading');
    rooms.get(key).then(() => {
      if (!disposed && requested === key) onRoomStatus(null);
    }, () => {
      if (!disposed && requested === key) onRoomStatus('error');
    });
  }
  function show(name) {
    skyCycle.refresh();
    const atStreet = ['Street','Market','Skyline','Junction','Parking'].includes(name);
    if (name === 'Dehradun' || atStreet) {
      loadDistrict();
      loadArchitecture();
    }
    // Keep one cached shadow map and move it to the street for close views.
    if (streetView || atStreet) {
      streetView = atStreet;
      showInfrastructure();
      if (streetView) loadInfrastructure();
      if (streetView) sun.target.position.fromArray(views[name][1]);
      else sun.target.position.set(0,0,0);
      const span = name === 'Skyline' ? 126 : streetView ? 57 : 108;
      Object.assign(sun.shadow.camera, {left:-span,right:span,top:span,bottom:-span});
      sun.shadow.camera.updateProjectionMatrix();
      renderer.shadowMap.needsUpdate = true;
    }
    loadDetails(name);
    controls.enabled = Boolean(views[name]);
    walk.show(name);
    if (controls.enabled) {
      const [eye, target] = views[name];
      camera.position.fromArray(eye);
      controls.target.fromArray(target);
      controls.update();
    }
    resize();
  }
  function zoom(factor) {
    camera.position.sub(controls.target).multiplyScalar(factor).add(controls.target);
    controls.update();
  }
  show('Courtyard');
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  controls.addEventListener('change', draw);

  function release(root) {
    root.traverse(object => {
      if (!object.isMesh) return;
      object.geometry.dispose();
      object.material.map?.dispose();
      object.material.normalMap?.dispose();
      object.material.emissiveMap?.dispose();
      object.material.dispose();
      if (object.isInstancedMesh) object.dispose();
    });
  }
  const failed = () => { if (!disposed) setStatus('failed'); };
  canvas.addEventListener('webglcontextlost', failed);
  const textures = landscapeTextures(draw);
  textures.solar=skyCycle;
  new HDRLoader().load('/landscape/light.hdr', sky => {
    if (disposed) return sky.dispose();
    sky.mapping = EquirectangularReflectionMapping;
    scene.environment = sky;
    scene.backgroundIntensity = 0.96;
    scene.environmentIntensity = 0.37;
    draw();
  }, undefined, () => { /* Keep the gradient and hemisphere light offline. */ });
  loader.loadAsync('/greenfield-campus.glb').then(({ scene: campus }) => {
    if (disposed) return release(campus);
    prepare(campus);
    campus.traverse(o=>{
      if(o.material?.name.startsWith('Street Campus ')) campusCars.push(o);
    });
    motion=cityMotion(scene,skyCycle.night,draw);
    scene.add(campus);
    updateLOD = campusLOD(campus);
    nature = natureLayer(campus, loader, release, shadows => {
      if (shadows) renderer.shadowMap.needsUpdate = true;
      draw();
    },skyCycle.air);
    exterior = campus;
    loadDistrict();
    renderer.shadowMap.needsUpdate = true;
    resize();
    setStatus('ready');
  }).catch(failed);

  return { show, zoom, move: walk.move, setConditions:skyCycle.set, dispose() {
    disposed = true;
    cancelAnimationFrame(frame);
    rooms.clear();
    observer.disconnect();
    walk.dispose();
    skyCycle.dispose();
    motion?.dispose();
    nature?.dispose();
    textures.dispose();
    scene.environment?.dispose();
    controls.dispose();
    canvas.removeEventListener('webglcontextlost', failed);
    release(scene);
    sun.shadow.dispose();
    renderer.dispose();
  }};
}
