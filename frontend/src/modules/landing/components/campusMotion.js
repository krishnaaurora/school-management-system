import { AdditiveBlending, BufferGeometry, CatmullRomCurve3, Color, DoubleSide, Float32BufferAttribute, Group,
  InstancedMesh, MeshBasicMaterial, MeshStandardMaterial, Object3D, PlaneGeometry, SphereGeometry, Vector3 } from 'three';

// Coordinates follow the existing ring and the two carriageways of the market road.
const loop = points => new CatmullRomCurve3(points.map(([x,z])=>new Vector3(x,.052,z)),true);
function ring(side) {
  const l=-142-side*2,r=121+side*2,n=-76-side*2,s=72+side*2,k=5+side*2;
  const points=[[l,s-k],[l,s-16],[l,n+16],[l,n+k],[l+.29*k,n+.29*k],[l+k,n],[l+18,n],
    [r-18,n],[r-k,n],[r-.29*k,n+.29*k],[r,n+k],[r,n+16],[r,s-16],[r,s-k],
    [r-.29*k,s-.29*k],[r-k,s],[r-18,s],[l+18,s],[l+k,s],[l+.29*k,s-.29*k]];
  return loop(side===1?points:points.reverse());
}
const market=()=>loop([[-150,-32.5],[-175.6,-12],[-196.6,6],[-216,24],[-237.6,43.8],[-260,63],
  [-266,68],[-270,67],[-267,64],[-243,45.5],[-221.7,24.5],[-191.4,-3.3],[-152,-33.7],[-148,-37],[-146,-35]]);
const walks=[
  [-153,-20,-172,-5.3],[-177,-1,-193,13],[-194,-11,-174,-26],
  [-147.3,4,-147.3,16],[-147.3,-38,-147.3,-51],[-136.8,-38,-136.8,-14],
  [-116,-81.2,-62,-81.2],[125.9,16,125.9,-14],[-124,77.3,-95,77.3]
];

function vehicle(faces,paint,night,count) {
  const coords=[],colors=[],lamps=[];
  for(const [hex,points] of faces){
    const c=new Color('#'+(hex==='paint'?paint:hex));
    for(let j=2;j<points.length;j++) for(const p of [points[0],points[j-1],points[j]]){
      coords.push(...p); colors.push(c.r,c.g,c.b);
      lamps.push(['d6e4e8','fffbda','f06549','aa1013'].includes(hex)?1:0);
    }
  }
  const geo=new BufferGeometry();
  for(const [key,data,size] of [['position',coords,3],['color',colors,3],['lamp',lamps,1]])
    geo.setAttribute(key,new Float32BufferAttribute(data,size));
  geo.computeVertexNormals();
  const mat=new MeshStandardMaterial({vertexColors:true,roughness:.36,metalness:.21,side:DoubleSide});
  mat.onBeforeCompile=shader=>{
    shader.uniforms.night=night;
    shader.vertexShader='attribute float lamp; varying float lit;\n'+shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nlit=lamp;');
    shader.fragmentShader='uniform float night; varying float lit;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',
      'outgoingLight+=night*lit*diffuseColor.rgb*4.;\n#include <opaque_fragment>');
  };
  const batch=new InstancedMesh(geo,mat,count);
  batch.receiveShadow=true;
  batch.frustumCulled=false;
  return batch;
}

function groundSpots(count,light=false){
  const mat=new MeshBasicMaterial({color:light?0xffbe74:0,transparent:true,depthWrite:false,opacity:.58});
  if(light)mat.blending=AdditiveBlending;
  mat.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec2 spot;\n'+shader.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nspot=uv*2.-1.;');
    shader.fragmentShader='varying vec2 spot;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',
      'diffuseColor.a*=1.-smoothstep(.1,1.,length(spot));\n#include <opaque_fragment>');
  };
  const mesh=new InstancedMesh(new PlaneGeometry(1,1).rotateX(-Math.PI/2),mat,count);
  mesh.frustumCulled=false;
  return mesh;
}

export function cityMotion(scene,night,draw) {
  const group=new Group(),carGroups=[];
  let lights;
  const shadows=groundSpots(40+2*walks.length);
  group.add(shadows);
  scene.add(group);
  const lanes=[ring(1),ring(-1),market()];
  const people=new InstancedMesh(new SphereGeometry(1,8,6),new MeshStandardMaterial({roughness:.86}),walks.length*2*16);
  people.frustumCulled=false;
  people.receiveShadow=true;
  group.add(people);
  const abort=new AbortController();
  const cars=[];
  for(const [index,path] of lanes.entries()){
    const count=[16,15,9][index];
    const length=path.getLength();
    for(let j=0;j<count;j++)cars.push({path,start:(j+.35)/count,rate:[7,6.6,5.4][index]/length});
  }
  fetch('/landscape/traffic.json',{signal:abort.signal}).then(r=>r.json()).then(({cars:data,lamps})=>{
    if(abort.signal.aborted)return;
    const paints=['e7e2d7','2e5370','a13828','9aa5ae','335450'];
    paints.forEach((paint,i)=>{
      const sites=cars.filter((_,j)=>j%paints.length===i);
      const mesh=vehicle(data[i%3],paint,night,sites.length+(i===0?3:0));
      carGroups.push({mesh,sites});group.add(mesh);
    });
    // Preserve the three cars off the ring when the static campus batch is hidden.
    [90,96,27].forEach((x,i)=>{
      const o=new Object3D();
      o.position.set(x,.052,[29,29,27][i]);
      o.rotation.y=i===2?0:Math.PI;o.updateMatrix();
      carGroups[0].mesh.setMatrixAt(carGroups[0].sites.length+i,o.matrix);
    });
    lights=groundSpots(lamps.length,true);
    lamps.forEach(([x,y],i)=>{
      const lamp=new Object3D();
      lamp.position.set(x,.119,-y);lamp.scale.set(12,1,12);lamp.updateMatrix();
      lights.setMatrixAt(i,lamp.matrix);
    });
    group.add(lights);
    draw();
  }).catch(e=>{if(!abort.signal.aborted)console.warn('Keeping stationary traffic',e);});
  const root=new Object3D(),part=new Object3D(),p=new Vector3(),dir=new Vector3(),color=new Color();
  const coats=['#265570','#ce7544','#5f314d','#e3ceb1','#14473d','#738298'];
  let seeded=false;
  function update(t,showPeople){
    let spot=0;
    if(lights){
      lights.visible=night.value>.01;
      lights.material.opacity=night.value*.24;
    }
    for(const {mesh,sites} of carGroups){
      sites.forEach(({path,start,rate},i)=>{
        const u=(start+t*rate)%1;
        path.getPointAt(u,p);path.getTangentAt(u,dir);
        root.scale.setScalar(1);root.position.copy(p);root.rotation.y=Math.atan2(-dir.z,dir.x);
        root.updateMatrix();mesh.setMatrixAt(i,root.matrix);
        root.position.y=.117;root.scale.set(6.4,1,3.3);root.updateMatrix();
        shadows.setMatrixAt(spot++,root.matrix);
      });
      mesh.instanceMatrix.needsUpdate=true;
    }
    people.visible=showPeople;
    shadows.count=spot;
    shadows.instanceMatrix.needsUpdate=true;
    if(!showPeople)return;
    let idx=0;
    function piece(x,y,z,w,h,d,tone,angle=0){
      part.position.set(x,y,z);part.scale.set(w,h,d);part.rotation.z=angle;
      part.updateMatrix();part.matrix.premultiply(root.matrix);
      people.setMatrixAt(idx,part.matrix);
      if(!seeded)people.setColorAt(idx,color.set(tone));
      idx++;
    }
    for(let i=0;i<walks.length*2;i++){
      const [x,z,b,c]=walks[i>>1], dx=b-x,dz=c-z, len=Math.hypot(dx,dz);
      const distance=t*(1.02+i%4*.105)+len*(.21+i*.47);
      const u=distance/len%2,sign=u<1?1:-1,offset=i%2?.285:-.285;
      const step=distance*4.8;
      root.position.set(x+dx*(1-Math.abs(1-u))-dz/len*offset,.217+.021*Math.abs(Math.cos(step)),z+dz*(1-Math.abs(1-u))+dx/len*offset);
      root.rotation.y=Math.atan2(-dz,dx)+(sign<0?Math.PI:0);
      root.scale.setScalar(.91+i%5*.035);root.updateMatrix();
      part.position.set(root.position.x,.243,root.position.z);
      part.rotation.set(0,root.rotation.y,0);part.scale.set(1.48,1,.81);part.updateMatrix();
      shadows.setMatrixAt(spot++,part.matrix);
      part.rotation.y=0;
      const skin=['#a16142','#794834','#c58e65'][i%3],coat=coats[i%coats.length],pants=i%2?'#263347':'#353130';
      piece(0,1.154,0,.154,.37,.214,coat,-.07);
      piece(.023,1.59,0,.117,.162,.103,skin);
      piece(.005,1.68,0,.128,.102,.116,'#281e1c');
      piece(-.158,1.19,0,.082,.235,.162,pants);
      for(const s of [-1,1]){
        const a=.55*Math.sin(step)*s, lower=a-.48*Math.max(0,s*Math.cos(step));
        const k=.41*Math.sin(a),h=.89-.41*Math.cos(a);
        const foot=k+.405*Math.sin(lower),height=h-.405*Math.cos(lower);
        piece(k/2,(.89+h)/2,s*.092,.094,.254,.091,pants,a);
        piece((k+foot)/2,(h+height)/2,s*.092,.075,.238,.074,pants,lower);
        piece(foot+.045,height-.017,s*.092,.147,.065,.08,'#242325');
        const elbow=-.3*Math.sin(a);
        piece(elbow/2,1.24,s*.215,.071,.195,.074,coat,-a);
        piece(elbow+.14*Math.sin(.38-a),.975,s*.215,.056,.174,.058,coat,.38-a);
        piece(elbow+.28*Math.sin(.38-a),.83,s*.215,.045,.075,.047,skin);
      }
    }
    shadows.count=spot;
    people.count=idx;people.instanceMatrix.needsUpdate=true;seeded=true;
  }
  return {update,ready:()=>carGroups.length>0,dispose:()=>abort.abort()};
}
