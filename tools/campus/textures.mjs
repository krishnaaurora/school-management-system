import sharp from 'sharp'
import {join} from 'node:path'
const [root,source]=process.argv.slice(2)
const dir=join(root,'landscape')
await sharp(join(source,'Greenfield-HQ/Hero.png')).webp({quality:89}).toFile(join(root,'greenfield-preview.webp'))
for(const name of ['brick_wall_001','brushed_concrete','tarred_gravel','leafy_grass','rectangular_paving','clean_asphalt','oak_veneer_01']){
  await sharp(join(dir,name+'.jpg')).resize(768).webp({quality:82}).toFile(join(dir,name+'.webp'))
  await sharp(join(source,'.cache',name+'_nor.jpg')).resize(512).webp({quality:85}).toFile(join(dir,name+'-normal.webp'))
}
