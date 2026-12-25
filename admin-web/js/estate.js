(()=>{
 const view=document.getElementById('workspaceView');
 const reduce=matchMedia('(prefers-reduced-motion:reduce)');
 let last='',target;
 function stylePage(){
  const heading=view.querySelector('h2')?.closest('.luxury-card:not(.executive-hero)');
  if(heading){heading.classList.add('estate-heading');heading.dataset.area=location.hash.split('/').pop().split('?')[0]}
  for(const w of view.querySelectorAll('.table-wrap'))if(w.scrollWidth>w.clientWidth)w.tabIndex=0;
  if(last===location.hash)return;
  last=location.hash;
  Array.from(view.children).slice(0,5).forEach((el,i)=>{
   if(el.classList.contains('executive-hero'))return;
   el.style.setProperty('--delay',i*65+'ms');
   el.classList.add('estate-in');
   el.addEventListener('animationend',()=>el.classList.remove('estate-in'),{once:true})
  })
 }
 new MutationObserver(stylePage).observe(view,{childList:true});
 stylePage();
 function clear(){if(target)target.style.removeProperty('transform');target=null}
 view.addEventListener('pointerleave',clear);
 view.addEventListener('pointermove',e=>{
  const card=e.target.closest('.grid-4>div');
  if(card!==target)clear();
  if(!card||reduce.matches||e.pointerType!=='mouse')return;
  target=card;
  const b=card.getBoundingClientRect(),x=(e.clientX-b.left)/b.width,y=(e.clientY-b.top)/b.height;
  card.style.setProperty('--beam',x*100+'% '+y*100+'%');
  card.style.transform='perspective(980px) translateY(-4px) rotateX('+((.5-y)*7)+'deg) rotateY('+((x-.5)*7)+'deg)'
 });
})();
