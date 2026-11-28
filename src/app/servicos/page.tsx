"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
type Servico={id:string;nome:string;descricao:string|null};
export default function Servicos(){
 const [servicos,setServicos]=useState<Servico[]|null>(null),[erro,setErro]=useState(false),[tentativa,setTentativa]=useState(0);
 useEffect(()=>{const c=new AbortController();setErro(false);void fetch('/api/catalogo',{cache:'no-store',signal:c.signal}).then(async r=>{const j=await r.json();if(!r.ok||!Array.isArray(j.servicos))throw new Error();if(!c.signal.aborted)setServicos(j.servicos);}).catch(()=>{if(!c.signal.aborted)setErro(true);});return()=>c.abort();},[tentativa]);
 return <main className="mx-auto max-w-5xl space-y-6 p-8"><h1 className="text-3xl font-bold">Serviços da Agência STR</h1><p>Consulte livremente. Para escolher um profissional, será necessário um cadastro de cliente ativo e contato confirmado.</p>
 {erro?<div role="alert"><p>Não foi possível consultar os serviços.</p><button className="rounded border p-3" onClick={()=>setTentativa(t=>t+1)}>Tentar novamente</button></div>:servicos===null?<p role="status">Consultando serviços...</p>:servicos.length===0?<p>Nenhum serviço publicado no momento.</p>:<div className="grid gap-4 md:grid-cols-2">{servicos.map(s=><article key={s.id} className="rounded-xl border p-6"><h2 className="text-xl font-bold">{s.nome}</h2><p>{s.descricao}</p><Link className="mt-4 inline-block text-teal-800 underline" href={'/contratar?servico='+encodeURIComponent(s.id)}>Escolher {s.nome}</Link></article>)}</div>}
 <p>Valores, disponibilidade e contratação dependem das próximas etapas. Nenhuma cobrança é feita ao consultar.</p></main>;
}
