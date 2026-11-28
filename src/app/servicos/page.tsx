"use client";
import Link from "next/link";
import {Sparkles,ShieldCheck} from "lucide-react";
import "../str-visual.css";
import {useEffect,useState} from "react";
type Servico={id:string;nome:string;descricao:string|null};
export default function Servicos(){
 const [servicos,setServicos]=useState<Servico[]|null>(null),[erro,setErro]=useState(false),[tentativa,setTentativa]=useState(0);
 useEffect(()=>{const c=new AbortController();setErro(false);void fetch('/api/catalogo',{cache:'no-store',signal:c.signal}).then(async r=>{const j=await r.json();if(!r.ok||!Array.isArray(j.servicos))throw new Error();if(!c.signal.aborted)setServicos(j.servicos);}).catch(()=>{if(!c.signal.aborted)setErro(true);});return()=>c.abort();},[tentativa]);
 return <main className="str-catalog"><section className="str-catalog-hero"><div className="str-wrap"><p className="str-eyebrow">CUIDADO QUE COMBINA COM A SUA ROTINA</p><h1>Mais leveza.<br/><em>Dentro e fora de casa.</em></h1><p>Conheça os serviços da Agência STR. Explore livremente e dê o próximo passo quando encontrar o que procura.</p></div></section><div className="str-wrap str-catalog-content"><div className="str-catalog-heading"><h2>Encontre seu próximo cuidado.</h2><span>Catálogo de serviços</span></div>
 {erro?<div role="alert" className="str-catalog-message"><p>Não foi possível consultar os serviços.</p><button onClick={()=>setTentativa(t=>t+1)}>Tentar novamente</button></div>:servicos===null?<p role="status" className="str-catalog-message">Consultando serviços...</p>:servicos.length===0?<p className="str-catalog-message">Nenhum serviço publicado no momento.</p>:<div className="str-catalog-grid">{servicos.map(s=><article key={s.id} className="str-catalog-card"><span className="str-catalog-icon"><Sparkles size={29} strokeWidth={1.5} aria-hidden="true"/></span><h3>{s.nome}</h3><p>{s.descricao || "Conheça os profissionais vinculados a este serviço."}</p><Link className="str-btn str-btn-dark" href={'/contratar?servico='+encodeURIComponent(s.id)}>Escolher {s.nome}</Link></article>)}</div>}
 <div className="str-catalog-help"><ShieldCheck size={26} aria-hidden="true"/><p><strong>Você escolhe quando continuar.</strong><br/>Navegue sem conta. Para selecionar um profissional, será necessário um cadastro ativo e contato confirmado. A consulta não gera cobrança ou reserva.</p></div>
 <div className="str-catalog-work"><div><h2>Seu talento também tem espaço aqui.</h2><p>Quer oferecer serviços? Comece pelo seu cadastro profissional.</p></div><Link href="/wizard/profissional">Quero trabalhar com a STR</Link></div>
 <p className="str-catalog-note">Disponibilidade por data, valores, solicitação, aceite e pagamento ainda não estão disponíveis neste ambiente.</p></div></main>;
}
