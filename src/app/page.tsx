import Link from "next/link";
export default function Home() {
  return <main className="min-h-screen bg-slate-50 text-slate-900">
    <section className="bg-gradient-to-br from-teal-950 via-teal-900 to-cyan-800 px-5 py-20 text-white"><div className="mx-auto max-w-6xl">
      <p className="font-semibold text-teal-200">Agência STR · Serviços domésticos</p>
      <h1 className="mt-5 max-w-3xl text-4xl font-bold leading-tight md:text-6xl">Mais praticidade para cuidar do seu lar.</h1>
      <p className="mt-6 max-w-2xl text-lg text-teal-100">Conheça nossos serviços e encontre profissionais independentes. Você pode navegar livremente; o cadastro é necessário quando quiser contratar ou oferecer seus serviços.</p>
      <div className="mt-8 flex flex-wrap gap-4"><Link href="/servicos" className="rounded-xl bg-white px-6 py-4 font-semibold text-teal-950">Conhecer os serviços</Link><Link href="/contratar" className="rounded-xl border px-6 py-4">Quero contratar</Link><Link href="/wizard/profissional" className="rounded-xl border px-6 py-4">Quero trabalhar</Link></div>
    </div></section>
    <section className="mx-auto grid max-w-6xl gap-6 px-5 py-14 md:grid-cols-2">
      <article className="rounded-2xl border bg-white p-7"><h2 className="text-2xl font-bold">Para quem precisa de um serviço</h2><p className="mt-4">Consulte o catálogo, escolha o serviço e complete seu cadastro para conhecer os profissionais elegíveis.</p><Link href="/contratar" className="mt-5 inline-block font-semibold text-teal-800 underline">Começar pela escolha do serviço</Link></article>
      <article className="rounded-2xl border bg-white p-7"><h2 className="text-2xl font-bold">Para quem quer trabalhar</h2><p className="mt-4">Cadastre sua candidatura, confirme seu contato e acompanhe a análise da STR na sua área.</p><Link href="/wizard/profissional" className="mt-5 inline-block font-semibold text-teal-800 underline">Fazer meu cadastro profissional</Link></article>
      <p className="md:col-span-2">A escolha de um profissional ainda não constitui reserva. Solicitação, aceite, disponibilidade por data e pagamento ainda não estão disponíveis neste ambiente.</p>
    </section>
    <footer className="border-t bg-white p-8 text-center text-sm">STR Serviços Domésticos · Intermediação de profissionais independentes.</footer>
  </main>;
}
