import { Scene, WebGLRenderer, PerspectiveCamera, HemisphereLight, DirectionalLight, PointLight, FogExp2, PCFShadowMap } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { EquirectangularReflectionMapping, ACESFilmicToneMapping } from 'three';
import { walkingControls } from './campusWalk';
import { detailMaterial, landscapeTextures } from './campusMaterials';
import { campusLOD } from './campusLOD';
import { finishDistrict } from './campusCity';

// Coordinates in metres after Blender's Z-up to glTF Y-up conversion.
const views = {
  Courtyard: [[0, 15.6, 65], [0, 3.1, 0]],
  'Bus plaza': [[53, 4.6, 23], [73, 2.5, 7]],
  Hills: [[-16, 40, 94], [0, 13, -45]],
  'Admissions court': [[61, 10, 93], [65, 3.3, 49]],
  Dehradun: [[110, 330, 294], [0, 0, -12]],
  Overview: [[-10, 145, 172], [-12, 0, 0]],
  Arrival: [[75, 3, 15], [79, 5.2, -4]],
  Entrance: [[19, 5, 31], [25, 6, 10]],
  Track: [[-34, 25, 63], [-65, 0, 13]],
};

export function createViewer(canvas, setStatus, onRoomStatus) {
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true });
  // Software WebGL is fill-rate limited, especially on high-DPI screens.
  const maxPixels = 1280 * 800;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.13;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const scene = new Scene();
  scene.fog = new FogExp2(0xcac4b7, 0.00104);
  const camera = new PerspectiveCamera(46, 1, 0.15, 1800);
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
  sun.shadow.bias = -0.00048;
  const fill = new HemisphereLight(0xfff9ef, 0xd4cabb, 1.2);
  scene.add(sun, fill);

  const roomLight = new PointLight(0xfff6e7, 17, 9);
  scene.add(roomLight);
  let disposed = false, frame = 0, updateLOD;
  let district, districtRequest, exterior;
  function loadDistrict() {
    if (!exterior || districtRequest || disposed) return;
    districtRequest = loader.loadAsync('/greenfield-district.glb').then(({scene: city}) => {
      if (disposed) return release(city);
      finishDistrict(city, exterior);
      // The district has baked ground shadows. Keep the school shadow map local.
      district = city;
      scene.add(city);
      draw();
    }).catch(error => {
      districtRequest = null;
      console.warn('District unavailable. Reopen Dehradun to retry.', error);
    });
  }
  function draw() {
    if (!disposed && !frame) frame = requestAnimationFrame(render);
  }
  function render() {
    frame = 0;
    updateLOD?.(camera);
    if (district) district.visible = controls.enabled;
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
    if (name === 'Dehradun') loadDistrict();
    loadDetails(name);
    controls.enabled = Boolean(views[name]);
    walk.show(name);
    fill.intensity = controls.enabled ? 1.2 : 2.05;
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
  new HDRLoader().load('/landscape/light.hdr', sky => {
    if (disposed) return sky.dispose();
    sky.mapping = EquirectangularReflectionMapping;
    scene.background = scene.environment = sky;
    scene.backgroundIntensity = 0.96;
    scene.environmentIntensity = 0.37;
    draw();
  }, undefined, () => { /* Keep the gradient and hemisphere light offline. */ });
  loader.loadAsync('/greenfield-campus.glb').then(({ scene: campus }) => {
    if (disposed) return release(campus);
    prepare(campus);
    scene.add(campus);
    updateLOD = campusLOD(campus);
    exterior = campus;
    loadDistrict();
    renderer.shadowMap.needsUpdate = true;
    resize();
    setStatus('ready');
  }).catch(failed);

  return { show, zoom, move: walk.move, dispose() {
    disposed = true;
    cancelAnimationFrame(frame);
    rooms.clear();
    observer.disconnect();
    walk.dispose();
    textures.dispose();
    scene.environment?.dispose();
    controls.dispose();
    canvas.removeEventListener('webglcontextlost', failed);
    release(scene);
    sun.shadow.dispose();
    renderer.dispose();
  }};
}
