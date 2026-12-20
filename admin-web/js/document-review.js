(()=>{
 const byId=x=>document.getElementById(x),dialog=byId('documentCheckDialog'),output=byId('documentCheckOutput');
 window.openDocumentCheck=()=>{output.replaceChildren();byId('documentFile').value='';byId('expectedName').value='';dialog.showModal()};
 byId('documentClose').onclick=()=>{dialog.close();byId('documentFile').value='';output.replaceChildren()};
 const row=(label,text)=>{const item=document.createElement('li');item.textContent=label+': '+text;output.append(item)};
 byId('documentRun').onclick=async()=>{
  output.replaceChildren();
  const file=byId('documentFile').files[0];
  if(!file){row('Document','Choose an image');return}
  if(!['image/jpeg','image/png','image/webp'].includes(file.type)||file.size>15000000){row('Document','Choose a JPG, PNG or WebP under 15 MB.');return}
  let bitmap;
  try{
   bitmap=await createImageBitmap(file);
   const warnings=[];
   if(Math.min(bitmap.width,bitmap.height)<600)warnings.push('low resolution');
   row('Resolution',bitmap.width+' × '+bitmap.height+(Math.min(bitmap.width,bitmap.height)<600?' — request higher resolution':' — adequate for review'));
   const scale=Math.min(1,500/Math.max(bitmap.width,bitmap.height)),cv=document.createElement('canvas');cv.width=Math.max(1,Math.round(bitmap.width*scale));cv.height=Math.max(1,Math.round(bitmap.height*scale));
   const ctx=cv.getContext('2d',{willReadFrequently:true});ctx.drawImage(bitmap,0,0,cv.width,cv.height);
   const {data}=ctx.getImageData(0,0,cv.width,cv.height),w=cv.width,h=cv.height,lum=new Float32Array(w*h);let sum=0;
   for(let i=0;i<lum.length;i++){lum[i]=.299*data[4*i]+.587*data[4*i+1]+.114*data[4*i+2];sum+=lum[i]}
   const mean=sum/lum.length;let energy=0,n=0;
   for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){const i=y*w+x;const v=4*lum[i]-lum[i-1]-lum[i+1]-lum[i-w]-lum[i+w];energy+=v*v;n++}
   if(mean<38||mean>242)warnings.push('poor lighting');
   if(n&&energy/n<70)warnings.push('possible blur');
   row('Lighting',mean<38?'Image may be too dark':mean>242?'Image may be overexposed':'No extreme lighting warning');
   row('Sharpness',n&&energy/n<70?'May be blurred or low contrast; inspect manually':'No strong blur warning from this heuristic');
   if('TextDetector' in window){
    try{const found=await new TextDetector().detect(bitmap);const raw=found.map(x=>x.rawValue||'').join(' '),expected=byId('expectedName').value.trim().toLowerCase();const norm=t=>t.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
     row('OCR',raw?'Text detected; officer should compare original image':'No readable text detected');
     if(expected){const matched=raw&&norm(raw).includes(norm(expected));if(!matched)warnings.push('name comparison uncertain');row('Name comparison',matched?'Expected name appears in detected text; verify identity manually':'Name not found or OCR uncertain; manual review')}
    }catch(_){row('OCR','Native OCR failed; inspect manually')}
   }else row('OCR','This browser does not support on-device text detection. Inspect document manually.');
   row('Recommendation',warnings.length?'Clarification recommended: '+warnings.join(', ')+'. Request improved evidence or inspect manually.':'Proceed to remote officer review; no strong image quality warning was found.');
   row('Decision','Image quality checks cannot establish authenticity or ownership. Officer approval remains required.');
  }catch(_){row('Document','Unable to decode image. Request another copy.')}finally{if(bitmap)bitmap.close()}
 };
})();
