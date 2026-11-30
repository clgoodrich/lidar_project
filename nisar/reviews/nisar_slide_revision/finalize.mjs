import fs from 'node:fs/promises';
// Windows sandbox does not permit hard links; retain exclusive publication.
const nativeLink=fs.link; fs.link=async (src,dst)=>{try{await nativeLink(src,dst);}catch(e){if(e.code!=='EPERM')throw e; await fs.copyFile(src,dst,1);}};
import {finalizePresentation} from 'file:///C:/Users/colto/.codex/plugins/cache/openai-primary-runtime/presentations/26.1105.12137/skills/presentations/container_tools/artifact_tool_utils.mjs';
const root='C:/Users/colto/Documents/GitHub/lidar_project';const skill='C:/Users/colto/.codex/plugins/cache/openai-primary-runtime/presentations/26.1105.12137/skills/presentations';
await fs.mkdir(root+'/tmp/nisar_slide_revision/output',{recursive:true});
const r=await finalizePresentation({workspaceDir:root,candidatePath:root+'/tmp/nisar_slide_revision/draft.pptx',finalPath:root+'/tmp/nisar_slide_revision/output/revised.pptx',pythonExecutable:'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1105-1297-0_26.1105.1297.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','2','--require-native-table-slide','3'],explicitTotalSlideCount:3,requiredNativeTableOwnerSlides:[2,3],verifyArtifactToolImport:true,receiptPath:root+'/tmp/nisar_slide_revision/validation.json'});console.log(JSON.stringify(r));


