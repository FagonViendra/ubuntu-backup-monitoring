#!/usr/bin/env python3
"""Build the offline 3D walkthrough and replay a recorded Nginx incident."""
import argparse
import base64
import json
from pathlib import Path

import dashboard

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / "mo-phong"
SCENES = (
    "01-server", "02-backup", "03-timer", "04-checksum",
    "05-restore", "06-mirror", "07-storage",
)


def uri(path):
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/{path.suffix[1:]};base64,{encoded}"


def render():
    ui = dashboard.page(ROOT / "evidence" / "incident.log", gallery=True)
    library = [
        dict(name=name + ".gif", anim=uri(MEDIA / (name + ".gif")),
             still=uri(MEDIA / "anh-tinh" / (name + ".png")))
        for name in SCENES
    ]
    for pattern in ('<title>Giám sát sao lưu trên Ubuntu</title>', '</style>',
                    '<span id="mode"></span></header>', '</main>', '</html>'):
        if ui.count(pattern) != 1:
            raise ValueError(f"Dashboard template changed at {pattern!r}")
    gallery="""<section id="gallery">
<div class="split-demo">
  <div class="stage"><img id="scene" alt=""></div>
  <aside aria-live="polite">
    <div class="spread"><span class="label" id="count"></span><span id="slideRef"></span></div>
    <h1 id="subject"></h1>
    <p id="summary"></p>
    <div id="evidence"></div>
    <div class="actions"><button id="previous">Trước</button><button id="next">Tiếp theo</button><button id="try" hidden>Thử bản B</button></div>
    <div id="status3d"></div>
  </aside>
</div>
<div id="sequence" aria-label="Chọn mô phỏng"></div>
<div class="spread toolbar"><span>Chọn cảnh bằng phím mũi tên trái và phải.</span><div><button id="motion">Ảnh tĩnh</button><a id="download" download>Tải GIF</a></div></div>
</section>
"""
    style="""<style>
#menu,.actions,#sequence,.toolbar div{display:flex;gap:8px;align-items:center}
#menu{margin-left:auto}#menu button{font-size:15px}
#gallery{display:block}#gallery .label{color:var(--mint);font-weight:700;letter-spacing:1.2px;font-size:15px}
.split-demo{display:grid;grid-template-columns:57% 43%;align-items:center;gap:0;padding:12px 0 9px;min-height:410px}
#gallery h1{margin:15px 0 19px;letter-spacing:-1.5px;font-size:clamp(33px,3.4vw,50px);line-height:1.15}
#gallery p{font-size:clamp(18px,1.55vw,23px);line-height:1.5;color:#cadef4}
#gallery aside{padding:0 15px 0 27px}
.stage{height:clamp(410px,64vh,552px);display:flex;align-items:center;justify-content:center}
.stage img{width:100%;height:100%;object-fit:contain;display:block}
#sequence{justify-content:space-between;padding:11px 0;gap:5px;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
#sequence button{flex:1;font-size:15px;padding:10px 3px}
#sequence button[aria-pressed=true]{background:#153d47;color:#89fff2}
#evidence{margin:22px 0 26px;font-size:17px;color:var(--orange)}
#slideRef{color:var(--low);font-size:15px}
#gallery .actions button{padding:10px 22px;border:1px solid #3a506e;color:var(--white)}
#gallery #next{background:var(--mint);color:#081828;border-color:var(--mint)}
#gallery .actions{flex-wrap:wrap}#gallery #try{color:var(--orange);border-color:var(--orange)}
@media(max-width:1110px){#gallery .actions button{padding:8px 13px;font-size:15px}}
#gallery #next:hover,#menu button[aria-pressed=true]:hover{background:#a4fff4}
#status3d{font-size:14px;color:var(--low);margin-top:19px}
.toolbar{padding:13px 2px;font-size:14px;color:var(--low)}
.toolbar a{padding:7px 16px;color:var(--mint);text-decoration:none;font-weight:600;border:1px solid var(--line);border-radius:7px}
.toolbar a:focus-visible{outline:2px solid var(--orange)}
#logpane{display:block}
@media(max-width:870px){.split-demo{grid-template-columns:51% 49%}#gallery aside{padding:20px 3px 20px 16px}#sequence{flex-wrap:wrap}#sequence button{min-width:118px}#gallery #subject{font-size:31px}.split-demo .stage{height:350px}header{flex-wrap:wrap}}
@media(max-width:640px){header{gap:9px}header .logo{width:100%}#menu{margin-left:0;gap:3px}#menu button{font-size:13px;padding:9px 10px}.split-demo{display:block;padding:0}.split-demo .stage{height:clamp(205px,33vh,295px)}#gallery aside{padding:10px 5px 23px}#gallery #subject{font-size:30px;letter-spacing:-1px;margin:8px 0}#gallery p{font-size:17px}#evidence{margin:13px 0 19px;font-size:15px}#sequence button{min-width:84px;font-size:13px}#gallery #status3d{margin-top:15px}.toolbar>span{display:none}.toolbar{justify-content:center}}
@media(max-width:470px){#mode{display:none}.stage{height:235px}#menu{width:100%}#menu button{flex:1}}
</style>"""
    ui=ui.replace('<title>Giám sát sao lưu trên Ubuntu</title>','<title>Mô phỏng và nhật ký Nginx trên Ubuntu</title>').replace('</style>','</style>'+style,1)
    ui=ui.replace('<span id="mode"></span></header>','<div id="menu"><button id="galleryBtn" aria-pressed="true">Mô phỏng 3D</button><button id="logBtn" aria-pressed="false">Nhật ký Nginx</button></div><span id="mode"></span></header>'+gallery+'<div id="logpane" hidden>').replace('</main>','</div></main>')
    js=r"""<script>
(()=>{
const clips=__LIB__;
const content=[
 ['Máy chủ',1,'Khi bản mới nhất bị hỏng','Một quản trị viên sửa nhầm cấu hình rồi sao lưu. Nếu gói mới còn bị hỏng, phiên bản nào có thể giúp đưa website hoạt động trở lại?','Bài thử trên Ubuntu 24.04.4 LTS trong WSL 2.'],
 ['Sao lưu',3,'Một gói cho mỗi lần lưu','Bash kiểm tra khóa ghi và dung lượng còn trống. GNU tar cùng gzip tạo gói nén. Chỉ sau khi xác minh mã SHA-256, chương trình mới đưa gói vào kho.','Thư mục nguồn và kho có vai trò riêng.'],
 ['Lập lịch',5,'Hai lịch chạy độc lập','Lịch sao lưu chạy hằng ngày lúc 02:00. Lịch giám sát lấy mẫu lần đầu sau một phút rồi lặp lại khoảng năm phút một lần.','Khi kho bận, dịch vụ sao lưu chờ 30 giây trước khi thử lại.'],
 ['Mã băm',7,'Bản B thay đổi sau khi lưu','Nhóm thêm 7 byte vào B. Lệnh giám sát ghi CHECKSUM và trả mã 2. Lệnh khôi phục trả mã 3 trước khi tạo thư mục đích.','Nhấn “Thử bản B” để xem mốc từ chối trong nhật ký.'],
 ['Nginx',9,'Khôi phục từ bản A','Trang chủ đã trả HTTP 404. Kịch bản kiểm tra bản A, giải nén riêng rồi cho Nginx phục vụ từ thư mục đó. Phản hồi HTTP 200 có nội dung trùng bản gốc.','Trung vị 1,822 giây trong 5 lượt chạy tự động.'],
 ['Kho phụ',11,'Khi mất đường dẫn kho gốc','Nhóm nhập gói A từ kho phụ vào môi trường mới. Cả 5 tệp khớp bản tham chiếu. Hai thiết bị trong hình biểu diễn hai đầu lưu trữ.','Phép thử dùng hai hệ thống tệp trên cùng máy. /dev/shm chỉ lưu tạm.'],
 ['Phiên bản',15,'Vẫn cần xử lý bản B','Trang web dùng bản A nên đã hoạt động. Gói mới nhất trong kho vẫn hỏng. Cần xác minh dữ liệu, tìm nguyên nhân và tạo bản sao mới.','Xem hai trạng thái cùng lúc trong nhật ký Nginx.']
];
let current=0,still=matchMedia('(prefers-reduced-motion: reduce)').matches;
const view=$("scene");
function showScene(i){
 current=(i+clips.length)%clips.length;
 let [name,slideNum,title,body,observation]=content[current],c=clips[current];
 set("count","MÔ PHỎNG "+String(current+1).padStart(2,"0")+" / 07");
 set("slideRef","Slide "+slideNum);
 set("subject",title);set("summary",body);set("evidence",observation);
 set("motion",still?"Phát GIF":"Ảnh tĩnh");
 set("next",current===6?"Xem nhật ký":"Tiếp theo");$("try").hidden=!(current===3||current===4);set("try",current===3?"Thử bản B":"Xem bản A");
 set("status3d",current===3||current===4?"Nút màu cam mở bản ghi lần chạy trên Ubuntu.":"Chuyển động minh họa quy trình, không biểu diễn tốc độ thực.");
 $("download").href=c.anim;$("download").download=c.name;
 view.src=still?c.still:c.anim;view.alt=title;
 [...$("sequence").children].forEach((b,i)=>press(b,i===current));
}
function switchToLog(on,step=3){
 halt();$("gallery").hidden=on;$("logpane").hidden=!on;
 press($("galleryBtn"),!on);press($("logBtn"),on);
 if(on){view.removeAttribute('src');slide=step;filtered=false;draw()}else{set("mode","Ngoại tuyến");showScene(current)}
 window.scrollTo(0,0)
}
content.forEach(([n],i)=>{let b=el("button",n);b.onclick=()=>showScene(i);$("sequence").append(b)});
$("previous").onclick=()=>showScene(current-1);
$("next").onclick=()=>{if(current===6)switchToLog(true);else showScene(current+1)};
$("try").onclick=()=>switchToLog(true,current===3?2:3);
$("motion").onclick=()=>{still=!still;showScene(current)};
$("logBtn").onclick=()=>switchToLog(true);
$("galleryBtn").onclick=()=>switchToLog(false);
addEventListener("keydown",e=>{
 if(e.altKey||e.ctrlKey||e.metaKey)return;
 const dir=e.key==="ArrowLeft"?-1:e.key==="ArrowRight"?1:0;
 if(dir){e.preventDefault();if($("logpane").hidden)showScene(current+dir);else{
   halt();slide=(slide+dir+4)%4;draw()
 }}
 if(e.key==="Escape"&&!$("logpane").hidden)switchToLog(false)
});
switchToLog(location.hash==="#nginx");
})();
</script>"""
    ui=ui.replace('</html>',js.replace('__LIB__',json.dumps(library,separators=(',',':')))+'\n</html>')
    return ui


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=Path("Demo-Ubuntu-3D.html"),
                        help="Write a new standalone HTML file")
    args = parser.parse_args()
    html = render()
    try:
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(html)
    except FileExistsError:
        parser.error("Tệp đã tồn tại. Chọn đường dẫn mới bằng tùy chọn --output.")
    print("OK", args.output, len(SCENES), "GIF")


if __name__ == "__main__":
    main()
