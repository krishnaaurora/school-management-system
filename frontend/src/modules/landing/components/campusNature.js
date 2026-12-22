import { detailedTrees } from './campusTrees';
import {
  BufferGeometry, Color, DoubleSide, Float32BufferAttribute, InstancedMesh, Matrix4,
  Mesh, MeshBasicMaterial, MeshDepthMaterial, MeshLambertMaterial, MirroredRepeatWrapping, PlaneGeometry, RGBADepthPacking, SRGBColorSpace, TextureLoader, Uint32BufferAttribute, Vector3,
} from 'three';

const base = '/landscape/';
const noise = `
  float hashLand(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.103,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
  }
  float valueLand(vec2 p) {
    vec2 a=floor(p), b=fract(p);
    b=b*b*(3.-2.*b);
    return mix(mix(hashLand(a),hashLand(a+vec2(1,0)),b.x),
      mix(hashLand(a+vec2(0,1)),hashLand(a+1.),b.x),b.y);
  }
  `;

function terrainSurface(material, map, rock, type, air) {
  material.map = map;
  material.color.setScalar(1);
  material.customProgramCacheKey = () => 'nature-'+type;
  material.onBeforeCompile = shader => {
    shader.uniforms.strata = {value:rock};
    const header = 'varying vec3 site; varying float incline;\n';
    shader.vertexShader = header + shader.vertexShader.replace('#include <project_vertex>', `
      #include <project_vertex>
      site=(modelMatrix*vec4(transformed,1.)).xyz;
      incline=abs(normal.y);`);
    shader.fragmentShader = header+'uniform sampler2D strata;\n'+noise+shader.fragmentShader.replace(
      '#include <map_fragment>', type === 'rock' ? `
      vec2 uv=site.xz+site.y*vec2(.12,.16);
      float stoneMix=valueLand(uv*.026)*.68+valueLand(uv*.19)*.32;
      vec3 woods=texture2D(map,uv/54.).rgb*vec3(.18,.42,.68);
      float scrub=valueLand(uv*.42)+valueLand(uv*.85);
      woods*=.56+.49*scrub;
      vec2 axis=normalize(site.xz);
      vec3 cliff=mix(texture2D(strata,site.zy/42.).rgb,texture2D(strata,site.xy/42.).rgb,axis.y*axis.y);
      float exposure=smoothstep(.6,.94,1.-incline+stoneMix*.34+site.y*.0011);
      float valley=mix(.62,1.,smoothstep(.0,85.,site.y));
      diffuseColor.rgb=mix(woods,cliff*vec3(.46,.63,.89),exposure)*(.37+.95*stoneMix)*valley;
      ` : `
      vec2 uv=site.xz;
      float moisture=valueLand(uv*.058)*.6+valueLand(uv*.32)*.4;
      uv+=vec2(valueLand(uv*.31),valueLand(uv*.39+22.))*1.25;
      vec3 shortGrass=texture2D(map,uv/3.3).rgb;
      vec3 mixedGrass=texture2D(map,mat2(.8,.6,-.6,.8)*uv/9.).rgb;
      vec3 sod=mix(shortGrass,mixedGrass,.35);
      vec3 tint=mix(vec3(.96,1.64,.72),vec3(.37,1.29,.83),moisture);
      float mowing=.89+.126*smoothstep(-.1,.1,sin(site.x*.69));
      float thatch=smoothstep(.46,.79,moisture)*valueLand(uv*.91);
      diffuseColor.rgb=sod*tint*${type === 'pitch' ? 'mowing*.89' : '(.95+.1*moisture-.28*thatch)'};
      `);
    if (type === 'rock') shader.uniforms.valleyAir=air;
    if (type === 'rock') shader.fragmentShader = 'uniform vec3 valleyAir;\n'+shader.fragmentShader.replace('#include <fog_fragment>', `
      float mist=1.-exp(-pow(length(cameraPosition-site)*.00094,2.4));
      gl_FragColor.rgb=mix(gl_FragColor.rgb,valleyAir,mist);`);
  };
  material.needsUpdate = true;
}

// Each radial row wraps without duplicating the seam.
function foothills(air, data, ground, relief) {
  const columns = 1024, rows = 85;
  const radii = new Float32Array(data,0,rows);
  const samples = new Int16Array(data,4*rows);
  if (samples.length !== rows*columns) throw new Error('Invalid terrain dimensions');
  const xyz = new Float32Array(samples.length*3), faces = new Uint32Array((rows-1)*columns*6);
  for (let i=0;i<samples.length;i++) {
    const theta = i%columns*Math.PI*2/columns;
    const radius = radii[Math.floor(i/columns)];
    xyz[3*i]=radius*Math.cos(theta);
    xyz[3*i+1]=samples[i]/10;
    xyz[3*i+2]=-radius*Math.sin(theta);
    if (i<samples.length-columns) {
      const next = i%columns===columns-1 ? i+1-columns : i+1;
      faces.set([i,i+columns,next,next,i+columns,next+columns],i*6);
    }
  }
  const geo = new BufferGeometry();
  geo.setAttribute('position',new Float32BufferAttribute(xyz,3));
  geo.setIndex(new Uint32BufferAttribute(faces,1));
  const mat = new MeshBasicMaterial({map:ground,side:DoubleSide,toneMapped:false});
  mat.onBeforeCompile=shader=>{
    shader.uniforms.relief={value:relief};
    shader.uniforms.valleyAir=air;
    const header='varying vec3 terrainPoint;\n';
    shader.vertexShader=header+shader.vertexShader.replace('#include <project_vertex>',
      '#include <project_vertex>\nterrainPoint=position;');
    shader.fragmentShader=header+'uniform sampler2D relief; uniform vec3 valleyAir;\n'+shader.fragmentShader
      .replace('#include <map_fragment>',`
        vec2 p=terrainPoint.xz;
        vec3 dem=textureLod(relief,vec2(.5)+p*vec2(1.,-1.)/64000.,.25).rgb;
        vec3 forest=texture2D(map,p/160.,-1.5).rgb;
        float coverValue=texture2D(map,vec2(p.y,-p.x)/670.,-1.2).g;
        vec3 woods=mix(vec3(.024,.057,.036),vec3(.14,.205,.088),clamp(coverValue*2.5,0.,1.));
        woods*=.44+forest.g*3.15;
        float variation=texture2D(map,p/2900.).g;
        woods*=.53+variation*2.6;
        vec3 rock=mix(vec3(.089,.093,.087),vec3(.31,.30,.26),dem.b);
        diffuseColor.rgb*=mix(woods,rock,dem.g*.74)*pow(dem.r*1.25,1.48)*(.58+.78*dem.b);
      `).replace('#include <fog_fragment>',`
        float km=length(terrainPoint-cameraPosition)*.001;
        float low=1.-smoothstep(40.,1700.,terrainPoint.y);
        float mist=1.-exp(-.052*km-.43*low*(1.-exp(-km*.54)));
        vec3 air=valleyAir*mix(vec3(.67,.78,.91),vec3(.91,.96,1.),low);
        gl_FragColor.rgb=mix(gl_FragColor.rgb,air,mist);
      `);
  };
  return {belt:new Mesh(geo,mat),radii,samples};
}

// Each atlas row is the same set of trees viewed at 0, 37 and 75 degrees.
// Choose the view in the vertex stage so camera moves never rebuild the forest.
function orientCrown(shader) {
  shader.vertexShader = shader.vertexShader.replace('#include <project_vertex>', `
    vec3 base = instanceMatrix[3].xyz;
    float h = instanceMatrix[1].y;
    float w = length(instanceMatrix[0].xyz);
    vec3 center = base + vec3(0.,.52*h,0.);
    vec3 eye = normalize(cameraPosition-center);
    vec3 right = normalize(vec3(eye.z+.00001,0.,-eye.x));
    vec3 up = cross(eye,right);
    // Stagger transitions by location, stable even when near trees leave a batch.
    vec2 seed = fract(base.xz*vec2(.173,.297));
    float angle = eye.y + (seed.x-.5)*.08;
    float row = step(.31,angle)+step(.825,angle);
    vMapUv = (uv + vec2(floor(seed.y*3.),row))/3.;
    float vertical = mix(h,w,eye.y*eye.y);
    vec3 point = center+right*position.x*w+up*(position.y-.52)*vertical;
    vec4 mvPosition = modelViewMatrix*vec4(point,1.);
    gl_Position = projectionMatrix*mvPosition;
  `);
}

// Keep the original crossed foliage for shrubs and as an offline fallback.
// The stem sits at 57% across the source and 6% above its lower edge.
function crossedFoliage(bush, nearby) {
  const geo = new BufferGeometry(), xyz=[], uv=[], faces=[];
  for(let i=0;i<(nearby ? 3 : 4);i++) {
    const angle=i*Math.PI/3;
    for(const [u,v] of [[0,0],[1,0],[1,1],[0,1]]) {
      const x=(u-(bush ? .54 : .57))*1.14;
      if (i===3) {
        xyz.push(x,(bush ? .52 : .72)+x*.16,(v-.5)*.94);
        uv.push(u,.34+v*.66);
      } else {
        xyz.push(x*Math.cos(angle),(v-(bush?0:.06))*1.13,x*Math.sin(angle));
        uv.push(u,bush ? .34+v*.66 : v);
      }
    }
    const k=i*4;
    faces.push(k,k+1,k+2,k,k+2,k+3);
  }
  geo.setAttribute('position',new Float32BufferAttribute(xyz,3));
  geo.setAttribute('uv',new Float32BufferAttribute(uv,2));
  geo.setIndex(faces);
  return geo;
}

function crowns(map, points, bush=false, nearby=false, atlas=null) {
  const geo = atlas ? new PlaneGeometry(1.32,1.32).translate(0,.52,0) : crossedFoliage(bush,nearby);
  const options={map:atlas || map,alphaTest:atlas ? .27 : .31,side:DoubleSide};
  const mat = new MeshBasicMaterial({...options,toneMapped:false});
  const trees = new InstancedMesh(geo,mat,points.length);
  if (atlas) {
    mat.onBeforeCompile=orientCrown;
    if (nearby) {
      const depth = new MeshDepthMaterial({...options,depthPacking:RGBADepthPacking});
      depth.onBeforeCompile=orientCrown;
      trees.customDepthMaterial=depth;
      trees.addEventListener('dispose',()=>depth.dispose());
    }
  }
  const m=new Matrix4(), scale=new Vector3(), tint=new Color();
  points.forEach(([x,y,z,width,height,autumn],i)=>{
    m.makeRotationY(i*2.39996).scale(scale.set(width,height,width)).setPosition(x,y,z);
    trees.setMatrixAt(i,m);
    tint.setRGB(.9+.53*Math.sin(i*14.2)**2, .98+.47*Math.sin(i*3.7)**2, .72+.36*Math.sin(i*.2)**2);
    if (bush) tint.multiplyScalar(1.35);
    if (atlas) {
      const warm = Math.sin(i*13.12)**2;
      tint.setRGB(.65+.72*warm,1.02+.52*Math.sin(i*3.7)**2,.62+.47*(1-warm));
    }
    if (autumn) tint.setRGB(3.1,1.31,.39);
    trees.setColorAt(i,tint);
  });
  return trees;
}

// Grow the low borders from the same bent leaf sprays as the overhead canopy.
function shrubs(map,points) {
  const xyz=[],uv=[],faces=[];
  for(let i=0;i<22;i++){
    const a=i*2.39996, c=Math.cos(a), s=Math.sin(a),k=i*4;
    const r=.18+.31*(i%6)/5, h=1.09-r*.92+.095*Math.sin(i*33);
    for(const [u,v] of [[0,0],[1,0],[1,1],[0,1]]){
      const x=r*(.17+.95*v),z=(u-.5)*.59;
      xyz.push(x*c-z*s,h*v-.04+z*.24,x*s+z*c);
      uv.push(u,v);
    }
    faces.push(k,k+1,k+2,k,k+2,k+3);
  }
  const geo=new BufferGeometry();
  geo.setAttribute('position',new Float32BufferAttribute(xyz,3));
  geo.setAttribute('uv',new Float32BufferAttribute(uv,2));
  geo.setIndex(faces);
  geo.computeVertexNormals();
  const leaves=new InstancedMesh(geo,new MeshLambertMaterial({map,side:DoubleSide,alphaTest:.22}),points.length);
  const m=new Matrix4(),size=new Vector3(),tint=new Color();
  points.forEach(([x,y,z,w,h],i)=>{
    m.makeRotationY(i*2.4).scale(size.set(w,h,w)).setPosition(x,y,z);
    leaves.setMatrixAt(i,m);
    leaves.setColorAt(i,tint.setRGB(1.1+1.36*Math.sin(7*i)**2,1.22+.85*Math.cos(i)**2,.76));
  });
  leaves.receiveShadow=true;
  leaves.castShadow=true;
  return leaves;
}

// Build a single tuft and repeat it along the planted borders. Only anchor
// blades close to soil level, keeping paths and the pitch clear.
function borderGrass(borders) {
  const xyz=[], colors=[];
  for(let i=0;i<17;i++) {
    const angle=i*2.39996, x=Math.cos(angle), z=Math.sin(angle);
    const r=.034*(i%5), h=.24+.13*Math.sin(i*7.73);
    const base=[x*r,0,z*r],mid=[x*(r+.046),h*.7,z*(r+.046)];
    const blade=(p,w)=>xyz.push(p[0]-w*z,p[1],p[2]+w*x);
    blade(base,.012);blade(base,-.012);blade(mid,.009);
    blade(mid,.009);blade(base,-.012);blade(mid,-.009);
    blade(mid,.009);blade(mid,-.009);blade([x*(r+.18),h,z*(r+.18)],0);
    const root=[.019,.031,.006],green=[.095,.18,.018];
    colors.push(...root,...root,...green,...green,...root,...green,...green,...green,.29,.38,.066);
  }
  const geometry=new BufferGeometry();
  geometry.setAttribute('position',new Float32BufferAttribute(xyz,3));
  geometry.setAttribute('color',new Float32BufferAttribute(colors,3));
  geometry.computeVertexNormals();
  const sites=borders.filter(([x,y,z,w])=>Math.abs(x)<105 && Math.abs(z)<85 && y<.2 && w<3.8);
  const material=new MeshLambertMaterial({side:DoubleSide,vertexColors:true});
  const grass=new InstancedMesh(geometry,material,sites.length*3);
  const m=new Matrix4();
  sites.forEach(([x,,z,w],i)=>{
    for(let k=0;k<3;k++) {
      const a=i*2.4+k*2.09;
      m.makeRotationY(a).setPosition(x+.4*w*Math.cos(a),-.01,z+.4*w*Math.sin(a));
      grass.setMatrixAt(i*3+k,m);
    }
  });
  grass.receiveShadow=true;
  return grass;
}

export function natureLayer(campus, gltf, release, repaint, air) {
  const loader = new TextureLoader();
  const controller = new AbortController();
  const textures = [];
  const ended = () => controller.signal.aborted;
  const data = async file => {
    const response = await fetch(base+file,{signal:controller.signal});
    if (!response.ok) throw new Error(file);
    return file.endsWith('json') ? response.json() : response.arrayBuffer();
  };
  async function texture(name) {
    const t=await loader.loadAsync(base+name+'.webp');
    if (ended()) {t.dispose();return;}
    if(name.endsWith('-normal')) t.flipY=false;
    else if(name!=='doon-relief') t.colorSpace=SRGBColorSpace;
    if(!name.startsWith('canopy')) t.wrapS=t.wrapT=MirroredRepeatWrapping;
    textures.push(t);
    return t;
  }
  const warn = error => {if(!ended()) console.warn('Using original landscape',error);};
  // Record the original transforms before distance culling compacts the batches.
  const borders=[], avenue=[], ornamentals=[];
  const transform=new Matrix4(), center=new Vector3(), size=new Vector3();
  campus.updateMatrixWorld(true);
  campus.traverse(o=>{
    if (!o.isInstancedMesh || o.name==='Canopy fallback') return;
    const name=o.material.name;
    const border=name.startsWith('Leaf ');
    if (!border && !['November','tree_small_02_leaves'].includes(name)) return;
    if (border) ornamentals.push(o);
    for(let i=0;i<o.count;i++) {
      o.getMatrixAt(i,transform);
      transform.premultiply(o.matrixWorld);
      center.setFromMatrixPosition(transform);
      size.setFromMatrixScale(transform);
      if (border) borders.push([center.x,center.y-size.y,center.z,2.75*size.x,2.04*size.y]);
      else {
        // Match the west verge in the Blender infrastructure export (Z = -north).
        if (center.x > -141 && center.x < -138 && center.z > -46 && center.z < 73) {
          center.x=-135.6;
          if (center.z>45) center.z=45+(center.z-45)*.72;
        }
        avenue.push([center.x,center.y,center.z,3.95*size.x,4.53*size.y,name==='November']);
      }
    }
  });
  texture('grass_ground').then(grass=>{
    if(ended())return;
    campus.traverse(o=>{
      const mat=o.material;
      if(mat && ['Turf','Meadow'].includes(mat.name)) terrainSurface(mat,grass,null,mat.name==='Turf'?'pitch':'grass');
    });
    repaint();
  }).catch(warn);
  Promise.all([data('doon.bin'),texture('aerial_grass_rock'),texture('doon-relief'),texture('rock_face_03')]).then(args=>{
    if(ended())return;
    const terrain=foothills(air,...args);
    campus.traverse(o=>{
      if(['Forested ridge','Granite mountains','Distant ridge'].includes(o.material?.name)) o.visible=false;
      if(o.material?.name==='Pasture') terrainSurface(o.material,args[1],args[3],'rock',air);
    });
    campus.add(terrain.belt);
    heights=terrain;
    upland();
    repaint();
  }).catch(warn);
  let grove, district, heights, margins, grass, hedge;
  gltf.loadAsync('/greenfield-margins.glb').then(({scene})=>{
    if(ended())return release(scene);
    margins=scene;
    scene.traverse(o=>{
      if(!o.isMesh)return;
      o.receiveShadow=true;
      o.material.side=DoubleSide;
    });
    campus.add(scene);
    repaint();
  }).catch(warn);
  function upland() {
    if (!grove || !heights || ended()) return;
    const points=[];
    let seed=91;
    const random=()=> (seed=Math.imul(48271,seed)>>>0)/4294967296;
    for(let i=0;i<3900;i++){
      // Sample between rings, matching the diagonal of each terrain quad.
      const y=1+random()**1.65*10, x=random()*1024;
      const row=Math.floor(y), col=Math.floor(x), u=x-col, v=y-row;
      const index=row*1024+col, next=row*1024+(col+1)%1024;
      const {samples,radii}=heights;
      const altitude=(u+v<1
        ? samples[index]*(1-u-v)+samples[next]*u+samples[index+1024]*v
        : samples[next]*(1-v)+samples[index+1024]*(1-u)+samples[next+1024]*(u+v-1))/10;
      const a=x*Math.PI/512, r=radii[row]+v*(radii[row+1]-radii[row]);
      const h=6+random()*12;
      points.push([r*Math.cos(a),altitude-h*.28,-r*Math.sin(a),h*.82,h]);
    }
    const forest=crowns(grove[0],points,false,false,grove[2]);
    forest.material.color.setRGB(.58,.68,.65);
    forest.material.fog=false;
    forest.material.onBeforeCompile=shader=>{
      orientCrown(shader);
      shader.uniforms.valleyAir=air;
      shader.fragmentShader='uniform vec3 valleyAir;\n'+shader.fragmentShader.replace('#include <fog_fragment>',`
        float mist=1.-exp(-.00045/gl_FragCoord.w);
        gl_FragColor.rgb=mix(gl_FragColor.rgb,valleyAir*.85,mist);
      `);
    };
    campus.add(forest);
    repaint();
  }
  const layers=[];
  const api={
    distance(camera){
      const {x,y,z}=camera.position;
      const close=x*x+y*y+z*z<132*132;
      if (margins) margins.visible=close;
      if (grass) grass.visible=close;
      if (hedge) hedge.geometry.setDrawRange(0,close ? Infinity : 6*6);
    },
    connect(city){district=city;plant();},
    dispose(){controller.abort();textures.forEach(t=>t.dispose());}
  };
  async function loadTrees() {
    const models=await gltf.loadAsync('/greenfield-trees.glb');
    if (ended()) return release(models.scene);
    let sprig;
    try {
      const forks=await data('tree-forks.json');
      sprig=await gltf.loadAsync('/greenfield-sprig.glb');
      if (ended()) return;
      api.update=detailedTrees(campus,layers,models.scene,sprig.scene,forks);
      texture('bark-normal').then(normal=>{
        if (!normal || ended()) return;
        for (const mesh of models.scene.children) {
          if (!mesh.name.startsWith('Bark')) continue;
          mesh.material.normalMap=normal;
          mesh.material.normalScale.setScalar(.52);
          mesh.material.needsUpdate=true;
        }
        repaint();
      }).catch(warn);
      campus.traverse(o=>{
        if (['November','tree_small_02_leaves','tree_small_02_branches','tree_small_02_trunk'].includes(o.material?.name)) o.visible=false;
      });
      repaint(true);
    } finally {
      if (!api.update) {
        release(models.scene);
        if (sprig) release(sprig.scene);
      }
    }
  }
  function plant() {
    if (!grove || !district || ended()) return;
    const [map,points]=grove;
    const instances=points.map(([x,y,r])=>[x,.01,-y,2.75*r,3.1*r]);
    const m=new Matrix4(),v=new Vector3(),s=new Vector3();
    district.traverse(o=>{
      if(o.material?.name==='District woodland') o.visible=false;
      if(o.name==='Valley grove') {
        o.visible=false;
        for(let i=0;i<o.count;i++){
          o.getMatrixAt(i,m);
          v.setFromMatrixPosition(m);
          s.setFromMatrixScale(m);
          instances.push([v.x,v.y-s.x*.64,v.z,2.9*s.x,2.9*s.y]);
        }
      }
    });
    const stands=crowns(map,instances,false,false,grove[2]);
    district.add(stands);
    const vergePoints=grove[3].map(([x,y,h])=>[x,.18,-y,h*.88,h]);
    for (const [x,y,h] of grove[4]) vergePoints.push([x,0,-y,h*.94,h]);
    const verge=crowns(map,vergePoints,false,true,grove[2]);
    verge.castShadow=true;
    district.add(verge);
    layers.push(stands,verge);
    loadTrees().catch(warn);
    repaint(true);
  }
  Promise.all([texture('canopy'),data('groves.json'),texture('canopy-atlas').catch(()=>null),
    data('avenue.json').catch(()=>[]),data('market-trees.json').catch(()=>[]),
    texture('hedge').catch(()=>null)]).then(result=>{
    if (ended()) return;
    for (const shrub of ornamentals) {
      shrub.visible=false;
    }
    campus.traverse(o=>{if (o.name==='Canopy fallback') o.visible=false;});
    const canopy=crowns(result[0],avenue,false,true,result[2]);
    canopy.castShadow=true;
    layers.push(canopy);
    grass=borderGrass(borders);
    if (result[5]) hedge=shrubs(result[5],borders);
    campus.add(hedge || crowns(result[0],borders,true,true),canopy,grass);
    repaint(true);
    grove=result;
    plant();
    upland();
  }).catch(warn);
  return api;
}
