const {chromium}=require('playwright-core'),fs=require('fs');
(async()=>{
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try{
const p=await b.newPage({viewport:{width:1280,height:720}});
p.setDefaultTimeout(80000);
p.on('pageerror',e=>console.log(e.message));
await p.route('**/campusViewer.js*',async r=>{
const response=await r.fetch();
const body=(await response.text()).replace('antialias: true','preserveDrawingBuffer: true, antialias: true').replace('renderer.render(scene, camera);','renderer.render(scene, camera);window.film={renderer,scene,camera,skyCycle,nature};');
await r.fulfill({response,body});
});
await p.goto('http://localhost:5173/');
await p.getByRole('button',{name:'Explore Campus in 3D',exact:true}).click();
await p.waitForFunction(()=>window.film?.scene.environment&&window.film?.nature?.update);
await p.waitForTimeout(3800);
const shoot=async (k,i)=>{
let frame=await p.evaluate(({k,i})=>{
let {renderer,scene,camera,skyCycle,nature}=window.film;
const eye=camera.clone(),t=i/127, u=t-.06*Math.sin(2*Math.PI*t);
const [[x,y,z],[a,h,c],f]=[
[[3+16*u,30-11*u,89-21*u],[10+5*u,6,0],40],
[[-.5+6*u,2.1+.34*u,20.3+.8*u],[6+5*u,3.4,6],55],
[[21-13*u,10+20*u,42+49*u],[17-6*u,7+4*u,3],42]
][k];
eye.position.set(x,y,z);eye.lookAt(a,h,c);eye.near=.1;eye.fov=f;eye.aspect=16/9;eye.updateProjectionMatrix();
nature.distance(eye); renderer.render(scene,eye);
return renderer.domElement.toDataURL('image/jpeg',.968).split(',')[1];
},{k,i});
if(frame.length<18000)throw Error('blank frame');
fs.writeFileSync('.cache/greenfilm/'+k+'-'+String(i).padStart(3,'0')+'.jpg',Buffer.from(frame,'base64'));
};
for(let k of [0,1,2]){
await p.evaluate(k=>{let {skyCycle,renderer}=window.film;renderer.setPixelRatio(1);renderer.setSize(1280,720,false);skyCycle.set({mode:k===2?'Sunset':'Day',weather:'Clear',paused:true})},k);
await p.waitForTimeout(750);
await shoot(k,0);await shoot(k,127);console.log(k,'sampled');
}
for(let k of [0,1,2]){
await p.evaluate(k=>window.film.skyCycle.set({mode:k===2?'Sunset':'Day',weather:'Clear',paused:true}),k);
await p.waitForTimeout(750);
for(let i=0;i<128;i++){
await shoot(k,i);if(i%32===0)console.log(k,i);
}}
}finally{await b.close()}
})()
