import { Color, DoubleSide, InstancedMesh, Matrix4, Vector3 } from 'three';

// The exported sprig runs along Blender +Y (glTF -Z). Keep the GLB's
// quantization transform when attaching it to the local branch frame.
function branchFrame(values) {
  const x = new Vector3().fromArray(values, 3);
  const z = new Vector3().fromArray(values, 6).negate();
  const y = z.clone().cross(x).normalize().multiplyScalar(x.length());
  return new Matrix4().makeBasis(x, y, z).setPosition(...values.slice(0, 3));
}

export function detailedTrees(root, groups, models, sprig, forks) {
  models.updateMatrixWorld(true);
  sprig.updateMatrixWorld(true);
  const capacity = groups.reduce((n, mesh) => n + mesh.count, 0);
  const maxClose = 4;
  function batch(source, count, foliage) {
    const mat = source.material;
    if (foliage) {
      mat.side = DoubleSide;
      mat.transparent = false;
      mat.depthWrite = true;
      mat.alphaTest = .34;
      mat.roughness = .87;
      // Approximate diffuse transmission through the thin leaf without a second pass.
      mat.onBeforeCompile = shader => {
        shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>', `
          #if NUM_DIR_LIGHTS > 0
            float throughLeaf = max(0., -dot(normal, directionalLights[0].direction));
            outgoingLight += .18 * throughLeaf * diffuseColor.rgb * directionalLights[0].color;
          #endif
          #include <opaque_fragment>
        `);
      };
    }
    const mesh = new InstancedMesh(source.geometry, mat, count);
    mesh.name = source.name;
    mesh.count = 0;
    mesh.castShadow = source.name !== 'TerminalSprig';
    mesh.receiveShadow = !foliage;
    mesh.visible = false;
    root.add(mesh);
    return {mesh, local:source.matrixWorld};
  }
  const variants = forks.map((sites, i) => ({
    wood:batch(models.getObjectByName('Bark'+i), capacity, false),
    crown:batch(models.getObjectByName('Crown'+i), capacity, true),
    sites:sites.map(branchFrame)
  }));
  const tips = batch(sprig.getObjectByName('TerminalSprig'), maxClose*Math.max(...forks.map(f=>f.length)), true);
  const batches = [tips, ...variants.flatMap(v=>[v.wood,v.crown])];
  const stands = groups.map(mesh => {
    mesh.computeBoundingSphere();
    const trees = Array.from({length:mesh.count}, (_, i) => {
      const transform = new Matrix4(), color = new Color();
      mesh.getMatrixAt(i, transform);
      mesh.getColorAt(i, color);
      return {transform, color, position:new Vector3().setFromMatrixPosition(transform),
        variant:variants[i%variants.length], near:false};
    });
    return {mesh,trees};
  });
  const last = new Vector3(Infinity,0,0), product = new Matrix4();
  function append({mesh,local}, transform, color) {
    if (color) mesh.setColorAt(mesh.count,color);
    mesh.setMatrixAt(mesh.count++,product.multiplyMatrices(transform,local));
  }
  // Repartition the original tree placements only when crossing distance
  // bands. Hysteresis prevents flicker and repeated shadow updates.
  let previousTips = [];
  return camera => {
    if (last.distanceToSquared(camera.position)<4) return false;
    last.copy(camera.position);
    const close = [];
    let changed = false;
    for (const {trees} of stands) {
      for (const tree of trees) {
        tree.distance = tree.position.distanceToSquared(last);
        const near = tree.distance < (tree.near ? 78 : 68)**2;
        if (tree.near !== near) changed = true;
        tree.near = near;
        if (tree.distance < 23**2) close.push(tree);
      }
    }
    const nearest = close.sort((a,b)=>a.distance-b.distance).slice(0,maxClose);
    if (!changed && nearest.length === previousTips.length && nearest.every(t=>previousTips.includes(t))) return false;
    previousTips = nearest;
    for (const {mesh} of batches) mesh.count = 0;
    for (const {mesh,trees} of stands) {
      mesh.count = 0;
      for (const {near,transform,color,variant} of trees) {
        if (near) {
          append(variant.wood,transform);
          append(variant.crown,transform,color);
        } else {
          mesh.setColorAt(mesh.count,color);
          mesh.setMatrixAt(mesh.count++,transform);
        }
      }
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
    const local = new Matrix4();
    for (const tree of nearest) {
      for (const site of tree.variant.sites) append(tips,local.multiplyMatrices(tree.transform,site),tree.color);
    }
    for (const {mesh} of batches) {
      mesh.visible = mesh.count > 0;
      if (mesh.visible) mesh.computeBoundingSphere();
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
    return changed;
  };
}
