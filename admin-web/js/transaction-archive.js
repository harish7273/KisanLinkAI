(()=>{
const el=id=>document.getElementById(id),dlg=el('transactionArchive'),body=el('historyRows'),note=el('historyNote');
let offset=0,busy=false;
const money=n=>'₹'+Number(n).toLocaleString('en-IN',{maximumFractionDigits:2});
async function load(more=false){
 if(busy)return;busy=true;if(!more){offset=0;body.replaceChildren()}
 el('historyMore').hidden=true;note.textContent='Loading stored order records…';
 try{
  const params=new URLSearchParams({offset:String(offset),limit:'50',q:el('historySearch').value.trim()});
  const r=await window.kisanDataStore._apiFetch('/api/v1/admin/history?'+params);
  for(const x of r.rows){
   const tr=document.createElement('tr');
   const values=[x.order_number+' / '+String(x.created_at).slice(0,10),x.crop_name+' · '+x.quantity+' '+x.unit,money(x.produce_total),money(x.delivery_fee),money(x.total_amount),x.status+' / '+x.payment_status];
   for(const value of values){const td=document.createElement('td');td.textContent=value;tr.append(td)}
   body.append(tr);
  }
  offset+=r.rows.length;note.textContent=(r.data_mode==='sample'?'Demo / sample data':'Real data')+' · '+offset+' of '+r.total+' matching orders';
  el('historyMore').hidden=offset>=r.total;
 }catch(e){note.textContent='History unavailable: '+e.message}
 finally{busy=false}
}
window.openTransactionArchive=()=>{el('historySearch').value='';dlg.showModal();load()};
el('historyClose').onclick=()=>dlg.close();el('historyForm').onsubmit=e=>{e.preventDefault();load()};el('historyMore').onclick=()=>load(true);
})();