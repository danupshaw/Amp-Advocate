// Local, declarative profile editor. All fields are independently validated by
// the integration on Save. No commands are sent from the configuration UI.
export const pages=["Overview","Sound","Equalization","Speakers","Zones","Video","Remote","Automation","Display","Amplifier settings"];
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const opt=(v,t,s)=>'<option value="'+esc(v)+'" '+(s===v?"selected":"")+'>'+esc(t)+'</option>';
const button=(action,label,i,j="")=>'<button data-action="'+action+'" data-i="'+i+'" data-j="'+j+'">'+esc(label)+'</button>';
const field=(label,i,j,key,value,type="text",extra="")=>'<label class="field">'+esc(label)+'<input data-profile="'+i+'" data-control="'+j+'" data-key="'+key+'" type="'+type+'" value="'+esc(value??"")+'" '+extra+'></label>';
const select=(label,i,j,key,value,opts)=>'<label class="field">'+esc(label)+'<select data-profile="'+i+'" data-control="'+j+'" data-key="'+key+'">'+opts.map(x=>opt(x[0],x[1],value)).join("")+'</select></label>';
export function profileEditor(profile,i,raw,opened=new Set()){
 const p=profile||{namespace:"",controls:[]};
 return '<details open><summary>MQTT connection and controls</summary><div class="body"><div class="fields">'+
 field("Dedicated topic namespace",i,"","namespace",p.namespace)+field("Availability topic (optional)",i,"","availability_topic",p.availability_topic)+field("Available payload",i,"","available_payload",p.available_payload??"online")+field("State timeout (seconds)",i,"","stale_after",p.stale_after??300,"number","min=15 max=86400")+'</div>'+
 p.controls.map((c,j)=>'<details class="map-card" data-control-card="'+i+':'+j+'" '+(opened.has(i+':'+j)?'open':'')+'><summary>'+esc(c.label||"New control")+' · '+esc(c.kind)+'</summary><div class="body"><div class="fields">'+
 field("Control ID",i,j,"id",c.id)+field("Label",i,j,"label",c.label)+select("Control type",i,j,"kind",c.kind,["toggle","number","select","readout"].map(x=>[x,x]))+
 select("Page",i,j,"page",c.page,pages.map(x=>[x,x]))+field("State topic",i,j,"state_topic",c.state_topic)+field("Command topic (optional)",i,j,"command_topic",c.command_topic)+field("State JSON key (optional)",i,j,"state_key",c.state_key)+field("Command JSON key (optional)",i,j,"command_key",c.command_key)+
 (c.kind==="number"?field("Minimum",i,j,"minimum",c.minimum??0,"number","step=any")+field("Maximum",i,j,"maximum",c.maximum??100,"number","step=any")+field("Step",i,j,"step",c.step??1,"number","step=any min=0.000001")+field("Unit",i,j,"unit",c.unit)+field("Scale",i,j,"scale",c.scale??1,"number","step=any")+field("Offset",i,j,"offset",c.offset??0,"number","step=any"):c.kind==="select"?field("Options (comma-separated)",i,j,"options",c.options?.join(", ")):c.kind==="toggle"?field("On payload",i,j,"true_payload",c.true_payload??"ON")+field("Off payload",i,j,"false_payload",c.false_payload??"OFF"):"")+
 select("Safety",i,j,"risk",c.risk??"sensitive",[["routine","Routine"],["sensitive","Sensitive"]])+field("Potential consequence",i,j,"consequence",c.consequence)+
 select("Available when",i,j,"when_id",c.when?.id??"",[["","Always"],...p.controls.filter((_,k)=>k!==j).map(x=>[x.id,x.label])])+field("Condition value (JSON or text)",i,j,"when_value",c.when?JSON.stringify(c.when.equals):"")+
 '</div>'+button("remove-profile-control","Remove control",i,j)+'</div></details>').join("")+
 button("add-profile-control","Add control",i)+'<details><summary>Advanced JSON mapping</summary><div class="body"><label class="field">MQTT profile JSON<textarea data-i="'+i+'" data-key="profile" spellcheck="false" rows="12">'+esc(raw??JSON.stringify(p,null,2))+'</textarea></label>'+button("apply-profile-json","Apply JSON to editor",i)+'</div></details></div></details>'
}
export function editProfile(profile,j,k,val,type){
 const c=j===""?profile:profile.controls[Number(j)];if(!c)return;
 if(k==="kind"){c.kind=val;for(const key of ["minimum","maximum","step","options","true_payload","false_payload","scale","offset","unit"])delete c[key];if(val==="number")Object.assign(c,{minimum:0,maximum:100,step:1});if(val==="select")c.options=["Option 1","Option 2"];if(val==="toggle")Object.assign(c,{true_payload:"ON",false_payload:"OFF"});if(val==="readout")delete c.command_topic;}
 else if(k==="options")c.options=val.split(",").map(x=>x.trim()).filter(Boolean);
 else if(k==="when_id"){if(!val)delete c.when;else c.when={id:val,equals:c.when?.equals??true}}
 else if(k==="when_value"){if(c.when){try{c.when.equals=JSON.parse(val)}catch{c.when.equals=val}}}
 else if(type==="number")c[k]=Number(val);
 else if(!val&&["availability_topic","command_topic","state_key","command_key","unit","consequence"].includes(k))delete c[k];
 else c[k]=val;
}
export function stagePortable(cfg,uid){
 if(!Array.isArray(cfg.amplifiers)||cfg.amplifiers.length>40)throw Error("Invalid portable configuration.");
 const amps=cfg.amplifiers.map(c=>{
  if(!["denon","entity","mqtt"].includes(c.adapter)||typeof c.name!=="string")throw Error("Invalid portable amplifier.");
  const row={id:uid(),name:c.name,adapter:c.adapter,hidden:!!c.hidden,default_page:c.default_page||"Overview",volume_limit:c.volume_limit??100,advanced:false,icon:c.icon||"amplifier",media_appearance:c.media_appearance||"classic"};
  if(c.adapter==="mqtt"){
   row.profile={namespace:"",stale_after:c.stale_after??300,controls:(c.profile_schema||[]).map(x=>{
    const {writable_requested,state_json,command_json,...spec}=x;
    return {...spec,state_topic:"",...(writable_requested?{command_topic:""}:{}),...(state_json?{state_key:""}:{}),...(command_json?{command_key:""}:{})}
   })};row._needsMapping=true;row._availabilityRequested=!!c.availability_requested;if(row._availabilityRequested)row.profile.availability_topic=""
  }else{row._needsMapping=true;if(c.adapter==="entity"){row.entities=[];row._entitySchema=c.entity_schema||[]}}
  return row
 });
 return {amplifiers:amps,default:amps[cfg.default_index]?.id??null,theme:["auto","light","dark"].includes(cfg.theme)?cfg.theme:"auto"}
}
