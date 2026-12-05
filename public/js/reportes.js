(() => {
"use strict";
const $=id=>document.getElementById(id), ui=window.ColmadoUI;
let datos=null;
$("h").value=ui.today(); const start=new Date($("h").value+"T12:00:00Z");start.setUTCDate(start.getUTCDate()-30);$("d").value=start.toISOString().slice(0,10);
const txt=v=>v==null?"—":String(v);
const dineroPorReporte = {caja:["contado","fiado","abonos","gastos","esperado","contado_real","diferencia"],horas:["importe","contado","fiado"],stock:[],mermas:["costo_salida"],auditoria:[],fiado:["fiado","abonos","saldo","limite_credito"],margen:["ventas","costo","margen_bruto"],suplidores:["total","pagado","saldo"],costos:["costo_unitario","anterior"],fiscal:["importe"]};
const mostrar=(reporte,c,v)=>v==null?"—":(dineroPorReporte[reporte]||[]).includes(c)?ui.formatMoney(v):String(v);
const td=(tag,v)=>{const e=document.createElement(tag);e.textContent=txt(v);return e;};
async function consultar(e){e?.preventDefault(); datos=null;$("exportar").disabled=$("imprimir").disabled=true;$("estado").textContent="Consultando…";$("nota").textContent="";const head=$("tabla").tHead,body=$("tabla").tBodies[0];head.replaceChildren();body.replaceChildren();try{const p=new URLSearchParams({desde:$("d").value,hasta:$("h").value});const r=await ui.api("/api/reportes/"+$("r").value+"?"+p);datos=r;const reporte=$("r").value;$("nota").textContent=r.nota;$("estado").textContent=r.filas.length+" registros"+(r.truncado?" (limitado a 5000; reduzca el intervalo)":"");const tr=head.insertRow();r.columnas.forEach(c=>tr.append(td("th",c.replaceAll("_"," "))));for(const fila of r.filas){const row=body.insertRow();r.columnas.forEach(c=>row.append(td("td",mostrar(reporte,c,fila[c]))));}$("exportar").disabled=$("imprimir").disabled=false;}catch(err){$("estado").textContent=err.message;}}
$("f").addEventListener("submit",consultar);
$("imprimir").addEventListener("click",()=>window.print());
const csv=v=>{let s=v==null?"":String(v);if(typeof v==="string"&&/^[\s]*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};
$("exportar").addEventListener("click",()=>{if(!datos)return;const lines=[datos.columnas.map(csv).join(","),...datos.filas.map(f=>datos.columnas.map(c=>csv(f[c])).join(","))];const url=URL.createObjectURL(new Blob(["\ufeff"+lines.join("\r\n")],{type:"text/csv;charset=utf-8"}));const a=document.createElement("a");a.href=url;a.download="reporte-"+$("r").value+".csv";a.click();URL.revokeObjectURL(url);});consultar();
})();