"use client";
import {useRef,useEffect,useState} from "react";
import {usePathname} from "next/navigation";
import BotaoSair from "@/components/wizard/botao-sair";
import Link from "next/link";
import {Menu,UserRound} from "lucide-react";
import "@/app/str-nav.css";
export default function SiteNav() {
 const pathname=usePathname();
 const [sessao,setSessao]=useState<{path:string;ativa:boolean}|null>(null);
 useEffect(()=>{let alive=true;let controller:AbortController|undefined;const consultar=()=>{controller?.abort();const c=new AbortController();controller=c;setSessao(null);fetch("/api/wizard/eu",{cache:"no-store",credentials:"same-origin",signal:c.signal}).then(async r=>{const j=r.ok?await r.json():null;if(alive&&!c.signal.aborted)setSessao({path:pathname,ativa:!!j?.conta});}).catch(()=>{if(alive&&!c.signal.aborted)setSessao({path:pathname,ativa:false});});};consultar();window.addEventListener("focus",consultar);return()=>{alive=false;controller?.abort();window.removeEventListener("focus",consultar);};},[pathname]);
 const mobile=useRef<HTMLDetailsElement>(null);
 const fechar=()=>mobile.current?.removeAttribute("open");
 return <header className="str-site-header"><nav aria-label="Navegação principal" className="str-site-nav">
   <Link href="/" className="str-brand" aria-label="STR Serviços — início"><strong>STR<span>.</span></strong><span className="str-brand-caption">serviços domésticos</span></Link>
   <div className="str-desktop-nav"><Link href="/servicos">Serviços</Link><Link href="/planos">Planos</Link><Link href="/contratar">Quero contratar</Link><Link href="/wizard/profissional">Quero trabalhar</Link></div>
   {sessao?.path===pathname && sessao.ativa ? <div className="flex flex-wrap items-center gap-2"><Link href="/wizard/conta" className="str-nav-enter"><UserRound size={18} aria-hidden="true"/>Minha conta</Link><BotaoSair/></div> : <Link href="/wizard/entrar" className="str-nav-enter"><UserRound size={18} aria-hidden="true"/>Entrar</Link>}
   <details className="str-mobile-nav" ref={mobile} onKeyDown={e=>{if(e.key==="Escape"){fechar();mobile.current?.querySelector("summary")?.focus();}}}><summary aria-label="Abrir menu de navegação"><Menu size={24} aria-hidden="true"/></summary><div><Link onClick={fechar} href="/servicos">Serviços</Link><Link onClick={fechar} href="/planos">Planos</Link><Link onClick={fechar} href="/contratar">Quero contratar</Link><Link onClick={fechar} href="/wizard/profissional">Quero trabalhar</Link></div></details>
 </nav></header>;
}
