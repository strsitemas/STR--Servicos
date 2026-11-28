"use client";
import {useRef} from "react";
import Link from "next/link";
import {Menu,UserRound} from "lucide-react";
import "@/app/str-nav.css";
export default function SiteNav() {
 const mobile=useRef<HTMLDetailsElement>(null);
 const fechar=()=>mobile.current?.removeAttribute("open");
 return <header className="str-site-header"><nav aria-label="Navegação principal" className="str-site-nav">
   <Link href="/" className="str-brand" aria-label="STR Serviços — início"><strong>STR<span>.</span></strong><span className="str-brand-caption">serviços domésticos</span></Link>
   <div className="str-desktop-nav"><Link href="/servicos">Serviços</Link><Link href="/contratar">Quero contratar</Link><Link href="/wizard/profissional">Quero trabalhar</Link></div>
   <Link href="/wizard/entrar" className="str-nav-enter"><UserRound size={18} aria-hidden="true"/>Entrar</Link>
   <details className="str-mobile-nav" ref={mobile} onKeyDown={e=>{if(e.key==="Escape"){fechar();mobile.current?.querySelector("summary")?.focus();}}}><summary aria-label="Abrir menu de navegação"><Menu size={24} aria-hidden="true"/></summary><div><Link onClick={fechar} href="/servicos">Serviços</Link><Link onClick={fechar} href="/contratar">Quero contratar</Link><Link onClick={fechar} href="/wizard/profissional">Quero trabalhar</Link></div></details>
 </nav></header>;
}
