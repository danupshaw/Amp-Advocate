import {CSS} from "./style.js";
import {AMP_CSS,RELEASE_020_CSS,RELEASE_030_CSS,RELEASE_040_CSS} from "./amp-style.js";
import {icons} from "./icons.js";
import {NavigationHost,navDefaults} from "./navigation-host.js";
import {help,capabilityHelp,manual} from "./help.js";
import {profileEditor,editProfile,stagePortable} from "./profiles.js";
import {modelFor,expandedCard,compactCard,setupMediaArt,pos,time as mediaTime} from "./media-card.js";
import {ArtworkLoader} from "./artwork.js";
import {pendingIndicator} from "./pending.js";
const base=new URL(".",import.meta.url).href;
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const svg=k=>'<svg aria-hidden="true" viewBox="0 0 24 24">'+(Object.hasOwn(icons,k)?icons[k]:icons["speaker"])+'</svg>';
const btn=(action,label,cls="",id="")=>'<button class="'+cls+'" data-action="'+action+'" data-id="'+esc(id)+'">'+esc(label)+'</button>';
const option=(v,label,selected)=>'<option value="'+esc(v)+'" '+(selected===v?'selected':'')+'>'+esc(label)+'</option>';
const clone=x=>JSON.parse(JSON.stringify(x));
const uid=()=>globalThis.crypto?.randomUUID?.()||"amp-"+Date.now()+"-"+Math.random().toString(36).slice(2);
const PAGES=["Overview","Sound","Equalization","Speakers","Zones","Video","Remote","Automation","Display","Amplifier settings"];
const oldPage=p=>({Inputs:"Overview",Sources:"Overview",Diagnostics:"Amplifier settings"}[p]||p);
const role=c=>c.semantic||c.id.split(":").pop();
const roleOrder=["power","volume","mute","source","sound","sound_mode","sound_category"];
const noHelp=c=>["power","volume","mute","source"].includes(role(c));
const appearanceModes=["classic","gradient","artwork","blur"];
const sameRef=(a,b)=>a&&b&&a.domain===b.domain&&a.platform===b.platform&&a.unique_id===b.unique_id;
const info=(key,label,body=help[key])=>body?'<button class="info-button" type="button" data-action="help" data-help="'+esc(body)+'" data-title="'+esc(label)+'" aria-label="Help: '+esc(label)+'">ⓘ</button>':"";
const identity=(a)=>{const m=a.model||"",brand=a.manufacturer||"";return (m.toLowerCase().startsWith(brand.toLowerCase())?m:[brand,m].filter(Boolean).join(" "))||"Custom amplifier"};
/* Patch existing nodes in place. No innerHTML replacement on state refresh. Keep
 * native select identity, input selection, user-expanded details and scroll. */
function key(n){return n.nodeType===1?(n.dataset.cap||n.dataset.editor||n.dataset.controlCard||n.dataset.stable||n.dataset.cardId||""):""}
function patch(old,fresh,active,force=false){
 if(old.nodeType!==fresh.nodeType||old.nodeName!==fresh.nodeName||key(old)!==key(fresh)){old.replaceWith(fresh.cloneNode(true));return}
 if(old.nodeType===3){if(old.data!==fresh.data)old.data=fresh.data;return}
 if(old.nodeType!==1)return;
 if(old.hasAttribute("data-status-slot")&&fresh.hasAttribute("data-status-slot"))return;
 const interactive=old===active&&["INPUT","SELECT","TEXTAREA"].includes(old.tagName);
 if(interactive&&!force)return;
 if(old.tagName==="IMG"&&old.classList.contains("media-art")&&old.dataset.artworkKey===fresh.dataset.artworkKey&&old.dataset.artworkSources===fresh.dataset.artworkSources)return;
 const retained=new Set(["aria-busy","data-pending-label","data-pending-disabled","data-render-disabled"]);
 if(old.hasAttribute("aria-busy"))old.dataset.renderDisabled=String(fresh.hasAttribute("disabled"));
 if(old.dataset.artReady&&old.dataset.cardId===fresh.dataset.cardId){
   const prior=old.querySelector(".media-art")?.dataset.artworkKey,next=fresh.querySelector(".media-art")?.dataset.artworkKey;
   if(prior===next&&next){retained.add("data-art-ready")}
 }
 for(const a of [...old.attributes])if(a.name!=="open"&&!retained.has(a.name)&&!(a.name==="disabled"&&old.hasAttribute("aria-busy"))&&!fresh.hasAttribute(a.name))old.removeAttribute(a.name);
 for(const a of [...fresh.attributes])if(a.name!=="open"&&old.getAttribute(a.name)!==a.value)old.setAttribute(a.name,a.value);
 const newKids=[...fresh.childNodes],oldKids=()=>[...old.childNodes].filter(n=>!n.dataset||!Object.hasOwn(n.dataset,"runtimeNode"));
 for(let i=0;i<newKids.length;i++){
   const next=newKids[i],current=oldKids()[i];
   if(!current){old.insertBefore(next.cloneNode(true),old.querySelector(":scope > [data-runtime-node]"));continue}
   patch(current,next,active,force)
 }
 while(oldKids().length>newKids.length)oldKids().at(-1).remove();
 if(old.tagName==="SELECT"||old.tagName==="INPUT"||old.tagName==="TEXTAREA"){
   if(old.value!==fresh.value)old.value=fresh.value;
   if(old.tagName==="INPUT")old.checked=fresh.checked;
 }
}
function patchHTML(node,html,active,force=false){const fresh=node.cloneNode(false);fresh.innerHTML=html;patch(node,fresh,active,force)}

const read=(x)=>{try{return JSON.parse(localStorage.getItem(x)||"null")}catch{return null}};
const write=(x,v)=>{try{localStorage.setItem(x,JSON.stringify(v))}catch{}};
const fmt=c=>c.value===null||c.value===undefined?"Unknown":typeof c.value==="boolean"?(c.value?"On":"Off"):String(c.value)+(c.unit?" "+c.unit:"");
const example=()=>({namespace:"audio/my_amplifier",availability_topic:"audio/my_amplifier/availability",available_payload:"online",stale_after:300,controls:[{id:"power",label:"Power",page:"Overview",kind:"toggle",state_topic:"audio/my_amplifier/power/state",command_topic:"audio/my_amplifier/power/set",true_payload:"ON",false_payload:"OFF",risk:"sensitive",consequence:"Turns the amplifier on or off."}]});
try{const font=new FontFace("AmpSignature",'url("'+base+'PlaywriteAUSA.ttf")');font.load().then(f=>document.fonts.add(f)).catch(()=>{})}catch{}
class AmpAdvocate extends HTMLElement {
 constructor(){super();this.attachShadow({mode:"open"});this.data=null;this.ui=read("amp_advocate/ui")||{amp:null,pages:{},scroll:{}};this.settings=false;this.draft=null;this.discovery=[];this.status="";this.saveStatus="";this.saveBusy=false;this.players=[];this.discoveryTier="confirmed";this.pending=false;this.editing=false;this.localOps=new Map();this.palettes=new Map();this.artworkLoader=new ArtworkLoader();this.refreshFailures=0;this.snapshotAt=0;this.retryAt=0;this.refreshFault=null;this.settled=new Map();this.playerFilter={};this.mediaModal=null;this.refreshQueued=false;this._connected=false;}
 set hass(value){this._hass=value;if(this._connected&&!this.data&&!this.loading)this.load();if(this.navHost&&this.data){this.navHost.update(this.data.navigation,value,this.clientWidth);this.shell.classList.toggle("dark",this.theme());this.root.querySelector(".logo").src=base+(this.theme()?"icon-dark.png":"icon.png")}}
 set panel(value){this._panel=value}
 connectedCallback(){
  this._connected=true;this.restoreScroll=true;for(const k of Object.keys(this.ui.pages))this.ui.pages[k]=oldPage(this.ui.pages[k]);this.shadowRoot.innerHTML='<style>'+CSS+AMP_CSS+RELEASE_020_CSS+RELEASE_030_CSS+RELEASE_040_CSS+'</style><div class="shell"><header class="app-header"><button class="icon" data-action="menu" aria-label="Open Amp Advocate navigation">'+svg("list")+'</button><div class="heading"><img class="logo" alt="" src="'+base+'icon.png"><h1>Amp Advocate</h1></div><span class="version"></span></header><div class="top-space"></div><div class="amp-scroll"><main class="content"></main></div><div class="bottom-space"></div><div class="savebar" hidden></div><div class="save-toast" role="status" hidden></div><div class="command-toast" role="status" hidden></div><dialog class="app-dialog"></dialog><dialog class="player-dialog media-popup" aria-label="Expanded secondary media player"></dialog></div>';
  this.root=this.shadowRoot;this.shell=this.root.querySelector(".shell");this.scroll=this.root.querySelector(".amp-scroll");this.content=this.root.querySelector("main");this.dialog=this.root.querySelector(".app-dialog");this.mediaDialog=this.root.querySelector(".media-popup");this.savebar=this.root.querySelector(".savebar");
  if(!this.boundEvents){this.root.addEventListener("click",e=>this.click(e));this.root.addEventListener("change",e=>this.change(e));this.root.addEventListener("input",e=>this.input(e));this.root.addEventListener("focusout",()=>this.queue());this.root.addEventListener("toggle",e=>{const k=e.target.dataset?.stable;if(k&&e.target.tagName==="DETAILS"){this.ui.details??={};this.ui.details[this.ui.amp+":"+k]=e.target.open;this.persist()}},true);this.boundEvents=true;}
  this.root.addEventListener("pointercancel",()=>{this.editing=false;this.activeSlider=null;this.queue()});
  this.mediaDialog.addEventListener("cancel",e=>{e.preventDefault();this.closeMedia()});this.mediaDialog.addEventListener("close",()=>{if(this.mediaModal)this.closeMedia()});
  this.beforeUnload=e=>{if(this.settings&&this.dirty){e.preventDefault();e.returnValue=""}};window.addEventListener("beforeunload",this.beforeUnload);
  this.scroll.onscroll=()=>{if(!this.settings){this.ui.scroll[this.ui.amp+":"+this.page()]=this.scroll.scrollTop;this.persist()}};
  this.dialog.addEventListener("cancel",e=>{e.preventDefault();if(this.finishConfirmation)this.finishConfirmation(false);else this.dialog.close("cancel")});
  // Existing Floating Nav Bar host uses a single mount. Reserve top below the header and bottom independently.
  this.navMount=document.createElement("div");this.navMount.style.display="contents";this.shell.append(this.navMount);
  this.navHost=new NavigationHost(this.navMount,clearance=>{for(const side of ["top","bottom"]){this.root.querySelector("."+side+"-space").style.minHeight=clearance[side]+"px";const mount=this.navMount.querySelector(".hosted-navigation."+side);if(mount)this.root.querySelector("."+side+"-space").append(mount)}},(side,error)=>{if(error)this.show(side+" navigation: "+error)});
  this.resize=new ResizeObserver(()=>{if(this.data)this.navHost.update(this.data.navigation,this._hass,this.clientWidth)});this.resize.observe(this);
  this.render();if(this._hass)this.load();
 }
 disconnectedCallback(){window.removeEventListener("beforeunload",this.beforeUnload);this.finishConfirmation?.(false);clearTimeout(this.saveTimer);clearTimeout(this.commandTimer);clearInterval(this.playClock);this.playClock=null;this._connected=false;this.unsubscribe?.();this.unsubscribe=null;this.resize?.disconnect();this.navHost?.disconnect();clearTimeout(this.timer);this.timer=null;clearInterval(this.periodic);this.periodic=null;this.artworkLoader.clear()}
 async req(op,payload={}){return this._hass.callWS({type:"amp_advocate/request",op,payload})}
 async load(){if(this.loading)return;this.loading=true;try{this.data=await this.req("snapshot");this.snapshotAt=Date.now();if(!this._connected)return;this.status="";this.render();if(!this.playClock)this.playClock=setInterval(()=>this.updateProgress(),1000);if(!this.unsubscribe&&this._hass.connection?.subscribeMessage){this.unsubscribe=await this._hass.connection.subscribeMessage(()=>this.queue(),{type:"amp_advocate/subscribe"});if(!this._connected){this.unsubscribe();this.unsubscribe=null}}if(!this.periodic)this.periodic=setInterval(()=>this.queue(),5000)}catch(e){this.show(e.message||"Could not connect to Amp Advocate.")}finally{this.loading=false}}
 queue(){if(!this._connected)return;if(this.pulling){this.refreshQueued=true;return}if(this.timer)return;this.timer=setTimeout(()=>{this.timer=null;this.pull()},Math.max(250,this.retryAt-Date.now()))}
 async loadPlayers(){try{this.players=(await this.req("players"))||[]}catch{/* Media selection remains optional; stored association is preserved. */}}
 async pull(){
  if(!this._connected)return;
  if(this.pulling){this.refreshQueued=true;return}
  if(Date.now()<this.retryAt){this.queue();return}
  this.pulling=true;let stage="snapshot";
  try{
   const next=await this.req("snapshot");
   if(!next||!Array.isArray(next.amplifiers))throw Error("Invalid snapshot");
   if(this._connected){this.data=next;this.snapshotAt=Date.now();stage="render";if(!this.settings)this.render(false);this.refreshFailures=0;this.retryAt=0;this.refreshFault=null;this.updateConnection()}
  }catch(e){
   this.refreshFailures++;this.retryAt=Date.now()+Math.min(30000,1000*2**Math.min(this.refreshFailures-1,5));
   this.refreshFault={operation:stage,error:stage==="render"?"Presentation update failed":"Snapshot unavailable",at:Date.now(),retries:this.refreshFailures,retryAt:this.retryAt};
   this.updateConnection();this.refreshQueued=true
  }finally{this.pulling=false;if(this.refreshQueued){this.refreshQueued=false;this.queue()}}
 }
 updateConnection(){
  const el=this.root?.querySelector(".refresh-health");if(!el)return;
  const impaired=this.refreshFailures>=3||this.amp()?.snapshot_health?.degraded;
  el.hidden=!impaired;el.textContent=impaired?"Updates delayed — last reported state shown":"";
 }
 persist(){write("amp_advocate/ui",this.ui)}
 amp(){return this.data?.amplifiers.find(a=>a.id===this.ui.amp&&!a.hidden)}
 page(){return oldPage(this.ui.pages[this.ui.amp]||this.amp()?.default_page||"Overview")}
 theme(){let t=this.draft?.theme||this.data?.theme||"auto";return t==="dark"||(t==="auto"&&(this._hass?.themes?.darkMode??matchMedia("(prefers-color-scheme: dark)").matches))}
 show(msg){this.status=String(msg);const el=this.content?.querySelector(".status-area");if(el){el.textContent=this.status;el.hidden=!this.status}else if(this._connected)this.render()}
 render(force=true){
  if(!this._connected)return;
  const before=this.scroll.scrollTop;this.shell.classList.toggle("dark",this.theme());this.root.querySelector(".logo").src=base+(this.theme()?"icon-dark.png":"icon.png");this.root.querySelector(".version").textContent=this.data?"v"+this.data.version:"";
  if(!this.data){this.content.innerHTML='<div class="status-area" role="status">'+esc(this.status||"Connecting to Home Assistant…")+'</div>'+btn("reload","Retry");return}
  const visible=this.data.amplifiers.filter(a=>!a.hidden);
  if(!this.amp())this.ui.amp=visible.find(a=>a.id===this.data.default)?.id||visible[0]?.id||null;
  const a=this.amp();if(a&&!a.pages.includes(this.page()))this.ui.pages[a.id]="Overview";
  let html='<div class="amp-nav"><label><span>Amplifier</span><select data-action="amp">'+(visible.length?visible.map(x=>option(x.id,x.name,this.ui.amp)).join(""):option("","No amplifier",null))+'</select></label><label><span>Page</span><select data-action="page" '+(!a?"disabled":"")+'>'+((a?.pages||["Overview"]).map(p=>option(p,p,this.page())).join(""))+'</select></label>'+btn("settings",this.settings?"Back to amplifier":"Settings",this.settings?"selected":"")+'</div><div class="refresh-health" role="status" hidden></div><div class="status-area" role="status" '+(!this.status?"hidden":"")+'>'+esc(this.status)+'</div>';
  if(this.settings)html+=this.manager();
  else if(!a)html+='<div class="amp-card hero"><h2>Your amplifier control center.</h2><p>Add a supported Denon, Marantz or custom MQTT amplifier to get started.</p>'+btn("settings","Open Amplifier Manager","primary")+'</div>';
  else{
   if(this.page()!=="Overview")html+='<div class="title-row"><div><h2 class="amp-name">'+(a.icon?svg(a.icon):"")+esc(a.name)+'</h2><div class="meta">'+esc(identity(a))+'</div></div><span class="connection '+(a.available?"online":"")+'">'+(a.available?"State available":"Unavailable")+'</span></div>';
   if(a.adapter==="denon"&&["Sound","Equalization","Speakers","Video","Remote"].includes(this.page()))html+='<div class="page-refresh">'+btn("refresh-page","Refresh controls")+info("refresh","Refresh controls")+'</div>';
   if(this.page()==="Amplifier settings")html+='<div class="amp-card"><h2>Amplifier preferences</h2>'+btn("edit-current","Edit this amplifier","primary")+'</div>'+this.controls(a)+this.diagnostics(a);
   else if(this.page()==="Overview")html+=this.overview(a);
   else if(this.page()==="Remote")html+=this.remote(a);
   else html+=this.controls(a);
  }
  patchHTML(this.content,html,this.activeSlider||this.root.activeElement,force);
  for(const d of this.content.querySelectorAll("details[data-stable]")){const saved=this.ui.details?.[this.ui.amp+":"+d.dataset.stable];if(saved!==undefined&&d.open!==saved)d.open=saved;}
  if(this.settings)this.addFieldHelp();
  this.savebar.hidden=!this.settings;
  this.savebar.style.display=this.settings?"flex":"none";
  patchHTML(this.savebar,this.settings?'<div class="save-actions">'+btn("save","Save changes","primary")+btn("discard","Discard changes")+'</div>':"",this.root.activeElement,force);
  for(const b of this.savebar.querySelectorAll("button"))b.disabled=this.saveBusy;
  this.shell.classList.toggle("settings-open",this.settings);
  this.scroll.scrollTop=this.restoreScroll?(this.ui.scroll[this.ui.amp+":"+this.page()]||0):before;this.restoreScroll=false;
  if(this.navHost)this.navHost.update(this.data.navigation,this._hass,this.clientWidth);
  this.persist();
  if(this.mediaModal)this.renderMedia();
  setupMediaArt(this.root,this.palettes,this.artworkLoader);this.applyPending();this.updateConnection();this.updateProgress();for(const input of this.root.querySelectorAll(".volume-level input[type=range]"))input.style.setProperty("--slider-level",((input.value-input.min)/(input.max-input.min)*100)+"%");
 }
 control(c){
  const dis=!c.writable||c.status!=="available";
  const attr=' data-cap="'+esc(c.id)+'" '+(dis?"disabled":"");
  let body="";
  if(c.kind==="toggle")body='<div class="toggle"><button data-action="toggle" data-value="true" '+attr+' class="'+(c.value===true?"selected":"")+'">On</button><button data-action="toggle" data-value="false" '+attr+' class="'+(c.value===false?"selected":"")+'">Off</button></div>';
  else if(c.kind==="select")body='<select aria-label="'+esc(c.label)+'" data-action="cap" '+attr+'>'+(!c.options.includes(c.value)?option("",fmt(c),""):"")+c.options.map(x=>option(x,x,c.value)).join("")+'</select>';
  else if(c.kind==="number"&&(typeof c.value==="number"||c.hardware_capability==="supported")&&c.minimum!==null&&c.maximum!==null&&c.minimum<=c.maximum){const val=typeof c.value==="number"?Math.max(c.minimum,Math.min(c.maximum,c.value)):c.minimum;const level=c.maximum===c.minimum?0:(val-c.minimum)/(c.maximum-c.minimum)*100;
   const known=typeof c.value==="number";const ranges=' min="'+c.minimum+'" max="'+c.maximum+'" step="'+(c.step||1)+'"'+(known?' value="'+val+'"':' aria-valuetext="Not reported"');
   body='<div class="number-row"><div class="console-fader horizontal '+(known?"":"unknown supplemental-unknown")+'"><div class="fader-track" style="--level:'+level+'%"><input type="range" aria-label="'+esc(c.label)+' slider" data-action="cap" '+attr+ranges+'></div><div class="ticks"></div></div><input type="number" aria-label="'+esc(c.label)+' exact value" data-action="cap" '+attr+ranges+'></div>';
  }else if(c.kind==="button")body='<button data-action="remote" '+attr+'>'+esc(c.label)+'</button>';
  else body='<div class="control-readout">'+esc(fmt(c))+'</div>';
  const supplemental=c.hardware_capability==="supported";
  const soundHint={retrieving:"Retrieving…","temporarily unavailable":"Temporarily unavailable",stale:"Reading stale",unverified:"Not yet verified","communication failure":"Receiver connection unavailable"};
  const hint=supplemental?(soundHint[c.availability]||(c.writable?"":"Read only")):c.status!=="available"?"Currently unavailable":!c.writable&&c.kind!=="readout"?"Read only":"";
  return '<div class="control" data-stable="'+esc(c.id)+'"><div class="control-title"><span>'+esc(c.label)+(noHelp(c)?"":info("cap",c.label,capabilityHelp(c)))+'</span>'+(c.kind==="number"?'<span class="value '+(role(c)==="volume"?"large":"")+'">'+esc(fmt(c))+'</span>':"")+'</div>'+body+(supplemental?'<div class="hint supplemental-hint"><span data-supplemental-spinner="'+esc(c.id)+'" class="supplemental-indicator"></span><span role="status">'+esc(hint)+'</span></div>':hint?'<div class="hint">'+esc(hint)+'</div>':"")+(Object.hasOwn(this.amp()?.restore_values||{},c.id)&&c.writable?btn("restore","Restore previous value","",c.id):"")+'</div>';

 }
 controls(a,exclude=[]){
  const p=this.page(),cs=a.capabilities.filter(c=>c.pages.includes(p)&&!exclude.includes(c.id)&&!(p==="Amplifier settings"&&c.kind==="readout"));
  let cards="",speakerCard="";
  if((p==="Speakers"||p==="Overview")){const i=cs.find(c=>c.semantic==="input_signal"||c.label.toLowerCase().includes("input signal")),o=cs.find(c=>c.semantic==="active_speakers"||c.label.toLowerCase().includes("active speakers"));if(i&&o&&typeof i.value==="string"&&typeof o.value==="string"){
   const inp=i.value.split(/\s+/),out=o.value.split(/\s+/);speakerCard+='<section class="amp-card"><h2>Signal and output channels</h2><div class="speaker-map">'+[...new Set([...out,...inp])].map(x=>'<div class="speaker-tile '+(inp.includes(x)?"native":"upmixed")+'">'+svg("speaker")+esc(x)+'<div>'+(!out.includes(x)?"Input only":inp.includes(x)?"Native":/^(SW[0-9]*|LFE)$/i.test(x)?"Bass routing":"Additional output")+'</div></div>').join("")+'</div><p class="meta">Reported input and active output. Additional channels may be upmixed; bass routing is not proof of upmixing.</p></section>'}}
  if(p==="Equalization"){
   const bands=cs.filter(c=>c.id.startsWith("eq:"));
   if(bands.length){cards+='<section class="amp-card eq-card"><h2>Graphic equalizer</h2><label class="field">Channel<select data-action="eq-channel">'+Object.entries(a.eq_channels||{}).map(([i,n])=>option(i,n,String(a.eq_channel))).join("")+'</select></label><div class="eq-plot" aria-label="Reported equalizer response">'+bands.map(c=>'<div class="eq-band"><div class="value">'+esc(fmt(c))+'</div><input type="range" orient="vertical" aria-label="'+esc(c.label)+' gain" data-action="cap" data-cap="'+esc(c.id)+'" min="-20" max="6" step=".5" value="'+c.value+'" '+(!c.writable?"disabled":"")+'><div class="eq-label">'+esc(c.label)+'</div></div>').join("")+'</div><p class="meta">Adjust a band on release. The full current curve is read, updated and verified as one receiver transaction.</p></section>'}
  }
  const groups=new Map();
  for(const c of cs){if(c.id.startsWith("eq:"))continue;const g=c.zone!=="Main"?c.zone:c.group?c.group:c.kind==="readout"?"Signal & status":c.id.includes(":volume")||c.id.includes(":mute")||c.id.includes(":power")?"Amplifier controls":p==="Overview"?"Source & sound":c.group||p; if(!groups.has(g))groups.set(g,[]);groups.get(g).push(c)}
  for(const [g,list] of groups)cards+='<section class="amp-card '+(g==="Amplifier controls"?"hero":"")+'"><h2>'+esc(g)+'</h2>'+list.map(c=>this.control(c)).join("")+'</section>';
  cards+=speakerCard;
  if(p==="Amplifier settings"&&!cs.length)return "";
  return '<div class="amp-grid">'+(cards||'<div class="empty">No available controls on this page.</div>')+'</div>';
 }
 mediaLook(a){return {card_appearance:a.media_appearance||"classic",layout:"balanced",density:"adaptive"}}
 overview(a){
  const core=a.capabilities.filter(c=>c.pages.includes("Overview")&&roleOrder.includes(role(c))&&c.zone==="Main").sort((x,y)=>roleOrder.indexOf(role(x))-roleOrder.indexOf(role(y)));
  const selectors=core.filter(c=>!["power","volume","mute"].includes(role(c)));
  const controls='<div class="amplifier-selectors">'+selectors.map(c=>this.control(c)).join("")+'</div>';
  const primary=modelFor(a,"primary"),secondary=modelFor(a,"secondary"),look=this.mediaLook(a);
  return expandedCard(primary,look,this.theme(),controls)+(secondary?compactCard(secondary,look,this.theme()):"")+this.controls(a,core.map(c=>c.id));
 }
 renderMedia(){
  const a=this.data?.amplifiers.find(x=>x.id===this.mediaModal),p=a&&modelFor(a,"secondary");
  if(!p){this.closeMedia();return}
  const y=this.mediaDialog.scrollTop;patchHTML(this.mediaDialog,expandedCard(p,this.mediaLook(a),this.theme())+'<div class="media-dialog-feedback command-toast" role="status" hidden></div>',this.activeSlider||this.root.activeElement,false);
  this.mediaDialog.scrollTop=y;this.showCommandToast();
 }
 openMedia(aid){
  if(this.dialog.open||this.mediaDialog.open)return;
  const a=this.data?.amplifiers.find(x=>x.id===aid);if(!a||!modelFor(a,"secondary"))return;
  this.mediaModal=aid;this.mediaScroll=this.scroll.scrollTop;this.renderMedia();this.mediaDialog.showModal();this.showCommandToast();this.scroll.classList.add("modal-locked");setupMediaArt(this.root,this.palettes,this.artworkLoader);this.applyPending();
 }
 closeMedia(){
  const y=this.mediaScroll;this.mediaModal=null;if(this.mediaDialog.open)this.mediaDialog.close();this.scroll.classList.remove("modal-locked");if(Number.isFinite(y))this.scroll.scrollTop=y;this.queue()
 }
 updateProgress(){
  if(!this.data)return;
  for(const a of this.data.amplifiers)for(const target of ["primary","secondary"]){
   const p=modelFor(a,target);if(!p||!p.duration)continue;const v=pos(p);if(v===null)continue;
   for(const x of this.root.querySelectorAll("[data-elapsed],[data-remaining]")){if(x.dataset.elapsed===p.id)x.textContent=mediaTime(v);if(x.dataset.remaining===p.id)x.textContent="−"+mediaTime(p.duration-v)}
   for(const x of this.root.querySelectorAll('input[data-media-key="seek"]'))if(x.dataset.amp===a.id&&x.dataset.mediaTarget===target&&x!==this.activeSlider&&!this.isPending(a.id,"media:"+target+":seek"))x.value=v;
  }
 }
 secondaryEditor(c,i){
  const own=this.data?.amplifiers.find(a=>a.id===c.id)?.integrated_player;
  const forbidden=new Set(this.players.filter(p=>sameRef(p.ref,own?.ref)||p.device_id&&p.device_id===c.device_id).map(p=>p.identity).filter(Boolean));
  const choices=this.players.filter(p=>!sameRef(p.ref,own?.ref)&&!forbidden.has(p.identity));
  const selected=this.players.find(p=>sameRef(p.ref,c.paired_player));
  const query=this.playerFilter[c.id]||"",q=query.toLowerCase();
  const filtered=choices.filter(p=>sameRef(p.ref,c.paired_player)||[p.name,p.integration,p.model,p.entity].some(v=>String(v||"").toLowerCase().includes(q)));
  const groups=new Map();for(const p of filtered){const k=p.identity||p.id||JSON.stringify(p.ref);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(p)}
  const options=[...groups.values()].map(rows=>{const body=rows.map(p=>option(String(this.players.indexOf(p)),[p.name,p.integration,p.model,p.group?"Speaker group":"",!p.available?"Unavailable":"",rows.length>1||this.players.filter(x=>x.name===p.name&&x.integration===p.integration).length>1?p.entity:""].filter(Boolean).join(" · "),sameRef(p.ref,c.paired_player)?String(this.players.indexOf(p)):null)).join("");return rows.length>1?'<optgroup label="'+esc(rows[0].name+" — alternate integrations")+'">'+body+'</optgroup>':body}).join("");
  const missing=c.paired_player&&!choices.some(p=>sameRef(p.ref,c.paired_player));
  return '<div class="secondary-settings"><label class="field"><span class="field-title">Secondary media player '+info("pair","Secondary media player")+'</span><input type="search" placeholder="Search media players" aria-label="Search media players" data-player-search="'+esc(c.id)+'" value="'+esc(query)+'"></label><label class="field"><select aria-label="Secondary media player" data-action="secondary" data-i="'+i+'">'+option("","None",c.paired_player?null:"")+(missing?option("missing",(selected?.name||"Previously selected player")+" · unavailable / amplifier itself","missing"):"")+options+'</select></label><small class="muted">'+filtered.length+' matching entities · Integration and group labels distinguish alternatives.</small><label class="field">Media card appearance<select data-i="'+i+'" data-key="media_appearance">'+appearanceModes.map((v,j)=>option(v,["Classic","Artwork gradient","Full artwork","Blurred artwork"][j],c.media_appearance||"classic")).join("")+'</select></label></div>'
 }
 remote(a){
  const zones=[...new Set(a.capabilities.filter(c=>["power","source","volume","mute"].includes(role(c))).map(c=>c.zone))];if(!zones.includes("Main"))zones.unshift("Main");
  const zone=zones.includes(this.ui.remoteZone?.[a.id])?this.ui.remoteZone[a.id]:"Main";
  const cs=a.capabilities.filter(c=>c.zone===zone&&(c.pages.includes("Remote")||["power","source","volume","mute"].includes(role(c))));
  const find=k=>cs.find(c=>role(c)===k);
  const button=k=>{const c=cs.find(x=>x.id==="remote:"+k);return c?'<button data-action="remote" data-cap="'+esc(c.id)+'" '+(!c.writable||c.status!=="available"?"disabled":"")+'>'+esc(k==="info"?"Info":k==="options"?"Option":c.label[0].toUpperCase()+c.label.slice(1))+'</button>':'<span class="blank"></span>'};
  const volume=find("volume"),quick=cs.find(c=>c.id==="quick_recall")||cs.find(c=>["quick_select","smart_select"].includes(role(c))),category=find("sound_category");
  const adjust=(d,l)=>volume?.writable&&typeof volume.value==="number"?'<button data-action="volume-step" data-cap="'+esc(volume.id)+'" data-value="'+d+'">'+l+'</button>':"";
  const categoryButtons=category?'<div class="quick-grid">'+category.options.map(x=>'<button data-action="select-button" data-cap="'+esc(category.id)+'" data-value="'+esc(x)+'" '+(!category.writable?"disabled":"")+' class="'+(x===category.value?"selected":"")+'">'+esc(x)+'</button>').join("")+'</div>':"";
  const quickButtons=quick?'<div class="control-title">Quick Select '+info("quick_recall","Quick Select")+'</div><div class="quick-grid">'+quick.options.slice(0,4).map(x=>'<button data-action="select-button" data-cap="'+esc(quick.id)+'" data-value="'+esc(x)+'" '+(!quick.writable||quick.status!=="available"?"disabled":"")+' class="'+(x===quick.value?"selected":"")+'">'+esc(x)+'</button>').join("")+'</div>'+(!quick.writable||quick.status!=="available"?'<div class="hint">'+esc(quick.detail||"Preset recall unavailable; refresh to check receiver support.")+'</div>':""):"";
  return '<section class="amp-card receiver-remote">'+(find("source")?this.control(find("source")):"")+(zones.length>1?'<label class="field"><span class="field-title">Zone '+info("zone","Receiver zone")+'</span><select data-action="remote-zone">'+zones.map(z=>option(z,z==="Main"?"Main Zone":z,zone)).join("")+'</select></label>':"")+
   '<div class="remote-power">'+["power","mute"].map(k=>find(k)?this.control(find(k)):"").join("")+'</div><div class="actions remote-volume">'+adjust(-1,"Volume −")+ (volume?'<span class="value">'+esc(fmt(volume))+'</span>':"")+adjust(1,"Volume +")+'</div>'+
   (zone==="Main"&&cs.some(c=>c.id.startsWith("remote:"))?'<div class="remote-grid">'+button("info")+'<span></span>'+button("options")+'<span></span>'+button("up")+'<span></span>'+button("left")+button("enter")+button("right")+'<span></span>'+button("down")+'<span></span>'+button("back")+'<span></span>'+button("setup")+'</div>':"")+
   cs.filter(c=>["monitor","sleep_timer","next_input"].includes(role(c))||c.id==="monitor").map(c=>this.control(c.id==="monitor"?{...c,label:"HDMI Out"}:c)).join("")+categoryButtons+quickButtons+
   '</section>';
 }
 diagnostics(a){
  const report=a.refresh_report||{};
  const problems=[...(report.errors||[]),...(a.snapshot_health?.issues||[]),...(this.refreshFault?[this.refreshFault]:[])];
  const errorDetails=problems.length?'<details data-stable="refresh-errors"><summary>Refresh details ('+problems.length+')</summary>'+problems.map(x=>'<div class="control"><strong>'+esc(x.operation)+'</strong><div>'+esc(x.error)+' · '+esc(new Date(x.timestamp?x.timestamp*1000:x.at||0).toLocaleString())+'</div><div class="hint">'+esc(x.retry||"Automatic retry")+(x.count||x.retries?' · '+esc(x.count||x.retries)+' attempt(s)':"")+'</div></div>').join("")+'</details>':"";
  const timestamp=t=>t?new Date(t*1000).toLocaleString():"Not recorded";
  const soundDetails=(a.supplemental_diagnostics||[]).map(x=>'<details data-stable="sound-report:'+esc(x.key)+'"><summary>'+esc(x.label)+' — '+esc(x.availability)+'</summary><div class="control"><div>'+esc(x.hardware_capability)+' · '+esc(x.evidence)+'</div><div>'+esc(x.applicability)+' · '+esc(x.applicability_reason)+'</div><div>'+esc(x.visible?"Visible":"Hidden")+' · '+esc(x.writable?"Writable":"Read only")+'</div><div>Last verified: '+esc(x.last_verified_value??"Not reported")+' · '+esc(timestamp(x.last_success))+'</div><div>Query: '+esc(x.query)+' · '+esc(timestamp(x.last_query))+' · '+esc(x.query_result)+'</div><div>'+esc(x.failure_reason)+' · '+esc(x.retry)+' · '+esc(x.attempts)+' attempt(s)</div><div>'+esc(x.invalidation)+' · Context '+esc(x.context_generation)+'</div>'+x.events.map(e=>'<div class="hint">'+esc(timestamp(e.timestamp))+' · '+esc(e.result)+' · '+esc(e.reason)+'</div>').join("")+'</div></details>').join("");
  return '<details class="amp-card advanced-diagnostics" data-stable="advanced-diagnostics"><summary>Advanced Diagnostics '+info("diagnostics","Advanced Diagnostics")+'</summary><div class="body"><p>'+esc(identity(a))+'</p><p>Firmware: '+esc(a.firmware||"Not reported")+'</p><p>Adapter: '+esc(a.adapter)+' · '+esc(this.data.fab_version||"No Denon dependency")+'</p><p>Refresh duration: '+esc(a.refresh_seconds??"Not measured")+' s</p><p>'+esc(report.connection||"No independent refresh requested.")+'</p><p>'+esc(report.optional_missing?.length?report.optional_missing.length+" optional responses missing; support remains unknown.":"")+'</p>'+errorDetails+'<label class="field"><span class="field-title">Refresh scope '+info("refresh","Capability refresh")+'</span><select data-action="refresh-scope">'+[["Amplifier settings","General and supplemental capabilities"],["Sound","Sound processing"],["Speakers","Speaker configuration"],["Equalization","Equalization"],["Video","Video and HDMI"],["Overview","Input and general state"],["Remote","Remote and presets"]].map(([v,l])=>option(v,l,this.refreshScope||"Amplifier settings")).join("")+'</select></label><div class="actions">'+btn("refresh","Refresh capabilities","primary")+btn("diagnostics","Export sanitized report")+'</div><div role="status" class="refresh-feedback">'+esc(this.refreshStatus||"")+'</div><details data-stable="reported"><summary>Reported controls and device status</summary><div class="body">'+a.capabilities.map(c=>'<div class="control"><strong>'+esc(c.label)+'</strong>'+info("cap",c.label,capabilityHelp(c))+'<div>'+esc(fmt(c))+'</div><div class="hint">'+esc(c.transport)+' · '+esc(c.evidence)+' · '+esc(c.status)+' · '+(c.writable?"Writable":"Read only")+' · '+esc(c.verification)+'</div></div>').join("")+'</div></details>'+(a.candidates?.length?'<details data-stable="matrix"><summary>Supplemental capability matrix '+info("matrix","Supplemental capability matrix")+'</summary><div class="body">'+a.candidates.map(c=>'<div class="control">'+esc(c.label)+' · '+esc(c.status)+'</div>').join("")+'</div></details>':"")+(soundDetails?'<details data-stable="sound-reports"><summary>Supplemental sound retrieval</summary>'+soundDetails+'</details>':"")+(a.adapter==="denon"?'<a href="'+manual+'" target="_blank" rel="noopener noreferrer">Denon AVR-X3900H manual</a>':"")+'</div></details>';
 }
 manager(){
  if(!this.draft)return '<div class="amp-card">Loading settings…</div>';
  const d=this.draft,choices=this.discovery.filter(x=>!d.amplifiers.some(c=>c.device_id===x.device_id));
  return '<section class="amp-card"><div class="title-row"><h2>Amplifier Manager</h2>'+info("discovery","Amplifier Manager")+'</div><div class="actions">'+btn("discover","Refresh discovery")+btn("add-mqtt","Add MQTT profile")+'</div><label class="field"><span class="field-title">Discovery filter '+info("discovery","Discovery filters")+'</span><select data-action="discovery-tier">'+[ ["confirmed","Confirmed amplifiers"],["potential","Include potential amplifiers"],["advanced","Advanced: all MQTT devices"]].map(([v,l])=>option(v,l,this.discoveryTier)).join("")+'</select></label><label class="field">Discover existing device<select data-action="add-device"><option value="">Choose a device…</option>'+choices.map(x=>option(String(this.discovery.indexOf(x)),x.name+" — "+(x.profile_id?"MC331":x.adapter==="denon"?"Denon / Marantz":x.classification||"MQTT"),"")).join("")+'</select></label><p class="meta">Only selected devices appear in Amp Advocate. Adding a device does not activate it.</p>'+
   d.amplifiers.map((c,i)=>this.editor(c,i)).join("")+
   '<label class="field">Default amplifier<select data-action="default">'+option("","First visible",d.default||"")+d.amplifiers.map(x=>option(x.id,x.name,d.default)).join("")+'</select></label></section>'+
   '<section class="amp-card"><h2>Appearance '+info("theme","Appearance")+'</h2><label class="field">Theme<select data-action="theme">'+["auto","light","dark"].map(x=>option(x,x==="auto"?"Follow Home Assistant":x,d.theme)).join("")+'</select></label></section>'+
   '<section class="amp-card"><h2>Floating navigation '+info("nav","Floating navigation")+'</h2>'+["top","bottom"].map(side=>{const x=d.navigation[side];return '<details><summary>'+side+' bar</summary><div class="body"><label class="check"><input type="checkbox" data-nav="'+side+'" data-key="enabled" '+(x.enabled?"checked":"")+'> Embed installed Floating Nav Bar</label><label class="check"><input type="checkbox" data-nav="'+side+'" data-key="clearance" '+(x.clearance?"checked":"")+'> Reserve dashboard space</label><div class="fields">'+["mobile","desktop"].map(k=>'<label class="field">'+k+' clearance (px)<input type="number" data-nav="'+side+'" data-key="'+k+'" min="0" max="300" value="'+x[k]+'"></label>').join("")+'</div><label class="field">Generated card YAML<textarea data-nav="'+side+'" data-key="yaml" rows="4">'+esc(x.yaml)+'</textarea></label></div></details>'}).join("")+'</section>'+
   '<section class="amp-card"><h2>Configuration portability '+info("portable","Portable and private backups",help.portable+" "+help.backup+" "+help.import)+'</h2><p class="meta">A portable export omits device bindings and MQTT topics. A local backup includes connection mappings; keep it private. Import stages changes for review and does not transmit commands.</p><div class="actions">'+btn("portable","Export portable profiles")+btn("backup","Export private backup")+btn("import","Import configuration")+'</div></section>';
 }
 editor(c,i){
  const x=this.discovery.find(x=>x.device_id===c.device_id&&x.adapter===c.adapter);
  let details=(x?.reason?'<p class="meta">'+esc(x.reason)+'</p>':"")+'<div class="fields"><label class="field">Display name<input data-i="'+i+'" data-key="name" value="'+esc(c.name)+'"></label><label class="field">Default page<select data-i="'+i+'" data-key="default_page">'+PAGES.map(p=>option(p,p,oldPage(c.default_page||"Overview"))).join("")+'</select></label><label class="field">Maximum volume (%)<input type="number" min="0" max="100" data-i="'+i+'" data-key="volume_limit" value="'+c.volume_limit+'"></label><label class="field">Amplifier icon<select data-i="'+i+'" data-key="icon">'+[["amplifier","Amplifier"],["speaker","Speaker"],["audio-lines","Audio"],["radio","Radio"],["tv","Receiver / TV"]].map(([v,n])=>option(v,n,c.icon||"amplifier")).join("")+'</select></label></div><label class="check"><input type="checkbox" data-i="'+i+'" data-key="hidden" '+(c.hidden?"checked":"")+'> Hide from application</label><label class="check"><input type="checkbox" data-i="'+i+'" data-key="advanced" '+(c.advanced?"checked":"")+' > Enable advanced receiver configuration</label><p class="meta">Advanced configuration can affect audio or video routing. Sensitive changes require confirmation.</p>';
  details+=this.secondaryEditor(c,i);
  if(c._needsMapping&&c.adapter!=="mqtt")details+='<label class="field">Bind to local device<select data-action="rebind" data-i="'+i+'"><option value="">Choose a compatible device…</option>'+this.discovery.map((d,j)=>d.adapter===c.adapter?option(String(j),d.name,String(this.discovery.indexOf(x))):"").join("")+'</select></label>';
  if(c.adapter==="mqtt")details+=profileEditor(c.profile,i,c._profileText,this.openControls);
  else if(c.adapter==="entity"){if(c._entitySchema?.length)details+='<details open><summary>Rebind imported controls</summary><div class="body">'+c._entitySchema.map((m,j)=>'<label class="field">'+esc(m.label)+'<select data-action="rebind-entity" data-i="'+i+'" data-j="'+j+'"><option value="">Choose local entity…</option>'+(x?.entities||[]).map((e,k)=>e.domain===m.domain?option(String(k),e.label,String((x?.entities||[]).findIndex(z=>JSON.stringify(z.ref)===JSON.stringify(m._ref)))):"").join("")+'</select></label>').join("")+'</div></details>';details+='<details><summary>Mapped MQTT entities ('+c.entities.length+')</summary><div class="body">'+(x?.entities||[]).map((e,j)=>{const index=c.entities.findIndex(m=>JSON.stringify(m.ref)===JSON.stringify(e.ref));const m=c.entities[index];return '<div class="control"><label class="check"><input type="checkbox" data-action="entity" data-i="'+i+'" data-j="'+j+'" '+(m?"checked":"")+'>'+esc(e.label)+' · '+esc(e.domain)+'</label>'+(m?'<div class="fields"><label class="field">Page<select data-i="'+i+'" data-map="'+index+'" data-key="page">'+PAGES.map(p=>option(p,p,m.page)).join("")+'</select></label><label class="field">Label<input data-i="'+i+'" data-map="'+index+'" data-key="label" value="'+esc(m.label)+'"></label><label class="field">Safety<select data-i="'+i+'" data-map="'+index+'" data-key="risk">'+option("sensitive","Sensitive",m.risk)+option("routine","Routine",m.risk)+'</select></label><label class="field">Consequence<input data-i="'+i+'" data-map="'+index+'" data-key="consequence" value="'+esc(m.consequence)+'"></label><label class="field"><span class="field-title">Feedback entity '+info("mapping","Separate state feedback")+'</span><select data-action="feedback-map" data-i="'+i+'" data-map="'+index+'" '+(x?.profile_id&&["power","source"].includes(m.semantic)?"disabled":"")+'>'+option("","Same entity",m.state_ref?null:"")+(x?.entities||[]).map((f,k)=>f.ref.unique_id!==m.ref.unique_id&&["sensor","binary_sensor","switch","select","number"].includes(f.domain)?option(String(k),f.label,m.state_ref&&sameRef(f.ref,m.state_ref)?String(k):null):"").join("")+'</select></label></div>':"")+'</div>'}).join("")+(x?"":"<p>Device missing; bindings are preserved.</p>")+'</div></details>';}
  else details+='<p class="meta">'+esc(x?x.manufacturer+" "+x.model:"Existing integration binding preserved")+'</p>';
  const expanded=this.openIds?.has(c.id)?"open":"";
  return '<details class="manager-card" data-editor="'+esc(c.id)+'" '+expanded+'><summary>'+esc(c.name)+' · '+esc(c.adapter==="denon"?"Denon / Marantz":c.adapter==="mqtt"?"MQTT profile":"MQTT entities")+'</summary><div class="body">'+details+'<div class="actions">'+btn("up","Move up","",String(i))+btn("down","Move down","",String(i))+btn("remove","Remove","danger",String(i))+'</div></div></details>';
 }
 rememberOpen(){this.openIds=new Set([...this.content.querySelectorAll("[data-editor][open]")].map(x=>x.dataset.editor));this.openControls=new Set([...this.content.querySelectorAll("[data-control-card][open]")].map(x=>x.dataset.controlCard))}
 async openSettings(){
  if(this.settings){this.leave();return}
  this.settings=true;this.draft=null;this.render();
  try{[this.draft,this.discovery]=await Promise.all([this.req("config"),this.req("discover",{tier:this.discoveryTier,include_existing:true}),this.loadPlayers()]);this.draft=clone(this.draft);this.dirty=false;this.openIds=new Set([this.ui.amp]);this.render();for(const el of this.content.querySelectorAll("[data-editor]"))if(el.dataset.editor===this.ui.amp)el.open=true}catch(e){this.show(e.message||"Unable to load settings")}
 }
 async leave(destination=()=>{}){
  if(this.saveBusy)return false;
  if(this.settings&&this.dirty){
   const result=await this.leaveDialog();
   if(result==="cancel") {this.render();return false}
   if(result==="save"&&!await this.saveDraft())return false;
  }
  this.settings=false;this.draft=null;this.dirty=false;this.restoreScroll=true;destination();this.render();this.pull();return true;
 }
 leaveDialog(){
  this.dialog.innerHTML='<h2>Unsaved settings</h2><p>Save your changes before leaving Settings?</p><div class="leave-options"><button class="primary" value="save">Save and leave</button><button value="discard">Discard and leave</button><button value="cancel">Cancel</button></div>';
  return new Promise(resolve=>{this.dialog.onclose=null;this.finishConfirmation=v=>{this.finishConfirmation=null;const result=typeof v==="string"?v:"cancel";this.dialog.close(result);resolve(result)};this.dialog.querySelectorAll("button").forEach(b=>b.onclick=()=>this.finishConfirmation(b.value));this.dialog.showModal()});
 }
 notifySave(msg,error=false){
  clearTimeout(this.saveTimer);this.saveStatus=msg;this.saveError=error;const el=this.root.querySelector(".save-toast");
  if(!el)return;el.textContent=msg;el.hidden=!msg;el.classList.toggle("error",error);
  if(!error&&msg)this.saveTimer=setTimeout(()=>{this.saveStatus="";el.hidden=true;el.textContent=""},3500)
 }
 notifyCommand(msg,error=false){
  clearTimeout(this.commandTimer);this.commandMessage=msg;this.commandError=error;this.showCommandToast();
  if(msg)this.commandTimer=setTimeout(()=>{this.commandMessage="";this.showCommandToast()},error?9000:3800)
 }
 showCommandToast(){for(const el of this.root.querySelectorAll(".command-toast")){el.textContent=this.commandMessage||"";el.hidden=!this.commandMessage||(this.mediaDialog?.open?!this.mediaDialog.contains(el):this.mediaDialog?.contains(el));el.classList.toggle("error",!!this.commandError)}
 }
 op(aid,key){
  const id=aid+"|"+key,local=this.localOps.get(id),remote=this.data?.amplifiers.find(a=>a.id===aid)?.operations?.[key];
  return local||(this.settled.has(id)&&Date.now()-this.settled.get(id)<6000&&["submitted","awaiting"].includes(remote?.phase)?null:remote)
 }
 isPending(aid,key){return ["received","submitted","awaiting"].includes(this.op(aid,key)?.phase)}
 applyPending(){
  for(const el of this.root.querySelectorAll("[data-cap],[data-media-key]")){
   const aid=el.dataset.amp||this.ui.amp,key=el.dataset.cap||"media:"+el.dataset.mediaTarget+":"+el.dataset.mediaKey,op=this.op(aid,key);
   // For multi-option momentary controls, only the pressed option displays the spinner.
   let pending=this.isPending(aid,key);
   if(pending&&el.tagName==="BUTTON"&&el.dataset.value!==undefined&&(el.closest(".toggle,.quick-grid")||el.dataset.action==="media-command")){
    const v=el.dataset.value;pending=v===String(op.requested)||v===JSON.stringify(op.requested)
   }
   pendingIndicator(el,pending,op?.message)
  }
  for(const el of this.root.querySelectorAll("[data-supplemental-spinner]")){const c=this.amp()?.capabilities.find(x=>x.id===el.dataset.supplementalSpinner);pendingIndicator(el,c?.availability==="retrieving","Retrieving current receiver value")}
  const power=this.root.querySelector(".primary-player .dialog-head button[data-cap]"),powerStatus=this.root.querySelector(".primary-player .power-status"),deviceModel=this.root.querySelector(".primary-player .device-model");
  if(powerStatus&&deviceModel){
   const op=power&&this.op(power.dataset.amp||this.ui.amp,power.dataset.cap),busy=power?.hasAttribute("aria-busy");
   const label=busy?(op?.message||"Waiting for amplifier confirmation…"):"";
   if(powerStatus.textContent!==label)powerStatus.textContent=label;
   powerStatus.hidden=!busy;deviceModel.hidden=!!busy;
  }
  for(const el of this.root.querySelectorAll('button[data-action="save"],button[data-action="discover"],button[data-action="refresh"],button[data-action="refresh-page"],select[data-action="eq-channel"],select[data-action="discovery-tier"]')){
   const action=el.dataset.action;pendingIndicator(el,action==="save"?this.saveBusy:action==="discover"||action==="discovery-tier"?!!this.discoverBusy:!!this.pending)
  }
 }
 async execute(aid,key,value,label,request){
  if(this.isPending(aid,key))return;
  const id=aid+"|"+key,entry={phase:"received",requested:value,message:label};this.settled.delete(id);this.localOps.set(id,entry);this.render(false);
  try{entry.phase="submitted";const result=await request();if(result===null)return;
   const verification=result?.verification||"Command submitted; confirmation unavailable.";
   entry.phase=/unconfirmed|timeout|unverified/i.test(verification)?"unverified":/one-shot|dispatch|no readback/i.test(verification)?"dispatched":"confirmed";
   this.notifyCommand(verification,entry.phase==="unverified");
  }catch(e){entry.phase="failed";this.notifyCommand(e.message||"Command failed.",true)}
  finally{this.localOps.delete(id);this.settled.set(id,Date.now());for(const [k,t] of this.settled)if(Date.now()-t>6000)this.settled.delete(k);this.activeSlider=null;this.editing=false;if(this._connected){this.render(false);this.queue()}}
 }
 async mediaCommand(aid,target,action,value){
  const label=action==="on"?"Powering on…":action==="off"?"Powering off…":action==="volume"?"Changing player volume…":action==="seek"?"Seeking…":"Applying "+action+"…";
  await this.execute(aid,"media:"+target+":"+action,value,label,()=>this.req("playback",{amp:aid,target,action,value}))
 }
 addFieldHelp(){
  const keys={"Default page":"default_page","Maximum volume (%)":"volume_limit","Hide from application":"hidden","Enable advanced receiver configuration":"advanced","Default amplifier":"default","Discover existing device":"discovery","Bind to local device":"mapping","Label":"entity","Safety":"risk","Consequence":"consequence","Dedicated topic namespace":"namespace","Availability topic (optional)":"availability_topic","State timeout (seconds)":"stale_after","Control type":"kind","State topic":"state_topic","Command topic (optional)":"command_topic","State JSON key (optional)":"state_key","Command JSON key (optional)":"command_key","Minimum":"minimum","Maximum":"maximum","Step":"step","Unit":"unit","Scale":"scale","Offset":"offset","Options (comma-separated)":"options","On payload":"true_payload","Off payload":"false_payload","Available when":"when_id","Condition value (JSON or text)":"when_value","MQTT profile JSON":"profile","Control ID":"control_id","Available payload":"available_payload"};
  for(const label of this.content.querySelectorAll("label.field,label.check")){
    if(label.querySelector(".info-button")||label.closest(".amp-nav"))continue;
    const raw=[...label.childNodes].filter(n=>n.nodeType===3),name=raw.map(n=>n.textContent).join("").trim();
    const field=label.querySelector("input,select,textarea");
    const code=keys[name]||(field?.dataset.nav?"nav":field?.dataset.profile!==undefined?"profile":null);
    if(!code)continue;
    const tpl=document.createElement("template");tpl.innerHTML=info(code,name||"Control mapping");
    if(label.classList.contains("field")&&raw.length&&field?.parentNode===label){
      const title=document.createElement("span");title.className="field-title";title.textContent=name;title.append(tpl.content);for(const n of raw)n.remove();label.insertBefore(title,field)
    }else label.append(tpl.content);
  }
 }
 addDevice(n){
  const x=this.discovery[n];if(!x||this.draft.amplifiers.some(c=>c.device_id===x.device_id)){this.show("Device is already selected or unavailable.");return}
  const id=uid();const c={id,name:x.name,adapter:x.adapter,device_id:x.device_id,entry_id:x.entry_id,hidden:false,default_page:"Overview",volume_limit:x.volume_limit??100,advanced:false,icon:"amplifier"};
  if(x.adapter==="entity")c.entities=clone(x.automatic_mappings||[]);
  this.rememberOpen();this.openIds.add(id);this.draft.amplifiers.push(c);this.dirty=true;this.render();
 }
 input(e){let t=e.target;
  if(["cap","media-range"].includes(t.dataset.action)&&t.type==="range"){
   this.editing=true;this.activeSlider=t;t.style.setProperty("--slider-level",((t.value-t.min)/(t.max-t.min)*100)+"%");
   const row=t.closest(".control"),band=t.closest(".eq-band"),volume=t.closest(".volume");
   if(volume){const pct=volume.querySelector(".pct");if(pct)pct.textContent=t.value+(t.dataset.cap?this.amp()?.capabilities.find(c=>c.id===t.dataset.cap)?.unit||"%":"%")}
   else if(row){const n=row.querySelector('input[type=number]');if(n)n.value=t.value;const displayed=row.querySelector(".value");if(displayed)displayed.textContent=t.value+" "+(this.amp().capabilities.find(c=>c.id===t.dataset.cap)?.unit||"");t.parentElement.style.setProperty("--level",(100*(t.value-t.min)/(t.max-t.min))+"%")}
   else if(band)band.querySelector(".value").textContent=t.value+" dB";
  }
  else if(t.dataset.playerSearch!==undefined){this.playerFilter[t.dataset.playerSearch]=t.value;this.rememberOpen();this.render(false)}
  else if(t.dataset.i!==undefined&&t.dataset.key&&t.type!=="checkbox"&&t.tagName!=="SELECT")this.editDraft(t);
  else if(t.dataset.nav&&t.type!=="checkbox")this.editNav(t);
  else if(t.dataset.profile!==undefined&&t.tagName!=="SELECT"){const c=this.draft.amplifiers[Number(t.dataset.profile)];editProfile(c.profile,t.dataset.control,t.dataset.key,t.value,t.type);delete c._profileText;this.dirty=true;}
 }
 editNav(t){const r=this.draft.navigation[t.dataset.nav];r[t.dataset.key]=t.type==="checkbox"?t.checked:t.type==="number"?Number(t.value):t.value;this.dirty=true}
 editDraft(t){
  const c=this.draft.amplifiers[Number(t.dataset.i)];if(!c)return;const k=t.dataset.key;
  const val=t.type==="checkbox"?t.checked:t.type==="number"?Number(t.value):t.value;
  if(k==="profile")c._profileText=val;
  else if(t.dataset.map!==undefined)c.entities[Number(t.dataset.map)][k]=val;
  else c[k]=val;this.dirty=true;
 }
 async change(e){
  const t=e.target,action=t.dataset.action;
  if(action==="eq-channel"){if(this.pending)return;this.pending=true;this.applyPending();try{this.data=await this.req("refresh",{amp:this.amp().id,page:"Equalization",channel:Number(t.value)})}catch(e){this.notifyCommand("Equalizer refresh failed. Try again.",true)}finally{this.pending=false;this.render()}return}
  if(action==="cap"){this.editing=false;this.activeSlider=null;if(t.value===""){this.render();return}await this.command(t.dataset.cap,t.type==="range"||t.type==="number"?Number(t.value):t.value,t.dataset.amp);return}
  if(action==="media-range"){this.activeSlider=null;this.editing=false;await this.mediaCommand(t.dataset.amp,t.dataset.mediaTarget,t.dataset.mediaKey,Number(t.value));return}
  if(action==="amp"||action==="page"){const value=t.value;await this.leave(()=>{if(action==="amp")this.ui.amp=value;else this.ui.pages[this.ui.amp]=value});return}
  if(action==="remote-zone"){this.ui.remoteZone??={};this.ui.remoteZone[this.amp().id]=t.value;this.render();return}
  if(action==="refresh-scope"){this.refreshScope=t.value;return}
  if(action==="secondary"){if(!this.draft||t.value==="missing")return;const c=this.draft.amplifiers[Number(t.dataset.i)];if(!c)return;if(t.value==="")delete c.paired_player;else if(this.players[Number(t.value)])c.paired_player=clone(this.players[Number(t.value)].ref);this.dirty=true;return}
  if(action==="discovery-tier"){if(this.discoverBusy)return;this.discoveryTier=t.value;this.rememberOpen();this.discoverBusy=true;this.applyPending();try{this.discovery=await this.req("discover",{tier:t.value,include_existing:true})}catch(e){this.notifyCommand("Discovery failed. Try again.",true)}finally{this.discoverBusy=false;this.render()}return}
  if(!this.settings||!this.draft)return;
  if(t.dataset.profile!==undefined){const c=this.draft.amplifiers[Number(t.dataset.profile)];editProfile(c.profile,t.dataset.control,t.dataset.key,t.value,t.type);delete c._profileText;this.dirty=true;if(t.dataset.key==="kind"||t.dataset.key==="when_id"){this.rememberOpen();this.render()}return}
  if(action==="feedback-map"){const c=this.draft.amplifiers[Number(t.dataset.i)],m=c.entities[Number(t.dataset.map)],x=this.discovery.find(d=>d.device_id===c.device_id);if(t.value==="")delete m.state_ref;else m.state_ref=clone(x.entities[Number(t.value)].ref);this.dirty=true;return}
  if(action==="rebind"){const c=this.draft.amplifiers[Number(t.dataset.i)],x=this.discovery[Number(t.value)];if(!x||this.draft.amplifiers.some(a=>a!==c&&a.device_id===x.device_id)){this.show("Choose an unused compatible device.");this.render();return}c.device_id=x.device_id;c.entry_id=x.entry_id;if(c.adapter==="entity"){c.entities=c._entitySchema?.length?[]:clone(x.automatic_mappings||[]);for(const e of c._entitySchema||[])delete e._ref}this.dirty=true;this.rememberOpen();this.render();return}
  if(action==="rebind-entity"){const c=this.draft.amplifiers[Number(t.dataset.i)],m=c._entitySchema[Number(t.dataset.j)],x=this.discovery.find(d=>d.device_id===c.device_id);const e=t.value===""?null:x?.entities[Number(t.value)];if(e&&c._entitySchema.some(z=>z!==m&&JSON.stringify(z._ref)===JSON.stringify(e.ref))){this.show("An entity can only bind to one control.");this.render();return}m._ref=e?.ref;this.dirty=true;this.rememberOpen();this.render();return}
  if(action==="theme"){this.draft.theme=t.value;this.dirty=true;this.rememberOpen();this.render()}
  else if(action==="default"){this.draft.default=t.value||null;this.dirty=true}
  else if(action==="add-device"&&t.value!=="")this.addDevice(Number(t.value));
  else if(action==="entity"){const i=Number(t.dataset.i),j=Number(t.dataset.j),c=this.draft.amplifiers[i],x=this.discovery.find(x=>x.device_id===c.device_id),item=x.entities[j];this.rememberOpen();if(t.checked)c.entities.push({ref:item.ref,label:item.label,page:["sensor","binary_sensor"].includes(item.domain)?"Amplifier settings":"Overview",risk:"sensitive",consequence:"May change amplifier operation."});else c.entities=c.entities.filter(m=>JSON.stringify(m.ref)!==JSON.stringify(item.ref));this.dirty=true;this.render()}
  else if(t.dataset.nav)this.editNav(t);
  else if(t.dataset.i!==undefined&&t.dataset.key)this.editDraft(t);
 }
 openMenu(){
  if(this.dialog.open)return;
  const amps=this.data?.amplifiers?.filter(a=>!a.hidden)||[];
  this.dialog.innerHTML='<div class="dialog-heading"><h2>Amp Advocate</h2><button class="icon" aria-label="Close navigation" data-close-menu>'+svg("x")+'</button></div><div class="menu-list">'+amps.map(a=>btn("menu-amp",a.name,a.id===this.ui.amp?"selected":"",a.id)).join("")+btn("menu-settings","Settings")+btn("ha-menu","Home Assistant sidebar")+'</div>';
  this.dialog.onclose=null;this.dialog.querySelector("[data-close-menu]").onclick=()=>this.dialog.close("cancel");this.dialog.returnValue="cancel";this.dialog.showModal()
 }
 async confirmDialog(title,body){
  this.dialog.innerHTML='<h2>'+esc(title)+'</h2><p>'+esc(body)+'</p><div class="actions"><button class="primary" value="confirm">Confirm</button><button value="cancel">Cancel</button></div>';
  return new Promise(resolve=>{this.dialog.onclose=null;this.finishConfirmation=approved=>{this.finishConfirmation=null;this.dialog.close(approved?"confirm":"cancel");resolve(approved)};this.dialog.querySelectorAll("button").forEach(b=>b.onclick=()=>this.finishConfirmation?.(b.value==="confirm"));this.dialog.returnValue="cancel";this.dialog.showModal()});
 }
 async command(key,value,aid=this.ui.amp){
  const a=this.data?.amplifiers.find(x=>x.id===aid),c=a?.capabilities.find(x=>x.id===key);if(!c||!c.writable||this.isPending(aid,key))return;
  const r=role(c),label=r==="power"?(value?"Powering on…":"Powering off…"):r==="source"?"Changing input to "+value+"…":r==="volume"?"Changing volume…":r==="mute"?(value?"Muting…":"Unmuting…"):"Applying "+c.label+"…";
  let token;
  if(c.risk==="sensitive"){if(this.dialog.open)return;try{const p=await this.req("prepare",{amp:aid,capability:key,value});if(!await this.confirmDialog(c.label,p.consequence+" Current: "+JSON.stringify(p.old)+". Proposed: "+JSON.stringify(p.new)+".")){this.render();return}token=p.token}catch(e){this.notifyCommand(e.message||"Unable to prepare command.",true);this.render();return}}
  await this.execute(aid,key,value,label,()=>this.req("command",{amp:aid,capability:key,value,...(token?{token}:{})}));
 }
 async saveDraft(){
  if(this.saveBusy||!this.draft)return false;
  this.saveBusy=true;this.notifySave("");this.render();
  try{
    const next=clone(this.draft);
    for(const c of next.amplifiers){
      if(c._profileText!==undefined){c.profile=JSON.parse(c._profileText);delete c._profileText}
      if(c._needsMapping&&c.adapter!=="mqtt"&&!c.device_id)throw Error("Bind "+c.name+" to a local device before saving.");
      if(c._entitySchema){if(c._entitySchema.some(m=>!m._ref))throw Error("Bind every imported entity in "+c.name+".");c.entities.push(...c._entitySchema.map(({domain,_ref,...v})=>({...v,ref:_ref})));delete c._entitySchema}
      if(c._needsMapping&&c.adapter==="mqtt"){if(c._availabilityRequested&&!c.profile.availability_topic)throw Error("Complete the availability mapping in "+c.name+".");if(c.profile.controls.some(x=>!x.state_topic||Object.hasOwn(x,"command_topic")&&!x.command_topic||Object.hasOwn(x,"state_key")&&!x.state_key||Object.hasOwn(x,"command_key")&&!x.command_key))throw Error("Complete the topic and payload mappings in "+c.name+".")}
      delete c._needsMapping;delete c._availabilityRequested
    }
    this.draft=clone(await this.req("save",next));this.dirty=false;this.render();this.notifySave("Settings saved successfully");try{this.data=await this.req("snapshot")}catch{/* Persistence already succeeded. */}return true;

  }catch(e){this.notifySave(e.message||"Save failed.",true);return false}
  finally{this.saveBusy=false;this.render()}
 }
 async click(e){
  const b=e.target.closest("button[data-action]");if(!b)return;const action=b.dataset.action; e.preventDefault();
  try{
   if(action==="menu"){this.openMenu();return}
   if(action==="help"){if(this.dialog.open)return;this.dialog.innerHTML='<h2>'+esc(b.dataset.title)+'</h2><p>'+esc(b.dataset.help)+'</p><button value="close">Close</button>';this.dialog.querySelector("button").onclick=()=>this.dialog.close();this.dialog.showModal();return}
   if(action==="media-open"){this.openMedia(b.dataset.amp);return}
   if(action==="media-close"){this.closeMedia();return}
   if(action==="media-command"){await this.mediaCommand(b.dataset.amp,b.dataset.mediaTarget,b.dataset.mediaKey,b.dataset.value!==undefined?JSON.parse(b.dataset.value):undefined);return}
   if(action==="select-button"){await this.command(b.dataset.cap,b.dataset.value);return}
   if(action==="volume-step"){const c=this.amp().capabilities.find(x=>x.id===b.dataset.cap);if(c?.writable&&typeof c.value==="number"){const step=c.step||1,raw=c.value+Number(b.dataset.value)*step,val=Math.max(c.minimum,Math.min(c.maximum,Math.round((raw-c.minimum)/step)*step+c.minimum));await this.command(c.id,val)}return}
   if(action==="ha-menu"){this.dialog.close("cancel");await this.leave(()=>this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true})));return}
   if(action==="menu-settings"){this.dialog.close("cancel");if(!this.settings)await this.openSettings();return}
   if(action==="menu-amp"){this.dialog.close("cancel");await this.leave(()=>{this.ui.amp=b.dataset.id});return}
   if(action==="edit-current"){const id=this.amp()?.id;await this.openSettings();if(this.draft){this.openIds=new Set([id]);this.render();for(const el of this.content.querySelectorAll("[data-editor]"))if(el.dataset.editor===id){el.open=true;el.scrollIntoView({block:"start"})}}return}
   if(action==="reload"){await this.load();return}
   if(action==="settings"){await this.openSettings();return}
   if(action==="restore"){await this.command(b.dataset.id,this.amp().restore_values[b.dataset.id]);return}
   if(action==="toggle"){await this.command(b.dataset.cap,b.dataset.value==="true",b.dataset.amp||this.ui.amp);return}
   if(action==="remote"){await this.command(b.dataset.cap,true);return}
   if(action==="refresh-page"){if(this.pending)return;this.pending=true;this.applyPending();try{this.data=await this.req("refresh",{amp:this.amp().id,page:this.page()});if(this.amp()?.refresh_report?.connection?.startsWith("Shared receiver connection unavailable"))this.notifyCommand("Receiver refresh unavailable; Home Assistant state remains available.",true)}catch(e){this.notifyCommand("Could not refresh controls. Try again.",true)}finally{this.pending=false;this.render()}return}
   if(action==="refresh"){if(this.pending)return;this.pending=true;this.refreshStatus="Refreshing reported capabilities…";this.render();try{this.data=await this.req("refresh",{amp:this.amp().id,page:this.refreshScope||"Amplifier settings"});this.refreshStatus="Refresh finished. Review the diagnostic evidence below."}catch(e){this.refreshStatus=e.message||"Refresh failed."}finally{this.pending=false;this.render()}return}
   if(action==="diagnostics"){this.download("amp-advocate-diagnostics.json",await this.req("diagnostics",{amp:this.amp().id}));return}
   if(!this.draft)return;
   this.rememberOpen();
   if(action==="discover"){if(this.discoverBusy)return;this.discoverBusy=true;this.applyPending();try{this.discovery=await this.req("discover",{tier:this.discoveryTier,include_existing:true})}finally{this.discoverBusy=false;this.render()}}
   else if(action==="add-profile-control"){const c=this.draft.amplifiers[Number(b.dataset.i)];c.profile.controls.push({id:"control-"+Date.now(),label:"New control",kind:"readout",page:"Amplifier settings",state_topic:"",risk:"routine"});delete c._profileText;this.dirty=true;this.render()}
   else if(action==="remove-profile-control"){if(!await this.confirmDialog("Remove control?","Removes this local mapping only."))return;const c=this.draft.amplifiers[Number(b.dataset.i)];c.profile.controls.splice(Number(b.dataset.j),1);delete c._profileText;this.dirty=true;this.render()}
   else if(action==="apply-profile-json"){const c=this.draft.amplifiers[Number(b.dataset.i)];const p=JSON.parse(c._profileText??JSON.stringify(c.profile));if(!p||!Array.isArray(p.controls))throw Error("Invalid profile JSON.");c.profile=p;delete c._profileText;this.dirty=true;this.render()}
   else if(action==="add-mqtt"){const id=uid();this.draft.amplifiers.push({id,name:"Custom amplifier",adapter:"mqtt",profile:example(),hidden:false,default_page:"Overview",volume_limit:100,advanced:false,icon:"amplifier"});this.openIds.add(id);this.dirty=true;this.render()}
   else if(["up","down","remove"].includes(action)){const i=Number(b.dataset.id),rows=this.draft.amplifiers;if(action==="remove"){if(!await this.confirmDialog("Remove amplifier?","Removes this amplifier from Amp Advocate only. Its integrations and hardware are unchanged."))return;const [removed]=rows.splice(i,1);if(this.draft.default===removed.id)this.draft.default=null}else{const j=i+(action==="up"?-1:1);if(j<0||j>=rows.length)return;[rows[i],rows[j]]=[rows[j],rows[i]]}this.dirty=true;this.render()}
   else if(action==="save"){await this.saveDraft()
   }else if(action==="discard"){if(!this.dirty||await this.confirmDialog("Discard changes?","Unsaved application settings will be discarded.")){this.dirty=false;await this.leave()}}
   else if(action==="portable"){this.download("amp-advocate-portable.json",await this.req("portable"))}
   else if(action==="backup"){if(await this.confirmDialog("Private backup","This contains local device references and MQTT mappings. Store it securely."))this.download("amp-advocate-private-backup.json",await this.req("config"))}
   else if(action==="import"){const file=document.createElement("input");file.type="file";file.accept=".json,application/json";file.onchange=async()=>{try{const f=file.files[0];if(!f||f.size>150000)throw Error("File is missing or too large.");const cfg=JSON.parse(await f.text());if(cfg.schema!==1||!Array.isArray(cfg.amplifiers))throw Error("Unsupported profile schema.");if(!await this.confirmDialog("Stage configuration?","Review every device and control mapping before Save. Existing profiles will not be changed until saved."))return;
      if(cfg.revision===undefined){const staged=stagePortable(cfg,uid);this.draft.theme=staged.theme;this.draft.amplifiers.push(...staged.amplifiers);if(staged.default)this.draft.default=staged.default;this.openIds=new Set(staged.amplifiers.map(a=>a.id));this.show("Portable profiles staged. Bind each local device or topic before Save.")}
      else{this.draft={...cfg,revision:this.draft.revision};this.show("Private backup staged. Check every binding before saving.")}
      this.dirty=true;this.render()}catch(err){this.show(err.message)}};file.click()}
  }catch(err){this.show(err.message||"Operation failed.")}
 }
 download(name,value){const u=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
}
customElements.define("amp-advocate-panel",AmpAdvocate);
