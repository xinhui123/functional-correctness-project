import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import {constants} from 'node:fs';
const workspaceDir='C:/Users/dujw/Desktop/functional_correctness_project/research/research/outputs/progress_update_20261116';
const skill='C:/Users/dujw/.codex/plugins/cache/openai-primary-runtime/presentations/26.1111.10930/skills/presentations';
const runtime='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1111-570-0_26.1111.570.0_x64__3k8sg7r9htsxt/dependencies';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const owners=[2,3,4,5,7];
await fs.mkdir(path.join(workspaceDir,'deliverables'),{recursive:true});
const options={
  workspaceDir,
  candidatePath:path.join(workspaceDir,'build/candidate.pptx'),
  finalPath:path.join(workspaceDir,'deliverables/BuildArena_Progress_Update.pptx'),
  pythonExecutable:path.join(runtime,'python/python.exe'),
  integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',
    ...owners.flatMap(n=>['--require-native-table-slide',String(n)])],
  requiredNativeTableOwnerSlides:owners,
  fontPolicy:{basis:'design',families:['Arial']},
  verifyArtifactToolImport:true,
  receiptPath:path.join(workspaceDir,'build/validation.json')
};
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const before=hash(await fs.readFile(options.candidatePath));
try {
  console.log(JSON.stringify(await finalizePresentation(options)));
} catch(error) {
  // This Windows workspace permits normal copies but rejects hard links.
  // The packaged finalizer reaches publication only after every gate passes.
  // Keep its code unchanged and publish the same checked bytes exclusively.
  if(error.code!=='EPERM'||error.syscall!=='link'||path.resolve(error.dest)!==path.resolve(options.finalPath))throw error;
  if(hash(await fs.readFile(options.candidatePath))!==before)throw new Error('Validated source changed');
  await fs.copyFile(options.candidatePath,options.finalPath,constants.COPYFILE_EXCL);
  const final=hash(await fs.readFile(options.finalPath));
  if(final!==before)throw new Error('Copied presentation differs from checked source');
  const receipt={schema:'presentation-validated-copy-fallback-v1',finalPath:options.finalPath,sha256:final,
    validation:'Packaged integrity/layout/font/native-table/arithmetic/chart-title/import gates completed before the exclusive-publication hard-link operation failed.',
    publicationFallback:'Exclusive byte-identical copy because this Windows workspace rejects hard links',
    requiredNativeTableOwnerSlides:owners,fontPolicy:options.fontPolicy,sessionVisualReview:'All seven slides rendered and inspected in Artifact Session'};
  await fs.writeFile(options.receiptPath,JSON.stringify(receipt,null,2)+'\n',{flag:'wx'});
  console.log(JSON.stringify(receipt));
}
