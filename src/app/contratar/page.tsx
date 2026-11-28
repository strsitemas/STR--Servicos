"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {INTENCAO_SERVICO,UUID_PERFIL} from "@/lib/wizard/navegacao";
type Servico={id:string;nome:string};
type Estado="carregando"|"visitante"|"profissional"|"confirmar"|"completar"|"pronto"|"inativo"|"erro";
export default function Contratar(){
 const [servicos,setServicos]=useState<Servico[]>([]),[id,setId]=useState(''),[estado,setEstado]=useState<Estado>('carregando'),[msg,setMsg]=useState(''),[busy,setBusy]=useState(false);
 useEffect(()=>{const c=new AbortController();void(async()=>{
  try{
   const catalogo=await fetch('/api/catalogo',{cache:'no-store',signal:c.signal});const j=await catalogo.json();
   if(!catalogo.ok||!Array.isArray(j.servicos))throw new Error('Não foi possível consultar os serviços.');
   if(c.signal.aborted)return;setServicos(j.servicos);
   let salvo='';try{salvo=sessionStorage.getItem(INTENCAO_SERVICO)||'';}catch{}
   const escolhido=new URL(window.location.href).searchParams.get('servico')||salvo;
   if(UUID_PERFIL.test(escolhido)&&j.servicos.some((s:Servico)=>s.id===escolhido)){setId(escolhido);try{sessionStorage.setItem(INTENCAO_SERVICO,escolhido);}catch{}}
   const r=await fetch('/api/wizard/eu',{cache:'no-store',signal:c.signal});
   if(r.status===401){if(!c.signal.aborted)setEstado('visitante');return;}if(!r.ok)throw new Error('Não foi possível consultar sua conta.');
   const {conta}=await r.json();if(c.signal.aborted)return;
   if(conta.papel!=='CLIENTE'){setEstado('profissional');return;}if(!conta.email_confirmado){setEstado('confirmar');return;}
   const p=await fetch('/api/wizard/perfil',{cache:'no-store',signal:c.signal});const perfil=await p.json();if(c.signal.aborted)return;
   if(p.status===404){setEstado('completar');return;}if(!p.ok)throw new Error('Não foi possível consultar seu cadastro.');setEstado(perfil.perfil.ativo?'pronto':'inativo');
  }catch(e){if(!c.signal.aborted){setEstado('erro');setMsg(e instanceof Error?e.message:'Não foi possível conectar.');}}
 })();return()=>c.abort();},[]);
 async function completar(){if(busy)return;setBusy(true);setMsg('');try{const r=await fetch('/api/wizard/perfil',{method:'POST',signal:AbortSignal.timeout(15000)});const j=await r.json();if(!r.ok)throw new Error(j.erro||'Não foi possível completar seu cadastro.');setEstado(j.perfil.ativo?'pronto':'inativo');}catch(e){setMsg(e instanceof Error?e.message:'Serviço indisponível.');}finally{setBusy(false);}}
 return <main className="mx-auto max-w-3xl space-y-6 p-8"><h1 className="text-3xl font-bold">Escolha seu serviço</h1><p>Navegue sem cadastro. Para escolher um profissional, entre com sua conta de cliente.</p>
 <label className="block">Serviço<select aria-label="Serviço" className="mt-2 block w-full rounded border p-3" value={id} onChange={e=>{setId(e.target.value);try{sessionStorage.setItem(INTENCAO_SERVICO,e.target.value);}catch{}}}><option value="">Selecione um serviço</option>{servicos.map(s=><option key={s.id} value={s.id}>{s.nome}</option>)}</select></label>
 <p role="status">{estado==='carregando'?'Consultando serviços e cadastro...':msg}</p>
 {estado==='visitante'&&<section className="space-y-4"><h2 className="text-xl font-bold">Como deseja continuar?</h2><div className="flex flex-wrap gap-5"><Link href="/wizard/cadastro?next=/contratar" className="rounded bg-teal-900 p-3 text-white">Criar conta de cliente</Link><Link href="/wizard/entrar?next=/contratar" className="rounded border p-3">Já tenho conta</Link></div></section>}
 {estado==='profissional'&&<p>Sua conta é de profissional. <Link href="/wizard/conta" className="underline">Acompanhar minha candidatura</Link>.</p>}
 {estado==='confirmar'&&<p>Confirme seu contato para continuar. <Link href="/wizard/conta" className="underline">Ir para confirmação de e-mail</Link>.</p>}
 {estado==='completar'&&<button className="rounded border p-3" disabled={busy} onClick={completar}>{busy?'Aguarde...':'Completar meu cadastro e continuar'}</button>}
 {estado==='inativo'&&<p>Seu cadastro precisa de análise da STR antes de continuar.</p>}
 {estado==='pronto'&&(id?<Link className="inline-block rounded bg-teal-900 p-3 text-white" href={'/wizard/profissionais?servico='+encodeURIComponent(id)}>Ver profissionais para este serviço</Link>:<p>Escolha um serviço para consultar os profissionais.</p>)}
 {estado==='erro'&&<button className="rounded border p-3" onClick={()=>window.location.reload()}>Tentar novamente</button>}
 {estado!=='carregando'&&!servicos.length&&estado!=='erro'&&<p>Nenhum serviço publicado no momento.</p>}
 <p>Esta etapa permite escolher um profissional. Ainda não envia solicitações, não reserva horários e não realiza cobranças.</p></main>;
}
