import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1105-1297-0_26.1105.1297.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const src='nisar_writeup/nisar_checkpoint_slides_methods_9t - Copy.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(src));
const replacements=[
['sh/3ah8rqlg','3   PROCESSING STEPS AND WHAT COULD GO WRONG','3   PROPOSED RESEARCH APPROACH'],
['sh/obq90bml','Verified pads found at a fixed inspection budget, lidar alone against lidar plus radar, answer the question. The bar is +0.05 recall.','Evaluate whether NISAR adds useful information about well pads and pits beyond lidar and imagery'],
['sh/m5cra54z','1   Build one input manifest for every date and layer','1   Identify study sites and reference features'],
['sh/m5cra54z','Tool: Python, h5py     Key choice: dates, masks, bands and exclusions listed; runs stop on a mismatch','Use mapped pads and pits, lidar, imagery and well records.'],
['sh/n6ls3alk','2   Geocode again on lidar heights','2   Assess the available radar data'],
['sh/n6ls3alk','Tool: own geocoder     Key choice: lidar DEM in place of Copernicus DEM, offsets fit on reference targets','Check coverage, image quality, seasonal availability and alignment.'],
['sh/n2l4fq98','3   Stack dates into a small fixed radar feature set','3   Investigate potential radar signatures'],
['sh/n2l4fq98','Tool: numpy, rasterio     Key choice: HH and HV level, local contrast and texture only','Compare brightness and consistency over time at features and similar ground.'],
['sh/m1c3mlsn',"4   Score the lidar detector's candidates with and without radar",'4   Evaluate what radar contributes'],
['sh/m1c3mlsn','Tool: scikit-learn     Key choice: same candidates and spatial folds, fixed once','Assess whether radar adds information beyond lidar and imagery.'],
['sh/943mhgre','5   Recall at a fixed budget on a reserved area','Expected outcome'],
['sh/943mhgre','Tool: cluster bootstrap     Key choice: budget, bar and labels fixed before scoring','Identify where NISAR may help, its limitations and methods worth developing.'],
['sh/83ulovat','What could go wrong','Questions to resolve']
];
for(const [id,a,b] of replacements)p.resolve(id).text.replace(a,b);
const t=p.resolve('tb/0jitonux');
const cells=[['Question','Why it matters','Possible approach'],['Can radar distinguish features this small?','Small features may blend with their surroundings.','Assess feature size and compare repeated observations.'],['Do the radar and reference maps align?','Offsets can mix a pit or pad with nearby ground.','Check alignment and evaluate terrain-based corrections.'],['Are differences specific to well features?','Vegetation, terrain and weather also affect radar.','Compare similar ground and use independent evidence.']];
for(let r=0;r<4;r++)for(let c=0;c<3;c++)t.cells.set(r,c,cells[r][c]);
p.resolve('nt/ofy9wn61').text='This project will investigate whether NISAR adds useful information about well pads and pits. We will first identify study sites and review the available reference evidence. Then we will assess radar coverage, quality and alignment before selecting detailed processing methods. We will explore differences in brightness and consistency over time between mapped features and comparable ground, and evaluate what radar contributes beyond lidar and imagery. Important questions include whether the features are large enough to distinguish, whether the datasets align, and whether vegetation, terrain or weather explain the differences. Lidar-assisted placement is one option to evaluate. Agreement with lidar alone would not independently validate that placement. The expected outcome is an assessment of where NISAR may help and which methods warrant further development.';
await (await PresentationFile.exportPptx(p)).save('tmp/nisar_slide_revision/draft.pptx');
for(let n=0;n<p.slides.items.length;n++)await fs.writeFile(`tmp/nisar_slide_revision/after${n+1}.png`,new Uint8Array(await (await p.export({slide:p.slides.items[n],format:'png',scale:1})).arrayBuffer()));
console.log('Draft saved');
