"use strict";
// The data-space tick plan matches research_plot/axis_views.py. Both limits
// are ordered for geometry and sorted only to enumerate visible tick values.
function axisPlan(c){
 const fail=msg=>{throw new Error(msg)};
 const num=v=>Number.isFinite(v)&&Math.abs(v)<=1e150;
 if(!c||!Array.isArray(c.limits)||c.limits.length!==2||!c.limits.every(num)||c.limits[0]===c.limits[1])
  fail("起点和终点应为不同的数值");
 const lo=Math.min(...c.limits),hi=Math.max(...c.limits),log=c.scale==="log";
 if(hi-lo<=1e-15*Math.max(Math.abs(hi),Math.abs(lo))||hi-lo<1e-150)fail("显示范围过窄，请拉开起点和终点");
 if(log&&(lo<1e-150||Math.log10(hi)===Math.log10(lo)))fail("对数轴起点和终点必须为正，且不能过近");
 if(!["linear","log"].includes(c.scale)||!["auto","step","list"].includes(c.mode)||
    typeof c.visible!=="boolean"||typeof c.grid!=="boolean"||!Array.isArray(c.ticks)||
    c.ticks.length>100||!c.ticks.every(num))fail("请核对坐标设置，主刻度最多 100 个");
 if(!num(c.step)||c.step<=0||!num(c.anchor))fail("间隔必须大于 0，基准位置应为数值");
 if(!Number.isInteger(c.minor)||c.minor<0||c.minor>9)fail("次刻度数应为 0 至 9 的整数");
 if(c.decimals!==null&&(!Number.isInteger(c.decimals)||c.decimals<0||c.decimals>10))fail("小数位应为 0 至 10 的整数，留空为自动");
 const major=[],minor=[];
 let step;
 if(c.mode==="list"){
  if(!c.ticks.length||c.ticks.some(v=>v<lo||v>hi))fail("请输入范围内的刻度位置，用逗号分隔");
  major.push(...c.ticks.slice().sort((a,b)=>a-b));
 }else if(log&&(c.mode==="step"||Math.log10(hi/lo)>=1.5)){
  const start=Math.log10(lo),stop=Math.log10(hi);
  const stride=c.mode==="step"?c.step:Math.max(1,Math.ceil((stop-start)/6));
  if(!Number.isInteger(stride)||stride>300)fail("对数间隔请填整数，如 1 表示每十倍");
  for(let e=Math.ceil(start-1e-12);e<=Math.floor(stop+1e-12);e+=stride)major.push(10**e);
 }else{
  let anchor=0;
  if(c.mode==="step"){step=c.step;anchor=c.anchor}
  else{
   const span=(hi-lo)/5;
   if(span<1e-150)fail("坐标范围过窄");
   const unit=10**Math.floor(Math.log10(span));
   step=[1,1.5,2,2.5,3,4,5,6,8,10].find(t=>t*unit>=span*(1-1e-12))*unit;
  }
  const first=(lo-anchor)/step,last=(hi-anchor)/step;
  if(Math.max(Math.abs(first),Math.abs(last))>=1e14||last-first>100)fail("刻度过密或基准过远，请增大间隔或调整基准");
  for(let i=Math.ceil(first-1e-10);i<=Math.floor(last+1e-10);i++){
   const value=anchor+i*step;
   major.push(Math.abs(value)<=Math.abs(anchor)*Number.EPSILON*2?0:+value.toPrecision(15));
  }
 }
 if(!major.length||major.length>100||new Set(major).size!==major.length||(log&&major[0]<=0))
  fail("范围内应有 1 至 100 个不同的主刻度");
 if(c.minor&&log&&Math.log10(hi/lo)<=12){
  for(let e=Math.floor(Math.log10(lo));e<=Math.floor(Math.log10(hi));e++)
   for(let i=2;i<10;i++){
    const v=i*10**e;
    if(v>=lo&&v<=hi&&!major.some(a=>Math.abs(a-v)<v*1e-10))minor.push(v);
   }
 }else if(c.minor&&!log){
  const pts=c.mode==="list"?major:[major[0]-step,...major,major.at(-1)+step];
  for(let j=1;j<pts.length;j++)for(let i=1;i<=c.minor;i++){
   const v=pts[j-1]+(pts[j]-pts[j-1])*i/(c.minor+1);
   if(v>=lo&&v<=hi)minor.push(v);
  }
 }
 const labels=major.map(v=>{
  let text=c.decimals===null?String(+v.toPrecision(12)):v.toFixed(c.decimals);
  if(c.decimals===null&&(Math.abs(v)>=1e12||v&&Math.abs(v)<1e-4))
   text=(+v.toPrecision(12)).toExponential().replace(/e([+-])(\d)$/,"e$10$2");
  return text.replaceAll("-","−");
 });
 if(new Set(labels).size<labels.length)fail("刻度文字重复，请增加小数位或改为自动");
 return {major,minor,labels};
}

function initAxisEditor(){
 const bar=data.format.kind==="bar";
 let side=bar?"y":"x",loaded="",dirty=false;
 const key=(i=currentPanel,k=side)=>i+"."+k;
 const viewOf=(i,k,views=state.views)=>views[key(i,k)]||data.panels[i-1][k];
 const notice=msg=>{$("axNotice").hidden=!msg;$("axNotice").textContent=msg||""};
 const read=id=>$(id).value===""?NaN:$(id).valueAsNumber;
 function readForm(){
  const scale=$("axScale").value,mode=$("axMode").value,log=scale==="log";
  return {limits:[read("axFrom"),read("axTo")],scale,mode,step:mode==="step"?read("axStep"):1,
   anchor:!log&&mode==="step"?read("axAnchor"):0,minor:log?Number($("axLogMinor").checked):read("axMinor"),
   ticks:mode==="list"?$("axList").value.trim().split(/[\s,，、;；]+/).filter(Boolean).map(Number):[],
   visible:$("axVisible").checked,grid:$("axGrid").checked,decimals:$("axDigits").value===""?null:read("axDigits")};
 }
 function extent(i,k,log){
  let lo=bar&&k==="y"?0:Infinity,hi=bar&&k==="y"?0:-Infinity;
  for(const curve of data.panels[i-1].curves)for(const r of curve.rows){
   if(!r)continue;
   const d=k==="x"?0:r[2]||0,v=k==="x"?r[0]:r[1];
   lo=Math.min(lo,v-d);hi=Math.max(hi,v+d);
  }
  if(log&&lo<=0)throw Error("子图 "+tag(i)+" 有非正值或误差棒跨零，无法取对数");
  if(log){lo=Math.log10(lo);hi=Math.log10(hi)}
  const pad=hi===lo?(log?.5:Math.abs(lo)*.1||1):(hi-lo)*base.margin;
  return log?[10**(lo-pad),10**(hi+pad)]:[lo-pad,hi+pad];
 }
 function validate(views){
  if(!views||typeof views!=="object"||Array.isArray(views))throw Error("坐标配置无效");
  for(const [name,c] of Object.entries(views)){
   const m=/^([1-9]\d?)\.([xy])$/.exec(name);
   if(!m||+m[1]>scenes.length||bar&&(m[2]==="x"||c.scale==="log"))throw Error("坐标类型与图形不匹配");
   if(c.scale==="log")extent(+m[1],m[2],true);
   axisPlan(c);
  }
 }
 function preview(){
  const log=$("axScale").value==="log",mode=$("axMode").value;
  $("stepRow").hidden=mode!=="step";$("listRow").hidden=mode!=="list";
  $("anchorRow").hidden=mode!=="step"||log;
  $("logMinorRow").hidden=!log;$("minorRow").hidden=log;
  $("stepLabel").textContent=log?"量级间隔":"间隔";
  $("axApply").textContent=dirty?"应用修改":"应用";
  try{
   const v=readForm();
   if(log)extent(currentPanel,side,true);
   const plan=axisPlan(v);
   $("tickPreview").textContent=v.visible?(plan.labels.length>7?
    plan.labels.slice(0,5).join("  ·  ")+"  …  "+plan.labels.at(-1):plan.labels.join("  ·  ")):"刻度已隐藏";
   if(dirty)notice("");
  }catch(e){$("tickPreview").textContent="";notice(e.message)}
 }
 function syncForm(force=false){
  const cfg=viewOf(currentPanel,side),signature=key()+JSON.stringify(cfg);
  if(!force&&loaded===signature)return;
  loaded=signature;dirty=false;notice("");
  $("axisX").disabled=bar;$("axScale").disabled=bar;
  $("axisX").setAttribute("aria-pressed",String(side==="x"));$("axisY").setAttribute("aria-pressed",String(side==="y"));
  $("axAll").hidden=!multi;$("axAll").textContent="应用到所有"+(side==="x"?"横":"纵")+"轴";
  $("axScale").value=cfg.scale;$("axMode").value=cfg.mode;
  $("axFrom").value=cfg.limits[0];$("axTo").value=cfg.limits[1];
  $("axAnchor").value=cfg.anchor;$("axStep").value=cfg.step;$("axDigits").value=cfg.decimals??"";
  $("axList").value=cfg.ticks.join(", ");$("axMinor").value=cfg.minor;$("axLogMinor").checked=!!cfg.minor;
  $("axVisible").checked=cfg.visible;$("axGrid").checked=cfg.grid;
  preview();
 }
 function apply(every=false,restore=false){
  const next=copy(state.views);
  try{
   if(restore)delete next[key()];
   else{
    const cfg=readForm();
    for(let i=1;i<=scenes.length;i++)if(every||i===currentPanel)next[key(i)]=copy(cfg);
   }
   validate(next);
  }catch(e){notice(e.message);status("坐标尚未更新",true);return false}
  state.views=next;syncForm(true);paint();commit();
  if(restore)status("已恢复原轴");
  return true;
 }
 const ready=()=>!dirty||apply();
 function activate(k){
  if(!ready())return;
  side=bar?"y":k;syncForm(true);
 }
 $("axisX").onclick=()=>activate("x");$("axisY").onclick=()=>activate("y");
 $("axApply").onclick=()=>apply();$("axAll").onclick=()=>apply(true);$("axRestore").onclick=()=>apply(false,true);
 function fitAxis(){
  const lim=extent(currentPanel,side,$("axScale").value==="log");
  if(read("axFrom")>read("axTo"))lim.reverse();
  $("axFrom").value=+lim[0].toPrecision(12);$("axTo").value=+lim[1].toPrecision(12);
 }
 $("axFit").onclick=()=>{
  try{fitAxis();dirty=true;preview()}catch(e){notice(e.message)}
 };
 $("axReverse").onclick=()=>{
  const a=$("axFrom"),b=$("axTo");[a.value,b.value]=[b.value,a.value];dirty=true;preview();
 };
 $("axesPane").addEventListener("input",e=>{
  if(e.target.id==="saveViews")return;
  dirty=true;
  if(e.target.id==="axScale"){
   $("axMode").value="auto";$("axStep").value=1;$("axDigits").value="";
   if(e.target.value==="log"&&Math.min(read("axFrom"),read("axTo"))<=0){
    try{fitAxis()}catch(err){notice(err.message);return}
   }
  }
  preview();
 });
 $("axesPane").addEventListener("keydown",e=>{
  if(e.key==="Enter"&&e.target.matches("input[type=number],input[type=text]")){e.preventDefault();apply()}
 });
 plot.addEventListener("dblclick",e=>{
  const hit=e.target.closest("g[id^='xtick_'],g[id^='ytick_'],[data-axis],g[id^='frame-']");
  if(!hit||!ready())return;
  const num=scenes.indexOf(hit.closest("g[id^='axes_']"))+1;
  if(!num)return;
  currentPanel=num;
  side=bar?"y":hit.dataset.axis||(/^(xtick_)|-(bottom|top)$/.test(hit.id)?"x":"y");
  select("pp-"+num+"-"+side);switchTab("axes");syncForm(true);$("axFrom").focus();$("axFrom").select();
 });
 function templateViews(){
  const out={};
  for(let i=1;i<=scenes.length;i++)for(const k of bar?["y"]:["x","y"])out[key(i,k)]=viewOf(i,k);
  validate(out);return out;
 }

 function svg(parent,name,attrs){
  const el=document.createElementNS(plot.namespaceURI,name);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  parent.append(el);return el;
 }
 function project(cfg,start,end){
  const f=cfg.scale==="log"?Math.log10:v=>v,[lo,hi]=cfg.limits.map(f);
  return value=>start+(f(value)-lo)/(hi-lo)*(end-start);
 }
 const groups=scenes.map((scene,j)=>{
  const frame=scene.querySelector("g[id^='patch_']"),box=frame.getBBox();
  const bg=svg(scene,"g",{"class":"axis-layer"});
  frame.after(bg);
  const layer=svg(scene,"g",{"class":"view-layer"});
  const legend=scene.querySelector("g[id$='-legend']");
  if(legend)legend.before(layer);
  const axis=all("g[id^='matplotlib.axis_']",scene);
  const original=all("g[id^='curve-'],g[id^='data-bar-'],g[id^='data-error-']",scene);
  const clip="ppclip"+(j+1);
  const defs=svg(scene,"defs",{});
  svg(svg(defs,"clipPath",{id:clip}),"rect",{x:box.x,y:box.y,width:box.width,height:box.height});
  layer.setAttribute("clip-path","url(#"+clip+")");
  return {box,bg,layer,original,axis,num:j+1,group:scene,cache:null,warning:""};
 });
 function ticksFor(panel,k,c,mapper){
  const {box,bg,num}=panel,{x,y,width:w,height:h}=box;
  const {major,minor,labels}=axisPlan(c),horizontal=k==="x",v=state.values;
  const root=svg(bg,"g",{"data-axis":k,id:"view-"+num+"-"+k});
  const both=base.ticks==="all"&&base.box==="full";
  const out=base.direction==="out"?1:base.direction==="inout"?.5:0;
  const offset=base.tickpad+out*base.ticklength;
  const bounds=[];
  function tick(value,label){
   const p=mapper(value),main=label!==undefined,len=base.ticklength*(main?1:.5);
   if(main&&c.grid)svg(root,"path",{d:horizontal?"M"+p+" "+y+"v"+h:"M"+x+" "+p+"h"+w,stroke:"#ddd","stroke-width":.4});
   if(!c.visible)return;
   const delta=out*len;
   let d=horizontal?"M"+p+" "+(y+h+delta)+"v"+(-len):"M"+(x-delta)+" "+p+"h"+len;
   if(both)d+=horizontal?"M"+p+" "+(y-delta)+"v"+len:"M"+(x+w+delta)+" "+p+"h"+(-len);
   svg(root,"path",{d,stroke:"black","stroke-width":v.tickwidth});
   if(!main)return;
   const t=svg(root,"text",{x:horizontal?p:x-offset,y:horizontal?y+h+offset+v.tick*.76:p,
     "font-family":"'"+v.font+"', 'Microsoft YaHei', sans-serif","font-size":v.tick,
     "text-anchor":horizontal?"middle":"end","dominant-baseline":horizontal?"alphabetic":"central"});
   t.textContent=label;bounds.push(t);
  }
  for(const val of minor)tick(val);
  major.forEach((value,i)=>tick(value,labels[i]));
  let previous=null;
  for(const text of bounds){
   const b=text.getBBox();
   if(previous&&Math.min(previous.x+previous.width,b.x+b.width)-Math.max(previous.x,b.x)>.1&&
    Math.min(previous.y+previous.height,b.y+b.height)-Math.max(previous.y,b.y)>.1)panel.warning="刻度文字过密，可增大间隔或缩小字号";
   previous=b;
  }
  const o=byId.get("pp-"+num+"-"+k);
  if(o&&bounds.length){
   const b=root.getBBox();
   if(horizontal)o.axisOffset=Math.max(0,b.y+b.height+base.xpad-o.box.y);
   else o.axisOffset=Math.min(0,b.x-base.ypad-o.box.x-o.box.width);
  }
 }
 function legendOptions(panel){
  const {box,num}=panel,o=byId.get("pp-"+num+"-legend");
  if(!o)return [];
  o.adjust=[0,0];
  if(base.loc!=="auto"||o.original.x||o.original.y)return [];
  const {x,y,width:w,height:h}=box;
  if(o.center[0]<x||o.center[0]>x+w||o.center[1]<y||o.center[1]>y+h)return [];
  const b=o.node.getBBox(),scale=sizing(o)/o.fontsize;
  const width=b.width*scale,height=b.height*scale;
  const ax=o.center[0]+(b.x-o.center[0])*scale,ay=o.center[1]+(b.y-o.center[1])*scale;
  const pad=state.values.marker/2+1;
  const opts=[[ax,ay],[x+2,y+2],[x+w-width-2,y+2],[x+2,y+h-height-2],[x+w-width-2,y+h-height-2]];
  return opts.map(([a,b])=>({left:a-pad,top:b-pad,right:a+width+pad,bottom:b+height+pad,
   penalty:0,offset:[a-ax,b-ay]}));
 }
 function drawData(panel,px,py){
  const {box,layer,num}=panel,{x,y,width:w,height:h}=box,v=state.values;
  const curves=data.panels[num-1].curves;
  const kind=data.format.kind,barWidth=.8/curves.length;
  const options=legendOptions(panel);
  let inside=0,total=0;
  curves.forEach((s,i)=>{
   const row=svg(layer,"g",{id:"view-curve-"+num+"-"+i});
   const marks=svg(row,"g",{}),size=v.marker*s.factor;
   const d=[],errors=[];
   let start=true,previous=null;
   for(const r of s.rows){
    if(!r){start=true;previous=null;continue}
    const X=r[0]+(bar?(i-(curves.length-1)/2)*barWidth:0);
    const a=px(X),b=py(r[1]),e=r[2];
    if(options.length){
     const left=bar?px(X-barWidth/2):a,right=bar?px(X+barWidth/2):a;
     const y0=py(r[1]-(e||0)),y1=py(r[1]+(e||0));
     for(const o of options){
      const t=Math.min(y0,y1,bar?py(0):b),u=Math.max(y0,y1,bar?py(0):b);
      if(left<=o.right&&right>=o.left&&t<=o.bottom&&u>=o.top)o.penalty++;
      else if(previous&&Math.min(a,previous[0])<=o.right&&Math.max(a,previous[0])>=o.left&&
       Math.min(b,previous[1])<=o.bottom&&Math.max(b,previous[1])>=o.top)o.penalty++;
     }
     if(!bar&&kind!=="scatter")previous=[a,b];
    }
    total++;
    if(a>=x-1e-6&&a<=x+w+1e-6&&b>=y-1e-6&&b<=y+h+1e-6)inside++;
    if(bar){
     const top=py(0),left=px(X-barWidth/2);
     svg(marks,"rect",{x:left,y:Math.min(top,b),width:px(X+barWidth/2)-left,height:Math.abs(top-b),
      fill:s.face,stroke:s.edge,"stroke-width":base.edge});
    }else{
     if(kind!=="scatter"){d.push((start?"M":"L")+a+" "+b);start=false}
     if(s.marker&&a>=x-size&&a<=x+w+size&&b>=y-size&&b<=y+h+size){
      svg(marks,"path",{d:s.marker,transform:"translate("+a+" "+b+") scale("+size+")",
       fill:s.face,stroke:s.edge,"stroke-width":base.edge/size,"data-point":"1"});
     }
    }
    if(e!==null){
     const p=py(r[1]-e),q=py(r[1]+e),cap=base.cap;
     errors.push("M"+a+" "+p+"V"+q);
     if(cap)for(const t of [p,q])errors.push("M"+(a-cap)+" "+t+"h"+(2*cap));
    }
   }
   if(d.length){
    const line=svg(row,"path",{d:d.join(" "),fill:"none",stroke:s.color,"stroke-width":v.line,"stroke-linecap":"square"});
    const dash={dotted:[1,1.65],dashed:[3.7,1.6],dashdot:[6.4,1.6,1,1.6]}[s.dash];
    if(dash)line.setAttribute("stroke-dasharray",dash.map(n=>n*v.line).join(" "));
    row.prepend(line);
   }
   if(errors.length){
    const error=svg(row,"path",{d:errors.join(" "),stroke:s.edge,"stroke-width":base.error,fill:"none","class":"errors"});
    if(!bar)row.prepend(error);
   }
  });
  panel.outside=total-inside;
  if(options.length){
   const best=options.sort((a,b)=>a.penalty-b.penalty)[0];
   const legend=byId.get("pp-"+num+"-legend");
   legend.adjust=best.offset;
   if(best.penalty&&!state.placements[legend.id])panel.warning="图例可能与数据重叠，可拖动图例";
  }
  if(inside===0)panel.warning="当前范围内没有数据点";
 }
 function paintAxes(){
  const changed=[];
  for(const panel of groups){
   const {num,box,bg,layer,original,axis}=panel;
   const x=state.views[key(num,"x")],y=state.views[key(num,"y")];
   const legend=byId.get("pp-"+num+"-legend");
   const signature=x||y?JSON.stringify([x,y,state.values,legend&&sizing(legend)]):"";
   if(signature!==panel.cache){
    panel.cache=signature;panel.warning="";panel.outside=0;
    bg.replaceChildren();layer.replaceChildren();
    for(const el of original)el.style.display=x||y?"none":"";
    const px=project(viewOf(num,"x"),box.x,box.x+box.width);
    const py=project(viewOf(num,"y"),box.y+box.height,box.y);
    for(const [i,k,c,mapper] of [[0,"x",x,px],[1,"y",y,py]]){
     const title=byId.get("pp-"+num+"-"+k);
     if(title)title.axisOffset=0;
     for(const el of axis[i].children)if(!el.id.startsWith("pp-"))el.style.display=c?"none":"";
     if(c)ticksFor(panel,k,c,mapper);
    }
    if(legend)legend.adjust=[0,0];
    if(x||y)drawData(panel,px,py);
   }
   if(signature)changed.push(panel);
  }
  const issue=changed.find(p=>p.warning),out=changed.reduce((n,p)=>n+p.outside,0);
  if(!dirty)notice(issue?(multi?"子图 "+tag(issue.num)+" · ":"")+issue.warning:out?out+" 个点在显示范围外，数据保留":"");
 }
 return {paint:paintAxes,sync:syncForm,ready,validate,templateViews,reset:()=>syncForm(true)};
}
