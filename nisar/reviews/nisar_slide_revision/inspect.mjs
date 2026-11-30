import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1105-1297-0_26.1105.1297.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const p=await PresentationFile.importPptx(await FileBlob.load('nisar_writeup/nisar_checkpoint_slides_methods_9t - Copy.pptx'));
const i=await p.inspect({kind:'slide,textbox,shape,table,notes',maxChars:30000});await fs.writeFile('tmp/nisar_slide_revision/inspect.txt',i.ndjson);console.log(i.ndjson);
for(let n=0;n<p.slides.items.length;n++)await fs.writeFile(`tmp/nisar_slide_revision/before${n+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[n],format:'png',scale:1})).arrayBuffer()));
