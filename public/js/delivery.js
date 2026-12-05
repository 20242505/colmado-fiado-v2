(() => {
 const {api,API,session,formatMoney,formatDate}=ColmadoUI, el=id=>document.getElementById(id);
 const labels={pendiente:"Pendiente",preparacion:"En preparación",listo:"Listo",asignado:"Asignado",en_ruta:"En ruta",entregado:"Entregado",cancelado:"Cancelado",fallido:"Fallido"};
 const next={pendiente:"preparacion",preparacion:"listo",listo:"asignado",asignado:"en_ruta",en_ruta:"entregado"};
 const active=p=>!!next[p.estado];
 let pedidos=[],zonas=[],riders=[],busy=false;
 const node=(tag,text,cls)=>{const n=document.createElement(tag); if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
 const btn=(text,fn)=>{const b=node("button",text,"btn secondary");b.type="button";b.addEventListener("click",async()=>{b.disabled=true;try{await fn()}catch(e){message(e.message,true)}finally{b.disabled=false}});return b};
 const message=(s,error=false)=>{el("deliveryStatus").textContent=s;el("deliveryStatus").classList.toggle("form-error",error)};
 async function cambio(p,estado,repartidor_id=null,motivo=null){
   await api(API+"/delivery/pedidos/"+p.id+"/estado",{method:"PATCH",body:{estado,repartidor_id,motivo}});
   message("Pedido DEL-"+p.id+" actualizado."); await cargar();
 }
 function pintar(){
   el("deliveryStats").replaceChildren(...[["Pendientes","pendiente"],["Preparación","preparacion"],["Listos","listo"],["En ruta","en_ruta"],["Entregados","entregado"]].map(([t,k])=>{
     const c=node("div",undefined,"delivery-stat");c.append(node("span",t),node("strong",pedidos.filter(p=>p.estado===k).length));return c;
   }));
   const f=el("filter").value;
   const visible=pedidos.filter(p=>!f||p.estado===f);
   el("pedidos").replaceChildren(...visible.map(p=>{
     const c=node("article",undefined,"delivery-order"+(p.atrasado?" late":""));
     const title=node("h3","DEL-"+String(p.id).padStart(4,"0")+" · "+p.cliente);
     const status=node("span",labels[p.estado]+(p.urgente?" · URGENTE":"")+(p.atrasado?" · Atrasado":""),"delivery-tag"+(p.urgente?" urgent":""));
     c.append(title,status,node("p",p.zona+" · "+p.direccion+" · "+p.telefono),node("p",formatMoney(p.total)+" estimado · "+p.minutos+" min"+(p.repartidor?" · "+p.repartidor:"")));
     const a=node("div",undefined,"delivery-actions");
     if(active(p)){
       if(p.estado==="listo"){
         const select=node("select");select.append(new Option("Selecciona repartidor",""),...riders.filter(r=>r.activo).map(r=>new Option(r.nombre+" · "+r.vehiculo,r.id)));a.append(select,btn("Asignar",()=>{if(!select.value)throw new Error("Selecciona repartidor.");return cambio(p,"asignado",Number(select.value))}));
       }else a.append(btn("Pasar a "+labels[next[p.estado]],()=>cambio(p,next[p.estado])));
       if(p.estado!=="en_ruta")a.append(btn("Cancelar",()=>{const m=prompt("Motivo de cancelación");if(m?.trim())return cambio(p,"cancelado",null,m.trim())}));
       else a.append(btn("Marcar fallido",()=>{const m=prompt("Motivo del fallo");if(m?.trim())return cambio(p,"fallido",null,m.trim())}));
       a.append(btn(p.urgente?"Quitar urgencia":"Urgente",async()=>{await api(API+"/delivery/pedidos/"+p.id+"/prioridad",{method:"PATCH",body:{urgente:!p.urgente}});await cargar()}));
     }
     const link=new URL("tracking.html",location.href);link.hash=p.token;
     const track=node("a","Seguimiento","btn secondary"); track.href=link.href;track.target="_blank";track.rel="noopener noreferrer";
     a.append(track,btn("Copiar enlace",async()=>{await navigator.clipboard.writeText(link.href);message("Enlace copiado para compartir por WhatsApp.")}));
     const details=node("details");const summary=node("summary","Ver artículos y bitácora");details.append(summary);
     details.addEventListener("toggle",async()=>{if(!details.open)return;try{const d=await api(API+"/delivery/pedidos/"+p.id);details.replaceChildren(summary,...d.items.map(i=>node("p",i.nombre+" · "+i.cantidad+" "+i.unidad+" · "+formatMoney(i.subtotal))),...d.eventos.map(e=>node("p",labels[e.nuevo]+" · "+formatDate(e.fecha,{hour:"2-digit",minute:"2-digit"})+(e.motivo?" · "+e.motivo:""))));}catch(e){message(e.message,true)}});
     c.append(a,details);return c;
   }));
   if(!visible.length)el("pedidos").append(node("p","No hay pedidos en esta vista. Crea uno desde caja."));
 }
 function config(){
   el("adminDelivery").hidden=session()?.rolClave!=="dueno";
   el("zonas").replaceChildren(...zonas.map(z=>{const c=node("div",undefined,"delivery-order");c.append(node("p",z.nombre+" · "+formatMoney(z.tarifa)+(z.activo?"":" · Inactiva")),btn("Editar",()=>{el("zonaId").value=z.id;el("zonaNombre").value=z.nombre;el("zonaTarifa").value=z.tarifa;el("zonaActivo").checked=z.activo}));return c}));
   el("riders").replaceChildren(...riders.map(r=>{const c=node("div",undefined,"delivery-order");c.append(node("p",r.nombre+" · "+r.vehiculo+(r.activo?"":" · Inactivo")),btn("Editar",()=>{el("riderId").value=r.id;el("riderNombre").value=r.nombre;el("riderTel").value=r.telefono;el("riderVehiculo").value=r.vehiculo;el("riderActivo").checked=r.activo}));return c}));
 }
 async function cargar(){if(busy)return;busy=true;try{const [p,z,r]=await Promise.all(["pedidos","zonas","repartidores"].map(k=>api(API+"/delivery/"+k)));pedidos=p.data;zonas=z.data;riders=r.data;pintar();config()}catch(e){message(e.message,true)}finally{busy=false}}
 el("filter").addEventListener("change",pintar);el("refresh").addEventListener("click",cargar);
 for(const [form,id,route,datos] of [
   ["zonaForm","zonaId","zonas",()=>({nombre:el("zonaNombre").value,tarifa:el("zonaTarifa").value,activo:el("zonaActivo").checked})],
   ["riderForm","riderId","repartidores",()=>({nombre:el("riderNombre").value,telefono:el("riderTel").value,vehiculo:el("riderVehiculo").value,activo:el("riderActivo").checked})]
 ]){
   el(form).addEventListener("reset",()=>{el(id).value=""});
   el(form).addEventListener("submit",async e=>{e.preventDefault(); const key=el(id).value;e.submitter.disabled=true;try{await api(API+"/delivery/"+route+(key?"/"+key:""),{method:key?"PUT":"POST",body:datos()});el(form).reset();message("Registro guardado.");await cargar()}catch(err){message(err.message,true)}finally{e.submitter.disabled=false}});
 }
 cargar();setInterval(()=>{if(!document.hidden&&!document.querySelector("details[open]")&&!document.activeElement?.closest(".delivery-actions"))cargar()},10000);
})();
