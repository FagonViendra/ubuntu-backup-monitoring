const metrics=[['cpu','CPU','#1474d9'],['ram','RAM','#7957d9'],['disk','Ổ đĩa','#049b80']];
function resourcePanel(s){
  const list=s.points.length?s.points:s.l.filter(e=>e.task==='monitor'&&e.fields.cpu).map(e=>[Date.parse(e.time),null,null,...['cpu','ram','disk'].map(k=>parseFloat(e.fields[k]))]);
  put('counter',list.length?list.length+' mẫu · '+(s.points.length?'mỗi giây':'nhật ký'):'Chờ mẫu đầu tiên');
  chartData=metrics.map((m,i)=>list.filter(p=>Number.isFinite(p[i+3])).map(p=>[p[0],p[i+3]]));
  $('metrics').innerHTML=metrics.map(([sym,label,color],i)=>{
    const pts=chartData[i],vals=pts.map(p=>p[1]);
    const max=Math.max(0,...vals),min= Math.min(max,...vals);
    const range=Math.max(1,(max-min)*1.22);
    const low=Math.max(0,min-(range-max+min)*.45);
    let graph='<span class="no-data">Chưa có dữ liệu</span>';
    if(pts.length){
      const coords=pts.map((p,j)=>[pts.length===1?140:(p[0]-pts[0][0])*280/Math.max(1,pts.at(-1)[0]-pts[0][0]),49-43*(p[1]-low)/range]);
      let line=coords.map(([x,y])=>x.toFixed(1)+','+y.toFixed(1)).join(' ');
      const id='fill'+i;
      graph='<svg viewBox="0 0 280 56" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+color+'" stop-opacity=".23"/><stop offset="1" stop-color="'+color+'" stop-opacity=".02"/></linearGradient></defs><path d="M0 13H280 M0 32H280 M0 51H280" stroke="#e7edf3" stroke-dasharray="3 4"/>';
      if(pts.length>=2)graph+='<polygon fill="url(#'+id+')" points="0,56 '+line+' 280,56"/><polyline points="'+line+'" stroke="'+color+'" stroke-linejoin="round" vector-effect="non-scaling-stroke" stroke-width="2" fill="none"/>';
      if(!s.points.length||pts.length<3)graph+=coords.map(([x,y])=>'<circle r="4" cx="'+x+'" cy="'+y+'" fill="'+color+'"/>').join('');
      graph+='</svg>';
    }
    return '<div class="measure" style="--accent:'+color+'"><div class="metric-name">'+icon(sym)+label+'</div><b>'+fmt(vals.at(-1))+'<span class="unit">%</span></b><div data-chart="'+i+'" class="graph">'+graph+'</div></div>'
  }).join('');
}
function recovery(s){
  const steps=milestones(s.l).map(i=>s.l[i]);
  const missing=steps[1], restored=steps.at(-1);
  const sec=missing?Math.max(0,((restored?Date.parse(restored.time):s.now)-Date.parse(missing.time))/1000):null;
  const txt=sec==null?'Chưa có sự cố':(restored?'':'Đang lỗi · ')+dur(sec)+(s.v.stepped?'¹':'');
  html('elapsed',icon('clock')+txt);
  $('elapsed').title='Khoảng từ HTTP 404 đến HTTP 200 trong nhật ký, bao gồm thời gian chờ Enter nếu có.';
  $('track').innerHTML=steps.map((row,i)=>{
    const label=['200 OK','404','Chặn B','200 OK'][i];
    const status=!row?'':(i===0||i===3?'up':'down');
    return '<div class="milestone"><span class="pinicon '+status+'">'+(row?icon(['check','x','shield','check'][i]):i+1)+'</span><b>'+(row?label:stages[i])+'</b><time>'+clock(row?.time)+'</time></div>'
  }).join('');
  const m=s.match, proof=$('match');
  proof.className=m===true?'good':m===false?'wrong':'';
  proof.innerHTML=icon(m===false?'warn':'shield')+(m==null?'Chờ khôi phục':m?'Nội dung trùng khớp':'Nội dung khác bản gốc');
  $('proof').disabled=!s.initial;
}
function events(s,force=false){
  const key=JSON.stringify([s.l,filter,query,limit]);
  if(cacheKey===key&&!force)return;
  cacheKey=key;
  items=s.l.map((row,j)=>({row,j,name:tasks[row.task]?.[0]||row.task,line:desc(row,s.ids)})).reverse();
  const selected=items.filter(({row,name,line})=>(filter==='all'||row.level===filter)&&(!query||[row.time,clock(row.time),row.task,name,line,row.level,row.detail].join(' ').toLocaleLowerCase('vi').includes(query)));
  put('qty',selected.length);
  for(const b of $('filters').children)pressed(b,b.dataset.level===filter);
  $('rows').innerHTML=selected.slice(0,limit).map(({row,j,name,line})=>{
    const [title,cl]=({ERROR:['Lỗi','bad'],WARN:['Cảnh báo','warn'],OK:['Thành công','ok']})[row.level]||[row.level,''];
    return '<tr data-row="'+j+'"><td title="'+esc(date(row.time))+'">'+clock(row.time)+'</td><td>'+icon(tasks[row.task]?.[1]||'circle')+'<button aria-label="'+esc(name+' '+clock(row.time)+' · Chi tiết')+'">'+esc(name)+'</button></td><td>'+badge(title,cl)+'</td><td>'+esc(line)+'</td><td>'+icon('chevron')+'</td></tr>';
  }).join('');
  $('empty').hidden=!!selected.length;
  put('empty',s.l.length?'Không tìm thấy sự kiện phù hợp.':'Đang chờ sự kiện của phiên demo.');
  $('more').hidden=selected.length<=limit;
  put('more','Xem thêm '+Math.min(20,Math.max(0,selected.length-limit))+' sự kiện')
}
function detail(which){
  const s=view;
  const row=(label,value)=>'<label>'+esc(label)+'</label><code>'+esc(value||'—')+'</code>';
  let title='',content='';
  if(which==='proof'||which===0){
    title='Đối chiếu SHA-256 của trang web';
    const initial=s.initial?.fields.sha256, final=s.final?.fields.sha256;
    content=badge(s.match==null?'Chưa đủ hai mốc':s.match?'Hai mã băm trùng nhau':'Hai mã băm khác nhau',s.match==null?'':s.match?'ok':'bad');
    content+=row('HTTP 200 · Trang gốc',initial)+row('HTTP 200 · Trang khôi phục',final);
    if(s.v.sha)content+=row('Lần đo lúc '+clock(s.now),s.v.sha);
    if(s.v.port)content+='<p>GET /index.html · '+esc(httpLabel(s.code))+' · '+(s.last?.[2]==null?'Không có phản hồi':fmt(s.last[2])+' ms')+'</p>';
    if(s.final)content+='<p>Thời gian từ 404 đến 200 tính theo nhật ký, bao gồm cả thời gian chờ Enter khi trình diễn từng bước.</p>';
  }else if(which===1||which===2){
    const a=s.archives[which-1];
    title='Bản sao '+(which===1?'A':'B');
    if(a.id){
      content=badge(a.valid===true?'Khớp SHA-256':a.valid===false?'Sai SHA-256':'Chưa xác nhận',a.valid==null?'':a.valid?'ok':'bad');
      content+=row('Mã bản sao',a.id);
      content+='<p>Đã lưu '+fmt(a.record.fields.bytes)+' byte lúc '+clock(a.record.time)+'.'+(a.actual?' Kích thước khi đo là '+fmt(a.size)+' byte.':'')+'</p>';
      if(a.expected)content+=row('SHA-256 đã lưu',a.expected)+row('SHA-256 đo lại từ data.tar.gz',a.actual);
      if(a.blocked)content+='<p>Chặn trước khi giải nén. Lệnh khôi phục trả mã 3.</p>';
      if(a.restored)content+='<p>Khôi phục vào recovered/'+esc(a.restored.fields.name)+'.</p>';
    }else content='<p>Chưa có bản sao này trong nhật ký của phiên.</p>';
  }else{
    const e=s.l[which.id];
    if(!e)return;
    title=tasks[e.task]?.[0]||e.task;
    content='<p>'+esc(date(e.time)+' · '+clock(e.time)+' UTC+7')+'</p><p>'+esc(desc(e,s.ids))+'</p>'+row('Nhật ký gốc (UTC)',[e.time,e.level,e.task,e.detail].join(' '));
  }
  put('modalTitle',title);
  $('details').innerHTML=content;
  hideTip();
  $('modal').showModal()
}
function lesson(p){
  const sim=p?.simulation;
  $('lesson').hidden=!p;
  put('resourcesTitle',sim?'Ubuntu · Số đo thật':'Tài nguyên Ubuntu');
  if(!p)return;
  $('lesson').classList.toggle('synthetic',!!sim);
  put('lessonKind','Bước '+p.number+'/'+p.total+' · '+(sim?'MÔ PHỎNG':'NGINX THẬT'));
  put('lessonTitle',p.title);
  $('scenarioInfo').hidden=!sim;
  if(!sim)return;
  const boxes=sim.metrics.map((v,i)=>
    '<strong class="'+(v>=sim.limits[i]?'hot':'')+'">'+metrics[i][1]+' '+fmt(v)+'%</strong>');
  boxes.push('<strong>Còn '+fmt(sim.free)+' MiB</strong>');
  boxes.push('<code>monitor='+fmt(sim.monitor)+(sim.alerts.length?' · '+esc(sim.alerts.join(' ')):'')+'</code>');
  if(sim.blocked)boxes.push('<code class="hot">low_space · rc=1</code>');
  html('scenarioValues',boxes.join(''));
  put('scenarioNote',sim.message);
}
function render(){
  const v=dataForDisplay(),s=view=facts(v);
  const recording=!connected||v.mode==='log', lost=broken&&connected&&!replay;
  const mode=lost?'Mất kết nối':replay?'Phát lại':recording?'Bản ghi':({live:'Trực tiếp',ended:'Đã kết thúc',waiting:'Chờ phiên',paused:'Tạm dừng'})[v.mode];
  put('mode',mode);
  $('mode').className='state '+(mode==='Trực tiếp'?'live':lost?'error':'');
  put('now',clock(s.now));put('date',date(s.now));
  put('sourceName',replay?'Mốc '+(step+1)+'/4':v.mode==='waiting'?'Theo dõi phiên Nginx mới':v.stepped?'Phiên từng bước':v.mode==='log'?'Nhật ký Ubuntu':'Nginx');
  const host='127.0.0.1:'+v.port;
  $('address').hidden=!(connected&&!replay&&v.port&&v.mode==='live'&&!lost);
  if(!$('address').hidden){
    put('host',host);
    $('address').href='http://'+host+'/index.html'
  }
  const message=lost?'Mất kết nối với bộ đo. Đang giữ các giá trị gần nhất.':
    recording||replay?'':({ended:'Phiên Nginx đã dừng. Bảng đang giữ kết quả cuối và sẽ tự nhận phiên tiếp theo.',waiting:'Chưa có phiên Nginx. Chạy bash web-demo.sh --step trong thư mục dự án để bắt đầu.',paused:'Tạm ngừng lấy mẫu. Đang giữ các giá trị gần nhất.'})[v.mode]||'';
  $('alert').hidden=!message;put('alert',message);
  $('play').hidden=!!replay||!milestones(v.events).every((n,i,a)=>n>=0&&(!i||a[i-1]<n));
  $('save').hidden=!connected||v.mode==='waiting'||!!replay||lost;
  $('interval').hidden=!v.points.length||!!replay;
  for(const b of $('interval').children)pressed(b,+b.dataset.window===minutes);
  $('playbar').hidden=!replay;
  if(replay){
    for(const b of $('stages').children)pressed(b,+b.dataset.step===step);
    $('toggle').innerHTML=icon(loop?'pause':'play');
    $('toggle').title=loop?'Tạm dừng':'Tiếp tục';
    $('toggle').setAttribute('aria-label',$('toggle').title);
  }
  lesson(v.presentation);updateCards(s);resourcePanel(s);recovery(s);events(s);
  const first=s.points.at(0)?.[0]||s.l[0]?.time;
  put('last',first?clock(first)+' – '+clock(s.now)+' · UTC+7':'UTC+7');
  put('foot',(s.v.stepped&&webEvent(s.l,'missing')?'¹ Tính cả thời gian chờ Enter. ':'')+(s.points.length?'Đỏ khi có mẫu lỗi, xám khi chưa đo.':'Các vạch thể hiện những lần kiểm tra được ghi trong nhật ký.'));
}
