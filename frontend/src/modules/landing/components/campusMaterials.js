import { TextureLoader, RepeatWrapping, SRGBColorSpace } from 'three';

// Project in metres, including across meshes joined during the web export.
const surfaces = {
  'Dressed kerbstone': ['brushed_concrete', 1.65, [1.22,1.19,1.14]],
  'Limestone window ledges': ['brushed_concrete', 1.8, [1.52,1.43,1.32]],
  'Street Cladding': ['brick_wall_001', 2.7, [2.33,2.65,3.15]],
  'Street Road': ['clean_asphalt', 5.8, [.94, 1.09, 1.29]],
  'Street wearing course': ['clean_asphalt', 5.8, [.94, 1.09, 1.29]],
  'Street Pavers': ['rectangular_paving', 3.1, [1.03, 1.02, 1.01]],
  'Board formed concrete': ['brushed_concrete', 3.5, [1.12, 1.04, 0.91]],
  'Mineral roof': ['tarred_gravel', 4, [0.74, 0.75, 0.78]],
  'Smoked brick': ['brick_wall_001', 3.5, [1.07, 1.39, 1.87]],
  'Fired clay': ['brick_wall_001', 3.5, [1.77, 1.45, 1.14]],
  Meadow: ['leafy_grass', 4.3, [0.48, 1.49, 0.21]],
  Sandstone: ['rectangular_paving', 3.6, [1.4, 1.51, 1.52]],
  Asphalt: ['clean_asphalt', 4, [2.25, 2.22, 2.15]],
  'Oiled oak': ['oak_veneer_01', 2, [0.89, 0.65, 0.41]],
};

export function landscapeTextures(draw) {
  const loader = new TextureLoader();
  const maps = new Map();
  const normals = new Map();
  const waiting = new Set();
  const renderCoat = {value:null};
  const stone = {value:null}, brick = {value:null}, plasterNormal = {value:null};
  const districtAO = {value:null};
  let disposed = false;
  loader.load('/landscape/district-ao.webp', map => {
    if (disposed) return map.dispose();
    districtAO.value = map;
    draw();
  });
  const reflection = {value:null};
  const slopes = {value:null};
  loader.load('/landscape/pond-slopes.webp', map => {
    if (disposed) return map.dispose();
    map.wrapS=map.wrapT=RepeatWrapping;
    slopes.value=map;
    draw();
  },undefined,()=>{});
  loader.load('/landscape/pond-probe.webp', map => {
    if (disposed) return map.dispose();
    map.colorSpace=SRGBColorSpace;
    reflection.value=map;
    draw();
  },undefined,()=>{});
  const wear = {value:null};
  const strength = {value:0};
  loader.load('/landscape/wear.webp', map => {
    if (disposed) return map.dispose();
    wear.value = map;
    strength.value = 1;
    draw();
  }, undefined, () => {});
  function apply(material) {
    const surface = surfaces[material.name];
    if (!surface) return;
    const [id, scale, tint] = surface;
    if (!maps.has(id)) {
      waiting.add(material);
      return;
    }
    waiting.delete(material);
    material.map = maps.get(id);
    material.normalMap = normals.get(id) ?? null;
    material.normalScale.setScalar(id === 'brick_wall_001' ? .55 : id === 'leafy_grass' ? .21 : .3);
    material.color.setRGB(...tint);
    const weather = id==='clean_asphalt' || material.name==='Street Pavers';
    material.customProgramCacheKey = () => 'box-' + scale + '-' + weather;
    material.onBeforeCompile = shader => {
      shader.uniforms.wearMap = wear;
      shader.uniforms.wearAmount = strength;
      shader.uniforms.districtAO = districtAO;
      const header = 'varying vec3 sitePosition;\n';
      shader.vertexShader = header + shader.vertexShader.replace(
        '#include <project_vertex>', `#include <project_vertex>
        sitePosition = (modelMatrix * vec4(transformed,1.)).xyz;`);
      shader.fragmentShader = header + 'uniform sampler2D districtAO, wearMap; uniform float wearAmount;\n' + shader.fragmentShader.replace(
        '#include <map_fragment>', `
          vec3 axis = abs(cross(dFdx(sitePosition), dFdy(sitePosition)));
          vec2 siteUV = axis.y > max(axis.x,axis.z) ? sitePosition.xz :
            vec2(axis.x > axis.z ? sitePosition.z : sitePosition.x, sitePosition.y);
          siteUV /= ${scale.toFixed(2)};
          diffuseColor *= texture2D(map, siteUV);
          ${weather ? `
            vec2 local=sitePosition.xz;
            vec3 shade=texture2D(districtAO,.5+vec2(local.x,-local.y)/900.).rgb;
            if(shade.r>0.) diffuseColor.rgb*=mix(1.,mix(shade.r,shade.b,.18),.8);
            float wear=texture2D(wearMap,.5+vec2(local.x,-local.y)/576.).r;
            float dust=texture2D(map,mat2(.8,.6,-.6,.8)*siteUV*.21).g;
            diffuseColor.rgb*=mix(1.,(.04+wear*1.09)*(.76+1.35*dust),wearAmount);
          ` : ''}
          // Three's normal and tangent-frame chunks must use the same projection.
          #ifdef USE_NORMALMAP
            #define vNormalMapUv siteUV
          #endif
        `);
    };
    material.needsUpdate = true;
  }
  async function loadSurface(id) {
    const base = '/landscape/' + id;
    const [tex, normal] = await Promise.all([
      loader.loadAsync(base + '.webp').catch(() => null),
      id === 'stone' ? null : loader.loadAsync(base + '-normal.webp').catch(() => null)
    ]);
    if (!tex || disposed) {
      tex?.dispose();
      normal?.dispose();
      return;
    }
    if (normal) {
      normal.wrapS = normal.wrapT = RepeatWrapping;
      normals.set(id, normal);
    }
    tex.colorSpace = SRGBColorSpace;
    tex.wrapS = tex.wrapT = RepeatWrapping;
    tex.anisotropy = 2;
    maps.set(id, tex);
    if (id === 'plaster') {
      renderCoat.value = tex;
      plasterNormal.value = normal;
    }
    if (id === 'stone') stone.value = tex;
    if (id === 'brick_wall_001') brick.value = tex;
    for (const material of waiting) {
      if (surfaces[material.name][0] === id) apply(material);
    }
    draw();
  }
  for (const id of new Set(['plaster','stone',...Object.values(surfaces).map(([id]) => id)])) loadSurface(id);
  return { apply, renderCoat, stone, brick, plasterNormal, districtAO, reflection, slopes, dispose() {
    disposed = true;
    districtAO.value?.dispose();
    reflection.value?.dispose();
    slopes.value?.dispose();
    waiting.clear();
    wear.value?.dispose();
    maps.forEach(map => map.dispose());
    normals.forEach(map => map.dispose());
  }};
}

const patterns = {
  brick: `
    vec2 p = vec2(pos.x + pos.z, pos.y) / vec2(.34, .115);
    p.x += .5 * mod(floor(p.y), 2.);
    vec2 edge = min(fract(p), 1. - fract(p));
    vec2 aa = max(fwidth(p), vec2(.0001));
    vec2 mask = smoothstep(vec2(.013,.04) - aa, vec2(.013,.04) + aa, edge);
    float fade = 1. - smoothstep(.22, 1.3, aa.y);
    vec3 face = diffuseColor.rgb * (.77 + .43 * grain(floor(p)));
    diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(.44,.36,.29), face, mask.x*mask.y),fade);
  `,
  paving: `
    vec2 p = pos.xz * vec2(1.2,1.9);
    vec2 edge = min(fract(p), 1. - fract(p));
    float joint = min(edge.x,edge.y);
    diffuseColor.rgb *= .93 + .12*grain(floor(p)) - .27*(1.-smoothstep(.0,.013+fwidth(joint),joint))*(1.-smoothstep(.02,.09,fwidth(p.x)));
  `,
  meadow: `
    diffuseColor.rgb *= .94 + .08*sin(pos.x*1.3+sin(pos.z*.76)) + .085*sin(pos.z*2.+pos.x) + .18*(grain(floor(pos.xz*29.))-.5);
  `,
  leaf: `
    diffuseColor.rgb *= .88 + .27*grain(floor(pos.xz*14.+pos.y)) + .12*sin(pos.x*4.+pos.y*3.);
  `,
  wood: `
    diffuseColor.rgb *= .96 + .09*sin(177.*(pos.x+pos.z)+sin(pos.y*2.7)) + .045*sin(pos.y*17.);
  `,
};

function pondSurface(mat,{reflection,slopes,solar}) {
  mat.roughness=.18;
  mat.metalness=.08;
  mat.transparent=false;
  mat.opacity=1;
  mat.depthWrite=true;
  mat.color.setRGB(.018,.083,.058);
  mat.onBeforeCompile=shader=>{
    shader.uniforms.pondSky=reflection;
    shader.uniforms.sunVector=solar.direction;
    shader.uniforms.night=solar.night;
    shader.uniforms.pondSlopes=slopes;
    const header='varying vec3 pondPoint;\n';
    shader.vertexShader=header+shader.vertexShader.replace('#include <project_vertex>',`
      #include <project_vertex>
      pondPoint=(modelMatrix*vec4(transformed,1.)).xyz;
    `);
    shader.fragmentShader=header+`
      uniform sampler2D pondSky;
      uniform vec3 sunVector;
      uniform float night;
      uniform sampler2D pondSlopes;
      // Packed camera faces (-Z,+X,+Z,-X,+Y) captured at the pond centre.
      vec3 pondReflection(vec3 d){
        vec3 a=abs(d);
        vec2 uv,cell;
        if(a.y>max(a.x,a.z)){uv=d.xz/a.y;cell=vec2(1.,0.);}
        else if(a.z>a.x){
          uv=vec2(-sign(d.z)*d.x,d.y)/a.z;
          cell=vec2(d.z<0.?0.:2.,1.);
        }else{
          uv=vec2(sign(d.x)*d.z,d.y)/a.x;
          cell=d.x>0.?vec2(1.,1.):vec2(0.);
        }
        return textureLod(pondSky,(cell+uv*.495+.5)/vec2(3.,2.),1.25).rgb;
      }
    `+shader.fragmentShader.replace('#include <opaque_fragment>',`
      vec2 p=pondPoint.xz-vec2(4.,12.);
      float rim=smoothstep(.61,1.,length(p/vec2(7.9,5.24)));
      vec2 ripple=(texture2D(pondSlopes,p/8.).rg-.502)*.085;
      ripple+=(texture2D(pondSlopes,mat2(.83,.55,-.55,.83)*p/3.7).rg-.502)*.038;
      vec3 n=normalize(vec3(.55*ripple.x,1.,ripple.y));
      vec3 view=normalize(cameraPosition-pondPoint);
      vec3 ray=reflect(-view,n);
      ray.xz+=p*.032;
      ray.y=max(ray.y,.017);
      vec3 reflected=pondReflection(ray);
      float fresnel=.105+.67*pow(1.-clamp(dot(view,n),0.,1.),2.6);
      vec3 bed=mix(vec3(.012,.061,.049),vec3(.086,.109,.048),rim);
      float shine=pow(max(0.,dot(normalize(ray),sunVector)),320.);
      outgoingLight=mix(.16*outgoingLight+.77*bed,reflected*vec3(.68,.8,.76),fresnel)+shine*vec3(2.,1.7,1.3);
      outgoingLight*=1.-night*.91;
      #include <opaque_fragment>
    `);
  };
}

export function detailMaterial(material, textures) {
  const name = material.name;
  if (name==='Pond') return pondSurface(material,textures);
  const style = name.startsWith('Leaf') ? 'leaf' : {
    'Smoked brick': 'brick', 'Fired clay': 'brick', Sandstone: 'paving',
    Meadow: 'meadow', Turf: 'meadow', 'Oiled oak': 'wood',
  }[name];
  if (name === 'Low iron glazing') material.depthWrite = false;
  if (/glass|glazing/i.test(name)) {
    material.metalness = 0.16;
    material.roughness = 0.12;
    material.envMapIntensity = 1.7;
  }
  if (['Granite mountains', 'Distant ridge', 'Forested ridge', 'Pasture'].includes(name)) {
    material.onBeforeCompile = shader => {
      shader.vertexShader = 'varying vec3 terrain;\n' + shader.vertexShader.replace(
        '#include <project_vertex>', '#include <project_vertex>\nterrain = (modelMatrix * vec4(transformed,1.)).xyz;');
      shader.fragmentShader = 'varying vec3 terrain;\n' + shader.fragmentShader.replace(
        '#include <color_fragment>', `#include <color_fragment>
        float ridge = sin(terrain.x*.038+sin(terrain.z*.03)*2.) * sin(terrain.y*.11+terrain.z*.029);
        float slope = abs(normalize(cross(dFdx(terrain),dFdy(terrain))).y);
        diffuseColor.rgb *= .69 + .21*slope + .09*ridge;
        `);
    };
  }
  if (!style) return textures.apply(material);
  material.customProgramCacheKey = () => style;
  material.onBeforeCompile = shader => {
    shader.vertexShader = 'varying vec3 pos;\n' + shader.vertexShader.replace(
      '#include <project_vertex>', `#include <project_vertex>
      vec4 surfacePoint = vec4(transformed,1.);
      #ifdef USE_INSTANCING
        surfacePoint = instanceMatrix * surfacePoint;
      #endif
      pos = (modelMatrix * surfacePoint).xyz;`);
    shader.fragmentShader = `varying vec3 pos;
      float grain(vec2 v) {
        vec3 q = fract(v.xyx * .1031);
        q += dot(q, q.yzx + 33.33);
        return fract((q.x + q.y) * q.z);
      }
    ` + shader.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n{' + patterns[style] + '}');
  };
  textures.apply(material);
}
