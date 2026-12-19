const $=id=>document.getElementById(id);
const paths={
  play:'M6 4.4Q6 3 7.4 3.8l12 7.2q1.4 1 0 2l-12 7.2Q6 21 6 19.6Z',
  pause:'M8 5v14m8-14v14',x:'M6 6l12 12M6 18 18 6',
  download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
  expand:'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5',shrink:'M9 4v5H4m16 0h-5V4m0 16v-5h5M4 15h5v5',
  external:'M14 4h6v6M20 4l-9 9m0-8H6a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-5',
  circle:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0',
  globe:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0M2.5 12h19m-9.5-9.5c-5.5 4-5.5 15 0 19 5.5-4 5.5-15 0-19',
  box:'M3 7l9-5 9 5v10l-9 5-9-5zm0 0 9 5 9-5M12 12v10M7.5 4.5l9 5',
  archive:'M3 4h18v5H3zM5 9v11h14V9m-9 4h4',
  check:'M5 12l4.5 4.5L19 7',up:'M12 20V4m-6 6 6-6 6 6',down:'M12 4v16m-6-6 6 6 6-6',
  warn:'M12 4L2 20h20L12 4zm0 6v4m0 3h.1',
  clock:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0M12 7v5l3 2',
  cpu:'M5 5h14v14H5zm4 4h6v6H9zM8 2v3m4-3v3m4-3v3M8 19v3m4-3v3m4-3v3M2 8h3m-3 4h3m-3 4h3m14-8h3m-3 4h3m-3 4h3',
  ram:'M2 6h20v11H2zM6 10v3m4-3v3m4-3v3m4-3v3M5 17v2m4-2v2m6-2v2m4-2v2',
  disk:'M2 14l3-9h14l3 9v5H2zm0 0h20m-17 2.5h.1m3 0h.1',
  shield:'M12 2q4 2.5 8 3v6q-.5 8-8 11-7.5-3-8-11V5q4-.5 8-3zm-4 10 3 3 5-6',
  arrow:'M4 12h16m-6-6 6 6-6 6',chevron:'M9 5l7 7-7 7',
  search:'M17.5 10.5a7 7 0 1 1-14 0 7 7 0 1 1 14 0M16 16l5 5',
  pulse:'M2 12h5l3-8 4 16 3-8h5',restore:'M3 4v6h6M3 10a9 9 0 1 1 2 8M12 7v5l3 2',
  bell:'M6 10a6 6 0 0 1 12 0c0 4 2 5 2 7H4c0-2 2-3 2-7m4 10q2 3 4 0',
  server:'M3 3h18v7H3zM3 14h18v7H3zM7 6.5h.1M7 17.5h.1',
  back:'M8 5l-6 7 6 7M2 12h19'
};
function icon(n){return '<svg aria-hidden="true" class="icon" viewBox="0 0 24 24"><path d="'+(paths[n]||paths.circle)+'"/></svg>'}
document.querySelectorAll('[data-i]').forEach(i=>i.outerHTML=icon(i.dataset.i));
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const put=(id,s)=>{if($(id).textContent!==String(s))$(id).textContent=s};
const html=(id,s)=>{if($(id).innerHTML!==s)$(id).innerHTML=s};
const pressed=(el,x)=>el.setAttribute('aria-pressed',String(x));
const fmtTime=new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',hourCycle:'h23',hour:'2-digit',minute:'2-digit',second:'2-digit'});
const fmtDate=new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',day:'2-digit',month:'2-digit',year:'numeric'});
const clock=t=>t?fmtTime.format(new Date(t)):'—';
const date=t=>t?fmtDate.format(new Date(t)):'';
const fmt=(n,k=2)=>n==null?'—':Number(n).toLocaleString('vi-VN',{maximumFractionDigits:k});
const sized=n=>n==null?'':n<1024?fmt(n)+' B':fmt(n/1024,1)+' KiB';
const dur=n=>n<1?'< 1 giây':n<60?Math.round(n)+' giây':Math.floor(n/60)+' phút '+Math.floor(n%60)+' giây';
const tasks={init:['Khởi tạo','server'],backup:['Sao lưu','archive'],monitor:['Giám sát','pulse'],http:['Nginx','globe'],verify:['Xác minh','shield'],restore:['Khôi phục','restore'],notice:['Thông báo','bell'],prune:['Xóa bản cũ','box'],mirror_push:['Chép kho','box'],mirror_pull:['Nhập kho','box']};
const stages=['Trang gốc','Mất trang','Chặn B','Phục hồi A'];
const milestones=l=>[l.findIndex(e=>e.task==='http'&&e.fields.stage==='initial'),l.findIndex(e=>e.task==='http'&&e.fields.stage==='missing'),l.findIndex(e=>e.task==='restore'&&e.fields.rc==='3'),l.findIndex(e=>e.task==='http'&&e.fields.stage==='restored')];
const webEvent=(log,stage)=>log.find(e=>e.task==='http'&&e.fields.stage===stage);
const badge=(text,cl,ic)=>'<span class="pill '+cl+'">'+(ic?icon(ic):'')+esc(text)+'</span>';
const httpLabel=n=>n===0?'Mất kết nối':n?'HTTP '+n:'Chưa đo';
const abc=(id,ids)=>{const j=ids.indexOf(id);return j===0?'Bản A':j===1?'Bản B':id||'Bản sao'};
function desc(e,ids){
  const f=e.fields, id=abc(f.id,ids);
  if(e.task==='http')return ({initial:'HTTP 200 · Trang gốc đang hoạt động.',missing:'HTTP 404 · Không tìm thấy index.html.',restored:'HTTP 200 · Trang đã được khôi phục.'})[f.stage]||e.detail;
  if(e.task==='init'&&f.files)return 'Đã tạo '+f.files+' tệp mẫu.';
  if(e.task==='backup'&&f.bytes)return id+' · Đã lưu '+fmt(f.bytes)+' byte.';
  if(e.task==='verify'&&e.level==='OK')return id+' khớp mã SHA-256.';
  if(e.task==='restore'&&f.rc==='3')return id+' sai mã băm, đã chặn trước khi giải nén.';
  if(e.task==='restore'&&f.name)return 'Đã khôi phục '+id.toLowerCase().replace(/ [ab]$/,m=>m.toUpperCase())+' vào recovered/'+f.name+'.';
  if(e.task==='monitor'&&f.cpu)return (f.alerts?f.alerts:'Trong ngưỡng')+' · CPU '+f.cpu+' · RAM '+f.ram+' · Ổ đĩa '+f.disk;
  if(e.task==='notice'&&f.mode)return (f.mode==='DRY_RUN'?'Ghi cục bộ, chưa gửi':'Đã gửi thông báo')+' · '+f.status;
  return e.detail;
}
let minutes=5, filter='all',query='',limit=12, replay=null,step=0,loop=null,broken=false;
let view, cacheKey='', items=[], chartData=[], heartbeat=[];
function dataForDisplay(){
  if(!replay)return feed;
  const log=replay.events, end=milestones(log)[step], next=log[end+1];
  const points=replay.points.filter(p=>p[0]<(next?Date.parse(next.time):Infinity)&&p[0]<=Date.parse(log[end].time)+1000);
  return {mode:'replay',events:log.slice(0,end+1),points,stamp:Date.parse(log[end].time),archives:[],stepped:replay.stepped};
}
function facts(v){
  const l=v.events||[], p=v.points||[], last=p.at(-1),manual=v.mode==='replay';
  const initial=webEvent(l,'initial'), final=webEvent(l,'restored'), web=l.findLast(e=>e.task==='http');
  const ids=l.filter(e=>e.task==='backup'&&e.level==='OK'&&e.fields.id).map(e=>e.fields.id);
  const archives=[0,1].map(i=>{
    const id=ids[i], a=v.archives[i], record=l.find(e=>e.task==='backup'&&id&&e.fields.id===id);
    const restored=l.find(e=>e.task==='restore'&&e.level==='OK'&&id&&e.fields.id===id);
    const blocked=l.find(e=>e.task==='restore'&&e.fields.rc==='3'&&id&&e.fields.id===id);
    const verified=l.findLast(e=>id&&e.fields.id===id&&(e.task==='monitor'||e.task==='verify'));
    let valid=a?a.valid:blocked?false:verified?!(verified.fields.alerts||'').includes('CHECKSUM')&&verified.level!=='ERROR':null;
    return {id,valid,record,restored,blocked,size:a?.size??(record?Number(record.fields.bytes):null),actual:a?.actual,expected:a?.expected};
  });
  const code=last&&!manual?last[1]:web?Number(web.fields.code):null;
  const now=v.stamp||Date.parse(l.at(-1)?.time);
  const points=p.filter(r=>r[0]>now-minutes*60000);
  const match=initial&&final&&/^[a-f0-9]{64}$/.test(initial.fields.sha256)?initial.fields.sha256===final.fields.sha256:null;
  return {v,l,last,initial,final,web,ids,archives,code,now,points,match,manual};
}
function tip(text,x,y){
  const a=$('tip');a.textContent=text;a.hidden=false;
  a.style.left=Math.max(6,Math.min(innerWidth-a.offsetWidth-6,x-a.offsetWidth/2))+'px';
  a.style.top=(y>a.offsetHeight+16?y-a.offsetHeight-12:y+18)+'px';
}
function hideTip(){ $('tip').hidden=true }
function batches(points,max){
  const n=Math.min(max,points.length);
  return Array.from({length:n},(_,i)=>points.slice(Math.floor(i*points.length/n),Math.floor((i+1)*points.length/n)));
}
function strip(num,s){
  const check=p=>num?p[num+5]:p[1]==null?null:p[1]===200;
  const list=s.points.length?s.points:s.l.filter(e=>e.task==='http'&&!num||(num&&e.fields.id===s.ids[num-1]&&e.fields.id&&(e.task==='monitor'||e.task==='verify'||(e.task==='restore'&&e.fields.rc==='3')))).map(e=>{
    const p=[Date.parse(e.time),Number(e.fields.code)];
    if(num)p[5+num]=e.level!=='ERROR'&&!(e.fields.alerts||'').includes('CHECKSUM');
    return p
  });
  const bars=batches(list,46), values=list.map(check).filter(x=>x!=null);
  heartbeat[num]=[];
  const html=bars.map((group,i)=>{
    const measured=group.filter(p=>check(p)!=null), faults=measured.filter(p=>!check(p));
    const mark=!measured.length?'':faults.length?'down':'up';
    let desc=clock(group[0][0])+(group.length>1?' – '+clock(group.at(-1)[0]):'');
    if(!measured.length)desc+='\nChưa có mẫu';
    else{
      const reading=num?faults.length?'SHA-256 không khớp':'SHA-256 hợp lệ':[...new Set(measured.map(p=>httpLabel(p[1])))].join(' / ');
      desc+='\n'+reading;
      if(measured.length>1)desc+='\n'+(measured.length-faults.length)+'/'+measured.length+' mẫu đạt';
      else if(!num&&measured[0][2]!=null)desc+=' · '+fmt(measured[0][2])+' ms'
    }
    heartbeat[num][i]=desc;
    return '<span class="beat '+mark+'" data-b="'+num+','+i+'"></span>'
  }).join('');
  const count=values.length, pass=values.filter(Boolean).length;
  const pct=count?fmt(100*pass/count,1)+'% '+(num?'khớp':'UP'):'Chưa có mẫu';
  const empty='<span class="beat"></span>'.repeat(46-bars.length);
  return '<div class="beats" aria-hidden="true">'+empty+html+'</div><div class="tail"><span>'+pct+'</span><span>'+(count?pass+'/'+count+' '+(s.points.length?'mẫu':'lần kiểm tra'):num?'Chờ sao lưu':'Chờ Nginx')+'</span></div>';
}
function updateCards(s){
  const code=s.code,up=code===200;
  const boxes=[['globe','Website Nginx',code==null?badge('Chờ đo','',null):badge(up?'UP':'DOWN',up?'ok':'bad',up?'up':'down'),httpLabel(code),s.last?.[2]!=null&&!s.manual?fmt(s.last[2])+' ms':s.web?clock(s.web.time):'']];
  s.archives.forEach((a,i)=>{
    const good=a.valid;
    const b=good==null?badge(!a.id?'Chưa tạo':'Chờ đo','',null):good?badge('Hợp lệ','ok','check'):badge('Sai SHA-256','bad','x');
    let h=!a.id?'Chưa có bản sao':a.blocked?'Đã chặn':a.restored?'Đã khôi phục':good===false?'Lỗi toàn vẹn':good===true?'Đã xác minh':'Chờ xác minh';
    boxes.push([i?'archive':'box',i?'Bản sao B':'Bản sao A',b,h,sized(a.size)])
  });
  boxes.forEach(([sym,name,tag,val,sub],index)=>{
    const btn=$('card'+index);
    btn.innerHTML='<div class="top"><div class="name"><span class="symbol">'+icon(sym)+'</span>'+name+'</div>'+tag+'</div><div class="val"><strong>'+val+'</strong><small>'+sub+'</small></div>'+strip(index,s);
  });
}
