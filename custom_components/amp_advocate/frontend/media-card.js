// MIT — presentation primitives ported from Crescendo 8637349748c7b949452bc62460fe2f4333ed755f.
// Amp Advocate owns routing, confirmation, amplifier limits and state.
import {icons} from "./icons.js";
export const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export function Icon(name){return '<svg aria-hidden="true" viewBox="0 0 24 24">'+((Object.hasOwn(icons,name)?icons[name]:null)||icons.speaker||"")+'</svg>'}
export const active=p=>["playing","buffering","paused"].includes(p.state);
export const capability=(p,k)=>p.caps?.includes(k);
export const percent=x=>Math.round((Number.isFinite(x)?x:0)*100);
export const pos=(p,now=Date.now()/1000)=>Number.isFinite(p.position)?Math.min(p.duration??Infinity,Math.max(0,p.position+(p.state==="playing"&&Number.isFinite(p.position_at)?Math.max(0,now-p.position_at):0))):null;
export const time=x=>Number.isFinite(x)?Math.floor(x/60)+":"+String(Math.floor(x%60)).padStart(2,"0"):"--:--";
const inactive=p=>["off","standby","unavailable","unknown"].includes(p.state);
const sources=p=>p.artwork_sources?.length?p.artwork_sources:p.artwork?[p.artwork]:[];
const picture=(p,alt)=>sources(p).length?'<img class="media-art" alt="'+esc(alt)+'" referrerpolicy="no-referrer" data-artwork-key="'+esc(p.artwork_key||p.id+":"+p.title+":"+p.artwork)+'" data-artwork-sources="'+esc(JSON.stringify(sources(p)))+'">':"";
export function artwork(p,theme,fallback="mascot",interactive=false){return '<div class="art" data-art-key="'+esc(p.id)+'" '+(interactive?'role="button" tabindex="0" data-art-open="'+esc(p.id)+'" aria-label="Expand artwork"':'')+'>'+Icon(p.icon||"music")+picture(p,"Media artwork")+'</div>'}
export function appearanceMode(p,s){return sources(p).length&&!inactive(p)?(p.appearance?.background||s.card_appearance||"classic"):"classic"}
export function backdrop(p,s){return '<div class="backdrop">'+(["artwork","blur"].includes(appearanceMode(p,s))?picture(p,""):"")+'</div>'}
export function playerAttributes(p,s,cls=""){return 'class="player '+esc(appearanceMode(p,s))+' '+esc(cls)+(inactive(p)?' inactive-player':'')+'" data-card-id="'+esc(p.id)+'" style="--vol:'+Math.max(0,Math.min(1,p.volume??0))+'"'}
const roleKey=c=>c.semantic||c.id.split(":").pop();
const find=(p,k)=>p.ampCaps?.find(c=>(c.semantic||c.id.split(":").pop())===k);
const usable=c=>c?.writable&&c.status==="available";
const attrs=(p,k,value)=>' data-media-target="'+esc(p.target)+'" data-media-key="'+esc(k)+'" data-amp="'+esc(p.amp)+'"'+(value!==undefined?' data-value="'+esc(JSON.stringify(value))+'"':"");
function iconButton(p,action,label,icon,cls="",value=undefined,disabled=false){
 const cap=p.target==="primary"&&["power","mute"].includes(action)?find(p,action):null;
 const bind=cap?'data-action="toggle" data-cap="'+esc(cap.id)+'" data-value="'+esc(String(value))+'" data-amp="'+esc(p.amp)+'"':'data-action="media-command"'+attrs(p,action,value);
 return '<button type="button" class="icon '+esc(cls)+'" '+bind+' title="'+esc(label)+'" aria-label="'+esc(label)+'" '+(["power","mute","shuffle","repeat"].includes(action)?'aria-pressed="'+(cls.includes("selected")||cls.includes("primary"))+'" ':"")+(disabled?"disabled":"")+'>'+Icon(icon)+'</button>'
}
const open=(p,action="media-open",label="Open expanded player",icon="maximize-2")=>'<button type="button" class="icon" data-action="'+action+'" data-amp="'+esc(p.amp)+'" aria-label="'+esc(label)+'" title="'+esc(label)+'">'+Icon(icon)+'</button>';
export function power(p){
 const c=find(p,"power");
 if(!c)return "";
 const known=typeof c.value==="boolean"&&c.status==="available",on=c.value===true;
 return iconButton(p,"power",!known?"Power unavailable":on?"Power off":"Power on","power",known?(on?"selected power-on":"power-off"):"power-unknown",!on,!known||!usable(c))
}
export function transport(p,expanded=false){
 const playing=["playing","buffering"].includes(p.state),middle=playing?"pause":"play";
 return '<div class="controls transport">'+
 (expanded&&p.target==="secondary"&&capability(p,inactive(p)?"on":"off")?iconButton(p,inactive(p)?"on":"off",inactive(p)?"Power on":"Power off","power",inactive(p)?"":"selected"):"")+
 (expanded&&capability(p,"previous")?iconButton(p,"previous","Previous track","skip-back"):"")+
 (capability(p,middle)?iconButton(p,middle,playing?"Pause":"Play",middle,playing?"selected":""):"")+
 (capability(p,"next")?iconButton(p,"next","Next track","skip-forward"):"")+
 (expanded&&capability(p,"stop")?iconButton(p,"stop","Stop","stop"):"")+
 (expanded&&capability(p,"shuffle")?iconButton(p,"shuffle",p.shuffle?"Disable shuffle":"Enable shuffle","shuffle",p.shuffle?"selected":"",!p.shuffle):"")+
 (expanded&&capability(p,"repeat")?iconButton(p,"repeat","Repeat: "+(p.repeat||"off"),p.repeat==="one"?"repeat-one":"repeat",p.repeat&&p.repeat!=="off"?"selected":"",({off:"all",all:"one",one:"off"})[p.repeat]||"off"):"")+'</div>'
}
// Same volume-level / volume-actions layout as Crescendo. Amplifier's native
// scale and ceiling are kept; no optimistic volume or invented unknown value.
export function volume(p,{compact=false}={}){
 if(p.target==="secondary"&&(inactive(p)||!Number.isFinite(p.volume)&&!capability(p,"mute")&&!capability(p,"play")&&!capability(p,"pause")&&!capability(p,"next")))return "";
 const c=p.target==="primary"?find(p,"volume"):null,m=p.target==="primary"?find(p,"mute"):null;
 const native=p.target==="primary",known=native?c&&typeof c.value==="number":Number.isFinite(p.volume);
 const v=known?(native?c.value:p.volume*100):null,lo=native?c?.minimum??0:0,hi=native?c?.maximum??100:p.maximum??100,step=native?c?.step||1:1;
 const can=native?usable(c):capability(p,"volume"),muteKnown=native?typeof m?.value==="boolean":typeof p.muted==="boolean",muted=native?m?.value:p.muted;
 const unit=native?(c?.unit||"%"):"%",display=v===null?"—":String(Math.round(v*10)/10)+unit;
 const bind=native?'data-action="cap" data-cap="'+esc(c?.id)+'" data-amp="'+esc(p.amp)+'"':'data-action="media-range"'+attrs(p,"volume");
 const level=known&&hi>lo&&Number.isFinite(lo)&&Number.isFinite(hi)?'<input type="range" aria-label="'+esc(p.name+' volume')+'" '+bind+' min="'+lo+'" max="'+hi+'" step="'+step+'" value="'+Math.max(lo,Math.min(hi,v))+'" '+(!can?"disabled":"")+'><span class="pct">'+esc(display)+'</span>':'<span class="volume-label">'+(known?esc(display):native?"Volume unknown":"")+'</span>';
 const mute=(native?!!m:capability(p,"mute"))?iconButton(p,"mute",muteKnown?(muted?"Unmute":"Mute"):"Mute unavailable",muted?"volume-x":"volume-2",muted?"primary":"",!muted,!muteKnown||(native?!usable(m):!capability(p,"mute"))):"";
 const playing=["playing","buffering"].includes(p.state),play=playing?"pause":"play";
 const controls=mute+(compact?((capability(p,play)?iconButton(p,play,playing?"Pause":"Play",play,playing?"selected":""):"")+(capability(p,"next")?iconButton(p,"next","Next track","skip-forward"):"")):"");
 return '<div class="volume"><div class="volume-level">'+level+'</div><div class="volume-actions">'+controls+'</div></div>'
}
export function progress(p){
 const v=pos(p);
 if(v==null||!p.duration)return "";
 return '<div class="progress"><input type="range" data-action="media-range"'+attrs(p,"seek")+' min="0" max="'+p.duration+'" value="'+v+'" aria-label="Playback progress" '+(!capability(p,"seek")?"disabled":"")+'><div class="times"><span data-elapsed="'+esc(p.id)+'">'+time(v)+'</span><span data-remaining="'+esc(p.id)+'">−'+time(p.duration-v)+'</span></div></div>'
}
const meta=(value,cls)=>'<span class="marquee '+cls+'" title="'+esc(value)+'"><span>'+esc(value)+'</span></span>';
export function compactCard(p,s,theme){
 const wake=inactive(p)&&capability(p,"on")?iconButton(p,"on","Power on","power"):"";
 const details=inactive(p)?"":'<h3>'+meta(p.title||p.source||"No media","track-name")+'</h3><div class="artist">'+meta(p.artist||p.album||"","artist-name")+'</div>'+volume(p,{compact:true});
 return '<article '+playerAttributes(p,s,"balanced density-adaptive secondary-player")+' data-stable="secondary-player">'+backdrop(p,s)+artwork(p,theme,s.fallback,false)+'<div class="meta"><div class="state-row"><div class="name">'+Icon(p.icon||"speaker")+'<button class="open" data-action="media-open" data-amp="'+esc(p.amp)+'" title="Open '+esc(p.name)+'">'+meta(p.name,"player-name")+'</button></div><div class="card-header-actions">'+wake+open(p)+'</div></div><div class="card-status"><span class="status '+esc(p.state)+'">'+esc(p.state)+'</span>'+(p.group?'<span class="group-tag">Speaker group</span>':"")+'</div>'+details+'</div></article>'
}
export function expandedCard(p,s,theme,extra=""){
 const primary=p.target==="primary",hasMedia=!!p.integrated||!primary;
 const art='<div class="popup-art">'+artwork(p,theme,undefined,false)+'</div>';
 const status='<span class="status '+esc(p.state)+'">'+esc(p.state)+'</span>';
 const header='<div class="dialog-head"><div class="media-device-heading"><h2 class="amp-name">'+(primary?Icon(p.icon||"speaker"):"")+esc(p.name)+'</h2>'+(primary?'<div class="media-model"><span class="device-model">'+esc(p.model)+'</span><span class="power-status" data-status-slot role="status" hidden></span></div>':"")+'</div>'+(primary?power(p):open(p,"media-close","Close","x"))+'</div>';
 const details=status+(hasMedia?'<h2 class="signature">'+esc(inactive(p)?"No media":p.title||p.source||"No media")+'</h2>'+(p.album?'<div class="artist signature">'+esc(p.album)+'</div>':"")+(p.artist?'<div class="artist signature">'+esc(p.artist)+'</div>':"")+transport(p,true):"")+volume(p)+(hasMedia?progress(p):"");
 return '<article '+playerAttributes(p,s,"expanded-player "+(primary?"overview-card primary-player"+(!hasMedia?" amplifier-only":""):"secondary-expanded"))+' data-stable="'+(primary?"overview":"secondary-expanded")+'">'+backdrop(p,s)+header+'<div class="expanded">'+(hasMedia?'<div>'+art+'</div>':"")+'<div>'+details+'</div></div>'+extra+'</article>'
}
export function modelFor(a,target){
 const p=target==="primary"?a.integrated_player:a.paired_player;
 if(target==="secondary"&&(!p||p.own))return null;
 if(target==="secondary"&&inactive(p))return {...p,target,amp:a.id,id:a.id+":"+target,integrated:false,title:null,artist:null,album:null,source:null,artwork:null,artwork_sources:[],volume:null,muted:null,position:null,duration:null,caps:(p.caps||[]).filter(k=>k==="on")};
 const main=a.capabilities.filter(c=>c.zone==="Main"&&c.pages.includes("Overview"));
 const power=main.find(c=>(c.semantic||c.id.split(":").pop())==="power");
 const source=main.find(c=>(c.semantic||c.id.split(":").pop())==="source");
 return {...(p||{}),target,amp:a.id,id:a.id+":"+target,integrated:!!p&&target==="primary",name:target==="primary"?a.name:p?.name||"Media player",icon:target==="primary"?a.icon||"speaker":p?.icon||"speaker",
  model:target==="primary"?[a.manufacturer,a.model].filter(Boolean).filter((x,i,arr)=>i!==0||!arr[1]?.toLowerCase().startsWith(x.toLowerCase())).join(" "):"",
  state:target==="primary"?(p?.state||(!a.available?"unavailable":power?.status!=="available"?"unknown":power?.value===true?"on":power?.value===false?"standby":"unknown")):p?.state||"unavailable",
  source:target==="primary"?(source?.value??p?.source):p?.source,ampCaps:target==="primary"?main:undefined,
  caps:p?.caps||[],volume:target==="primary"?(typeof main.find(c=>roleKey(c)==="volume")?.value==="number"?main.find(c=>roleKey(c)==="volume").value/100:null):p?.volume};
}
// Adapted Crescendo palette extraction (same binning/contrast strategy). Art
// is same-origin and error handling never substitutes fictitious artwork.
export function setupMediaArt(root,cache,loader){
 loader.sync(root,(img,src)=>{
   const card=img.closest(".player");if(!card)return;if(!card.classList.contains("gradient")){card.dataset.artReady="true";return}
   let colors=cache.get(src);
   if(!colors){try{const c=document.createElement("canvas");c.width=c.height=32;const ctx=c.getContext("2d",{willReadFrequently:true});ctx.drawImage(img,0,0,32,32);const data=ctx.getImageData(2,2,28,28).data,bins=new Map();for(let i=0;i<data.length;i+=4){if(data[i+3]<180)continue;const rgb=[data[i],data[i+1],data[i+2]],k=rgb.map(v=>Math.floor(v/48)).join(","),bin=bins.get(k)||{n:0,sum:[0,0,0]};bin.n++;rgb.forEach((v,j)=>bin.sum[j]+=v);bins.set(k,bin)}const ranked=[...bins.values()].sort((a,b)=>b.n-a.n),first=ranked[0];if(first){const rgb=first.sum.map(v=>v/first.n),second=ranked.find(b=>b.n>=first.n*.22&&b.sum.map(v=>v/b.n).some((v,i)=>Math.abs(v-rgb[i])>75));colors=[rgb,second?second.sum.map(v=>v/second.n):rgb.map(v=>v*.55+60)]}}catch{}if(colors){if(cache.size>=128)cache.delete(cache.keys().next().value);cache.set(src,colors)}}
   if(colors){card.dataset.artReady="true";const css=rgb=>"rgb("+rgb.map(Math.round).join(",")+")";card.style.setProperty("--card-palette",css(colors[0]));card.style.setProperty("--card-palette2",css(colors[1]));const light=colors.map(rgb=>rgb.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4})).map(([r,g,b])=>.2126*r+.7152*g+.0722*b).reduce((a,b)=>a+b,0)/2;card.style.setProperty("--art-foreground",light<.35?"#fff":"#211710")}

  });
}
