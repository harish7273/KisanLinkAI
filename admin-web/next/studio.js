(()=>{
const root=document.querySelector('#workspaceView');
function layout(){
 const hero=root.querySelector('.executive-hero'), garden=hero?.querySelector('.garden');
 if(garden){
 const ribbon=document.createElement('nav');ribbon.className='launch';
 ribbon.append(...garden.querySelectorAll('button'));garden.remove();
 const panels=hero.querySelector('.canopy');
 hero.after(ribbon,panels);
 panels.classList.add('readouts');
 const strip=document.createElement('div');strip.className='fieldStats';
 for(const row of [...panels.lastElementChild.querySelectorAll('.pulseRow')].slice(0,3)) strip.append(row.cloneNode(true));
 hero.append(strip);
 const dock=hero.querySelector('.cropDock');if(dock) ribbon.after(dock);
 }
 const board=root.querySelector('.freight');
 if(board&&!board.dataset.studio){
 board.dataset.studio='1';
 const heading=root.querySelector('.estate-heading');
 if(heading)heading.classList.add('compact');
 }
 for(const table of root.querySelectorAll('.kisan-data-table')){
 if(table.dataset.searchable||!table.tHead||table.rows.length<6)continue;
 table.dataset.searchable='1';
 const box=document.createElement('input');box.type='search';box.className='filterRecords';
 box.placeholder=({ta:'இந்த அட்டவணையில் தேடுக',hi:'इस तालिका में खोजें'})[window.kisanI18n.locale]||'Search this table';
 box.setAttribute('aria-label',box.placeholder);
 box.oninput=()=>{for(const body of table.tBodies)for(const row of body.rows)row.classList.toggle('filteredOut',!row.textContent.toLocaleLowerCase().includes(box.value.trim().toLocaleLowerCase()))};
 (table.closest('.table-wrap')||table).before(box);
 }
}
new MutationObserver(layout).observe(root,{childList:true,subtree:true});layout()
})();window.addEventListener('hashchange',()=>requestAnimationFrame(()=>{document.getElementById('mainContent').scrollTop=0;window.scrollTo(0,0)}));
(()=>{
const root=document.querySelector('#workspaceView'),motion=matchMedia('(prefers-reduced-motion:no-preference)');
let active,frame;
function clear(){cancelAnimationFrame(frame);active?.classList.remove('illuminated');active=null}
root.addEventListener('pointerleave',clear);
root.addEventListener('pointermove',e=>{
if(e.pointerType!=='mouse'||!motion.matches)return clear();
const card=e.target.closest('.launch button,.readouts article,.freightJob,.ledgerSide,.estate-heading,.executive-hero,.chart-grid-2>.luxury-card');
if(active!==card)clear();
if(!card)return;
active=card;cancelAnimationFrame(frame);
frame=requestAnimationFrame(()=>{
const b=card.getBoundingClientRect(),x=(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height,k=b.width>520?3:8;
for(const [key,v] of Object.entries({rx:(.5-y)*k+'deg',ry:(x-.5)*k+'deg',mx:x*100+'%',my:y*100+'%',pan:40+y*4+'%'}))card.style.setProperty('--'+key,v);
card.classList.add('illuminated')
})});
motion.addEventListener('change',clear);
window.addEventListener('hashchange',clear)
})();
(()=>{
const side=document.querySelector('#sidebar'),nav=document.querySelector('#sidebarNavList'),bar=document.querySelector('#topBar');
const labels=[['Workspace','பணியிடம்','कार्यस्थान'],['Commerce','வணிகம்','व्यापार'],['Administration','நிர்வாகம்','प्रशासन'],['Tools','கருவிகள்','उपकरण']];
const tools=bar.lastElementChild,trigger=document.createElement('button');
trigger.className='studioTools';trigger.type='button';tools.classList.add('studioTray');bar.insertBefore(trigger,tools);
function show(v){tools.classList.toggle('expanded',v);trigger.setAttribute('aria-expanded',String(v))}
trigger.onclick=()=>show(!tools.classList.contains('expanded'));
document.addEventListener('click',e=>{if(e.target!==trigger&&!e.target.closest('select'))show(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&tools.classList.contains('expanded')){show(false);trigger.focus()}});
show(false);
function group(){
 const lang=({ta:1,hi:2})[window.kisanI18n.locale]||0;
 trigger.textContent=labels[3][lang]+'  +';
 let prev=-1;
 for(const li of nav.children){
 const b=li.querySelector('button');if(!b)continue;
 const path=b.getAttribute('onclick')||'';
 const key=/audit|settings/.test(path)?2:/orders|disputes|support|finance|quality/.test(path)?1:0;
 if(key!==prev)li.dataset.section=labels[key][lang];else delete li.dataset.section;
 prev=key;b.title=b.textContent.trim()
 }
}
new MutationObserver(group).observe(nav,{childList:true});group()
})();

