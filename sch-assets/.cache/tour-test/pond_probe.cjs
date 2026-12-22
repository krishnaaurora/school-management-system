const {chromium}=require('playwright-core');
const sharp=require('sharp');
(async()=>{
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try {
  const p=await browser.newPage({viewport:{width:1100,height:650}});
  p.setDefaultTimeout(90000);
  await p.route('**/campusViewer.js*',async route=>{
    const response=await route.fetch();
    const body=(await response.text()).replace('antialias: true','preserveDrawingBuffer: true, antialias: true').replace('renderer.render(scene, camera);',
      'renderer.render(scene, camera); window.probe={renderer,scene,camera};');
    await route.fulfill({response,body});
  });
  await p.goto(process.argv[2]||'http://127.0.0.1:5186/');
  for(const name of ['Explore Campus in 3D','Pond'])
    await p.getByRole('button',{name,exact:true}).click();
  await p.waitForFunction(()=>window.probe?.scene.getObjectByName('TerminalSprig') && window.probe.scene.environment);
  await p.waitForTimeout(2400);
  const faces=await p.evaluate(()=>{
    const {renderer,scene,camera}=window.probe;
    scene.traverse(object=>{if(object.material?.name==='Pond')object.visible=false;});
    const eye=camera.clone();
    eye.position.set(4,.31,12);
    eye.fov=90;
    eye.aspect=1;
    eye.near=.08;
    eye.updateProjectionMatrix();
    renderer.setSize(512,512,false);
    const images=[];
    for(const [x,y,z] of [[0,0,-1],[1,0,0],[0,0,1],[-1,0,0],[0,1,0]]) {
      if (y)eye.up.set(0,0,1);
      eye.lookAt(4+x,.31+y,12+z);
      renderer.render(scene,eye);
      const image=renderer.domElement.toDataURL();
      if(image.length<15000) throw new Error('Empty reflection capture '+image.length);
      images.push(image);
    }
    return images;
  });
  await sharp({create:{width:1536,height:1024,channels:3,background:'#accad9'}})
    .composite(faces.map((image,i)=>({input:Buffer.from(image.split(',')[1],'base64'),left:i%3*512,top:Math.floor(i/3)*512})))
    .webp({quality:90}).toFile('school-management-system/frontend/public/landscape/pond-probe.webp');
} finally {await browser.close();}
})();
