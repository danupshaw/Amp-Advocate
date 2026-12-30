// The spinner is a stable, dedicated DOM node, excluded from state reconciliation.
export function pendingIndicator(el,pending,label="Waiting for confirmation"){
 const button=el.tagName==="BUTTON"||el.hasAttribute("data-supplemental-spinner");
 let spinner=button?el.querySelector(":scope > .pending-spinner"):null;
 if(pending){
  if(!el.hasAttribute("aria-busy"))el.setAttribute("aria-busy","true");
  el.setAttribute("data-pending-label",label);
  if(button&&!spinner){
   spinner=document.createElement("span");spinner.className="pending-spinner";spinner.dataset.runtimeNode="";spinner.setAttribute("aria-hidden","true");el.append(spinner)
  }
  if(["BUTTON","INPUT","SELECT"].includes(el.tagName)){
   // Disable only this control; native disabled state is restored by the next patch.
   if(!el.disabled){el.dataset.pendingDisabled="";el.disabled=true}
  }
 }else{
  el.removeAttribute("aria-busy");el.removeAttribute("data-pending-label");spinner?.remove();
  if(Object.hasOwn(el.dataset,"pendingDisabled")){delete el.dataset.pendingDisabled;el.disabled=el.dataset.renderDisabled==="true"}
 }
}
