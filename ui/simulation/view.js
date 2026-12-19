const $=id=>document.getElementById(id);
const demo=JSON.parse($('simulation-data').textContent);
const labels=['CPU','RAM','Ổ đĩa'];
const colors=['#1174d5','#7851d2','#078366'];
const icons=[
  'M5 5h14v14H5zm4 4h6v6H9zM8 2v3m4-3v3m4-3v3M8 19v3m4-3v3m4-3v3M2 8h3m-3 4h3m-3 4h3m14-8h3m-3 4h3m-3 4h3',
  'M2 6h20v11H2zM6 10v3m4-3v3m4-3v3m4-3v3M5 17v2m4-2v2m6-2v2m4-2v2',
  'M2 14l3-9h14l3 9v5H2zm0 0h20m-17 2.5h.1m3 0h.1'
];
const fmt=n=>n.toLocaleString('vi-VN',{maximumFractionDigits:1});
const chip=(text,tone)=>'<span class="chip '+tone+'">'+text+'</span>';
let selected=demo.initial, phase=0;

function graph(seq,index,color){
  const coords=seq.map((p,i)=>(i*300/(seq.length-1)).toFixed(2)+','+(104-p[index]));
  const target=104-demo.limits[index];
  const points=coords.join(' ');
  const id='shade'+index;
  return '<svg class="graph" viewBox="0 0 300 108" preserveAspectRatio="none" aria-hidden="true">'+
    '<defs><linearGradient id="'+id+'" x1="0" y1="0" x2="0" y2="1"><stop stop-color="'+color+'" stop-opacity=".22"/><stop offset="1" stop-color="'+color+'" stop-opacity=".015"/></linearGradient></defs>'+
    '<path d="M0 54H300 M0 104H300" stroke="#e7edf3" fill="none" stroke-dasharray="4 3"/>'+
    '<path d="M0 '+target+'H300" stroke="#da8b32" stroke-width="1.25" stroke-dasharray="5 4" vector-effect="non-scaling-stroke"/>'+
    '<polygon fill="url(#'+id+')" points="0,104 '+points+' 300,104"/>'+
    '<polyline points="'+points+'" fill="none" stroke="'+color+'" stroke-width="2.4" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round"/>'+
    '<circle cx="300" cy="'+(104-seq.at(-1)[index])+'" r="4.3" fill="'+color+'" stroke="white" stroke-width="1.5"/></svg>';
}

function card(seq,state,index){
  const value=state.metrics[index], limit=demo.limits[index];
  const tooHigh=value>=limit, critical=tooHigh&&phase===2;
  const color=!tooHigh?colors[index]:critical?'#d6384f':'#ce7512';
  const status=tooHigh?chip(critical?'Nguy cấp':'Cảnh báo',critical?'bad':'warn'):chip('Ổn định','ok');
  return '<section class="box card" style="--accent:'+color+';--tint:'+color+'14">'+
    '<div class="line"><div class="signal"><span class="symbol"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[index]+'"/></svg></span><b>'+labels[index]+'</b></div>'+status+'</div>'+
    '<div class="stats"><strong>'+value+'<span>%</span></strong><small>Ngưỡng ≥ '+limit+'%</small></div>'+
    graph(seq,index,color)+'<div class="scale"><span>0 giây</span><span>'+seq.length+' giây</span></div></section>';
}

function finding(state){
  const required=demo.source+demo.reserve;
  const warning=state.alerts.length>0;
  let title, message;
  if(state.blocked){
    title='Hết chỗ trống, chặn sao lưu';
    message='Ổ giả lập còn 0 MiB. Kiểm tra dung lượng trả về low_space (mã 1) trước khi tạo gói. Bản sao cũ vẫn được giữ.';
  }else if(warning){
    if(selected==='disk'||selected==='all'){
      title='Đã cảnh báo, ổ vẫn đủ chỗ';
      message='Ổ đĩa vượt ngưỡng '+demo.limits[2]+'%. Điều kiện tạo gói vẫn đạt vì còn hơn '+required+' MiB trống.';
    }else{
      const cpu=selected==='cpu';
      title=cpu?'CPU đang hoạt động ở mức cao':'RAM đang gần đầy';
      message=(cpu?'Tác vụ nén có thể mất nhiều thời gian hơn.':'Các tiến trình có thể thiếu bộ nhớ.')+' Cảnh báo '+(cpu?'CPU':'RAM')+' không tự chặn sao lưu.';
    }
  }else if(phase===3){
    title='Các chỉ số đã trở lại bình thường';
    message='Giám sát trở về mã 0. Ổ đĩa đủ chỗ để thử sao lưu lại. Đây là mốc phục hồi giả lập.';
  }else{
    title='Tài nguyên trong giới hạn';
    message='Chưa có cảnh báo. Hệ thống cần đủ chỗ cho dữ liệu nguồn và phần dung lượng dự phòng.';
  }
  $('finding').style.setProperty('--accent',!warning?'#08795c':phase===2?'#be2640':'#a45b09');
  $('headline').textContent=title;
  $('explanation').textContent=message;
  $('state').innerHTML='<code>'+(warning?'WARN':'OK')+' monitor · rc='+state.monitor+'</code>'+(warning?' · '+state.alerts.join(' / '):'');
  $('free').textContent=fmt(state.free)+' MiB';
  $('available').style.width=(100*state.free/demo.capacity)+'%';
  $('minimum').style.left=(100*required/demo.capacity)+'%';
  $('requirement').textContent='Cần '+required+' MiB gồm '+demo.source+' MiB nguồn và '+demo.reserve+' MiB dự phòng.';
}

function render(){
  const scenario=demo.scenarios[selected], state=scenario.steps[phase];
  const seq=scenario.points.slice(0,(phase+1)*demo.seconds);
  for(const b of $('choices').children)b.setAttribute('aria-pressed',b.dataset.name===selected);
  for(const b of $('phases').children)b.setAttribute('aria-current',Number(b.dataset.phase)===phase?'step':'false');
  $('back').disabled=phase===0;
  $('next').firstElementChild.textContent=phase===3?'Làm lại':'Tiếp theo';
  $('cards').innerHTML=labels.map((_,i)=>card(seq,state,i)).join('');
  finding(state);
  $('count').textContent=seq.length+' mẫu · 1 mẫu/giây giả lập';
  $('events').innerHTML=scenario.steps.slice(0,phase+1).reverse().map(s=>
    '<tr><td>'+s.step+'. '+demo.stages[s.step-1]+'</td><td>'+
    (s.monitor?chip('WARN · 2','warn'):chip('OK · 0','ok'))+
    '</td><td><code>'+(s.alerts.join(' · ')||'—')+'</code></td><td>'+
    (s.blocked?chip('Chặn · low_space · 1','bad'):'Đủ chỗ · '+fmt(s.free)+' MiB')+'</td></tr>'
  ).join('');
}

function move(i){
  phase=Math.max(0,Math.min(3,i));
  render();
}
function advance(){move((phase+1)%4)}
for(const [name,scenario] of Object.entries(demo.scenarios)){
  const b=document.createElement('button');
  b.textContent=scenario.name;b.dataset.name=name;
  b.onclick=e=>{selected=name;move(0);if(e.detail)b.blur()};
  $('choices').append(b);
}
demo.stages.forEach((title,i)=>{
  const b=document.createElement('button');
  b.innerHTML='<span>'+(i+1)+'</span>'+title;
  b.dataset.phase=i;
  b.onclick=e=>{move(i);if(e.detail)b.blur()};
  $('phases').append(b);
});
$('back').onclick=e=>{move(phase-1);if(e.detail)$('back').blur()};
$('next').onclick=advance;
if(document.fullscreenEnabled){
  $('expand').hidden=false;
  $('expand').onclick=async e=>{
    if(e.detail)$('expand').blur();
    try{
      if(document.fullscreenElement)await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    }catch{$('expand').title='Dùng phím F11 để mở toàn màn hình'}
  };
  document.addEventListener('fullscreenchange',()=>{
    $('expand').title=document.fullscreenElement?'Thoát toàn màn hình':'Toàn màn hình';
    $('expand').setAttribute('aria-label',$('expand').title);
  });
}
document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||e.isComposing)return;
  if(e.key==='Enter'&&e.repeat){e.preventDefault();return}
  if(e.key==='Enter'&&!e.target.closest('button')){e.preventDefault();advance()}
  if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
    e.preventDefault();if(!e.repeat)move(phase+(e.key==='ArrowRight'?1:-1));
  }
});
render();
