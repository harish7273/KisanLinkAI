(()=>{
 const view=document.querySelector('#workspaceView');
 const make=(tag,cls,text)=>{const el=document.createElement(tag);el.className=cls;if(text!=null)el.textContent=text;return el};
 const t=k=>window.kisanI18n.t(k);
 function refresh(){
 const title=view.querySelector('h2'),head=title?.closest('.luxury-card');
 if(!head||head.dataset.placed)return;
 head.dataset.placed='1';
 const area=location.hash.split('/').pop().split('?')[0];
 const ds=window.kisanDataStore;
 view.dataset.page=area;
 document.documentElement.classList.toggle('dispatch',area==='operations');
 if(head.classList.contains('executive-hero')){
 const grids=view.querySelectorAll(':scope>.grid-4');
 grids[0]?.classList.add('overviewMetrics');grids[1]?.classList.add('overviewTotals');
 const charts=view.querySelector('.chart-grid-2');
 if(charts&&grids[1])charts.after(grids[1]);
 return
 }
 const rows={
 'field-kyc':[ds.kycQueue?.length?ds.kycQueue:ds.users.filter(u=>u.role!=='staff'),'kycStatus'],
 users:[ds.users,'role'],orders:[ds.orders,'status'],finance:[ds.payouts,'status'],
 quality:[ds.qualityScans,'grade'],support:[ds.supportTickets,'priority'],
 disputes:[ds.disputes,'status'],audit:[ds.auditLogs,'actor'],settings:[ds.fraudFlags,'severity']
 }[area];
 const lang=window.kisanI18n.locale;
 const tx=(en,ta,hi)=>lang==='ta'?ta:lang==='hi'?hi:en;
 if(area==='finance'&&!location.hash.includes('?')){
 const grid=view.querySelector('.grid-4');
 if(!grid)return;
 const panel=make('section','ledger');
 const title=make('h3','',tx('Order value by status','ஆர்டர் நிலை வாரியாக மதிப்பு','स्थिति के अनुसार ऑर्डर मूल्य'));
 const chart=make('div','ledgerChart');
 const side=make('div','ledgerSide');
 const select=make('select','');
 const tabs=[tx('All orders','அனைத்து ஆர்டர்கள்','सभी ऑर्डर'),tx('Delivered and settled','வழங்கப்பட்டவை','वितरित और निपटाए गए'),tx('In transit','பயணத்தில்','रास्ते में')];
 tabs.forEach((v,i)=>select.add(new Option(v,i)));
 select.setAttribute('aria-label',title.textContent);
 const list=make('div','ledgerRows');
 function paint(){
 list.replaceChildren();side.replaceChildren();
 const sums=new Map();let total=0,n=0;
 for(const o of ds.orders){
 if(select.value==='1'&&!['Delivered','Settled'].includes(o.status)||select.value==='2'&&o.status!=='In Transit')continue;
 if(!Number.isFinite(o.rawAmount)||o.rawAmount<0)continue;
 sums.set(o.status,(sums.get(o.status)||0)+o.rawAmount);total+=o.rawAmount;n++
 }
 const money=x=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2,minimumFractionDigits:0}).format(x);
 side.append(make('span','',tabs[select.selectedIndex]),make('b','',n?money(total):'—'),make('span','',n+' '+t('nav_orders')));
 for(const [status,value] of [...sums].sort((a,b)=>b[1]-a[1])){
 const row=make('div','ledgerRow'),track=make('div','ledgerTrack'),bar=make('div','ledgerBar');
 bar.style.width=(total?100*value/total:0)+'%';track.append(bar);
 row.append(make('span','',status),track,make('b','',money(value)));list.append(row)
 }
 if(!n)list.append(make('p','',tx('No matching orders','ஆர்டர்கள் இல்லை','कोई ऑर्डर नहीं')))
 }
 select.onchange=paint;paint();chart.append(title,select,list);panel.append(side,chart);grid.after(panel);
 if(!ds.payouts.length){const body=view.querySelector('.kisan-data-table tbody');if(body&&!body.rows.length){const cell=body.insertRow().insertCell();cell.colSpan=6;cell.textContent=tx('No withdrawal requests loaded','பணம் பெறும் கோரிக்கைகள் இல்லை','कोई निकासी अनुरोध नहीं')}}
 return
 }
 if(area==='operations'){
 const card=view.querySelector('#adminMap')?.parentElement;
 if(!card)return;
 const queue=make('section','dispatchQueue');
 const orders=ds.orders.filter(o=>o.status==='In Transit');
 const label=make('h3','',t('status_transit')+' ('+orders.length+')');
 const search=make('input','findJob');search.type='search';
 search.placeholder=tx('Search ID, driver, crop or place','எண், ஓட்டுநர், பயிர், இடம்','आईडी, चालक, फसल या स्थान');
 search.setAttribute('aria-label',search.placeholder);
 queue.append(label,search);
 const scroll=make('div','jobList');queue.append(scroll);
 for(const o of orders){
 const b=make('button','job');b.type='button';
 const line=make('span','jobTop');line.append(make('b','',o.orderId),make('span','',o.qty));
 b.append(line,make('strong','',o.crop),make('span','routeLine',[o.farmerLocation,o.deliveryAddress].filter(Boolean).join('  /  ')),make('span','driverName',o.driver));
 b.onclick=()=>inspectOrderAction(o.orderId);scroll.append(b)
 }
 const empty=make('p','',tx('No matching deliveries','பொருந்தும் விநியோகங்கள் இல்லை','कोई डिलीवरी नहीं मिली'));
 queue.append(empty);
 search.oninput=()=>{let n=0;const q=search.value.toLocaleLowerCase().trim();
 for(const job of scroll.children){job.hidden=!job.textContent.toLocaleLowerCase().includes(q);if(!job.hidden)n++}
 label.textContent=t('status_transit')+' ('+n+')';empty.hidden=n!==0;scroll.hidden=!n;scroll.scrollTop=0};
 search.oninput();
 const tag=make('span','dispatchTag',ds.isLiveConnected&&ds.isProductionRealMode()?tx('Route preview','பாதை முன்னோட்டம்','मार्ग पूर्वावलोकन'):tx('Sample routes','மாதிரி பாதைகள்','नमूना मार्ग'));
 card.querySelector('h3').append(tag);
 card.classList.add('dispatchMap');card.after(queue);
 return
 }
 if(!rows||!Array.isArray(rows[0])||!rows[0].length)return;
 const [data,key]=rows,groups=new Map();
 for(const row of data){
 const name=row[key];if(!name)continue;
 groups.set(name,(groups.get(name)||0)+1)
 }
 if(!groups.size)return;
 const rail=make('section','breakdown');rail.setAttribute('aria-label',title.textContent.trim());
 const keys={Delivered:'status_delivered','In Transit':'status_transit',approved:'tab_approved',pending:'tab_pending',rejected:'tab_rejected'};
 const total=[...groups.values()].reduce((s,v)=>s+v,0);
 for(const [name,count] of [...groups].sort((a,b)=>b[1]-a[1])){
 const label=keys[name]&&t(keys[name]);
 const item=make('div','measure');
 const ratio=count/total;
 item.append(make('span','',label&&label!==keys[name]?label:String(name).replaceAll('_',' ')),make('b','',count.toLocaleString('en-IN')),make('small','',Math.round(ratio*100)+'%'));
 const bar=make('div','track'),fill=make('div','fill');fill.style.width=ratio*100+'%';bar.append(fill);item.append(bar);rail.append(item)
 }
 head.after(rail)
 }
 new MutationObserver(refresh).observe(view,{childList:true});refresh()
})();
