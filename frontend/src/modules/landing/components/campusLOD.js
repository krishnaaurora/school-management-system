import { BufferGeometry, Float32BufferAttribute, IcosahedronGeometry, InstancedMesh, Matrix4, Vector3 } from 'three';

function canopyEnvelope(shrub) {
  const base = new IcosahedronGeometry(1, 0);
  const vertices = [];
  const lobes = shrub ? 3 : 7;
  const vertex = new Vector3();
  for (let i = 0; i < lobes; i++) {
    const angle = i * 2.4;
    const offset = new Vector3(Math.cos(angle) * .4, Math.sin(i * 4) * .41, Math.sin(angle) * .4);
    for (let j = 0; j < base.attributes.position.count; j++) {
      vertex.fromBufferAttribute(base.attributes.position, j).multiplyScalar(shrub ? .77 : .65).add(offset);
      vertices.push(vertex.x, vertex.y, vertex.z);
    }
  }
  base.dispose();
  return new BufferGeometry().setAttribute('position', new Float32BufferAttribute(vertices, 3));
}

// Keep each instanced batch intact near the visitor. Far canopies use a
// low-poly envelope fitted to that species. The separate trunks stay visible.
export function campusLOD(root) {
  const batches = [];
  const last = new Vector3(Infinity, Infinity, Infinity);
  const matrix = new Matrix4();
  const point = new Vector3();
  root.updateMatrixWorld(true);
  root.traverse(mesh => {
    if (!mesh.isInstancedMesh) return;
    const name = mesh.material.name;
    const shrub = name.startsWith('Leaf ');
    const branch = name === 'tree_small_02_branches';
    if (!shrub && !branch && !['November', 'tree_small_02_leaves'].includes(name)) return;

    const original = mesh.instanceMatrix.array.slice();
    const positions = [];
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, matrix);
      positions.push(new Vector3().setFromMatrixPosition(matrix).applyMatrix4(mesh.matrixWorld));
    }
    // Conservative bounds remain valid as instances change groups.
    mesh.computeBoundingSphere();
    let far;
    if (!branch) {
      mesh.geometry.computeBoundingBox();
      const bounds = mesh.geometry.boundingBox;
      const size = bounds.getSize(new Vector3()).multiplyScalar(.48);
      const center = bounds.getCenter(new Vector3());
      const geometry = canopyEnvelope(shrub);
      geometry.scale(size.x, size.y, size.z);
      geometry.translate(center.x, center.y, center.z);
      geometry.computeVertexNormals();
      const material = mesh.material.clone();
      material.vertexColors = false;
      material.flatShading = false;
      far = new InstancedMesh(geometry, material, mesh.count);
      far.applyMatrix4(mesh.matrix);
      far.name = 'Canopy fallback';
      far.castShadow = far.receiveShadow = true;
      far.boundingSphere = mesh.boundingSphere.clone();
      far.boundingSphere.radius *= 1.2;
    }
    batches.push({ mesh, original, positions, far, near: new Uint8Array(mesh.count), range: shrub ? 78 : 136 });
  });
  for (const { mesh, far } of batches) if (far) mesh.parent.add(far);

  return camera => {
    camera.getWorldPosition(point);
    if (point.distanceToSquared(last) < 16) return;
    last.copy(point);
    for (const { mesh, original, positions, far, near, range } of batches) {
      let close = 0, distant = 0;
      for (let i = 0; i < positions.length; i++) {
        const limit = range + (near[i] ? 9 : 0);
        near[i] = positions[i].distanceToSquared(point) < limit * limit;
        matrix.fromArray(original, i * 16);
        if (near[i]) mesh.setMatrixAt(close++, matrix);
        else if (far) far.setMatrixAt(distant++, matrix);
      }
      mesh.count = close;
      mesh.instanceMatrix.needsUpdate = true;
      if (far) {
        far.count = distant;
        far.instanceMatrix.needsUpdate = true;
      }
    }
  };
}
