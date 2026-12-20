"use strict";
const $=id=>document.getElementById(id);
const data=JSON.parse($("payload").textContent),base=data.style;
const shell=document.documentElement.cloneNode(true);
shell.querySelector("#payload").textContent="";
const all=(sel,root=document)=>Array.from(root.querySelectorAll(sel));
const round=n=>Math.round(n*100)/100, clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n));
const copy=o=>JSON.parse(JSON.stringify(o));
const props={label:["轴标题",3,28,.05],tick:["刻度",3,26,.05],legend:["图例",3,26,.05],
 line:["数据线",.05,5,.01],frame:["边框",.05,5,.01],tickwidth:["刻度线",.05,4,.01],marker:["符号大小",.5,16,.05]};
const keys=["font",...Object.keys(props)];
const defaults={values:Object.fromEntries(keys.map(k=>[k,base[k]])),placements:copy(base.placements||{}),scale:100,text:{},letters:base.letters,views:{}};
let state=copy(data.state||defaults),active="",zoom=1,drag=null,historyStack=[],future=[],last=copy(state);
const svg=new DOMParser().parseFromString(data.svg,"image/svg+xml").documentElement;
if(svg.localName!=="svg")throw new Error("矢量图解析失败");
$("drawing").appendChild(document.importNode(svg,true));
const plot=$("drawing").firstElementChild;
const view=plot.viewBox.baseVal,W=view.width,H=view.height;
$("doc").textContent=data.name;
document.title=data.name+" · Plot Studio";
$("preset").textContent=data.template;
$("dims").textContent=round(W*25.4/72)+" × "+round(H*25.4/72)+" mm";
$("png").lastElementChild.textContent=base.dpi+" dpi";
const names={x:"横轴标题",y:"纵轴标题",legend:"图例",letter:"面板编号",title:"图标题"};
const scenes=all("g[id^='axes_']",plot);
// An unnumbered Python export has no letters in its SVG. Rebuild the handles
// from the corresponding frame so numbering can be re-enabled in the editor.
if(scenes.length>1&&base.letters==="off"){
 scenes.forEach((scene,i)=>{
  const box=scene.querySelector("g[id^='patch_']").getBBox();
  const g=document.createElementNS(plot.namespaceURI,"g"),text=document.createElementNS(plot.namespaceURI,"text");
  g.id="pp-"+(i+1)+"-letter";
  text.setAttribute("x",box.x-3.8*base.label);text.setAttribute("y",box.y);
  text.setAttribute("dominant-baseline","central");text.setAttribute("font-size",base.placements?.[g.id]?.size||base.label);
  text.style.fontFamily=base.font;text.textContent="("+String.fromCharCode(97+i)+")";
  g.append(text);plot.append(g);
 });
}
const elements=all("g[id^='pp-']",plot).map(node=>{
 const [,num,type]=node.id.split("-"),box=node.getBBox();
 const role=type==="legend"?"legend":"label";
 const original=base.placements?.[node.id]||{};
 const fontsize=original.size||base[role];
 const center=[box.x+box.width/2,box.y+box.height/2];
 const hit=document.createElementNS(plot.namespaceURI,"rect");
 Object.entries({x:box.x-1,y:box.y-1,width:box.width+2,height:box.height+2,fill:"transparent","class":"hit"}).forEach(([k,v])=>hit.setAttribute(k,v));
 node.appendChild(hit);
 const title=(scenes.length>1?"("+String.fromCharCode(96+Number(num))+")  ":"")+names[type];
 $("target").add(new Option(title,node.id));
 return {id:node.id,node,num,type,box,center,role,fontsize,original};
});
const byId=new Map(elements.map(o=>[o.id,o]));
// Preserve the original SVG (including math typesetting) until a field is edited.
const labels=new Map(),multi=scenes.length>1;
let currentPanel=1,lastHit="";
const tag=(num,kind=state.letters)=>{
 const c=String.fromCharCode(96+Number(num));
 return ({plain:c,paren:"("+c+")",wide:"（"+c+"）",upper:"("+c.toUpperCase()+")",off:String(num)})[kind];
};
function rememberText(o,node,key,index){
 const nodes=Array.from(node.childNodes).filter(el=>!el.classList?.contains("hit"));
 const lines=all("text",node);
 const value=lines.map(el=>{
  const spans=all("tspan",el);
  return spans.length?spans.map(part=>part.textContent).join(""):el.textContent;
 }).join(" ").trim();
 const box=node===o.node?o.box:node.getBBox();
 const el=document.createElementNS(plot.namespaceURI,"text");
 const x=box.x+(index?0:box.width/2),y=box.y+box.height/2;
 for(const [attr,val] of Object.entries({x,y,"text-anchor":index?"start":"middle",
     "dominant-baseline":"central","font-size":o.fontsize})){
  el.setAttribute(attr,val);
 }
 if(o.type==="y")el.setAttribute("transform","rotate(-90 "+x+" "+y+")");
 labels.set(key,{key,o,node,el,index,nodes,value,last:value});
}
for(const o of elements){
 if(o.type==="legend"){
  all("g[id^='entry-']",o.node).forEach((node,i)=>rememberText(o,node,o.id+"-"+(i+1),i+1));
 }else rememberText(o,o.node,o.id);
}
function paintText(){
 for(const v of labels.values()){
  const {o,node,key,el,nodes}=v,letter=o.type==="letter";
  if(letter)node.style.display=state.letters==="off"?"none":"";
  const text=letter?tag(o.num):state.text[key]??v.value;
  if(text!==v.last){
   if(text===v.value){
    el.remove();node.prepend(...nodes);
   }else{
    if(v.last===v.value){nodes.forEach(n=>n.remove());node.prepend(el)}
    el.textContent=text;
   }
   v.last=text;
  }
  el.style.fontFamily="'"+state.values.font+"', 'Microsoft YaHei', sans-serif";
 }
}
function switchTab(tab){
 if(tab!=="axes"&&!axisUI.ready())return;
 for(const name of ["text","style","axes"]){
  $(name+"Pane").hidden=tab!==name;
  $(name+"Tab").setAttribute("aria-pressed",String(tab===name));
 }
 $("panelChooser").hidden=!multi||tab==="style";
 document.querySelector("aside").scrollTop=0;
}
$("textTab").onclick=()=>switchTab("text");
$("styleTab").onclick=()=>switchTab("style");
$("axesTab").onclick=()=>switchTab("axes");
$("panelChooser").hidden=$("shareX").hidden=!multi;
$("letters").disabled=!elements.some(o=>o.type==="letter");
const legendGroups=elements.filter(o=>o.type==="legend");
const shared=data.shared??(multi&&legendGroups.length===1);
$("legendTitle").textContent=shared?"共用图例":"图例";
const panelButtons=scenes.map((scene,i)=>{
 const btn=document.createElement("button");
 btn.onclick=()=>{if(!axisUI.ready())return;currentPanel=i+1;select("pp-"+currentPanel+"-y")};
 btn.setAttribute("aria-label","子图 "+(i+1));$("panels").append(btn);
 return btn;
});
function setText(v,text){
 if(text===v.value)delete state.text[v.key];else state.text[v.key]=text;
}
for(const v of labels.values()){
 const {o,key,index}=v;
 if(o.type==="letter")continue;
 const row=document.createElement("label"),caption=document.createElement("span");
 const input=document.createElement("input");
 input.type="text";input.maxLength=220;input.id="text-"+key;input.spellcheck=false;
 input.setAttribute("aria-label",index?"图例 "+index:names[o.type]);
 caption.textContent=index?String(index).padStart(2,"0"):names[o.type];
 if(index){
  const swatch=document.createElement("i");
  swatch.style.background=base.colors[(index-1)%base.colors.length];row.append(swatch);
 }
 row.append(caption,input);$(index?"entries":"labels").append(row);
 v.input=input;v.row=row;
 input.onfocus=()=>{active=o.id;sync(input);mark()};
 input.oninput=()=>{
  setText(v,input.value);paintText();mark();status("已修改 · 未保存");
 };
 input.onblur=commit;
 input.onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing)input.blur()};
}
function syncText(except){
 $("letters").value=state.letters;
 panelButtons.forEach((btn,i)=>{
  btn.textContent=tag(i+1);
  btn.setAttribute("aria-pressed",String(i+1===currentPanel));
 });
 let count=0;
 for(const v of labels.values()){
  if(!v.row)continue;
  v.row.hidden=Number(v.o.num)!==currentPanel&&!(shared&&v.index);
  if(!v.row.hidden&&v.index)count++;
  const text=state.text[v.key]??v.value;
  if(v.input!==except&&v.input.value!==text)v.input.value=text;
 }
 $("legendSection").hidden=count===0;$("legendCount").textContent=count+" 条";
}
$("letters").onchange=e=>{state.letters=e.target.value;sync();paint();commit()};
$("shareX").onclick=()=>{
 const val=labels.get("pp-"+currentPanel+"-x");
 if(!val)return;
 for(const v of labels.values())if(v.o.type==="x")setText(v,val.input.value);
 sync();paint();commit();
};
function nearestField(o,y){
 if(o.type!=="legend")return o.id;
 let delta=Infinity,key="";
 for(const v of labels.values())if(v.o===o){
  const b=v.node.getBoundingClientRect(),d=Math.abs(b.top+b.height/2-y);
  if(d<delta){key=v.key;delta=d}
 }
 return key;
}
plot.addEventListener("dblclick",e=>{
 if(!lastHit)return;
 const input=labels.get(lastHit)?.input;
 if(!input&&!lastHit.endsWith("-letter"))return;
 e.preventDefault();switchTab("text");
 const field=input||$("letters");
 field.focus();field.select?.();field.scrollIntoView({block:"nearest"});
});
const targets=all("g[id^='xtick_'] g[id^='text_'],g[id^='ytick_'] g[id^='text_']",plot).map(node=>{
 const b=node.getBBox();return [node,b.x+b.width/2,b.y+b.height/2];
});
const fonts=all("text,tspan",plot).map(e=>[e,e.style.fontFamily]);
const frames=all("g[id^='frame-'] path",plot);
const ticks=all("g[id^='xtick_'] defs path,g[id^='ytick_'] defs path,g[id^='xtick_'] use,g[id^='ytick_'] use",plot);
const lines=all("g[id^='curve-'] > path,g[id$='-legend'] g[id^='line2d_'] > path",plot);
const markers=all("g[id^='curve-'] use,g[id$='-legend'] use",plot).map(el=>[el,Number(el.getAttribute("x")),Number(el.getAttribute("y"))]);
const axisUI=initAxisEditor();
function status(text,warn=false){$("status").textContent=text;$("status").classList.toggle("problem",warn)}
function sizing(o){return state.placements[o.id]?.size??state.values[o.role]}
function info(o){
 const p=state.placements[o.id]||{},x=(p.x||0)-(o.original.x||0),y=(p.y||0)-(o.original.y||0);
 const [dx,dy]=o.adjust&&p.x==null&&p.y==null?o.adjust:[0,0];
 return {x:x+dx+(o.type==="y"?o.axisOffset||0:0),y:y+dy+(o.type==="x"?o.axisOffset||0:0),size:sizing(o),factor:sizing(o)/o.fontsize};
}
function mark(){
 const select=byId.get(active);
 $("focus").hidden=!select||select.node.style.display==="none";
 if($("focus").hidden)return;
 const box=select.node.getBoundingClientRect(),rect=$("paper").getBoundingClientRect();
 Object.assign($("focus").style,{left:box.left-rect.left-2+"px",top:box.top-rect.top-2+"px",width:box.width+4+"px",height:box.height+4+"px"});
}
const transform=(x,y,k)=>"translate("+x+" "+y+") scale("+k+") translate("+(-x)+" "+(-y)+")";
function legendScale(el){
 const id=el.closest("g[id$='-legend']")?.id;
 return id?info(byId.get(id)).factor:1;
}
function paint(){
 const v=state.values;
 paintText();
 axisUI.paint();
 for(const [el,font] of fonts)el.style.fontFamily=v.font===base.font?font:"'"+v.font+"', 'Microsoft YaHei', sans-serif";
 for(const o of elements){
   const p=info(o);
   o.node.setAttribute("transform","translate("+p.x+" "+p.y+") "+transform(...o.center,p.factor));
 }
 for(const [el,x,y] of targets)el.setAttribute("transform",transform(x,y,v.tick/base.tick));
 for(const [el,x,y] of markers)el.setAttribute("transform",transform(x,y,v.marker/base.marker/legendScale(el)));
 for(const el of frames)el.style.strokeWidth=v.frame;
 for(const el of ticks)el.style.strokeWidth=v.tickwidth;
 for(const el of lines)el.style.strokeWidth=v.line/legendScale(el);
 fitAxisLabels();
 mark();
}
function fitAxisLabels(){
 let left=0,top=0,right=W,bottom=H;
 const inverse=plot.getScreenCTM().inverse();
 for(const g of all("[data-axis]",plot)){
  const [_,num,k]=g.id.split("-");
  for(const node of [g,byId.get("pp-"+num+"-"+k)?.node]){
   if(!node)continue;
   const b=node.getBoundingClientRect();
   if(!b.width&&!b.height)continue;
   const a=new DOMPoint(b.left,b.top).matrixTransform(inverse),z=new DOMPoint(b.right,b.bottom).matrixTransform(inverse);
   left=Math.min(left,a.x-base.outer);top=Math.min(top,a.y-base.outer);
   right=Math.max(right,z.x+base.outer);bottom=Math.max(bottom,z.y+base.outer);
  }
 }
 const w=right-left,h=bottom-top;
 if(Math.max(Math.abs(view.x-left),Math.abs(view.y-top),Math.abs(view.width-w),Math.abs(view.height-h))<.001)return;
 plot.setAttribute("viewBox",[left,top,w,h].join(" "));
 plot.setAttribute("width",w+"pt");plot.setAttribute("height",h+"pt");
 fit();
}
function commit(){
 if(JSON.stringify(last)!==JSON.stringify(state)){
  historyStack.push(last);if(historyStack.length>80)historyStack.shift();
  last=copy(state);future=[];status("已修改 · 未保存");
 }
 $("undo").disabled=!historyStack.length;$("redo").disabled=!future.length;
}
function step(from,to){
 if(!from.length)return;
 to.push(last);state=from.pop();last=copy(state);sync();commit();paint();status("已修改 · 未保存");
}
$("undo").onclick=()=>step(historyStack,future);
$("redo").onclick=()=>step(future,historyStack);
const fields={};
function bind(parent,key,caption,min,max,inc,range=true){
 const wrap=document.createElement(range?"div":"label");
 if(range)wrap.className="control";
 const text=document.createElement(range?"label":"span");text.textContent=caption;
 const input=document.createElement("input");input.type="number";input.min=min;input.max=max;input.step=inc;
 input.id="edit-"+key;input.setAttribute("aria-label",caption);text.htmlFor=input.id;
 const slider=range?input.cloneNode():null;
 wrap.append(text);
 if(slider){slider.type="range";slider.id="slider-"+key;wrap.append(slider)}
 wrap.append(input);$(parent).append(wrap);
 fields[key]=[input,slider].filter(Boolean);
 for(const el of fields[key]){
  el.oninput=()=>{
   if(!el.value||!Number.isFinite(+el.value)||+el.value<min||+el.value>max)return;
   const value=round(+el.value);
   if(key==="scale"){state.scale=value}
   else if(key in props){
    state.values[key]=value;
    if(key==="label"||key==="legend"){
     for(const o of elements)if(o.role===key&&state.placements[o.id])delete state.placements[o.id].size;
    }
   }else if(active){(state.placements[active]??={})[key]=value}
   sync(el);paint();status("已修改 · 未保存");
  };
  el.onchange=()=>{sync();commit()};
  el.onblur=()=>{sync();commit()};
 }
}
bind("xy","x","X / pt",-600,600,.25,false);
bind("xy","y","Y / pt",-600,600,.25,false);
bind("specific","size","所选字号",3,36,.25);
bind("physical","scale","比例 %",50,200,1);
for(const [k,p] of Object.entries(props))bind(["tick","label","legend"].includes(k)?"typography":"strokes",k,...p);
if(!Array.from($("font").options).some(o=>o.value===base.font))$("font").add(new Option(base.font));
$("font").onchange=()=>{state.values.font=$("font").value;paint();commit()};
function sync(except){
 syncText(except);
 axisUI.sync();
 const o=byId.get(active),v=state.values,p=state.placements[active]||{};
 const current={...v,x:p.x||0,y:p.y||0,size:o?sizing(o):9,scale:state.scale};
 dimensions();
 for(const [k,els] of Object.entries(fields))for(const el of els){
  el.disabled=k!=="scale"&&!(k in props)&&!o;
  if(el!==except)el.value=round(current[k]);
 }
 $("target").value=active;
 $("font").value=v.font;
 $("position").textContent=o?"X "+round(current.x)+"    Y "+round(current.y)+" pt":"";
 $("resetOne").disabled=!o;
}
function select(id){
 active=id;
 const o=byId.get(id);
 if(o&&!(shared&&o.type==="legend"))currentPanel=Number(o.num);
 sync();mark();
}
$("target").onchange=e=>select(e.target.value);
$("resetOne").onclick=()=>{
 if(base.placements?.[active])state.placements[active]=copy(base.placements[active]);
 else delete state.placements[active];
 sync();paint();commit();
};
$("reset").onclick=()=>{state=copy(defaults);axisUI.reset();sync();paint();commit()};
function dimensions(){
 $("actual").textContent=$("dims").textContent=round(view.width*25.4/72*state.scale/100)+" × "+round(view.height*25.4/72*state.scale/100)+" mm";
}
function fit(){
 const pane=$("workspace"),scale=Math.min((pane.clientWidth-78)/view.width,(pane.clientHeight-78)/view.height)*zoom;
 $("paper").style.width=Math.max(.2,scale)*view.width+"px";
 dimensions();
 $("fit").textContent=zoom===1?"适应":Math.round(zoom*100)+"%";
 mark();
}
$("plus").onclick=()=>{zoom=Math.min(zoom*1.25,5);fit()};
$("minus").onclick=()=>{zoom=Math.max(zoom/1.25,.4);fit()};
$("fit").onclick=()=>{zoom=1;fit()};
new ResizeObserver(fit).observe($("workspace"));
function point(e){return new DOMPoint(e.clientX,e.clientY).matrixTransform(plot.getScreenCTM().inverse())}
function setPosition(dx,dy){
 const p=state.placements[active]??={};
 p.x=clamp(round(dx),-600,600);p.y=clamp(round(dy),-600,600);
 const obj=byId.get(active),pos=info(obj);
 obj.node.setAttribute("transform","translate("+pos.x+" "+pos.y+") "+transform(...obj.center,pos.factor));
 sync();mark();
}
plot.addEventListener("pointerdown",e=>{
 if(e.button!==0||drag)return;
 const moved=e.target.closest("g[id^='pp-']");
 if(!moved){lastHit="";$("focus").hidden=true;return}
 if(!axisUI.ready())return;
 e.preventDefault();select(moved.id);$("workspace").focus({preventScroll:true});
 const o=byId.get(active),p=state.placements[active]||{},start=point(e);
 lastHit=nearestField(o,e.clientY);
 const panel=scenes[o.num-1]?.querySelector("g[id^='patch_']")?.getBBox();
 const guides=[[o.center[0]],[o.center[1]]];
 if(panel){guides[0].push(panel.x+panel.width/2);guides[1].push(panel.y+panel.height/2)}
 const [dx,dy]=o.adjust&&p.x==null&&p.y==null?o.adjust:[0,0];
 drag={pointer:e.pointerId,start,ox:p.x??dx,oy:p.y??dy,o,guides,previous:copy(state)};
 plot.setPointerCapture(e.pointerId);
});
plot.addEventListener("pointermove",e=>{
 if(!drag||drag.pointer!==e.pointerId)return;
 const p=point(e),d=drag,o=d.o,dx=p.x-d.start.x,dy=p.y-d.start.y;
 const next=[dx+d.ox,dy+d.oy];
 if(e.shiftKey)next[Math.abs(dx)>Math.abs(dy)?1:0]=Math.abs(dx)>Math.abs(dy)?d.oy:d.ox;
 for(let i=0;i<2;i++){
  const guide=$(i?"hguide":"vguide");guide.hidden=true;
  let anchor=o.center[i]+next[i]-(o.original[i?"y":"x"]||0);
  if($("snap").checked&&!e.altKey){
   const target=d.guides[i].find(v=>Math.abs(v-anchor)<4/plot.getScreenCTM().a);
   if(target!=null){
    next[i]+=target-anchor;guide.hidden=false;
    guide.style[i?"top":"left"]=(target-(i?view.y:view.x))/(i?view.height:view.width)*100+"%";
   }
  }
 }
 setPosition(...next);
});
function end(e){
 if(!drag||e.pointerId!==drag.pointer)return;
 if(e.type==="pointercancel"){state=drag.previous;sync();paint()}
 $("vguide").hidden=$("hguide").hidden=true;drag=null;commit();
}
plot.addEventListener("pointerup",end);plot.addEventListener("pointercancel",end);
document.addEventListener("keydown",e=>{
 if(e.key==="Escape")toggle(false);
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="s"){e.preventDefault();$("save").click();return}
 if(e.target.matches("input,select,textarea"))return;
 if(e.ctrlKey||e.metaKey){
  const k=e.key.toLowerCase();
  if(["z","y","s"].includes(k)){e.preventDefault();$(k==="s"?"save":k==="y"||e.shiftKey?"redo":"undo").click()}
  return;
 }
 const move={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
 if(!move||!active||drag)return;
 e.preventDefault();const p=state.placements[active]||{},inc=e.shiftKey?1:.25;
 $("focus").hidden=false;
 const obj=byId.get(active),[dx,dy]=obj.adjust&&p.x==null&&p.y==null?obj.adjust:[0,0];
 setPosition((p.x??dx)+move[0]*inc,(p.y??dy)+move[1]*inc);commit();
});
function toggle(open){
 $("choices").hidden=!open;
 $("export").setAttribute("aria-expanded",String(open));
}
$("export").onclick=()=>toggle($("choices").hidden);
document.addEventListener("click",e=>{if(e.target.id!=="export"&&!e.target.closest("#export"))toggle(false)});
function download(blob,ext){
 const a=document.createElement("a");
 a.href=URL.createObjectURL(blob);a.download=data.name+"-edited."+ext;
 document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(a.href),30000);
 status("已导出 "+ext.toUpperCase());
}
$("save").onclick=()=>{
 if(!axisUI.ready())return;
 shell.querySelector("#payload").textContent=JSON.stringify({...data,state}).replaceAll("<","\\u003c");
 download(new Blob(["<!doctype html>\n",shell.outerHTML],{type:"text/html;charset=utf-8"}),"html");
};
$("template").onclick=$("json").onclick=()=>{
 if(!axisUI.ready())return;
 const snapshot={...base};
 for(const k of ["placements","xlim","ylim","xscale","yscale","xstep","ystep"])delete snapshot[k];
 const {values,scale,placements,letters}=state;
 const config={schema:"python-plot-editor/1",template:data.template,format:data.format,snapshot,values,scale,placements,letters};
 if($("saveViews").checked){
  try{config.views=axisUI.templateViews()}catch(e){status(e.message,true);return}
 }
 download(new Blob([JSON.stringify(config,null,2)],{type:"application/json"}),"json");
};
$("load").onclick=()=>$("file").click();
$("file").onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 try{
  if(file.size>1000000)throw Error();
  const obj=JSON.parse(await file.text());
  if(obj.schema!=="python-plot-editor/1"||!obj.values||!obj.placements)throw Error();
  const next=copy(defaults);next.placements={};
  next.text=copy(state.text);
  next.views=copy(obj.views??state.views);
  axisUI.validate(next.views);
  if(obj.format&&["count","columns","kind"].some(k=>obj.format[k]!==data.format[k])){
   status("版式不同，请用 Python 重新绘图",true);return;
  }
  next.letters=obj.letters??state.letters;
  if(!Array.from($("letters").options).some(o=>o.value===next.letters))throw Error();
  next.scale=obj.scale??100;
  if(!Number.isFinite(next.scale)||next.scale<50||next.scale>200)throw Error();
  for(const k of keys){
   const v=obj.values[k];
   if(k==="font"){
    if(!Array.from($("font").options).some(o=>o.value===v))throw Error();
   }else if(!Number.isFinite(v)||v<=0||v>100)throw Error();
   next.values[k]=v;
  }
  for(const [id,p] of Object.entries(obj.placements)){
   if(!/^pp-[1-9]\d?-(x|y|title|legend|letter)$/.test(id))throw Error();
   for(const [k,v] of Object.entries(p)){
    if(!["x","y","size"].includes(k)||!Number.isFinite(v)||Math.abs(v)>600||(k==="size"&&(v<3||v>72)))throw Error();
   }
   next.placements[id]=p;
  }
  state=next;axisUI.reset();sync();paint();commit();status("已载入模板");
 }catch{status("请选择本编辑器导出的模板",true)}
 finally{e.target.value=""}
};
function vector(){
 const clone=plot.cloneNode(true);
 const screen=plot.getScreenCTM().inverse();
 let x=view.x,y=view.y,r=view.x+view.width,b=view.y+view.height;
 for(const node of [...elements.map(o=>o.node),...targets.map(t=>t[0]),...frames,...all("[data-axis]",plot)]){
  if(node.style.display==="none"||!node.getClientRects().length)continue;
  const rect=node.getBoundingClientRect();
  const a=new DOMPoint(rect.left,rect.top).matrixTransform(screen);
  const z=new DOMPoint(rect.right,rect.bottom).matrixTransform(screen);
  const pad=frames.includes(node)?state.values.frame/2:0;
  x=Math.min(x,a.x-pad);y=Math.min(y,a.y-pad);r=Math.max(r,z.x+pad);b=Math.max(b,z.y+pad);
 }
 const w=(r-x)*state.scale/100,h=(b-y)*state.scale/100;
 clone.setAttribute("viewBox",[x,y,r-x,b-y].join(" "));
 const paper=clone.querySelector("#patch_1 path");
 if(paper)paper.setAttribute("d","M"+x+" "+y+"H"+r+"V"+b+"H"+x+"Z");
 clone.setAttribute("width",w+"pt");clone.setAttribute("height",h+"pt");
 all(".hit",clone).forEach(el=>el.remove());
 // Matplotlib reuses marker definitions across panels and legend entries.
 for(const el of all("g",clone))if(el.style.display==="none"){
  for(const defs of all("defs",el))clone.prepend(defs);
  el.remove();
 }
 if(state.letters==="off")all("g[id$='-letter']",clone).forEach(el=>el.remove());
 return {blob:new Blob([new XMLSerializer().serializeToString(clone)],{type:"image/svg+xml;charset=utf-8"}),w,h};
}
$("svg").onclick=()=>{if(axisUI.ready())download(vector().blob,"svg")};
function pngDpi(buffer,dpi){
 let a=new Uint8Array(buffer),view=new DataView(buffer);
 let found=false;
 for(let i=8;i+12<=a.length;i+=view.getUint32(i)+12){
  if(view.getUint32(i+4)===0x70485973){found=true;break}
 }
 if(!found){
  const out=new Uint8Array(a.length+21);
  out.set(a.subarray(0,33));out.set(a.subarray(33),54);
  a=out;buffer=a.buffer;view=new DataView(buffer);
  view.setUint32(33,9);view.setUint32(37,0x70485973);a[49]=1;
 }
 for(let i=8;i+12<=a.length;i+=view.getUint32(i)+12){
  if(view.getUint32(i+4)!==0x70485973)continue;
  const ppm=Math.round(dpi/0.0254);view.setUint32(i+8,ppm);view.setUint32(i+12,ppm);
  let crc=0xffffffff;
  for(let k=i+4;k<i+17;k++){
   crc^=a[k];for(let j=0;j<8;j++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
  }
  view.setUint32(i+17,crc^0xffffffff);break;
 }
 return new Blob([buffer],{type:"image/png"});
}
$("png").onclick=async()=>{
 if(!axisUI.ready())return;
 const {blob,w,h}=vector(),url=URL.createObjectURL(blob);
 try{
  const img=new Image();img.src=url;await img.decode();
  const canvas=document.createElement("canvas");
  if(w*h*(base.dpi/72)**2>90000000)throw Error();
  canvas.width=Math.round(w*base.dpi/72);canvas.height=Math.round(h*base.dpi/72);
  const ctx=canvas.getContext("2d");ctx.fillStyle="white";ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(img,0,0,canvas.width,canvas.height);
  const png=await new Promise(resolve=>canvas.toBlob(resolve));
  download(pngDpi(await png.arrayBuffer(),base.dpi),"png");
 }catch{status("PNG 导出失败，请改用 SVG",true)}
 finally{URL.revokeObjectURL(url)}
};
select(elements.find(o=>o.type==="legend")?.id||elements[0]?.id||"");
sync();paint();commit();fit();
if(data.state)status("已打开编辑副本");
