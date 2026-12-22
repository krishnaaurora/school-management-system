import { BackSide, BufferGeometry, Color, Float32BufferAttribute, LineBasicMaterial, LineSegments,
  MathUtils, Mesh, ShaderMaterial, SphereGeometry, Vector3 } from 'three';
import { solarPosition } from './doonSun';

const smooth = MathUtils.smoothstep;
const skyShader = `
  uniform sampler2D panorama;
  uniform vec3 solar, horizon;
  uniform float day, dusk, drift, cover, ready;
  varying vec3 ray;
  float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
  void main(){
    vec3 d=normalize(ray);
    float alt=max(d.y,0.);
    float nearSun=max(dot(d,solar),0.);
    vec2 uv=vec2(atan(d.z,d.x)*.15915494+.5,asin(clamp(d.y,-1.,1.))*.31830989+.5);
    uv.x=fract(uv.x+drift);
    vec3 cloud=texture2D(panorama,uv).rgb;
    vec3 layer=texture2D(panorama,vec2(fract(uv.x*2.-drift*2.6),.54+alt*.25)).rgb;
    vec3 blue=mix(horizon,vec3(.12,.39,.78),smoothstep(0.,.55,alt));
    vec3 daylight=mix(blue,min(cloud,vec3(1.25)),ready*(.16+.74*cover));
    vec3 grey=mix(vec3(.16,.195,.235),vec3(.68,.73,.78),smoothstep(.06,1.4,layer.g));
    daylight=mix(daylight,grey,cover*cover*.87);
    vec3 sunset=mix(vec3(.98,.29,.085),vec3(.065,.083,.24),smoothstep(-.05,.39,alt));
    daylight=mix(daylight,sunset*(.46+.68*min(1.,cloud.r)),dusk*.94);
    vec2 stars=vec2(atan(d.z,d.x),asin(d.y))*295.;
    float speck=step(.997,hash(floor(stars)))*(1.-smoothstep(.04,.4,length(fract(stars)-.5)));
    vec3 night=mix(horizon,vec3(.003,.008,.032),smoothstep(0.,.48,alt));
    night+=.019*min(cloud,vec3(1.))*cover+speck*alt*(1.-cover);
    vec3 sky=mix(night,daylight,day);
    sky+=mix(vec3(1.,.83,.53),vec3(1.,.33,.05),dusk)*(1.-cover*.91)*
      (pow(nearSun,36.)*.46+pow(nearSun,720.)*2.3+smoothstep(.99994,.999987,nearSun)*7.)*day;
    gl_FragColor=vec4(mix(horizon,sky,smoothstep(-.055,.09,d.y)),1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

export function atmosphere(scene, renderer, camera, sun, fill, draw) {
  const sky = new Mesh(new SphereGeometry(30000,36,18),new ShaderMaterial({
    side:BackSide,depthWrite:false,
    uniforms:{ panorama:{value:null},solar:{value:new Vector3()},horizon:{value:new Color()},
      day:{value:1},dusk:{value:0},drift:{value:0},cover:{value:0},ready:{value:0} },
    vertexShader:`varying vec3 ray;
      void main(){ray=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:skyShader
  }));
  sky.renderOrder=100;
  const u=sky.material.uniforms;
  const drops=[];
  for(let i=0;i<720;i++){
    const x=Math.random()*27-13.5,y=Math.random()*14,z=Math.random()*27-13.5;
    drops.push(x,y,z,x+.046,y-.32,z);
  }
  const geometry=new BufferGeometry();
  geometry.setAttribute('position',new Float32BufferAttribute(drops,3));
  const rain=new LineSegments(geometry,new LineBasicMaterial({color:0xb9d1e4,transparent:true,opacity:.36,depthWrite:false}));
  const fall={value:0};
  rain.material.onBeforeCompile=shader=>{
    shader.uniforms.fall=fall;
    shader.vertexShader='uniform float fall;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      float tip=mod(float(gl_VertexID),2.)*.32;
      vec3 transformed=position;
      transformed.y=mod(position.y+tip-fall,14.)-tip-7.;`);
  };
  rain.frustumCulled=false;
  scene.add(sky,rain);
  const night={value:0}, air={value:new Color()}, baseColors=new WeakMap();
  let mode='Live',weather='Auto',paused=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let lastLight=-Infinity,lastFrame=0,elapsed=0,shadowMinute,previousWalk,clockText;
  let timer, cover=0, wet=0;
  function setLight(now,walking) {
    const pos=solarPosition(now,mode);
    const minute=Math.floor(pos.minute);
    const clock=String(Math.floor(minute/60)).padStart(2,'0')+':'+String(minute%60).padStart(2,'0');
    if(clockText!==clock){clockText=clock;api.onClock?.(clock);}
    const day=smooth(pos.y,-.125,.067);
    const dusk=1-smooth(Math.abs(pos.y),.018,.235);
    night.value=1-smooth(pos.y,-.09,.06);
    u.day.value=day;u.dusk.value=dusk;u.cover.value=cover;
    u.solar.value.set(pos.x,pos.y,pos.z);
    sun.position.copy(u.solar.value).multiplyScalar(130).add(sun.target.position);
    sun.color.set(0xffedd1).lerp(new Color(0xff863e),dusk);
    sun.intensity=3.25*smooth(pos.y,-.012,.14)*(1-.91*cover);
    if(shadowMinute!==minute || previousWalk!==walking){
      renderer.shadowMap.needsUpdate=true;
      shadowMinute=minute;
    }
    previousWalk=walking;
    fill.color.set(0x89adf8).lerp(new Color(0xfff9ef),day).lerp(new Color(0xffaf86),dusk*day*.62);
    fill.intensity=walking?1.95:.48+day*(.91-.31*cover);
    scene.environmentIntensity=.042+day*(.34-.18*cover);
    scene.fog.color.set(0x203556).lerp(new Color(0xcad8df),day)
      .lerp(new Color(0xf69e78),day*dusk*.82).lerp(new Color(0x8595a1),wet*day*.75);
    scene.fog.density=.00076+.00059*cover+.0032*wet;
    air.value.copy(scene.fog.color).convertLinearToSRGB();
    u.horizon.value.copy(scene.fog.color);
    // Atlas trees are unlit, so match their exposure to the surrounding meshes.
    scene.traverse(o=>{
      const mat=o.material;
      if(!mat?.isMeshBasicMaterial) return;
      if(!baseColors.has(mat)) baseColors.set(mat,mat.color.clone());
      mat.color.copy(baseColors.get(mat)).multiplyScalar(.082+day*(.918-.35*cover));
    });
  }
  function wake(){ lastFrame=0;lastLight=-Infinity;draw(); }
  document.addEventListener('visibilitychange',wake);
  const api={night,air,direction:u.solar,refresh:wake,
    set(options){
      mode=options.mode;weather=options.weather;paused=options.paused;
      shadowMinute=null;wake();
    },
    update(t,walking,active,move){
      clearTimeout(timer);
      const dt=lastFrame?Math.min(.85,(t-lastFrame)/1000):0;
      lastFrame=t;
      if(!paused&&!walking)elapsed+=dt;
      const now=Date.now();
      if(t-lastLight>=3000||previousWalk!==walking||scene.environment!==u.panorama.value){
        const wave=.5+.32*Math.sin(elapsed*.021)+.17*Math.sin(elapsed*.057);
        cover=({Clear:.04,Cloudy:.82,Rain:1})[weather]??wave;
        wet=weather==='Rain'?1:weather==='Auto'?smooth(cover,.81,.97):0;
        setLight(now,walking);lastLight=t;
      }
      sky.position.copy(camera.position);
      u.panorama.value=scene.environment;
      u.ready.value=scene.environment?1:0;
      u.drift.value=elapsed*.00084;
      rain.visible=wet>.025&&!walking;
      rain.position.copy(camera.position);
      rain.material.opacity=wet*.43;
      fall.value=elapsed*10;
      if(!walking)move(elapsed);
      if(!document.hidden){
        const delay=paused||walking?15000:active||rain.visible?72:650;
        timer=setTimeout(draw,delay);
      }
    },
    dispose(){
      clearTimeout(timer);
      document.removeEventListener('visibilitychange',wake);
      rain.geometry.dispose();rain.material.dispose();
    }
  };
  return api;
}
