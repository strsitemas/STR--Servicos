export class ErroAvaliacao extends Error {constructor(message:string,public leituraAtualizada=false){super(message);}}
export type AcaoAvaliacao={acao:string;tipo?:string;nota:string};
export type EstadoFila={ativa:string|null;acaoAtiva:string|null;acoes:Record<string,string>;pendentes:string[];bloqueada:boolean};
export const chaveAcao=(a:AcaoAvaliacao)=>a.tipo||'DECISAO';
// Cada entrada representa um clique explícito. Somente uma gravação por vez,
// usando a revisão devolvida pela gravação anterior, sem repetir requisições.
export class FilaAvaliacao {
 private fila:AcaoAvaliacao[]=[];private ativa:AcaoAvaliacao|null=null;private bloqueada=false;private cancelada=false;
 constructor(private executar:(a:AcaoAvaliacao)=>Promise<void>,private mudou:(s:EstadoFila)=>void,private falhou:(e:unknown)=>void){}
 private publicar(){this.mudou({ativa:this.ativa?chaveAcao(this.ativa):null,acaoAtiva:this.ativa?.acao||null,acoes:Object.fromEntries([...(this.ativa?[this.ativa]:[]),...this.fila].map(a=>[chaveAcao(a),a.acao])),pendentes:[...(this.ativa?[chaveAcao(this.ativa)]:[]),...this.fila.map(chaveAcao)],bloqueada:this.bloqueada});}
 adicionar(a:AcaoAvaliacao){
  const key=chaveAcao(a);if(this.bloqueada||this.cancelada||this.ativa&&chaveAcao(this.ativa)===key||this.fila.some(x=>chaveAcao(x)===key))return false;
  if(key==='DECISAO'&&(this.ativa||this.fila.length))return false;
  if(this.ativa&&chaveAcao(this.ativa)==='DECISAO')return false;
  this.fila.push({...a});this.publicar();if(!this.ativa)void this.processar();return true;
 }
 private async processar(){
  while(this.fila.length&&!this.cancelada){
   this.ativa=this.fila.shift()!;this.publicar();
   try{await this.executar(this.ativa);}catch(e){this.fila=[];this.bloqueada=!(e instanceof ErroAvaliacao&&e.leituraAtualizada);if(!this.cancelada)this.falhou(e);break;}finally{this.ativa=null;if(!this.cancelada)this.publicar();}
  }
 }
 reiniciar(){if(this.ativa||this.fila.length)return false;this.bloqueada=false;this.cancelada=false;this.publicar();return true;}
 cancelar(){this.cancelada=true;this.fila=[];}
}
export const NOMES_ANEXOS:Record<string,string>={FOTO:'Foto',IDENTIDADE_FRENTE:'Identidade — frente',IDENTIDADE_VERSO:'Identidade — verso',ANTECEDENTES:'Certidão de antecedentes'};
export function pendenciasAprovacao(d:{etapa:string;dados:unknown;anexos:{tipo:string;verificacao:string}[]},nota:string){
 const faltas:string[]=[];if(d.etapa!=='ENVIADO')faltas.push('A ficha precisa estar enviada para análise.');if(!d.dados)faltas.push('O candidato precisa completar a ficha.');
 for(const [tipo,nome] of Object.entries(NOMES_ANEXOS))if(!d.anexos.some(a=>a.tipo===tipo&&a.verificacao==='ACEITO'))faltas.push(nome+': ainda não conferido.');
 if(!nota.trim())faltas.push('Preencha o motivo da decisão abaixo.');return faltas;
}
