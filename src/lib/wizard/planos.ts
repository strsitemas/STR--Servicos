export const CODIGOS=['EXPERIMENTAL','AVULSO','MENSAL'] as const;
export type Codigo=typeof CODIGOS[number];
export type Plano={codigo:Codigo;preco_centavos:number;dias:number;ativo:boolean;beneficios:string;revisao:number};
export function planoValido(v:unknown):v is Plano {
 if(!v||typeof v!=='object'||Array.isArray(v))return false;
 const p=v as Plano;
 return CODIGOS.includes(p.codigo)&&Number.isSafeInteger(p.revisao)&&p.revisao>=1&&p.revisao<2147483647&&Number.isSafeInteger(p.preco_centavos)&&p.preco_centavos>=0&&p.preco_centavos<=1000000&&Number.isSafeInteger(p.dias)&&p.dias>=0&&p.dias<=365&&typeof p.ativo==='boolean'&&typeof p.beneficios==='string'&&p.beneficios.trim().length>=5&&p.beneficios.length<=1000&& (p.codigo==='EXPERIMENTAL'?p.preco_centavos===0&&p.dias>0:p.codigo==='AVULSO'?p.preco_centavos>0&&p.dias===0:p.preco_centavos>0&&p.dias>0);
}
