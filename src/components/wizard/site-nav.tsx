import Link from "next/link";
export default function SiteNav() {
  return <header className="border-b bg-white text-slate-900"><nav aria-label="Navegação principal" className="mx-auto flex max-w-6xl flex-wrap items-center gap-5 px-5 py-5">
    <Link href="/" className="mr-auto text-xl font-black text-teal-900">STR Serviços</Link>
    <Link href="/servicos">Serviços</Link><Link href="/contratar">Quero contratar</Link>
    <Link href="/wizard/profissional">Quero trabalhar</Link><Link href="/wizard/entrar">Entrar</Link>
  </nav></header>;
}
