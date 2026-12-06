import assert from "node:assert/strict";
const values=[], effects=[];
let cursor=0,poll,job=false,samples={};
const rows=[{id:"offline",name:"Альфа",ms:null,tested:1},{id:"slow",name:"Вена",ms:105,tested:1},{id:"fast",name:"Берлин",ms:8,tested:1}];
const list={rows,id:"slow",name:"Вена",connected:false,subscription:"one",default:"one",profiles:["one"]};
let hold=null; let phase="ping";
const calls=[];
let enabled=false;
const rpc=async(action,args)=>{
 calls.push([action,args]);
 if(hold?.action===action) await hold.promise;
 switch(action) {
 case "power": return {enabled};
 case "set-power": enabled=args.enabled;return {enabled};
 case "list": return list;
 case "poll": return {running:job,progress:"2 из 3",phase,sub:"one",samples,result:list};
 case "all": job=true; return {running:true,progress:"Начинаю проверку…"};
 case "default": list.default=args.sub;return list;
 case "add": return {message:"Ссылка передана"};
 case "ping": return {message:"Пинг Happ: 37 мс"};
 case "choose": return {...list,id:args.id};
 }
};
globalThis.SP_REACT={
 createElement:(type,props,...children)=>({type,props:props||{},children}),
 useState(v){const i=cursor++;if(!(i in values))values[i]=typeof v==="function"?v():v;return [values[i],x=>{values[i]=x;}];},
 useRef(v){const i=cursor++;return values[i]||=( {current:v} );},
 useEffect(fn){const i=cursor++;if(!values[i]){values[i]=true;effects.push(fn);}}
};
globalThis.setInterval=fn=>{poll=fn;return 1;};
globalThis.DFL=Object.fromEntries(["PanelSection","PanelSectionRow","ButtonItem","TextField","DialogButton","Focusable","ToggleField"].map(x=>[x,x]));
let storedLanguage="ru";
globalThis.document={documentElement:{lang:"ru-RU"}};
globalThis.window={localStorage:{getItem:()=>storedLanguage,setItem:(_,v)=>{storedLanguage=v;}},__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit:{connect:()=>({callable:()=>rpc})}};
const {default:init}=await import("../dist/index.js");
const powerPanel=init().content.type;
const renderPower=()=>{cursor=0;return powerPanel();};
renderPower();
effects.forEach(fn=>fn());
await new Promise(setImmediate);
const off=renderPower();
assert.equal(off.children[1].props.enabled,false);
assert.equal(poll,undefined);
assert.deepEqual(calls.map(([name])=>name),["power"]);
const toggle=off.children[0].children[0].children[0];
assert.equal(toggle.props.checked,false);
await toggle.props.onChange(true);
const child=renderPower().children[1];
const panel=child.type;
let panelMode=storedLanguage;
function changeLanguage(next){storedLanguage=panelMode=next;}
values.length=0;effects.length=0;
function render(enabled=true){cursor=0;const tree=panel({languageMode:panelMode,changeLanguage,enabled}),found={};function walk(node){if(!node||typeof node!=="object")return;if(node.props.key)found[node.props.key]=node.type==="DialogButton"?node:node.children[0];node.children.forEach(walk);}walk(tree);return found;}
render();effects.forEach(fn=>fn());await new Promise(setImmediate);
let ui=render();
const ids=ui=>Object.keys(ui).filter(id=>rows.some(r=>r.id===id));
assert.deepEqual(ids(ui),["fast","slow","offline"]);
assert.match(JSON.stringify(ui.offline),/Нет ответа/);
assert.ok(Object.keys(ui).indexOf("one")<Object.keys(ui).indexOf("measure"));
assert.ok(ui.actions.children.includes(ui.one) && ui.actions.children.includes(ui.connect));
assert.ok(ui.search && ui.order && !ui.filters && !ui.open);
const beforePing=calls.length;
await ui.one.props.onClick();
assert.deepEqual(calls.slice(beforePing).map(([action])=>action),["ping"]);
assert.ok(!render().fast.props.disabled);
assert.match(JSON.stringify(render().current),/37 мс/);
ui=render();
ui.order.props.onClick();assert.deepEqual(ids(render()),["offline","fast","slow"]);
ui.search.props.onChange({target:{value:"Бер"}});assert.deepEqual(ids(render()),["fast"]);
ui.search.props.onChange({target:{value:"неизвестный"}});assert.ok(render().empty);
ui.search.props.onChange({target:{value:""}});
await render().measure.props.onClick();assert.ok(render().measure.props.disabled);
samples={slow:{ms:91,tested:2,id:"slow"}};await poll();
ui=render();assert.match(JSON.stringify(ui.progress),/2 из 3/);assert.deepEqual(ids(ui)[0],"slow");
assert.ok(!ui.fast.props.disabled && !ui.connect.props.disabled && !ui.options.props.disabled && !ui.order.props.disabled);
samples.fast={id:"fast",ms:19,tested:2};await poll();assert.deepEqual(ids(render()).slice(0,2),["fast","slow"]);
await render().fast.props.onClick();assert.deepEqual(calls.at(-1),["choose",{id:"fast"}]);
job=false;await poll();ui=render();assert.deepEqual(ids(ui),["fast","slow","offline"]);assert.match(JSON.stringify(ui.notice),/Ответили 2 из 3/);
await ui.fast.props.onClick();assert.deepEqual(calls.at(-1),["choose",{id:"fast"}]);console.log("Panel: numeric sorting, unavailable last, alphabetical order, search, empty results, single-click select, progress and completion OK");
values[0]={...list,profiles:["one","two"],profileHints:{two:"Вторая группа"}};
render().options.props.onClick();
ui=render();assert.ok(ui["sub-one"].props.disabled);assert.ok(ui["sub-two"]);assert.ok(ui.url && ui.add && ui.refresh && !ui.scan && !ui.pin && !ui.open);
ui.url.props.onChange({target:{value:"https://example.org/sub"}});
assert.ok(!render().add.props.disabled);
await render().add.props.onClick();assert.ok(calls.some(([a,d])=>a==="add" && d.url==="https://example.org/sub"));
values[0]={...list,profiles:["one","two"]};
await render()["sub-two"].props.onClick();
assert.ok(calls.some(([a,d])=>a==="default" && d.sub==="two"));
list.default="one";
values[0]={...list,default:"one",rows:[...rows,...Array.from({length:6},(_,i)=>({id:"more"+i,name:"Узел "+i}))]};
const deferred=new Promise(resolve=>hold={action:"ping",resolve});
hold.promise=deferred;
const foreground=render().one.props.onClick();
ui=render();
for(const id of ["connect","measure","fast"]) assert.ok(ui[id].props.disabled,id);
assert.ok(ui.one.props["aria-disabled"] && !ui.one.props.disabled);
const beforeRepeat=calls.length;await ui.one.props.onClick();assert.equal(calls.length,beforeRepeat);
for(const id of ["servers","options","order","more","search"]) assert.ok(!ui[id].props.disabled,id);
ui.options.props.onClick(); assert.ok(render().add.props.disabled);
render().servers.props.onClick();
hold.resolve();await foreground;hold=null;
assert.ok(!render().fast.props.disabled);
const delayedList=new Promise(resolve=>hold={action:"list",resolve});hold.promise=delayedList;
const now=Date.now;Date.now=()=>now()+5000;
const refresh=poll();await new Promise(setImmediate);assert.equal(calls.at(-1)[0],"list");
await render().fast.props.onClick();
assert.equal(calls.at(-1)[0],"choose");hold.resolve();await refresh;hold=null;Date.now=now;values[0]=list;
job=true;phase="prepare";await poll();
ui=render();
for(const id of ["connect","one","measure","fast"])assert.ok(ui[id].props.disabled,id);
for(const id of ["options","order"])assert.ok(!ui[id].props.disabled,id);
phase="ping";await poll();ui=render();assert.ok(!ui.connect.props.disabled && !ui.fast.props.disabled);
job=false;await poll();
values[0]={...list,default:"one",stale:true};ui=render();assert.ok(ui.fast.props.disabled && !ui.measure.props.disabled);
values[0]={...list,default:"two",subscription:"one",connected:true};ui=render();assert.ok(!ui.connect.props.disabled && ui.one.props.disabled);
values[0]={installed:false,rows:[]};ui=render();assert.ok(ui.install);assert.ok(!ui.connect && !ui.measure);
values[0]={installed:true,rows:[],name:"",connected:false};ui=render();assert.ok(ui.url && ui.add && !ui.open);assert.ok(!ui.connect && !ui.install);
console.log("Panel: install prompt, subscription import, default picker and rescan verified");

assert.ok(ui["lang-ru"].props.disabled);
ui["lang-en"].props.onClick();
assert.equal(storedLanguage,"en");
assert.equal(render().url.props.label,"Subscription URL");
render()["lang-steam"].props.onClick();
assert.equal(storedLanguage,"steam");
assert.equal(render().url.props.label,"Ссылка подписки");
globalThis.document.documentElement.lang="fr-FR";
assert.equal(render().url.props.label,"Subscription URL");
values.splice(1);
assert.ok(render()["lang-steam"].props.disabled);
console.log("Language: legacy preference, manual override, Match Steam, fallback and reopen verified");

values.length=0;effects.length=0;poll=undefined;
const callCount=calls.length;
const disabled=render(false);
effects.forEach(fn=>fn());
assert.equal(poll,undefined);
assert.equal(calls.length,callCount);
for(const id of ["servers","options","connect","one","measure","order","search","fast"]){
 assert.equal(disabled[id].props.disabled,true,id);
}
console.log("Off: panel controls visible and disabled, no RPC or polling interval");
