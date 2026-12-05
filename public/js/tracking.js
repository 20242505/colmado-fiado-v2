(() => {
 const token=location.hash.slice(1),labels={pendiente:"Pedido recibido",preparacion:"En preparación",listo:"Listo para despacho",asignado:"Repartidor asignado",en_ruta:"En camino",entregado:"Entregado",cancelado:"Cancelado",fallido:"Entrega fallida"};
 const el=id=>document.getElementById(id);
 async function cargar(){try{
 if(!/^[A-Za-z0-9_-]{43}$/.test(token))throw new Error("Enlace de seguimiento inválido.");
 const r=await fetch("/api/delivery/tracking/"+encodeURIComponent(token),{cache:"no-store"});if(!r.ok)throw new Error("No se pudo consultar este pedido.");
 const d=await r.json();el("trackingId").textContent="Pedido DEL-"+String(d.id).padStart(4,"0");el("trackingEstado").textContent=labels[d.estado];
 el("timeline").replaceChildren(...d.eventos.map(e=>{const li=document.createElement("li"),t=document.createElement("strong"),h=document.createElement("small");t.textContent=labels[e.nuevo];h.textContent=new Intl.DateTimeFormat("es-DO",{dateStyle:"medium",timeStyle:"short",timeZone:"America/Santo_Domingo"}).format(new Date(e.fecha));li.append(t,h);return li}));
 el("trackingStatus").textContent="Actualizado automáticamente";
 }catch(e){el("trackingStatus").textContent=e.message}}
 cargar();setInterval(cargar,10000);
})();
