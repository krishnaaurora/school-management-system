import {join} from 'node:path'
import {NodeIO} from '@gltf-transform/core'
import {ALL_EXTENSIONS, EXTMeshoptCompression, EXTTextureWebP} from '@gltf-transform/extensions'
import {MeshoptEncoder} from 'meshoptimizer'
import {reorder,prune,quantize,weld} from '@gltf-transform/functions'
import {readFile} from 'node:fs/promises'
import {dirname} from 'node:path'
await MeshoptEncoder.ready
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder})
const [input, output] = process.argv.slice(2)
const interiors = ['Classrooms', 'Reception']
const district = process.argv.includes('--district')
for (const group of district ? ['Campus','District'] : ['Campus', ...interiors]) {
  const doc = await io.read(input)
  const scene = doc.getRoot().listScenes()[0]
  const isDistrict = n => n.getName().startsWith('District ')
  if (!scene.listChildren().some(n => group === 'District' ? isDistrict(n) : n.getName() === group)) throw new Error('Missing ' + group)
  for (const n of scene.listChildren()) {
    if (isDistrict(n) && district ? group !== 'District' :
        group === 'Campus' ? interiors.includes(n.getName()) : n.getName() !== group) scene.removeChild(n)
  }
  for (const m of doc.getRoot().listMeshes()) {
    for (const p of m.listPrimitives()) {
      if (!p.getMaterial()?.getBaseColorTexture()) p.setAttribute('TEXCOORD_0', null)
    }
  }
  // Keep full-precision positions so signs remain legible across the city-scale mesh.
  if (group === 'District') {
    await doc.transform(prune())
    for (const texture of doc.getRoot().listTextures()) {
      const webp = await readFile(join(dirname(input),'district.webp'))
      texture.setImage(webp).setMimeType('image/webp')
    }
    doc.createExtension(EXTTextureWebP).setRequired(true)
  }
  await doc.transform(prune(), quantize({pattern:group === 'District' ? /^(POSITION|NORMAL|COLOR_0)$/ : /^(NORMAL|COLOR_0)$/,quantizePosition:16,quantizeNormal:8}), weld(),
    reorder({encoder:MeshoptEncoder,target:'size'}))
  doc.createExtension(EXTMeshoptCompression).setRequired(true)
    .setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE})
  await io.write(join(output, 'greenfield-' + group.toLowerCase() + '.glb'), doc)
}
