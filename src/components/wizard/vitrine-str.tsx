import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";
import { ArrowDown, ArrowRight, HeartHandshake, CalendarDays, ShieldCheck, Sparkles, House, UserRound } from "lucide-react";
import "./vitrine-str.css";
export default function VitrineSTR({tipo,children}:{tipo:"contratar"|"trabalhar";children:ReactNode}) {
 const trabalho=tipo==="trabalhar";
 const beneficios=trabalho?[
  {Icon:CalendarDays,titulo:"Seu tempo, suas escolhas",texto:"Você define os dias e horários em que deseja prestar serviços."},
  {Icon:HeartHandshake,titulo:"Seu trabalho tem valor",texto:"Apresente sua experiência a pessoas que procuram serviços domésticos."},
  {Icon:UserRound,titulo:"Liberdade para decidir",texto:"Aceitar ou recusar uma proposta é uma decisão sua."}
 ]:[
  {Icon:House,titulo:"Uma casa que acolhe",texto:"Explore serviços para cuidar dos espaços que fazem parte da sua vida."},
  {Icon:ShieldCheck,titulo:"Escolha com clareza",texto:"Consulte os profissionais aprovados após entrar com sua conta de cliente."},
  {Icon:Sparkles,titulo:"Mais tempo para você",texto:"Encontre o tipo de cuidado que combina com sua rotina."}
 ];
 const passos=trabalho?["Preencha seu cadastro","Confirme seu contato e acompanhe a análise","Organize sua disponibilidade após a aprovação"]:["Explore o catálogo","Entre com sua conta de cliente","Conheça os profissionais e sua disponibilidade"];
 const perguntas=trabalho?[["Quem define meus horários?","Você define a sua disponibilidade. A STR não determina sua jornada."],["Posso trabalhar fora da plataforma?","Sim. A proposta da STR é intermediar serviços de profissionais independentes."],["O cadastro garante serviços?","Não. O cadastro passa por análise e não representa garantia de contratação ou renda."]]:[["Preciso criar conta para conhecer os serviços?","Não. Você pode consultar o catálogo antes de entrar."],["Quem define a disponibilidade?","Os próprios profissionais informam os horários em que desejam atender."],["Selecionar um profissional já é contratar?","Não. A seleção por si só não representa uma contratação ou cobrança."]];
 return <div className={"str-vitrine "+(trabalho?"str-vitrine-work":"str-vitrine-hire")}>
  <section className="str-vitrine-hero" aria-label={trabalho?"Oportunidades para profissionais":"Cuidado para sua casa"}>
   <div className="str-vitrine-copy"><p className="str-vitrine-kicker">{trabalho?"RESPEITO • AUTONOMIA • OPORTUNIDADE":"CUIDADO • CONFIANÇA • BEM-ESTAR"}</p>
   <h2>{trabalho?<>Seu talento merece <em>ser valorizado.</em></>:<>Uma casa bem cuidada. <em>Uma vida mais leve.</em></>}</h2>
   <p className="str-vitrine-lead">{trabalho?"Apresente seu trabalho, escolha seus horários e construa novas conexões com autonomia.":"Da organização à limpeza, encontre o cuidado que faz sentido para sua casa e para o seu tempo."}</p>
   <div className="str-vitrine-actions"><a className="str-vitrine-cta" href="#str-comecar">{trabalho?"Quero me cadastrar":"Escolher meu serviço"}<ArrowDown size={18}/></a><a href="#str-como-funciona">Como funciona <ArrowRight size={15}/></a></div>
   <p className="str-vitrine-note">{trabalho?"Cadastro sujeito à análise. Sem promessa de renda.":"Explore sem compromisso. A escolha é sua."}</p></div>
   <figure className="str-vitrine-photo"><Image src="/str-visual/lar-str-v1.png" width={1536} height={1024} sizes="(max-width: 760px) 100vw, 50vw" alt="Profissional cuidando de um ambiente doméstico acolhedor"/><figcaption>Imagem ilustrativa</figcaption><div className="str-vitrine-photo-note"><HeartHandshake aria-hidden="true"/><span>{trabalho?"Trabalho digno. Escolhas livres.":"Cuidado que faz diferença."}</span></div></figure>
  </section>
  <section className="str-vitrine-benefits" aria-label="Benefícios">{beneficios.map(({Icon,titulo,texto})=><article key={titulo}><span><Icon size={25} aria-hidden="true"/></span><h3>{titulo}</h3><p>{texto}</p></article>)}</section>
  <section className="str-vitrine-form" id="str-comecar" aria-label={trabalho?"Comece seu cadastro":"Encontre seu serviço"}><div className="str-vitrine-form-intro"><p className="str-vitrine-kicker">SEU PRÓXIMO PASSO</p><h2>{trabalho?"Comece a escrever sua história.":"O cuidado começa com uma escolha."}</h2><p>{trabalho?"Conte um pouco sobre você e acompanhe seu cadastro.":"Escolha o serviço que precisa. Você pode explorar antes de criar uma conta."}</p></div><div className="str-vitrine-functional">{children}</div></section>
  <section className="str-vitrine-how" id="str-como-funciona"><p className="str-vitrine-kicker">SIMPLES E TRANSPARENTE</p><h2>Como funciona</h2><div>{passos.map((p,i)=><article key={p}><span>0{i+1}</span><h3>{p}</h3></article>)}</div></section>
  <section className="str-vitrine-faq"><h2>O que você precisa saber</h2>{perguntas.map(([q,a])=><details key={q}><summary>{q}</summary><p>{a}</p></details>)}</section>
  <section className="str-vitrine-end"><h2>{trabalho?"Novas possibilidades começam aqui.":"Seu lar merece esse cuidado."}</h2><a className="str-vitrine-cta" href="#str-comecar">{trabalho?"Iniciar cadastro":"Explorar serviços"}<ArrowRight size={18}/></a><Link href={trabalho?"/contratar":"/wizard/profissional"}>{trabalho?"Conhecer os serviços":"Também quero trabalhar"}</Link></section>
 </div>;
}
