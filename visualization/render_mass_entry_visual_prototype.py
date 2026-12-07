from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = [
    REPO_ROOT / "visualization" / "outputs" / "p0_p1_mass_entry_visual_prototype_v0.1.html",
    REPO_ROOT
    / "frontend"
    / "research-dashboard"
    / "src"
    / "content"
    / "assets"
    / "mass-entry-viewer.html",
]


HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>参数化质量体入湖可视化原型</title>
<style>
:root{--ink:#102a43;--muted:#627d98;--line:#d9e2ec;--paper:#f5f7fa;--lake:#1e88a8;--deep:#0d5f7a;--mass:#9a5b32;--accent:#d05a3a;--good:#168a5b}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:14px/1.5 "Microsoft YaHei","Noto Sans CJK SC",system-ui,sans-serif}.shell{max-width:1480px;margin:auto;padding:22px}.head{display:flex;justify-content:space-between;gap:18px;align-items:flex-start}.head h1{margin:0 0 5px;font-size:25px}.head p{margin:0;color:var(--muted)}.badge{padding:7px 12px;border-radius:999px;background:#fff1e8;color:#a84626;font-weight:800;white-space:nowrap}.controls{display:grid;grid-template-columns:auto 1fr repeat(4,minmax(120px,.38fr));gap:12px;align-items:end;margin:17px 0 13px;padding:14px 16px;background:white;border:1px solid var(--line);border-radius:14px;box-shadow:0 7px 22px #243b5310}.controls button{border:0;border-radius:9px;padding:10px 17px;background:var(--ink);color:white;font-weight:800;cursor:pointer}.control label{display:flex;justify-content:space-between;gap:8px;color:var(--muted);font-size:11px;font-weight:700}.control b{color:var(--ink)}input[type=range]{width:100%;accent-color:var(--accent)}.timeline{min-width:250px}.stagebar{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:12px}.stage{padding:9px 12px;border:1px solid var(--line);border-radius:10px;background:#eef3f7;color:var(--muted)}.stage strong{display:block;color:inherit}.stage.active{background:#fff0e6;border-color:#e89b75;color:#a84626}.stage.done{background:#e7f5ee;border-color:#86cbaa;color:var(--good)}.grid{display:grid;grid-template-columns:minmax(0,2.2fr) minmax(260px,.75fr);gap:13px}.panel{background:white;border:1px solid var(--line);border-radius:14px;box-shadow:0 7px 22px #243b530d;overflow:hidden}.panel h2{font-size:14px;margin:0;padding:12px 15px 8px}.scene-wrap{position:relative}.scene-wrap canvas{display:block;width:100%;height:510px}.legend{position:absolute;left:15px;bottom:14px;display:flex;gap:12px;flex-wrap:wrap;padding:7px 10px;background:#ffffffdd;border:1px solid var(--line);border-radius:8px;font-size:11px}.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}.metrics{display:grid;gap:10px;padding:12px}.metric{padding:13px;border:1px solid var(--line);border-radius:11px;background:#fbfcfd}.metric span{display:block;color:var(--muted);font-size:11px}.metric b{display:block;margin-top:2px;font-size:20px}.metric small{color:var(--muted)}.chart{margin:0 12px 12px;padding:10px;border:1px solid var(--line);border-radius:11px}.chart canvas{display:block;width:100%;height:170px}.note{margin-top:13px;padding:12px 15px;border:1px solid #efc2a8;background:#fff7f1;border-radius:12px;color:#824326}.note strong{display:block;margin-bottom:2px}.foot{color:var(--muted);font-size:11px;margin:10px 3px 0}@media(max-width:900px){.shell{padding:12px}.head{display:block}.badge{display:inline-block;margin-top:9px}.controls{grid-template-columns:auto 1fr}.control{grid-column:span 1}.grid{grid-template-columns:1fr}.scene-wrap canvas{height:430px}.stagebar{grid-template-columns:1fr 1fr}}@media(max-width:560px){.controls{grid-template-columns:1fr}.controls button,.timeline,.control{grid-column:1}.scene-wrap canvas{height:360px}}
</style>
</head>
<body>
<main class="shell">
  <header class="head"><div><h1>参数化质量体入湖：P0–P1运动学原型</h1><p>把“人为给定入湖边界”变成可播放的质量体轨迹、浸没过程与水体扰动代理。</p></div><span class="badge">可视化原型 · 非双向耦合CFD</span></header>
  <section class="controls" aria-label="原型参数">
    <button id="play" type="button">▶ 播放</button>
    <div class="control timeline"><label><span>时间</span><b id="time-label">−4.00 s</b></label><input id="time" type="range" min="-4" max="18" step="0.02" value="-4"></div>
    <div class="control"><label><span>质量体体积</span><b id="volume-label"></b></label><input id="volume" type="range" min="10000" max="200000" step="5000" value="50000"></div>
    <div class="control"><label><span>入湖速度</span><b id="speed-label"></b></label><input id="speed" type="range" min="5" max="40" step="1" value="18"></div>
    <div class="control"><label><span>入湖角度</span><b id="angle-label"></b></label><input id="angle" type="range" min="10" max="45" step="1" value="28"></div>
    <div class="control"><label><span>动量传递系数</span><b id="coupling-label"></b></label><input id="coupling" type="range" min="0.10" max="0.80" step="0.05" value="0.35"></div>
  </section>
  <section class="stagebar" aria-label="过程阶段">
    <div class="stage" data-stage="slide"><strong>P0</strong>沿坡运动</div><div class="stage" data-stage="impact"><strong>P0.5</strong>接触与浸没</div><div class="stage" data-stage="wave"><strong>P1</strong>扰动生成</div><div class="stage" data-stage="propagate"><strong>P2接口</strong>向SWE2D传递</div>
  </section>
  <section class="grid">
    <article class="panel"><h2>纵剖面动画</h2><div class="scene-wrap"><canvas id="scene"></canvas><div class="legend"><span><i class="dot" style="background:#9a5b32"></i>参数化质量体</span><span><i class="dot" style="background:#1e88a8"></i>湖水</span><span><i class="dot" style="background:#d05a3a"></i>动量方向</span><span><i class="dot" style="background:#168a5b"></i>传播波前</span></div></div></article>
    <aside class="panel"><h2>当前帧代理量</h2><div class="metrics">
      <div class="metric"><span>质量体中心速度</span><b id="metric-speed">—</b><small>预设运动学轨迹</small></div>
      <div class="metric"><span>浸没比例</span><b id="metric-submerged">—</b><small>几何代理</small></div>
      <div class="metric"><span>累计排开体积</span><b id="metric-volume">—</b><small>不是新增水量</small></div>
      <div class="metric"><span>动量传递代理</span><b id="metric-impulse">—</b><small>用于后续源项接口设计</small></div>
    </div><div class="chart"><canvas id="chart"></canvas></div></aside>
  </section>
  <div class="note"><strong>这一版能说明什么</strong>可以直观看到质量体何时、从哪里、以什么尺度进入湖中，以及一个参数化源项如何随时间激活。它尚未把动态床面或守恒源项写入SWE2D，因此不能用于定量预测涌浪高度。</div>
  <p class="foot">所有数值均为可调的合成演示参数；下一步若进入数值可信版本，需要增加动态占据体积、质量/动量守恒诊断和公开水槽实验校验。</p>
</main>
<script>
"use strict";
const $=id=>document.getElementById(id), scene=$("scene"), chart=$("chart"), play=$("play"), time=$("time");
const controls={volume:$("volume"),speed:$("speed"),angle:$("angle"),coupling:$("coupling")};
let playing=false, startClock=0, startT=-4, raf=0;
function values(){return{t:+time.value,V:+controls.volume.value,v:+controls.speed.value,a:+controls.angle.value*Math.PI/180,k:+controls.coupling.value}}
function fmt(n,d=0){return n.toLocaleString("zh-CN",{maximumFractionDigits:d,minimumFractionDigits:d})}
function size(c){const d=devicePixelRatio||1,r=c.getBoundingClientRect();c.width=Math.max(300,Math.round(r.width*d));c.height=Math.max(150,Math.round(r.height*d));const g=c.getContext("2d");g.setTransform(d,0,0,d,0,0);return{g,w:r.width,h:r.height}}
function state(p){
  const q=Math.max(0,p.t), submerged=p.t<0?0:1-Math.exp(-q/1.15), speed=p.t<0?p.v:p.v*Math.exp(-q/3.6);
  const displaced=p.V*submerged, rate=p.t<0?0:p.V/1.15*Math.exp(-q/1.15), impulse=p.k*1800*p.V*p.v*submerged/1e9;
  const amp=1.35*p.k*Math.pow(p.V/50000,.34)*Math.pow(p.v/18,1.15)*Math.sin(p.a)/Math.sin(28*Math.PI/180);
  return{submerged,speed,displaced,rate,impulse,amp};
}
function stage(t){return t<0?0:t<1.6?1:t<5?2:3}
function updateStages(t){const active=stage(t);document.querySelectorAll(".stage").forEach((el,i)=>{el.classList.toggle("active",i===active);el.classList.toggle("done",i<active)})}
function drawArrow(g,x1,y1,x2,y2,color){const a=Math.atan2(y2-y1,x2-x1);g.strokeStyle=color;g.fillStyle=color;g.lineWidth=3;g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.stroke();g.beginPath();g.moveTo(x2,y2);g.lineTo(x2-11*Math.cos(a-.45),y2-11*Math.sin(a-.45));g.lineTo(x2-11*Math.cos(a+.45),y2-11*Math.sin(a+.45));g.closePath();g.fill()}
function drawScene(p,s){const {g,w,h}=size(scene),sy=h*.43,lakeX=w*.48,impactX=w*.505;
  const grad=g.createLinearGradient(0,0,0,h);grad.addColorStop(0,"#dff3fb");grad.addColorStop(1,"#f8fbfd");g.fillStyle=grad;g.fillRect(0,0,w,h);
  g.fillStyle="#97a889";g.beginPath();g.moveTo(0,h*.13);g.lineTo(0,h*.91);g.lineTo(w*.64,h*.91);g.lineTo(lakeX,sy);g.closePath();g.fill();
  g.strokeStyle="#667c5c";g.lineWidth=3;g.beginPath();g.moveTo(0,h*.13);g.lineTo(lakeX,sy);g.stroke();
  const water=g.createLinearGradient(0,sy,0,h);water.addColorStop(0,"#55b7ceaa");water.addColorStop(1,"#0d5f7add");g.fillStyle=water;g.beginPath();g.moveTo(lakeX,sy);for(let x=lakeX;x<=w;x+=3){let dy=0;if(p.t>=0){const front=impactX+p.t*w*.024,dist=x-front,sig=Math.max(16,w*.025);dy=-s.amp*13*Math.exp(-(dist*dist)/(2*sig*sig))*Math.exp(-p.t/14);dy+=Math.sin((x-impactX)*.055-p.t*4)*s.amp*2.5*Math.exp(-Math.max(0,x-impactX)/(w*.34))}g.lineTo(x,sy+dy)}g.lineTo(w,h);g.lineTo(lakeX,h);g.closePath();g.fill();
  g.fillStyle="#786b5c";g.beginPath();g.moveTo(w*.89,h*.9);g.lineTo(w*.91,sy-h*.055);g.lineTo(w*.95,sy-h*.055);g.lineTo(w*.98,h*.9);g.closePath();g.fill();g.fillStyle="#4f453a";g.fillRect(w*.905,sy-h*.06,w*.055,7);
  let x,y,rot;if(p.t<0){const u=Math.max(0,Math.min(1,(p.t+4)/4));x=w*(.10+.405*u);y=h*(.19)+u*(sy-h*.19-8);rot=p.a*.72}else{const u=1-Math.exp(-p.t/3.2);x=impactX+w*.135*u;y=sy+h*.205*u;rot=p.a*.72*(1-u)+.12}
  const r=Math.pow(p.V/50000,1/3),rx=Math.max(23,w*.045*r),ry=Math.max(14,h*.037*r);g.save();g.translate(x,y);g.rotate(rot);g.fillStyle="#9a5b32";g.strokeStyle="#633719";g.lineWidth=2;g.beginPath();g.ellipse(0,0,rx,ry,0,0,Math.PI*2);g.fill();g.stroke();for(let i=0;i<18;i++){const u=Math.sin(i*91.31)*.5+.5,v=Math.sin(i*37.17+2)*.5+.5,px=(u*2-1)*rx*.78,py=(v*2-1)*ry*.70;g.fillStyle=i%3?"#b8794b":"#714222";g.beginPath();g.arc(px,py,2.2+(i%3),0,Math.PI*2);g.fill()}g.restore();
  if(p.t>-0.2&&p.t<3.2){for(let i=0;i<24;i++){const age=p.t+Math.sin(i*7.7)*.14,dir=(i/23-.5)*2.4,px=impactX+Math.sin(dir)*age*w*.025,py=sy-Math.max(0,Math.cos(dir)*age*h*.12-age*age*h*.035);g.fillStyle="#d8f5ff";g.beginPath();g.arc(px,py,2+(i%3),0,Math.PI*2);g.fill()}}
  if(p.t<2.8){const len=35+Math.min(1,p.v/30)*28;drawArrow(g,x-rx*.2,y-ry*.8,x+Math.cos(rot)*len,y+Math.sin(rot)*len,"#d05a3a")}
  if(p.t>=0){const front=Math.min(w*.89,impactX+p.t*w*.024);g.strokeStyle="#168a5b";g.setLineDash([6,5]);g.lineWidth=2;g.beginPath();g.moveTo(front,sy-30);g.lineTo(front,sy+55);g.stroke();g.setLineDash([]);g.fillStyle="#168a5b";g.font="700 11px sans-serif";g.fillText("传播波前",Math.min(front+6,w-72),sy+50)}
  g.fillStyle="#102a43";g.font="700 12px sans-serif";g.fillText(`t = ${p.t.toFixed(2)} s`,14,22);g.fillStyle="#627d98";g.font="11px sans-serif";g.fillText("岸坡",20,h*.34);g.fillText("湖面",lakeX+12,sy-10);g.fillText("冰碛坝",w*.89,sy-h*.08);
}
function drawChart(p){const {g,w,h}=size(chart),pad={l:36,r:10,t:20,b:24},x=t=>pad.l+(t+4)/22*(w-pad.l-pad.r),base=h-pad.b;g.clearRect(0,0,w,h);g.strokeStyle="#d9e2ec";g.beginPath();g.moveTo(pad.l,pad.t);g.lineTo(pad.l,base);g.lineTo(w-pad.r,base);g.stroke();
  const curves=[{color:"#1e88a8",label:"浸没比例",fn:t=>t<0?0:1-Math.exp(-t/1.15)},{color:"#d05a3a",label:"源项强度",fn:t=>t<0?0:Math.exp(-t/1.15)}];curves.forEach((c,j)=>{g.strokeStyle=c.color;g.lineWidth=2;g.beginPath();for(let i=0;i<=180;i++){const t=-4+i/180*22,v=c.fn(t),xx=x(t),yy=base-v*(base-pad.t-8);i?g.lineTo(xx,yy):g.moveTo(xx,yy)}g.stroke();g.fillStyle=c.color;g.font="11px sans-serif";g.fillText(c.label,pad.l+j*84,12)});g.strokeStyle="#334e68";g.beginPath();g.moveTo(x(p.t),pad.t);g.lineTo(x(p.t),base);g.stroke();g.fillStyle="#627d98";g.fillText("−4 s",pad.l,base+17);g.fillText("18 s",w-pad.r-24,base+17)}
function render(){const p=values(),s=state(p);$("time-label").textContent=`${p.t<0?"−":""}${Math.abs(p.t).toFixed(2)} s`;$("volume-label").textContent=`${fmt(p.V)} m³`;$("speed-label").textContent=`${p.v} m/s`;$("angle-label").textContent=`${Math.round(p.a*180/Math.PI)}°`;$("coupling-label").textContent=p.k.toFixed(2);$("metric-speed").textContent=`${s.speed.toFixed(2)} m/s`;$("metric-submerged").textContent=`${(s.submerged*100).toFixed(1)}%`;$("metric-volume").textContent=`${fmt(s.displaced)} m³`;$("metric-impulse").textContent=`${s.impulse.toFixed(2)} GN·s`;updateStages(p.t);drawScene(p,s);drawChart(p)}
function tick(now){if(!playing)return;const elapsed=(now-startClock)/1000*4.2;let t=startT+elapsed;if(t>18){t=-4;startT=-4;startClock=now}time.value=t;render();raf=requestAnimationFrame(tick)}
play.addEventListener("click",()=>{playing=!playing;play.textContent=playing?"❚❚ 暂停":"▶ 播放";if(playing){startT=+time.value;startClock=performance.now();raf=requestAnimationFrame(tick)}else cancelAnimationFrame(raf)});time.addEventListener("input",()=>{if(playing){startT=+time.value;startClock=performance.now()}render()});Object.values(controls).forEach(el=>el.addEventListener("input",render));window.addEventListener("resize",render);render();
</script>
</body>
</html>
"""


def main() -> int:
    for output in OUTPUTS:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(HTML, encoding="utf-8")
        print(f"Wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
