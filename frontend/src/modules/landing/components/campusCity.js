import { Color, IcosahedronGeometry, InstancedMesh, Matrix4, MeshLambertMaterial, Vector3 } from 'three';

export function finishArchitecture(group, night) {
  group.traverse(mesh => {
    if (!mesh.isMesh) return;
    mesh.castShadow = mesh.receiveShadow = true;
    const mat = mesh.material;
    if (mat.name === 'Doon Shop light') mat.emissive.setRGB(.85,.64,.38);
    if (mat.name === 'Doon Rooms') {
      mesh.castShadow = false;
      mat.map.anisotropy = 4;
      mat.roughness = .16;
      mat.metalness = .12;
      mat.envMapIntensity = 1.15;
      mat.onBeforeCompile = shader => {
        shader.uniforms.night=night;
        shader.fragmentShader = 'uniform float night;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
          // Shift the view into each room while keeping the reveal fixed.
          vec2 tile=floor(vMapUv*4.);
          vec2 pane=fract(vMapUv*4.);
          vec3 view=normalize(vViewPosition);
          vec3 face=normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition)));
          vec3 up=mat3(viewMatrix)*vec3(0.,1.,0.);
          vec2 offset=vec2(dot(view,cross(up,face)),-dot(view,up));
          vec2 sampleUV=clamp(pane-.095*offset,.012,.988);
          vec2 rim=min(pane,1.-pane);
          diffuseColor*=texture2D(map,(tile+sampleUV)*.25);
          diffuseColor.rgb*=.48+.52*smoothstep(0.,.09,min(rim.x,rim.y));
        `).replace('#include <opaque_fragment>',`
          vec3 ray=inverseTransformDirection(reflect(-view,normal),viewMatrix);
          float sky=smoothstep(-.13,.22,ray.y+.04*sin(13.*ray.x));
          float fresnel=pow(clamp(1.-abs(dot(view,normal)),0.,1.),3.);
          vec3 tint=mix(vec3(.009,.019,.021),vec3(.12,.18,.23),sky);
          float occupied=step(.37,fract(dot(tile,vec2(.357,.723))));
          outgoingLight=outgoingLight*.58+diffuseColor.rgb*.19+tint*(.38+fresnel)*(1.-.88*night);
          outgoingLight+=diffuseColor.rgb*vec3(2.3,1.29,.59)*occupied*night;
          #include <opaque_fragment>
        `);
      };
    }
    if (mat.name === 'City Shopfront') {
      mat.map.anisotropy = 4;
      mat.emissiveMap = mat.map;
      mat.emissive.setRGB(.18,.15,.11);
      mat.onBeforeCompile = shader => {
        shader.fragmentShader = shader.fragmentShader.replace('#include <opaque_fragment>',`
          if(fract(vMapUv.y*8.)<.5){
            vec3 r=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);
            float windowLight=smoothstep(-.23,.14,r.y+.065*sin(15.*r.x));
            float side=pow(1.-abs(dot(normalize(vViewPosition),normal)),2.);
            outgoingLight=outgoingLight*.53+vec3(.062,.092,.12)*windowLight*(.48+side);
          }
          #include <opaque_fragment>
        `);
      };
    }
    if (mat.name === 'City Glazing') mat.envMapIntensity = 1.6;
    if (mat.name !== 'City Solar' && mat.name !== 'City Roof') return;
    const solar = mat.name === 'City Solar';
    mat.customProgramCacheKey = () => mat.name;
    mat.onBeforeCompile = shader => {
      const header = 'varying vec3 roofPoint;\n';
      shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>',`
        #include <project_vertex>
        roofPoint=(modelMatrix*vec4(transformed,1.)).xyz;`);
      shader.fragmentShader = header + shader.fragmentShader.replace('#include <color_fragment>',`
        #include <color_fragment>
        vec3 n=normalize(cross(dFdx(roofPoint),dFdy(roofPoint)));
        vec2 along=vec2(-n.z,n.x)/max(.001,length(n.xz));
        float u=dot(roofPoint.xz,along)*${solar?'5.':'3.2'};
        float aa=fwidth(u);
        float line=1.-smoothstep(.015,.07+aa,abs(fract(u)-.5));
        diffuseColor.rgb*=1.+${solar?'1.4':'-.32'}*line*(1.-smoothstep(.15,.65,aa));
      `);
    };
  });
}

// Follow the existing valley mesh beyond the OSM extract. One draw call
// for the belt of trees, with no elevation requests or per-frame raycasts.
export function finishDistrict(city, campus, textures) {
  city.traverse(mesh => {
    if (!mesh.isMesh) return;
    const material = mesh.material;
    material.roughness = .94;
    if (material.name === 'District streets') {
      material.map.anisotropy = 4;
      material.onBeforeCompile = shader => {
        shader.uniforms.districtAO = textures.districtAO;
        const header = 'varying vec2 footprintUV;\n';
        shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>',`
          #include <project_vertex>
          footprintUV=.5+(modelMatrix*vec4(transformed,1.)).xz*vec2(1.,-1.)/900.;`);
        shader.fragmentShader = header + 'uniform sampler2D districtAO;\n' + shader.fragmentShader.replace('#include <map_fragment>',`
          #include <map_fragment>
          vec3 shade=texture2D(districtAO,footprintUV).rgb;
          if(shade.r>0.) diffuseColor.rgb*=mix(1.,mix(shade.r,shade.b,.18),.8);
        `);
      };
    }
    if (material.name === 'District woodland') material.color.setHex(0xabb9a1);
    if (material.name === 'District buildings') {
      material.onBeforeCompile = shader => {
        shader.uniforms.plaster = textures.renderCoat;
        shader.uniforms.night = textures.solar.night;
        for (const key of ['stone','brick','districtAO','plasterNormal']) shader.uniforms[key] = textures[key];
        shader.vertexShader = 'varying vec3 districtPoint;\n' + shader.vertexShader.replace(
          '#include <project_vertex>',
          '#include <project_vertex>\ndistrictPoint = (modelMatrix * vec4(transformed, 1.)).xyz;');
        shader.fragmentShader = 'uniform float night; uniform sampler2D plaster,stone,brick,districtAO,plasterNormal; varying vec3 districtPoint;\n' + shader.fragmentShader.replace(
          '#include <color_fragment>', `#include <color_fragment>
          vec3 p = floor(districtPoint * 24.);
          float grain = fract(dot(fract(p*.1031), vec3(39.3,31.7,23.1)));
          float storey = mod(districtPoint.y,3.1);
          float floorBand = smoothstep(.0,.18,storey)*(1.-.36*smoothstep(2.34,3.09,storey));
          float base = smoothstep(.0,1.6,districtPoint.y);
          float runoff = sin(districtPoint.x*3.4+districtPoint.z*4.3);
          float streak = sin(districtPoint.x*21.7+districtPoint.z*14.1+runoff);
          float dirt = smoothstep(2.15,3.04,storey)*(.08+.05*runoff+.03*streak);
          float mottling = sin(districtPoint.z*2.7+districtPoint.x+sin(districtPoint.y*2.3));
          vec3 axis=abs(cross(dFdx(districtPoint),dFdy(districtPoint)));
          bool roof=axis.y>max(axis.x,axis.z);
          // The district export gives each window a dark, uniform vertex tint.
          float paneSeed=fract(diffuseColor.r*32.4+diffuseColor.g*13.9+floor(districtPoint.y/3.1)*.357);
          float litPane=(!roof && diffuseColor.r<.14 && storey>.79 && storey<2.42) ? step(.51,paneSeed):0.;
          vec2 uvWall=roof ? districtPoint.xz : vec2(axis.x>axis.z ? districtPoint.z : districtPoint.x,districtPoint.y);
          float finish=texture2D(plaster,uvWall*.23).g;
          float stain=texture2D(plaster,uvWall*vec2(.39,.048)).g;
          float weather=finish>0.?clamp(.54+finish*.93+stain*.24,.29,1.36):1.;
          bool brickwork=diffuseColor.r>diffuseColor.g*1.6;
          bool stonework=districtPoint.y<.67;
          if(!roof && (stonework || brickwork)){
            vec3 masonry=stonework ? texture2D(stone,uvWall*.29).rgb*vec3(1.65,1.76,2.)
                                   : texture2D(brick,uvWall*.35).rgb*vec3(2.4,2.8,3.3);
            if(masonry.r>0.) diffuseColor.rgb*=mix(vec3(1.),masonry,.83);
          }
          vec3 shade=texture2D(districtAO,.5+districtPoint.xz*vec2(1.,-1.)/900.).rgb;
          if(shade.r>0.) weather*=mix(1.,mix(shade.r,shade.g,smoothstep(.2,5.,districtPoint.y)),.64);
          float relief=roof ? .91 : (.38+.58*base)*(.49+.44*floorBand+.115*grain+.035*mottling-dirt);
          diffuseColor.rgb *= relief*weather;
          `).replace('#include <normal_fragment_maps>',`
          #include <normal_fragment_maps>
          vec3 detail=texture2D(plasterNormal,uvWall*.23).xyz;
          if(!roof && detail.b>.1){
            vec3 vertical=mat3(viewMatrix)*vec3(0.,1.,0.);
            normal=normalize(normal+.32*((detail.x-.5)*cross(vertical,normal)+(detail.y-.5)*vertical));
          }
          `).replace('#include <opaque_fragment>',`
          outgoingLight+=night*litPane*vec3(.66,.34,.115)*(.54+.46*paneSeed);
          #include <opaque_fragment>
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
