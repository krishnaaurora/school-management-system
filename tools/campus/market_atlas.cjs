// Build bilingual shop fascias with Chromium's Devanagari shaping.
const { chromium }=require('playwright-core');
const sharp=require('sharp');
const fs=require('node:fs');
(async()=>{
  const browser=await chromium.launch({channel:'chrome'});
  try {
    const page=await browser.newPage();
    const names=[
      ['Doon Book House','दून बुक हाउस','BOOKS  •  STATIONERY','173b36','ffe8b9'],
      ['CEDAR COFFEE','सीडर कॉफ़ी','ROASTERS  •  DEHRADUN','50281e','ffdfb0'],
      ['Valley Bakehouse','वैली बेकहाउस','BREAD  •  MITHAI','96351e','fff2c3'],
      ['HILL PHARMACY','हिल फार्मेसी','MEDICINES  •  WELLNESS','006654','f7ffea'],
      ['PALTAN MARKET','पलटन मार्केट','FRESH  •  LOCAL','414622','ffe799'],
      ['Mussoorie Chai','मसूरी चाय','CHAI  •  SPICES','973d13','fff1bc'],
      ['Doon Optics','दून ऑप्टिक्स','EYE TESTING  •  FRAMES','133654','f1f4ea'],
      ['KUMAON CRAFT','कुमाऊँ शिल्प','HANDMADE  •  UTTARAKHAND','692743','ffdf97']
    ];
    const png=await page.evaluate(async({names,retail})=>{
      const canvas=document.createElement('canvas');
      canvas.width=1024;canvas.height=2048;
      const c=canvas.getContext('2d');
      const stock=new Image();stock.src=retail;await stock.decode();
      c.drawImage(stock,0,0);
      names.forEach(([en,hi,sub,bg,ink],i)=>{
        c.save();c.translate(0,i*256);
        c.fillStyle='#'+bg;c.fillRect(0,0,1024,128);
        c.strokeStyle=c.fillStyle='#'+ink;c.lineWidth=3;c.strokeRect(8,7,1008,114);
        c.fillRect(639,23,2,81);
        c.textAlign='center';c.textBaseline='middle';
        c.font='bold 72px '+(i%2?'Arial':'Georgia');c.fillText(en,325,55,581);
        c.font='bold 23px Arial';c.fillText(sub,326,98,542);
        c.font='bold 59px "Nirmala UI", sans-serif';c.fillText(hi,829,70,330);
        c.restore();
      });
      return canvas.toDataURL();
    },{names,retail:'data:image/png;base64,'+fs.readFileSync('.cache/retail.png').toString('base64')});
    await sharp(Buffer.from(png.split(',')[1],'base64')).png().toFile('.cache/market-hi.png');
    await sharp('.cache/market-hi.png').extract({left:0,top:0,width:1024,height:128}).toFile('.cache/fascia.png');
    const path='school-management-system/frontend/public/landscape/';
    for(const [id,key] of [['worn_cracked_plaster','plaster'],['large_sandstone_blocks','stone']]){
      for(const [suffix,out] of [['Diffuse',''],['nor_gl','-normal']]){
        await sharp('.cache/'+id+'_'+suffix+'.jpg').resize(768).webp({quality:86}).toFile(path+key+out+'.webp');
      }
    }
  } finally {await browser.close();}
})();
