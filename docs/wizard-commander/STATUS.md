# STR Wizard Commander — Estado e gates

## Implementado no código gerado (não homologado)
- WC-M02: cadastro básico de contas CLIENTE com senha scrypt
- WC-M03: login, logout e sessão HTTP-only (cookie Secure)
- WC-M04: candidatura de profissionais com status PENDENTE
- WC-M05: API administrativa protegida por token para análise de candidaturas
- WC-M06: API de consulta a profissionais aprovados, apenas por cliente com contato confirmado
- Páginas em `/wizard/` (não substituem páginas existentes)

## NÃO implementado / NÃO declarar pronto
- Confirmação de e-mail e recuperação de senha; email_confirmado inicia FALSE
- Rate limiting persistente e proteção anti-abuso (obrigatórios antes de disponibilização pública)
- Coleta/validação segura de documentos e fluxo jurídico de verificação
- Integração do cadastro às tabelas legadas `clientes` e `profissionais`
- Proteção da API legada `/api/catalogo` (continua conforme código original)
- Módulos de contratação, orçamento, agenda, execução, avaliação e pagamentos Stripe
- Migração aplicada e integração real ao Neon
- Homologação HTTP/E2E de fluxo completo

## Segurança
- O Wizard **não executa** migrações ou deploy
- Os endpoints gerados funcionam apenas com VERCEL_ENV=preview, NEON_BRANCH=homologacao e o branch ID previsto
- Não inserir pessoas reais, não publicar a funcionalidade antes dos gates de segurança e LGPD
- O módulo de identidade usa tabelas `contas`, `sessoes` e `candidaturas_profissionais` separadas das entidades de domínio; integração é etapa pendente, não solução duplicada definitiva

## Ordem de finalização
1. Homologar migração WC-001 em banco isolado e integrar dados de domínio
2. Implementar confirmação de contato, recuperação de senha e rate limits
3. Testar cadastro, sessões e aprovação sem dados pessoais reais
4. Integrar catálogo legado à autorização server-side
5. Implementar contratação, preços, agenda e aceite
6. Implementar pagamentos em sandbox, avaliações e gestão

**Não considerar qualquer módulo de negócio homologado por um simples build.**
