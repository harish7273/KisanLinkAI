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
 title.textContent=tx('Shipments & dispatch','சரக்கு விநியோகம்','शिपमेंट और वितरण');
 const board=make('section','freight');
 const pane=make('div','manifest'),detail=make('aside','consignment');
 const search=make('input','findJob'),tabs=make('div','tripTabs'),list=make('div','freightList');
 search.type='search';search.placeholder=tx('Search orders, crops, drivers or towns','ஆர்டர், பயிர், ஓட்டுநர், ஊர்','ऑर्डर, फसल, चालक या शहर');
 search.setAttribute('aria-label',search.placeholder);
 const stage=['Posted','Assigned','In Transit','Out for Delivery','Delivered','Settled'];
 const words={'':tx('All','அனைத்தும்','सभी'),Posted:tx('Created','உருவாக்கப்பட்டது','बनाया गया'),Assigned:tx('Assigned','ஒதுக்கப்பட்டது','आवंटित'),'In Transit':t('status_transit'),'Out for Delivery':tx('Out for delivery','விநியோகத்தில்','वितरण के लिए निकला'),Delivered:t('status_delivered'),Settled:tx('Completed','முடிந்தது','पूर्ण'),Accepted:tx('Accepted','ஏற்றது','स्वीकृत'),Cancelled:tx('Cancelled','ரத்து','रद्द'),Disputed:tx('Disputed','சர்ச்சை','विवाद'),'Ready Pickup':tx('Ready for pickup','சேகரிக்க தயார்','पिकअप के लिए तैयार')};
 const orders=ds.orders,states=['',...new Set([...stage,...orders.map(o=>o.status)])].filter(k=>!k||orders.some(o=>o.status===k));
 let filter=orders.some(o=>o.status==='In Transit')?'In Transit':'',chosen=null;
 const info=(k,v)=>{const box=make('div','freightField');box.append(make('small','',k),make('strong','',v||'–'));return box};
 const crop=o=>(lang==='ta'?o.cropTamil:lang==='hi'?o.cropHindi:'')||o.crop;
 const pickup=tx('Pickup','எடுக்கும் இடம்','पिकअप'),drop=tx('Delivery address','சேருமிடம்','डिलीवरी पता'),carrier=tx('Carrier','ஓட்டுநர்','वाहक');
 function ticket(o){
 const box=make('div','ticket');
 const top=make('div','ticketTop');
 const pill=make('span','waybill',words[o.status]||o.status);pill.dataset.stage=o.status;
 top.append(make('b','',String(o.orderId).startsWith('#')?o.orderId:'#'+o.orderId),pill);
 const art=make('img','cargoArt');art.alt='';
 const type=String(o.vehicleType||'').toLowerCase();
 art.src='assets/vehicles/vehicle_'+(/bike|two.wheeler/.test(type)?'bike':/reefer|cold/.test(type)?'reefer':/auto|three.wheeler/.test(type)?'mini_truck':'tata_ace')+'.svg';
 box.append(top,info(drop,o.deliveryAddress),info(pickup,o.farmerLocation),info(crop(o),o.qty),art);
 return box
 }
 function show(o,clicked){
 chosen=o;detail.replaceChildren();
 for(const el of list.children)el.setAttribute('aria-pressed',String(el.dataset.id===String(o.orderId)));
 detail.append(make('h3','',tx('Shipment','சரக்கு','शिपमेंट')+' #'+o.orderId),ticket(o));
 const rail=make('div','stopRail');
 const idx=stage.indexOf(o.status==='Ready Pickup'?'Assigned':o.status==='Accepted'?'Posted':o.status);
 if(idx>=0){stage.forEach((k,i)=>rail.append(make('span',i<=idx?'reached':'',words[k])));detail.append(rail)}
 const facts=make('div','facts');
 facts.append(info(carrier,o.driver),info(tx('Farmer','விவசாயி','किसान'),o.farmer),info(tx('Transport','போக்குவரத்து','परिवहन'),o.vehicleType),info(tx('Order value','ஆர்டர் மதிப்பு','ऑर्डर मूल्य'),o.gross));
 const open=make('button','inspectFreight',tx('Order details','ஆர்டர் விவரம்','ऑर्डर विवरण'));open.onclick=()=>inspectOrderAction(o.orderId);
 const map=make('button','inspectFreight',t('nav_fleet'));map.onclick=()=>card.scrollIntoView({block:'center'});
 detail.append(facts,open,map);
 if(clicked&&matchMedia('(max-width:900px)').matches)detail.scrollIntoView({block:'start'})
 }
 function paint(){
 const q=search.value.toLocaleLowerCase().trim().replace(/^#/,'');
 const hits=orders.filter(o=>[o.orderId,o.driver,crop(o),o.crop,o.farmer,o.deliveryAddress,o.farmerLocation].join(' ').toLocaleLowerCase().includes(q));
 tabs.replaceChildren();list.replaceChildren();detail.replaceChildren();
 for(const key of states){
 const n=key?hits.filter(o=>o.status===key).length:hits.length;
 const tab=make('button','',(words[key]||key)+' '+n);tab.setAttribute('aria-pressed',String(key===filter));tab.onclick=()=>{filter=key;paint()};tabs.append(tab)}
 const rows=hits.filter(o=>!filter||o.status===filter);
 for(const o of rows){const b=make('button','freightJob');b.dataset.id=o.orderId;b.append(ticket(o));b.onclick=()=>show(o,true);list.append(b)}
 if(rows.length)show(rows.includes(chosen)?chosen:rows[0]);else list.append(make('p','',tx('No matching deliveries','பொருத்தங்கள் இல்லை','कोई मिलान नहीं')));
 list.scrollTop=0;
 }
 search.oninput=paint;pane.append(search,tabs,list);board.append(pane,detail);head.after(board);paint();
 const tag=make('span','dispatchTag',ds.isLiveConnected&&ds.isProductionRealMode()?tx('Route preview','பாதை முன்னோட்டம்','मार्ग पूर्वावलोकन'):tx('Sample routes','மாதிரி பாதைகள்','नमूना मार्ग'));
 card.querySelector('h3').append(tag);
 card.classList.add('dispatchMap');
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
