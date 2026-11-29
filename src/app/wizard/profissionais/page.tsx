"use client";
import Link from "next/link";
import BotaoSair from "@/components/wizard/botao-sair";
import PreferenciaServico from "@/components/wizard/preferencia-servico";
import { useEffect, useRef, useState } from "react";
import type { ProfissionalSelecionavel } from "@/lib/wizard/profissionais";

type Estado = "carregando" | "pronto" | "erro";
export default function ProfissionaisPage() {
  const [profissionais, setProfissionais] = useState<ProfissionalSelecionavel[]>([]);
  const [autorizado, setAutorizado] = useState(false);
  const [cursor, setCursor] = useState<string | null>(null);
  const [estado, setEstado] = useState<Estado>("carregando");
  const [msg, setMsg] = useState("");
  const [selecionado, setSelecionado] = useState<ProfissionalSelecionavel | null>(null);
  const [selecionando, setSelecionando] = useState(false);
  const servico = useRef<string | null>(null);
  const listRequest = useRef<AbortController | null>(null);
  const selectionRequest = useRef<AbortController | null>(null);
  async function carregar(apos: string | null = null) {
    listRequest.current?.abort(); selectionRequest.current?.abort(); setSelecionando(false);
    const controller = new AbortController(); listRequest.current = controller;
    setEstado("carregando"); setMsg(""); setSelecionado(null);
    try {
      const r = await fetch("/api/wizard/profissionais?" + new URLSearchParams({...servico.current ? {servico:servico.current} : {}, ...apos ? {cursor:apos} : {}}).toString(),
        { cache: "no-store", signal: controller.signal });
      const j = await r.json();
      if (controller.signal.aborted) return;
      if (!r.ok) { setAutorizado(false); setProfissionais([]); setCursor(null); throw new Error(j.erro || "Consulta indisponível."); }
      setAutorizado(true); setProfissionais(old => apos ? [...old, ...j.profissionais] : j.profissionais);
      setCursor(j.proximoCursor); setEstado("pronto");
    } catch (error) {
      if (controller.signal.aborted) return;
      setEstado("erro"); setMsg(error instanceof Error ? error.message : "Não foi possível conectar.");
    }
  }
  useEffect(() => {
    servico.current=new URL(window.location.href).searchParams.get("servico");
    void carregar();
    return () => { listRequest.current?.abort(); selectionRequest.current?.abort(); };
  }, []);
  async function selecionar(id: string) {
    if (selecionando) return;
    selectionRequest.current?.abort();
    const controller = new AbortController(); selectionRequest.current = controller;
    setSelecionando(true); setSelecionado(null); setMsg("");
    try {
      const r = await fetch("/api/wizard/profissionais?" + new URLSearchParams({id,...servico.current ? {servico:servico.current} : {}}).toString(), { cache: "no-store", signal: controller.signal });
      const j = await r.json();
      if (controller.signal.aborted) return;
      if (!r.ok) {
        if (r.status === 401 || r.status === 403) { setAutorizado(false); setProfissionais([]); setCursor(null); }
        if (r.status === 404) setProfissionais(old => old.filter(p => p.id !== id));
        throw new Error(j.erro || "Seleção indisponível.");
      }
      setSelecionado(j.profissional);
      setMsg("Profissional selecionado. Nenhuma solicitação foi criada.");
    } catch (error) {
      if (!controller.signal.aborted) setMsg(error instanceof Error ? error.message : "Não foi possível conectar.");
    } finally { if (!controller.signal.aborted) setSelecionando(false); }
  }
  return <main className="mx-auto max-w-3xl space-y-5 p-8">
    <h1 className="text-2xl font-bold">Escolher profissional</h1>
    <p>Conheça os profissionais aprovados pela STR. Quando você escolhe um serviço, a lista mostra somente profissionais vinculados a ele. Os horários são definidos exclusivamente pelo prestador. Consulte a disponibilidade e envie uma solicitação; o aceite não constitui contratação definitiva.</p>
    <nav className="flex gap-5"><Link href="/contratar">Voltar à escolha do serviço</Link><Link href="/wizard/conta">Minha conta e cadastro</Link>{autorizado ? <BotaoSair /> : <Link href="/wizard/entrar">Entrar</Link>}</nav>
    <p role="status">{estado === "carregando" ? "Consultando profissionais..." : msg}</p>
    {estado === "erro" && <button className="rounded border p-3" onClick={() => void carregar()}>Tentar novamente</button>}
    {estado === "pronto" && profissionais.length === 0 && <p>Nenhum profissional elegível encontrado.</p>}
    <ul className="space-y-4">{profissionais.map(p => <li key={p.id} className="rounded border p-4">
      <h2 className="font-bold">{p.nome}</h2><p>{[p.cidade,p.uf].filter(Boolean).join(" — ") || "Localização não informada"}</p><p>{/^limpesa pós obra$/i.test(p.especialidade) ? "Limpeza pós-obra" : p.especialidade}</p>
      {p.apresentacao && <details className="mt-3 rounded-lg bg-emerald-50 p-3"><summary className="cursor-pointer font-semibold text-emerald-950">Experiência e apresentação</summary><p className="mt-3 whitespace-pre-line">{p.apresentacao}</p><p className="mt-3 text-sm text-slate-600">Informações declaradas pelo profissional.</p></details>}
      <button disabled={selecionando || estado === "carregando"} className="mt-3 rounded border p-3" onClick={() => void selecionar(p.id)} aria-pressed={selecionado?.id === p.id}>Selecionar {p.nome}</button>
    </li>)}</ul>
    {cursor && estado === "pronto" && <button className="rounded border p-3" onClick={() => void carregar(cursor)}>Carregar mais profissionais</button>}
    {selecionado && <section aria-label="Profissional selecionado" className="rounded border p-4"><h2 className="font-bold">Sua escolha</h2><p>{selecionado.nome}</p><p>Escolha conferida neste momento. Ainda não há reserva ou contratação.</p>{servico.current ? <PreferenciaServico key={selecionado.id+servico.current} id={selecionado.id} servico={servico.current}/> : <Link href="/contratar">Escolha um serviço para continuar</Link>}</section>}
  </main>;
}
