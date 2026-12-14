import {join} from 'node:path'
import {NodeIO} from '@gltf-transform/core'
import {ALL_EXTENSIONS, EXTMeshoptCompression} from '@gltf-transform/extensions'
import {MeshoptEncoder} from 'meshoptimizer'
import {reorder,prune,quantize,weld} from '@gltf-transform/functions'
await MeshoptEncoder.ready
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder})
const [input, output] = process.argv.slice(2)
const interiors = ['Classrooms', 'Reception']
for (const group of ['Campus', ...interiors]) {
  const doc = await io.read(input)
  const scene = doc.getRoot().listScenes()[0]
  if (!scene.listChildren().some(n => n.getName() === group)) throw new Error('Missing ' + group)
  for (const n of scene.listChildren()) {
    if (group === 'Campus' ? interiors.includes(n.getName()) : n.getName() !== group) scene.removeChild(n)
  }
  for (const m of doc.getRoot().listMeshes()) {
    for (const p of m.listPrimitives()) {
      if (!p.getMaterial()?.getBaseColorTexture()) p.setAttribute('TEXCOORD_0', null)
    }
  }
  // Keep full-precision positions so signs remain legible across the city-scale mesh.
  await doc.transform(prune(), quantize({pattern:/^(NORMAL|COLOR_0)$/,quantizeNormal:8}), weld(),
    reorder({encoder:MeshoptEncoder,target:'size'}))
  doc.createExtension(EXTMeshoptCompression).setRequired(true)
    .setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE})
  await io.write(join(output, 'greenfield-' + group.toLowerCase() + '.glb'), doc)
}
