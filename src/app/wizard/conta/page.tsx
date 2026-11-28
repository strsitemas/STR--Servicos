"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import PerfilConta from "@/components/wizard/perfil-conta";
type Conta = { nome: string; papel: string; email_confirmado: boolean };
export default function MinhaConta() {
  const [conta, setConta] = useState<Conta | null>(null);
  const [msg, setMsg] = useState("Carregando...");
  useEffect(() => { fetch("/api/wizard/eu", { cache: "no-store" }).then(async r => {
    if (!r.ok) { setMsg("Entre com sua conta para acessar esta área."); return; }
    const j = await r.json(); setConta(j.conta); setMsg("");
  }).catch(() => setMsg("Não foi possível consultar a conta.")); }, []);
  const [enviando, setEnviando] = useState(false);
  async function confirmar() {
    if (enviando) return;
    setEnviando(true);
    try {
      const r = await fetch("/api/wizard/solicitar-confirmacao", { method: "POST", signal: AbortSignal.timeout(15000) });
      const j = await r.json();
      setMsg(r.ok ? "Se permitido, enviaremos o link de confirmação para seu e-mail." : r.status === 429 ? "Muitas tentativas. Aguarde 15 minutos." : j.erro || "Envio indisponível.");
    } catch { setMsg("Não foi possível conectar. Tente novamente."); }
    finally { setEnviando(false); }
  }
  async function sair() { await fetch("/api/wizard/sair", { method: "POST" }); window.location.assign("/wizard/entrar"); }
  return <main className="mx-auto max-w-2xl p-8"><h1 className="text-2xl font-bold">Minha conta</h1>{conta ? <><p>Olá, {conta.nome}. Perfil: {conta.papel}.</p><p>Contato confirmado: {conta.email_confirmado ? "sim" : "não"}.</p><p role="status">{msg}</p>{!conta.email_confirmado && <button disabled={enviando} className="mt-4 rounded border p-3" onClick={confirmar}>{enviando ? "Aguarde..." : "Enviar confirmação de e-mail"}</button>}{conta.papel === "PROFISSIONAL" && <div className="my-5 rounded-xl bg-emerald-50 p-5"><Link href="/wizard/documentos" className="font-semibold text-emerald-900 underline">Completar ficha e enviar documentos</Link><p className="mt-2 text-sm">Acompanhe a análise e corrija pendências neste espaço.</p></div>}<PerfilConta papel={conta.papel} confirmado={conta.email_confirmado} /><p>O acesso a profissionais depende da confirmação do contato e do cadastro ativo.</p>{conta.papel === "CLIENTE" && <p><Link href="/contratar" className="underline">Continuar para escolher meu serviço</Link></p>}<p className="mt-5 text-sm"><Link href="/str" className="underline">Administração STR</Link></p><button className="mt-4 rounded border p-3" onClick={sair}>Sair</button></> : <p role="status">{msg}</p>}</main>;
}
