// Client-only, shared transient image resolution. Never persist URLs or tokens.
export class ArtworkLoader {
 constructor(){this.entries=new Map();this.visible=new Map()}
 clear(){for(const r of this.entries.values()){clearTimeout(r.timer);r.cancelled=true}this.entries.clear();this.visible.clear()}
 sync(root,ready){
  this.visible=new Map();
  for(const img of root.querySelectorAll(".media-art[data-artwork-key]")){
   if(img.closest("dialog")&&!img.closest("dialog").open)continue;
   let sources;try{sources=JSON.parse(img.dataset.artworkSources)}catch{continue}
   const key=img.dataset.artworkKey;if(!key||!sources?.length)continue;
   if(!this.visible.has(key))this.visible.set(key,[]);
   this.visible.get(key).push(img);
   let r=this.entries.get(key);
   if(!r){r={key,sources,attempt:0,index:0};this.entries.set(key,r);this.load(r,ready)}
   if(r.url)this.paint(r,ready);else if(r.nextRetry&&Date.now()>=r.nextRetry){r.nextRetry=0;r.index=0;this.load(r,ready)}
  }
  // Bounded memory; retry only for visible cards. In-flight callbacks never paint another track.
  for(const [key,r] of this.entries){if(!this.visible.has(key)){clearTimeout(r.timer);r.timer=null;if(!r.url){r.cancelled=true;this.entries.delete(key)}}}
  while(this.entries.size>64){const key=[...this.entries.keys()].find(k=>!this.visible.has(k));if(!key)break;this.entries.delete(key)}
 }
 load(r,ready){
  if(r.cancelled)return;
  if(r.index>=r.sources.length){
   if(r.attempt>=2){r.nextRetry=Date.now()+60000;return}
   r.attempt++;r.index=0;r.timer=setTimeout(()=>{r.timer=null;if(this.visible.has(r.key))this.load(r,ready)},r.attempt===1?2000:10000);return
  }
  let url=r.sources[r.index++];
  // Proxy requests stay on current HA origin; only add a transient track key to
  // HA proxy URLs, not signed third-party URLs.
  if(url.startsWith("/api/media_player_proxy/"))url+=(url.includes("?")?"&":"?")+"amp_art="+encodeURIComponent(r.key)+(r.attempt?"&amp_retry="+r.attempt:"");
  const image=new Image();image.referrerPolicy="no-referrer";
  let done=false,timeout;const finish=ok=>{if(done)return;done=true;clearTimeout(timeout);image.onload=image.onerror=null;if(r.cancelled)return;if(ok){r.url=url;this.paint(r,ready)}else this.load(r,ready)};
  image.onload=()=>finish(true);image.onerror=()=>finish(false);
  timeout=setTimeout(()=>finish(false),8000);image.src=url
 }
 paint(r,ready){
  for(const img of this.visible.get(r.key)||[]){
   if(!img.isConnected||img.dataset.artworkKey!==r.key)continue;
   const apply=()=>{if(img.isConnected&&img.dataset.artworkKey===r.key&&img.getAttribute("src")===r.url&&img.naturalWidth){img.classList.add("ready");ready(img,r.key)}};
   if(img.getAttribute("src")!==r.url){
    const url=r.url;
    img.addEventListener("load",apply,{once:true});
    img.addEventListener("error",()=>{if(r.url===url&&img.getAttribute("src")===url){r.url=null;for(const node of this.visible.get(r.key)||[]){node.classList.remove("ready");node.removeAttribute("src");delete node.closest(".player")?.dataset.artReady}this.load(r,ready)}},{once:true});
    img.src=url
   }
   if(img.complete)apply()
  }
 }
}
