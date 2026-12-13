import { pipeline, env } from '@huggingface/transformers';
import fs from 'node:fs';
import { performance } from 'node:perf_hooks';
env.cacheDir='/private/tmp/trustcheck-model-benchmark/model-cache';
env.allowLocalModels=false;
const samples=JSON.parse(fs.readFileSync('/private/tmp/trustcheck-model-benchmark/samples.json'));
const report={runtime:'Transformers.js 3.8.1, Node CPU ONNX; not browser timing',quantization:'fp32',labelBasis:'Filenames only; not independently verified',models:[]};
for(const id of ['onnx-community/Deep-Fake-Detector-v2-Model-ONNX','onnx-community/ai-image-detect-distilled-ONNX']) {
 const entry={id,results:[]};report.models.push(entry);
 try {
  const start=performance.now();
  console.log('Loading',id);
  const classify=await pipeline('image-classification',id,{dtype:'fp32',device:'cpu'});
  entry.loadSeconds=(performance.now()-start)/1000;
  console.log('Loaded',id,entry.loadSeconds.toFixed(2),'seconds');
  for(const s of samples.filter(s => s.kind === 'image' || s.path.endsWith('-2.jpg'))){
   const t=performance.now();
   try {
    const predictions=await classify(s.path,{top_k:2});
    const row={...s,predictions,seconds:(performance.now()-t)/1000};
    entry.results.push(row);console.log(JSON.stringify(row));
   }catch(e){entry.results.push({...s,error:String(e)});console.log('Sample error',s.sample,String(e));}
   fs.writeFileSync('/private/tmp/trustcheck-model-benchmark/results-fp32.json',JSON.stringify(report,null,2));
  }
  await classify.dispose();
 }catch(e){entry.error=String(e);console.log('Model failed:',String(e));}
 fs.writeFileSync('/private/tmp/trustcheck-model-benchmark/results-fp32.json',JSON.stringify(report,null,2));
}
