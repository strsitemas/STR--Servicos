"use client";
import { useState } from "react";
export default function CadastroProfissional() {
  const [msg, setMsg] = useState("");
  async function enviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setMsg("Processando...");
    const form = new FormData(e.currentTarget);
    const payload = Object.fromEntries(form.entries());
    try {
      const resp = await fetch("/api/wizard/cadastrar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...payload, papel: "PROFISSIONAL" }) });
      const data = await resp.json();
      setMsg(resp.ok ? "Candidatura registrada, pendente de verificação." : data.erro || "Erro");
    } catch { setMsg("Serviço indisponível"); }
  }
  return <main className="mx-auto max-w-md p-8"><h1 className="text-2xl font-bold">Cadastro de profissional</h1><form className="mt-5 grid gap-3" onSubmit={enviar}><input name="nome" aria-label="Nome" placeholder="Nome completo" required className="border p-3"/><input name="email" aria-label="E-mail" type="email" placeholder="E-mail" required className="border p-3"/><input name="senha" aria-label="Senha" type="password" placeholder="Senha forte" required minLength={12} className="border p-3"/><input name="cidade" aria-label="Cidade" placeholder="Cidade" required className="border p-3"/><input name="uf" aria-label="UF" placeholder="UF" minLength={2} maxLength={2} required className="border p-3"/><input name="especialidade" aria-label="Especialidade" placeholder="Especialidade" required className="border p-3"/><button className="rounded bg-slate-900 p-3 text-white">Enviar candidatura</button></form><p role="status" className="mt-4">{msg}</p></main>;
}
