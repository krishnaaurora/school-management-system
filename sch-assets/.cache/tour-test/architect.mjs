import {NodeIO} from '@gltf-transform/core'
import {ALL_EXTENSIONS, EXTMeshoptCompression} from '@gltf-transform/extensions'
import {MeshoptEncoder} from 'meshoptimizer'
import {prune, quantize, reorder, weld} from '@gltf-transform/functions'

await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({'meshopt.encoder':MeshoptEncoder})
const doc = await io.read(process.argv[2])
for (const mesh of doc.getRoot().listMeshes()) {
  for (const primitive of mesh.listPrimitives()) {
    if (!primitive.getMaterial()?.getBaseColorTexture()) primitive.setAttribute('TEXCOORD_0',null)
  }
}
await doc.transform(prune(), quantize({pattern:/^(POSITION|NORMAL|COLOR_0)$/,quantizePosition:16,quantizeNormal:8}),
  weld(), reorder({encoder:MeshoptEncoder,target:'size'}))
doc.createExtension(EXTMeshoptCompression).setRequired(true)
  .setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE})
await io.write(process.argv[3],doc)
