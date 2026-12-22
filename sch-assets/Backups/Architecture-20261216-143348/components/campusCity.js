import { Color, IcosahedronGeometry, InstancedMesh, Matrix4, MeshLambertMaterial, Vector3 } from 'three';

// Follow the existing valley mesh beyond the OSM extract. One draw call
// for the belt of trees, with no elevation requests or per-frame raycasts.
export function finishDistrict(city, campus) {
  city.traverse(mesh => {
    if (!mesh.isMesh) return;
    const material = mesh.material;
    material.roughness = .94;
    if (material.name === 'District streets') material.map.anisotropy = 4;
    if (material.name === 'District woodland') material.color.setHex(0xabb9a1);
    if (material.name === 'District buildings') {
      material.onBeforeCompile = shader => {
        shader.vertexShader = 'varying vec3 districtPoint;\n' + shader.vertexShader.replace(
          '#include <project_vertex>',
          '#include <project_vertex>\ndistrictPoint = (modelMatrix * vec4(transformed, 1.)).xyz;');
        shader.fragmentShader = 'varying vec3 districtPoint;\n' + shader.fragmentShader.replace(
          '#include <color_fragment>', `#include <color_fragment>
          vec3 p = floor(districtPoint * 24.);
          float grain = fract(dot(fract(p*.1031), vec3(39.3,31.7,23.1)));
          float storey = mod(districtPoint.y,3.1);
          float floorBand = smoothstep(.0,.18,storey)*(1.-.36*smoothstep(2.34,3.09,storey));
          float base = smoothstep(.0,1.6,districtPoint.y);
          float runoff = sin(districtPoint.x*3.4+districtPoint.z*4.3);
          diffuseColor.rgb *= (.41+.55*base)*(.53+.43*floorBand+.086*grain+.032*runoff);
          `);
      };
    }
  });
  let hillside;
  campus.traverse(mesh => {
    if (mesh.material?.name === 'Pasture') hillside = mesh;
  });
  if (!hillside) return;
  hillside.updateWorldMatrix(true, false);
  const {index, attributes: {position}} = hillside.geometry;
  const points = [];
  let seed = 2081;
  const random = () => (seed = Math.imul(seed, 16807) >>> 0) / 4294967296;
  const vertex = i => new Vector3().fromBufferAttribute(position, index ? index.getX(i) : i)
    .applyMatrix4(hillside.matrixWorld);
  const count = index ? index.count : position.count;
  for (let i = 0; i < count; i += 3) {
    const a = vertex(i), b = vertex(i + 1).sub(a), c = vertex(i + 2).sub(a);
    const samples = Math.floor(Math.abs(b.x*c.z - b.z*c.x)/340 + random());
    for (let n = 0; n < samples; n++) {
      const t = Math.sqrt(random()), u = random();
      const p = a.clone().addScaledVector(b,t*(1-u)).addScaledVector(c,t*u);
      const distance = Math.hypot(p.x,p.z);
      if (distance < 445 || distance > 580 + random()*105) continue;
      p.y = Math.max(distance < 493 ? 0 : -5, p.y);
      points.push(p);
    }
  }
  const geometry = new IcosahedronGeometry(1, 0);
  const crown = geometry.attributes.position;
  const normal = geometry.attributes.normal;
  for (let i = 0; i < crown.count; i++) {
    const v = new Vector3().fromBufferAttribute(crown,i);
    normal.setXYZ(i,v.x,v.y,v.z);
    const scale = 1 + .14*Math.sin(12*v.x + 7*v.z + 9*v.y);
    crown.setXYZ(i,v.x*scale,v.y*scale,v.z*scale);
  }
  const forest = new InstancedMesh(geometry, new MeshLambertMaterial(), points.length);
  const matrix = new Matrix4(), color = new Color();
  points.forEach((p,i) => {
    const r = 2.8 + random()*4.3;
    matrix.makeRotationY(random()*Math.PI).scale(new Vector3(r,r*(.84+random()*.56),r*.91))
      .setPosition(p.x,p.y+r*.64,p.z);
    forest.setMatrixAt(i,matrix);
    color.setHex([0x354528,0x45522d,0x596036,0x34432d][i%4]);
    forest.setColorAt(i,color);
  });
  forest.name = 'Valley grove';
  city.add(forest);
}
