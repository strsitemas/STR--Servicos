"use client";
import { useState } from "react";
import { destinoSeguro } from "@/lib/wizard/navegacao";
export default function Login() {
  const [msg, setMsg] = useState("");
  async function entrar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setMsg("Autenticando...");
    const payload = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      const resp = await fetch("/api/wizard/entrar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
      const data = await resp.json();
      if (resp.ok) window.location.assign(destinoSeguro(window.location.search));
      else setMsg(data.erro || "Falha na autenticação");
    } catch { setMsg("Serviço indisponível"); }
  }
  return <main className="mx-auto max-w-md p-8"><h1 className="text-2xl font-bold">Entrar</h1><form onSubmit={entrar} className="mt-5 grid gap-3"><input name="email" type="email" aria-label="E-mail" placeholder="E-mail" required className="border p-3"/><input name="senha" type="password" aria-label="Senha" placeholder="Senha" required className="border p-3"/><button className="rounded bg-slate-900 p-3 text-white">Entrar</button></form><p className="mt-4"><a href="/wizard/cadastro?next=/contratar">Criar conta de cliente</a> · <a href="/wizard/profissional">Quero trabalhar</a></p><p className="mt-4"><a href="/wizard/recuperar-senha">Esqueci minha senha</a></p><p role="status" className="mt-4">{msg}</p></main>;
}
