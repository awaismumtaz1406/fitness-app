"use strict";
const one=(s,root=document)=>root.querySelector(s);
const all=(s,root=document)=>Array.from(root.querySelectorAll(s));
function node(tag,text,parent){
 const el=document.createElement(tag);
 el.textContent=text;
 parent.append(el);
 return el;
}
async function request(url,method="GET",data={}){
 const response=await fetch(url,{method,headers:{"Content-Type":"application/json","X-CSRFToken":one('[name=csrfmiddlewaretoken]').value},body:method==="GET"?undefined:JSON.stringify(data)});
 if(response.status===204)return;
 const body=await response.json().catch(()=>null);
 if(!body)throw Error("Could not verify your request. Check your connection.");
 if(!response.ok)throw Error(body.reply||body.detail||Object.values(body).flat().join(" "));
 return body;
}
for(const a of all("nav a")){
 one("svg",a).setAttribute("viewBox","0 0 24 24");
 if(location.pathname===a.pathname)a.setAttribute("aria-current","page");
}
for(const field of all("input[type=password]")){
 const toggle=node("button","Show",field.parentElement);
 toggle.type="button";toggle.className="quiet mt-1";
 toggle.onclick=()=>{
  field.type=field.type==="text"?"password":"text";
  toggle.textContent=field.type==="password"?"Show":"Hide";
 };
}
for(const form of all("[data-api]")){
 form.onsubmit=async e=>{
  e.preventDefault();
  const output=one("output",form),btn=one("button",form);
  btn.disabled=true;output.textContent="Saving…";
  try{
   await request(form.dataset.api,form.dataset.method||"POST",Object.fromEntries(new FormData(form)));
   location.reload();
  }catch(error){output.textContent=error.message;btn.disabled=false}
 };
}
const meal=one("#meal");
if(meal){
 const rows=JSON.parse(one("#meal-data").textContent);
 for(const btn of all("[data-edit]"))btn.onclick=()=>{
  const row=rows[btn.dataset.edit];
  for(const [name,value] of Object.entries(row))if(meal.elements.namedItem(name))meal.elements.namedItem(name).value=value??"";
  meal.dataset.api="/api/me/nutrition/"+row.id+"/";meal.dataset.method="PATCH";
  one("#meal-title").textContent="Edit meal";one("[type=reset]",meal).hidden=false;
  meal.elements.meal_name.focus();
 };
 meal.onreset=()=>{
  meal.dataset.api="/api/me/nutrition/";meal.dataset.method="POST";
  one("#meal-title").textContent="Log a meal";one("[type=reset]",meal).hidden=true;
 };
 for(const btn of all("[data-remove]"))btn.onclick=async()=>{
  if(!confirm("Delete this meal?"))return;
  try{await request(btn.dataset.remove,"DELETE");location.reload()}catch(e){alert(e.message)}
 };
}
const water=one("#water");
if(water){
 let busy=false;
 async function drink(action="",amount){
  if(busy || (action==="reset"&&!confirm("Reset today's intake?")))return;
  busy=true;
  const out=one("output",water);
  out.textContent=action?"Saving…":"";
  try{
   const row=await request("/api/me/water/"+(action?action+"/":""),action?"POST":"GET",amount?{amount_ml:amount}:{});
   if(row.date!==water.dataset.date){location.reload();return}
   one("#intake").textContent=row.amount_ml;
   one("progress",water).value=Math.min(100,row.percent);
   one("#percent").textContent=row.percent+"%";
   const history=one("#water-history");
   if(history && action){
    let line=one("[data-today]",history);
    if(!line){
     one(".empty",history)?.remove();
     line=document.createElement("div");line.dataset.today="";line.className="line";
     one("h2",history).after(line);
    }
    line.textContent=row.date+" · "+row.amount_ml+" ml";
   }
   out.textContent=action?"Saved":"";
   if(action&&one("#charts"))loadCharts();
  }catch{out.textContent="Could not confirm intake. Refresh before retrying."}
  finally{busy=false}
 }
 for(const b of all("[data-water]"))b.onclick=()=>drink(b.dataset.water);
 one("#custom").onsubmit=e=>{e.preventDefault();drink("increment",one("input",e.target).value)};
 const local=new Intl.DateTimeFormat("sv-SE",{timeZone:"Asia/Karachi"});
 setInterval(()=>{if(local.format(new Date())!==water.dataset.date)drink()},1000);
 document.addEventListener("visibilitychange",()=>{if(!document.hidden)drink()});
}
for(const clock of all("[data-clock]")){
 const [start,reset]=all("button",clock);
 let elapsed=0,origin=0;
 function draw(){
  const seconds=Math.floor((elapsed+(origin?Date.now()-origin:0))/1000);
  one("output",clock).textContent=[Math.floor(seconds/60),seconds%60].map(x=>String(x).padStart(2,"0")).join(":");
  start.textContent=origin?"Pause":"Start";
 }
 start.onclick=()=>{if(origin){elapsed+=Date.now()-origin;origin=0}else origin=Date.now();draw()};
 reset.onclick=()=>{elapsed=origin=0;draw()};
 setInterval(draw,500);
}
const entries=one("#entries");
if(entries){
 const library=JSON.parse(one("#library").textContent);
 function renumber(){
  const rows=all("fieldset",entries);
  one("#id_form-TOTAL_FORMS").value=rows.length;
  one("#id_form-INITIAL_FORMS").value=0;
  one("#add").disabled=rows.length>=20;
  rows.forEach((row,i)=>{
   one("legend",row).textContent="Exercise "+(i+1);
   for(const el of all("label,input,select",row))for(const attr of ["name","id","for"])if(el.hasAttribute(attr))
    el.setAttribute(attr,el.getAttribute(attr).replace(/form-(?:__prefix__|[0-9]+)-/,"form-"+i+"-"));
   const remove=one(".remove",row);
   remove.disabled=rows.length===1;
   remove.onclick=()=>{if(confirm("Remove this exercise from the session?")){row.remove();renumber()}};
   const group=one("select",row),exercise=one("[name$=-exercise]",row);
   const list=one("datalist",row)||node("datalist","",row);
   list.id="moves"+i;exercise.setAttribute("list",list.id);
   group.onchange=()=>{list.replaceChildren();for(const move of library[group.value]||[])node("option",move,list).value=move};
   group.onchange();
  });
 }
 one("#add").onclick=()=>{entries.append(one("#blank").content.cloneNode(true));renumber()};
 renumber();
}
const chat=one("#chat");
if(chat){
 const input=one("[maxlength]",chat),send=one("button",chat),out=one("output",chat),conversation=one("#conversation");
 for(const btn of all("#suggestions button"))btn.onclick=()=>{input.value=btn.textContent;input.focus()};
 one("#clear").onclick=()=>{conversation.replaceChildren();chat.reset();out.textContent="";send.textContent="Send"};
 chat.onsubmit=async e=>{
  e.preventDefault();if(send.disabled)return;
  const message=input.value.trim();if(!message)return;
  send.disabled=input.disabled=one("#clear").disabled=true;
  out.textContent="Coach is typing…";
  try{
   const data=await request("/ai/api/chat/","POST",{message,consent:one("[type=checkbox]",chat).checked});
   node("p",message,conversation);node("p",data.reply,conversation);
   input.value="";out.textContent="";send.textContent="Send";
  }catch(error){out.textContent=error.message;send.textContent="Retry"}
  finally{send.disabled=input.disabled=one("#clear").disabled=false;input.focus()}
 };
}
const range=one("#range"),charts=one("#charts");
const colors=["#bcf666","#77cafa","#f6b879"];
let version=0;
function plot(title,type,labels,series,allowZero=false){
 const card=node("article","",charts);
 node("h2",title,card);
 if(!series.some(([,values])=>values.some(v=>v!=null&&(allowZero||v>0)))){
  node("small","No entries for this period.",card);return;
 }
 const canvas=node("canvas","",node("div","",card));
 canvas.setAttribute("aria-label",title);canvas.setAttribute("role","img");
 const datasets=series.map(([label,data],i)=>({label,data,backgroundColor:type==="doughnut"?colors:colors[i],borderColor:colors[i],borderWidth:2,pointRadius:3,spanGaps:false}));
 return new Chart(canvas,{type,data:{labels,datasets},options:{animation:false,maintainAspectRatio:false,plugins:{legend:{display:series.length>1||type==="doughnut"}},scales:type==="doughnut"?{}:{x:{ticks:{maxTicksLimit:5}},y:{beginAtZero:type==="bar",ticks:{precision:type==="bar"?0:undefined}}}}});
}
async function loadCharts(){
 const seq=++version,out=one("output",range);
 out.textContent="Loading trends…";
 try{
  const data=await request("/api/me/progress/?"+new URLSearchParams(new FormData(range)));
  if(seq!==version)return;
  for(const c of all("canvas",charts))Chart.getChart(c)?.destroy();
  charts.replaceChildren();
  const rows=data.daily,values=k=>rows.map(r=>r[k]),labels=values("date");
  plot("Body weight · kg","line",labels,[["kg",values("weight")]]);
  plot("Energy · kcal","bar",labels,[["Food",values("calories")],["Exercise",values("burned")]]);
  plot("Water · ml","bar",labels,[["ml",values("water")]],true);
  plot("Workouts · week of","bar",Object.keys(data.weeks),[["Sessions",Object.values(data.weeks)]]);
  plot("Logged macros · g","doughnut",["Protein","Carbs","Fats"],[["Grams",data.distribution]]);
  const movements=Object.entries(data.strength);
  const chart=plot("Peak load · kg","line",labels,movements.slice(0,1).map(([name,points])=>[name,points.map(p=>p[1])]));
  if(chart){
   const select=document.createElement("select");select.setAttribute("aria-label","Movement");
   chart.canvas.parentNode.before(select);
   movements.forEach(([name],i)=>node("option",name,select).value=i);
   select.onchange=()=>{
    const [name,points]=movements[select.value];
    chart.data.labels=points.map(p=>p[0]);chart.data.datasets[0].label=name;
    chart.data.datasets[0].data=points.map(p=>p[1]);chart.update();
   };
   select.onchange();
  }
  out.textContent="";
 }catch{out.textContent="Could not load trends. Check dates and try again."}
}
if(range){
 Chart.defaults.color="#c6ceca";Chart.defaults.borderColor="#ffffff12";
 const {days,start,end}=range.elements;
 days.onchange=()=>{start.value=end.value="";start.required=end.required=!days.value};
 start.onchange=end.onchange=()=>{days.value="";start.required=end.required=true};
 range.onsubmit=e=>{e.preventDefault();loadCharts()};
 loadCharts();
}
