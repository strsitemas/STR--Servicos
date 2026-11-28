"use client";
import {useEffect,useState} from "react";
export default function MinhaApresentacao() {
 const [texto,setTexto]=useState(""),[revisao,setRevisao]=useState(""),[msg,setMsg]=useState("Consultando apresentação...");
 const [ocupado,setOcupado]=useState(false),[conflito,setConflito]=useState(false),[versaoServidor,setVersaoServidor]=useState<{apresentacao:string;revisao:string}|null>(null);
 useEffect(()=>{const c=new AbortController();void fetch("/api/wizard/apresentacao-profissional",{cache:"no-store",signal:c.signal}).then(async r=>{
  const j=await r.json();if(c.signal.aborted)return;if(!r.ok){setMsg(j.erro||"Não foi possível consultar a apresentação.");return;}
  setTexto(j.perfil.apresentacao);setRevisao(j.perfil.revisao);setMsg("");
 }).catch(()=>{if(!c.signal.aborted)setMsg("Não foi possível conectar.");});return()=>c.abort();},[]);
 async function salvar(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();if(ocupado||!revisao||conflito)return;setOcupado(true);setMsg("");
  try{
   const r=await fetch("/api/wizard/apresentacao-profissional",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({apresentacao:texto,revisao}),signal:AbortSignal.timeout(15000)});
   const j=await r.json();if(!r.ok){if(r.status===409)setConflito(true);throw new Error(j.erro||"Não foi possível salvar.");}
   setTexto(j.perfil.apresentacao);setRevisao(j.perfil.revisao);setMsg("Apresentação salva. Sua situação na análise da STR não foi alterada.");
  }catch(e){setMsg(e instanceof Error?e.message:"Não foi possível conectar. Consulte a versão atual antes de tentar novamente.");}
  finally{setOcupado(false);}
 }
 async function consultar(){
  if(ocupado)return;setOcupado(true);setMsg("");
  try{const r=await fetch("/api/wizard/apresentacao-profissional",{cache:"no-store",signal:AbortSignal.timeout(15000)});const j=await r.json();if(!r.ok)throw new Error(j.erro||"Consulta indisponível.");
   setVersaoServidor(j.perfil);setMsg("Versão salva consultada. Seu rascunho foi preservado.");
  }catch(e){setMsg(e instanceof Error?e.message:"Não foi possível consultar.");}finally{setOcupado(false);}
 }
 return <section aria-label="Minha apresentação profissional" className="mt-6 rounded-2xl border border-emerald-100 bg-emerald-50/40 p-5">
  <h3 className="text-lg font-semibold text-emerald-950">Minha apresentação profissional</h3>
  <p className="mt-2 text-sm text-slate-600">Conte sua experiência, cursos, qualificações e tipos de serviço que realiza. Se tiver referências, mencione que pode apresentá-las à STR quando solicitado.</p>
  <p className="mt-2 text-sm text-slate-600">Este texto poderá ser lido por clientes aptos quando seu perfil estiver elegível. Não informe documentos, endereço, nomes ou contatos de outras pessoas.</p>
  <form className="mt-4 space-y-3" onSubmit={salvar}>
   <label className="block font-medium" htmlFor="apresentacao-profissional">Experiência e apresentação</label>
   <textarea id="apresentacao-profissional" value={texto} onChange={e=>setTexto(e.target.value)} rows={7} maxLength={2000} disabled={ocupado||!revisao} className="w-full rounded-lg border bg-white p-3 text-base" aria-describedby="apresentacao-limite"/>
   <p id="apresentacao-limite" className="text-sm text-slate-600">{texto.length}/2.000 caracteres. Informações declaradas por você; salvar não aprova seu cadastro.</p>
   <div className="flex flex-wrap gap-3"><button disabled={ocupado||!revisao||conflito} className="rounded-lg bg-emerald-900 px-5 py-3 font-semibold text-white disabled:opacity-50">{ocupado?"Aguarde...":"Salvar apresentação"}</button><button type="button" disabled={ocupado} onClick={consultar} className="rounded-lg border bg-white px-4 py-3 disabled:opacity-50">Consultar versão salva</button></div>
  </form>
  {versaoServidor&&<div className="mt-4 rounded-lg border bg-white p-4"><h4 className="font-semibold">Texto salvo atualmente</h4><p className="mt-2 whitespace-pre-line">{versaoServidor.apresentacao||"Nenhuma apresentação informada."}</p><button className="mt-3 rounded border p-2" disabled={ocupado} onClick={()=>{setTexto(versaoServidor.apresentacao);setRevisao(versaoServidor.revisao);setConflito(false);setVersaoServidor(null);setMsg("Versão salva carregada para edição.");}}>Usar versão salva para editar</button></div>}
  <p aria-live="polite" className="mt-3 text-sm text-slate-700">{msg}</p>
 </section>;
}
