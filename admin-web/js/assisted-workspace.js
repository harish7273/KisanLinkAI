(()=> {
 const byId=id=>document.getElementById(id);
 const api=(path,options)=>window.kisanDataStore._apiFetch('/api/v1/admin/assisted'+path,options);
 const source=byId('assistedStatus'), list=byId('assistedRows'), dlg=byId('assistedDialog'), form=byId('assistedForm');
 let working=false;
 function status(msg){source.textContent=msg}
 function wrap(text,tag='p'){const x=document.createElement(tag);x.textContent=text;return x}
 async function refresh(){
  list.replaceChildren();status('Loading requests…');
  try{
   const rows=await api('');
   if(!Array.isArray(rows))throw Error('Unexpected response');
   status(rows.length+' assisted requests in this data mode');
   for(const r of rows){
    const line=document.createElement('div');line.className='request';
    const left=document.createElement('div');
    left.append(wrap(r.name+' · '+r.role.replaceAll('_',' '),'b'),wrap(r.district+' · '+r.channel+' · '+r.purpose.replaceAll('_',' ')),wrap(r.phone+' · '+r.notes));
    const select=document.createElement('select');select.setAttribute('aria-label','Request status');
    for(const v of ['OPEN','IN_PROGRESS','RESOLVED']){const option=document.createElement('option');option.value=v;option.textContent=v.replaceAll('_',' ');select.append(option)}
    select.value=r.status;
    select.onchange=async()=>{select.disabled=true;try{await api('/'+encodeURIComponent(r.id),{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:select.value})});await refresh()}catch(e){status('Could not update: '+e.message);select.value=r.status;select.disabled=false}};
    line.append(left,select);list.append(line);
   }
   if(!rows.length)list.append(wrap('No assisted requests yet.'));
  }catch(e){status('Assisted service is unavailable on the selected backend. No request was saved. '+e.message)}
 }
 window.openAssistedWorkspace=()=>{dlg.showModal();refresh()};
 byId('assistedClose').onclick=()=>dlg.close();
 byId('assistedRefresh').onclick=refresh;
 form.onsubmit=async e=>{
  e.preventDefault();if(working)return;working=true;
  const fd=new FormData(form),data=Object.fromEntries(fd);data.consent=fd.get('consent')==='on';const button=byId('assistedSave');button.disabled=true;
  try{await api('',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});form.reset();await refresh()}catch(e){status('Request was not saved: '+e.message)}finally{working=false;button.disabled=false}
 };
 const Voice=window.SpeechRecognition||window.webkitSpeechRecognition;
 const voice=byId('assistedVoice');
 if(!Voice){voice.disabled=true;voice.title='Speech recognition is unavailable in this browser'}
 else voice.onclick=()=>{try{const rec=new Voice();rec.lang=byId('assistedSpeechLanguage').value;rec.onresult=e=>{byId('assistedNotes').value=(byId('assistedNotes').value+' '+e.results[0][0].transcript).trim().slice(0,400);status('Review the dictated notes before saving.')};rec.onerror=()=>status('Speech recognition unavailable. Enter notes manually.');rec.start();status('Listening…')}catch(e){status('Microphone unavailable. Enter notes manually.')}};
 const fees=byId('feesDialog');
 window.openFeeWorkspace=()=>fees.showModal();
 byId('feesClose').onclick=()=>fees.close();
 function calculate(){
  const produce=Math.max(0,Number(byId('feeProduce').value)||0), freight=Math.max(0,Number(byId('feeFreight').value)||0);
  const money=x=>'₹'+x.toLocaleString('en-IN',{maximumFractionDigits:2,minimumFractionDigits:2});
  byId('feeFarmer').textContent=money(produce);byId('feeBuyer').textContent=money(produce+freight);byId('feeDriver').textContent=money(freight);
  byId('proposedFarmer').textContent=money(produce*.99);byId('proposedRevenue').textContent=money(produce*.01);
 }
 byId('feeProduce').oninput=calculate;byId('feeFreight').oninput=calculate;calculate();
})();
