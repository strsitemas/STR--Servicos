import {createCipheriv,createDecipheriv,randomBytes} from 'node:crypto';
import {sessao} from './session';
import {bancoWizard} from './database';
import {sha256} from './security';
import {vinculosHabilitados} from './perfil';
export const TIPOS = ['FOTO','IDENTIDADE_FRENTE','IDENTIDADE_VERSO','ANTECEDENTES'] as const;
export type TipoAnexo = typeof TIPOS[number];
export function habilitado(){return vinculosHabilitados() && /^[a-f0-9]{64}$/.test(process.env.STR_DOCUMENTS_ENCRYPTION_KEY||'');}
export function cifrar(raw:Buffer,contexto:string){
 const key=Buffer.from(process.env.STR_DOCUMENTS_ENCRYPTION_KEY||'','hex');if(key.length!==32)throw Error('Indisponível');
 const iv=randomBytes(12),c=createCipheriv('aes-256-gcm',key,iv);c.setAAD(Buffer.from(contexto));
 return Buffer.concat([iv,c.update(raw),c.final(),c.getAuthTag()]).toString('base64');
}
export function decifrar(value:string,contexto:string){
 const raw=Buffer.from(value,'base64');if(raw.length<28)throw Error('Indisponível');
 const c=createDecipheriv('aes-256-gcm',Buffer.from(process.env.STR_DOCUMENTS_ENCRYPTION_KEY||'','hex'),raw.subarray(0,12));
 c.setAAD(Buffer.from(contexto));c.setAuthTag(raw.subarray(-16));return Buffer.concat([c.update(raw.subarray(12,-16)),c.final()]);
}
export async function administrador(req:Request){
 if(!habilitado())return null;const c=await sessao(req);
 if(!c||c.email_confirmado!==true)return null;const sql=bancoWizard();if(!sql)return null;
 const rows=await sql`SELECT a.senha_inicial_hash,c.senha_hash FROM str_servicos.administradores_str a JOIN str_servicos.contas c ON c.id=a.conta_id WHERE a.conta_id=${c.id}::uuid AND a.ativo=true AND c.email_confirmado=true`;
 const a=rows[0];return a && (!a.senha_inicial_hash || a.senha_inicial_hash!==sha256(String(a.senha_hash))) ? c:null;
}
export function mesmaOrigem(req:Request){
 const origin=req.headers.get('origin');if(!origin || req.headers.get('sec-fetch-site')==='cross-site')return false;
 return origin===new URL(req.url).origin || origin===process.env.STR_PUBLIC_BASE_URL;
}
export async function corpoLimitado(req:Request,max=16000){
 if(Number(req.headers.get('content-length')||'0')>max)throw Error('TAMANHO');
 const reader=req.body?.getReader();if(!reader)return Buffer.alloc(0);const chunks:Uint8Array[]=[];let size=0;
 try{for(;;){const r=await reader.read();if(r.done)break;size+=r.value.length;if(size>max){await reader.cancel();throw Error('TAMANHO');}chunks.push(r.value);}}
 finally{reader.releaseLock();}return Buffer.concat(chunks);
}
export async function jsonLimitado(req:Request){try{const j=JSON.parse((await corpoLimitado(req)).toString('utf8'));return j && typeof j==='object'&&!Array.isArray(j)?j:null;}catch{return null;}}
export function tipoArquivo(b:Buffer,tipo:TipoAnexo){
 if(b.length<12||b.length>1048576)return null;
 if(b.subarray(0,8).equals(Buffer.from([137,80,78,71,13,10,26,10])))return {mime:'image/png',ext:'png'};
 if(b[0]===255&&b[1]===216&&b[2]===255&&b[b.length-2]===255&&b[b.length-1]===217)return {mime:'image/jpeg',ext:'jpg'};
 if(tipo!=='FOTO'&&b.subarray(0,5).toString()==='%PDF-'&&b.subarray(-1024).includes(Buffer.from('%%EOF')))return {mime:'application/pdf',ext:'pdf'};
 return null;
}
