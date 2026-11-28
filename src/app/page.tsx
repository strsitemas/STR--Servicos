import Link from "next/link";
import Image from "next/image";
import { Sparkles, Shirt, LayoutGrid, House, ShieldCheck, HeartHandshake, Check, BriefcaseBusiness, Heart } from "lucide-react";
import "./str-visual.css";
const categorias = [
  {nome:"Limpeza residencial",texto:"O prazer de chegar e se sentir em casa.",icone:House,tom:"verde"},
  {nome:"Faxina completa",texto:"Um cuidado a mais, em cada detalhe.",icone:Sparkles,tom:"coral"},
  {nome:"Passadoria",texto:"Mais tempo para você. Menos tarefas na rotina.",icone:Shirt,tom:"azul"},
  {nome:"Organização",texto:"Espaço para o que faz bem à sua vida.",icone:LayoutGrid,tom:"amarelo"},
];
export default function Home() {
  return <main className="str-home">
    <section className="str-hero" aria-labelledby="titulo-inicio"><div className="str-wrap str-hero-grid">
      <div className="str-hero-copy"><p className="str-eyebrow"><span/>CUIDADO COM A CASA. RESPEITO POR PESSOAS.</p>
        <h1 id="titulo-inicio">Sua casa bem cuidada.<br/><em>Seu tempo de volta.</em></h1>
        <p className="str-lead">Um lar leve faz diferença na vida. Conheça os serviços da STR e encontre profissionais independentes para cuidar do que importa para você.</p>
        <div className="str-hero-actions"><Link href="/servicos" className="str-btn str-btn-coral">Conhecer os serviços</Link><Link href="/wizard/profissional" className="str-text-link">Quero trabalhar com a STR</Link></div>
        <div className="str-hero-note"><ShieldCheck size={20} aria-hidden="true"/><p>Navegue livremente.<br/><strong>Cadastre-se quando quiser dar o próximo passo.</strong></p></div>
      </div>
      <figure className="str-hero-scene"><div className="str-photo-shell"><Image src="/str-visual/lar-str-v1.png" width={1536} height={1024} preload sizes="(max-width: 760px) 100vw, 52vw" alt="Imagem ilustrativa de uma profissional cuidando de uma casa iluminada e acolhedora" className="str-hero-photo"/><figcaption>Imagem ilustrativa</figcaption></div>
        <div className="str-photo-caption"><span className="str-heart-badge"><Heart size={22} aria-hidden="true"/></span><div><strong>Mais cuidado. Mais leveza.</strong><span>O bem-estar começa em casa.</span></div></div>
        <span className="str-photo-word" aria-hidden="true">é bom estar em casa.</span>
      </figure>
    </div></section>
    <section className="str-values" aria-label="O jeito STR de cuidar"><div className="str-wrap str-values-grid">
      <div><ShieldCheck aria-hidden="true"/><p><strong>Contato confirmado</strong><span>Mais clareza para se conectar.</span></p></div>
      <div><HeartHandshake aria-hidden="true"/><p><strong>Profissionais independentes</strong><span>Pessoas e trabalho valorizados.</span></p></div>
      <div><Sparkles aria-hidden="true"/><p><strong>Escolha com tranquilidade</strong><span>Conheça os serviços antes de se cadastrar.</span></p></div>
    </div></section>
    <section className="str-services str-wrap" aria-labelledby="titulo-servicos"><div className="str-section-top"><div><p className="str-eyebrow">UM RESPIRO NA SUA ROTINA</p><h2 id="titulo-servicos">Deixe espaço para<br/><em>viver mais.</em></h2></div><p>Da casa em ordem às roupas cuidadas,<br/>encontre o cuidado que combina com você.</p></div>
      <div className="str-category-grid">{categorias.map(({nome,texto,icone:Icone,tom})=><Link key={nome} href="/servicos" className={"str-category str-tone-"+tom}><span className="str-category-icon"><Icone size={28} strokeWidth={1.6} aria-hidden="true"/></span><h3>{nome}</h3><p>{texto}</p><span className="str-category-link">Explorar serviços</span></Link>)}</div>
      <p className="str-category-note">Consulte no catálogo as categorias disponíveis no momento.</p>
    </section>
    <section className="str-how-section"><div className="str-wrap str-how-grid"><div><p className="str-eyebrow">DO SEU JEITO, NO SEU TEMPO</p><h2>Encontrar o cuidado certo<br/>pode ser <em>mais simples.</em></h2><p className="str-section-copy">Você conhece a agência e os serviços sem compromisso. A conta entra quando você decide continuar.</p><Link href="/contratar" className="str-btn str-btn-dark">Começar pela escolha do serviço</Link></div><div className="str-steps">
        <article><span><House size={23} aria-hidden="true"/></span><div><h3>Encontre o que sua casa precisa</h3><p>Explore o catálogo e escolha um serviço para sua rotina.</p></div></article>
        <article><span><ShieldCheck size={23} aria-hidden="true"/></span><div><h3>Complete seu cadastro</h3><p>Entre na sua conta, confirme seu e-mail e vincule seu perfil de cliente.</p></div></article>
        <article><span><HeartHandshake size={23} aria-hidden="true"/></span><div><h3>Conheça os profissionais</h3><p>Consulte quem está aprovado e vinculado ao serviço escolhido.</p></div></article>
      </div></div></section>
    <section className="str-wrap str-work-section"><div className="str-work-card"><div className="str-work-symbol" aria-hidden="true"><BriefcaseBusiness size={62} strokeWidth={1.25}/><span><Check size={23}/></span></div><div><p className="str-eyebrow">O SEU TALENTO TEM VALOR</p><h2>Você cuida de lares.<br/><em>A gente aproxima pessoas.</em></h2><p>Apresente seus serviços, cadastre sua candidatura e acompanhe a análise da STR. Seu próximo passo começa aqui.</p></div><Link href="/wizard/profissional" className="str-btn str-btn-light">Quero trabalhar</Link></div></section>
    <section className="str-wrap str-stage-note" aria-label="Etapa atual da plataforma"><ShieldCheck size={21} aria-hidden="true"/><p><strong>Conheça e escolha com clareza.</strong> Neste ambiente, a escolha de um profissional ainda não cria uma reserva. Solicitação, aceite, disponibilidade por data e pagamento ainda não estão disponíveis.</p></section>
    <footer className="str-footer"><div className="str-wrap str-footer-top"><Link href="/" className="str-footer-brand">STR<span>.</span><small>Serviços domésticos</small></Link><p>Cuidado com a casa.<br/>Mais leveza para a vida.</p><nav aria-label="Navegação do rodapé"><Link href="/servicos">Conhecer serviços</Link><Link href="/wizard/profissional">Trabalhar com a STR</Link><Link href="/wizard/entrar">Acessar minha conta</Link></nav></div><div className="str-wrap str-footer-bottom"><p>STR Serviços Domésticos · Intermediação de profissionais independentes.</p><Link href="/contratar">Seu próximo passo começa aqui.</Link></div></footer>
  </main>;
}
