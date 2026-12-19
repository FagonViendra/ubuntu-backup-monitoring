$('simulation').hidden=!connected;
for(let i=0;i<3;i++){
  const b=document.createElement('button');
  b.className='card panel';b.id='card'+i;b.setAttribute('aria-haspopup','dialog');
  b.onclick=()=>detail(i);$('cards').append(b)
}
$('cards').onpointermove=e=>{
  const d=e.target.closest('[data-b]');
  if(!d)return hideTip();
  const [k,i]=d.dataset.b.split(',');
  tip(heartbeat[k][i],e.clientX,e.clientY)
};
$('cards').onpointerleave=hideTip;
$('metrics').onpointermove=e=>{
  const g=e.target.closest('.graph');if(!g)return hideTip();
  const k=+g.dataset.chart, data=chartData[k]; if(!data.length)return;
  const rect=g.getBoundingClientRect(), i=Math.max(0,Math.min(data.length-1,Math.round((data.length-1)*(e.clientX-rect.left)/rect.width)));
  const [when,value]=data[i];
  tip(clock(when)+' · '+metrics[k][1]+' '+fmt(value)+'%',e.clientX,e.clientY)
};
$('metrics').onpointerleave=hideTip;
window.addEventListener('scroll',hideTip,{passive:true});
window.addEventListener('blur',hideTip);
$('proof').onclick=()=>detail('proof');
$('close').onclick=()=>$('modal').close();
$('modal').onclick=e=>{if(e.target===$('modal')&&e.clientX<$('modal').getBoundingClientRect().left||e.target===$('modal')&&e.clientX>$('modal').getBoundingClientRect().right)$('modal').close()};
$('rows').onclick=e=>{const r=e.target.closest('[data-row]');if(r)detail({id:+r.dataset.row})};
$('search').oninput=e=>{query=e.target.value.trim().toLocaleLowerCase('vi');limit=12;events(view)};
for(const b of $('filters').children)b.onclick=()=>{filter=b.dataset.level;limit=12;events(view)};
for(const b of $('interval').children)b.onclick=()=>{minutes=+b.dataset.window;render()};
$('more').onclick=()=>{limit+=20;events(view)};
function halt(){clearInterval(loop);loop=null}
function start(){
  halt();if(step===3)step=0;
  loop=setInterval(()=>{step++;if(step>=3)halt();render()},3500);
  render()
}
function resetFilters(){query='';filter='all';limit=12;$('search').value=''}
$('play').onclick=()=>{replay=feed;step=0;resetFilters();start()};
$('exitplay').onclick=()=>{halt();replay=null;resetFilters();render()};
$('toggle').onclick=()=>{if(loop){halt();render()}else start()};
stages.forEach((name,i)=>{
 const b=document.createElement('button');b.dataset.step=i;
 b.textContent=(i+1)+'. '+name;b.onclick=()=>{halt();step=i;render()};$('stages').append(b)
});
if(document.fullscreenEnabled){
 $('expand').hidden=false;
 $('expand').onclick=async()=>{
   try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
   catch{$('expand').title='Nhấn F11 để chuyển chế độ toàn màn hình'}
 };
 document.addEventListener('fullscreenchange',()=>{
   $('expand').innerHTML=icon(document.fullscreenElement?'shrink':'expand');
   $('expand').title=document.fullscreenElement?'Thoát toàn màn hình':'Toàn màn hình';
   $('expand').setAttribute('aria-label',$('expand').title)
 });
}
let busy=false;
async function pull(){
  if(busy||document.hidden)return;
  busy=true;
  const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),3500);
  try{
    const r=await fetch('/status.json',{cache:'no-store',signal:ctrl.signal});
    if(!r.ok)throw Error();
    const data=await r.json();
    if(data.session!==feed.session&&!replay){resetFilters();if($('modal').open)$('modal').close()}
    feed=data;broken=false;
  }catch{broken=true}
  finally{clearTimeout(timer);busy=false}
  if(!replay)render()
}
render();
if(connected){setInterval(pull,1000);document.addEventListener('visibilitychange',pull)}
