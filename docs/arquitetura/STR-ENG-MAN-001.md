# STR Serviços | Manual técnico de engenharia e manutenção

**STR-ENG-MAN-001 · versão 1.0 · 06/12/2026**

**Classificação:** interno — engenharia, operação e segurança. **Estado:** proposta documental para aprovação; não constitui autorização de implantação. **Base imutável:** commit `fbef99051a25a7b6d81a2b9ece2a34f36b513287` (comentário do ZIP exportado por `git archive`). **Responsável pela aprovação:** proprietário do projeto STR Software. **Revisão:** a cada alteração de contrato, migração, integração ou ambiente.

## Sumário de navegação

1. Controle de evidências e leitura obrigatória
2. Visão executiva e domínio
3. Arquitetura, componentes e fronteiras
4. Inventário operacional e isolamento de ambientes
5. Modelo de segurança transversal
6. Catálogo de APIs (API-01 a API-28)
7. Persistência, migrações e invariantes
8. Integrações externas e contratos de adaptação
9. Runbook de manutenção, evolução e recuperação
10. Estratégia de testes e critérios de aceitação
11. Registro de dívidas técnicas e riscos (DT-001 a DT-020)
12. Governança de evolução e entrega

Apêndices A e B: índice documental e integridade de arquivos.

## 1. Controle de evidências e leitura obrigatória

Este manual documenta o estado estático do código versionado, não a disponibilidade real dos serviços. Fonte primária: `STR-SERVICOS-COMMIT-ATUAL.zip`, SHA-256 `9ab6170b2da947017242320e166c774f60f0bd23011de09c07d877603f3f5cdc`. A análise não executou aplicação, testes, migrações, consultas remotas, deploy nem análise de dependências contra bases de vulnerabilidades. Os registros de homologação são evidências documentais anteriores; não equivalem a novos testes. O ZIP não contém histórico Git, configurações secretas de ambientes nem checkpoints externos. Não é possível concluir o estado atual do WC49-D/E a partir dele.

**Vocabulário:** IMPLEMENTADO = identificado no código; REGISTRADO = consta de documento histórico; PROPOSTO = ação futura sujeita à aprovação; NÃO VERIFICADO = evidência ausente ou insuficiente. Prioridade P0 = impeditivo de liberação ou risco crítico de operação; P1 = tratar antes da ampliação de uso ou em ciclo próximo; P2 = melhoria planejada. Prioridades são classificação desta auditoria, não comprovação de exploração.

**Ordem de autoridade:** autorização expressa do responsável e política comercial vigente; `AGENTS.md` e documentação Next instalada; requisitos, arquitetura e status pertinentes; manifesto `tools/str_wizard/package-manifest.json`; checkpoints e relatórios externos; código e histórico Git; evidência remota de leitura. Em caso de conflito, não alterar silenciosamente. O código define o comportamento observado; o requisito vigente define o comportamento desejado. Abrir decisão rastreável quando divergirem.

**Regra de mudança:** nenhuma alteração de código, arquitetura, SQL, gates, credenciais, ambientes ou deploy sem autorização explícita. Este manual é um artefato independente; nada foi integrado ao repositório.

## 2. Visão executiva e domínio

A STR Serviços conecta tomadores e prestadores independentes. O sistema administra identidade, validação documental, serviços, disponibilidade, solicitações, orçamentos, acordos e acesso comercial. A prestação e a negociação são entre os usuários; a plataforma cobra pelo acesso que permite iniciar contato. A adequação jurídica e de proteção de dados permanece sujeita a validação especializada.

**Política vigente:** WC48.25 (04/12/2026) substitui as regras anteriores conflitantes. Cadastro, pesquisa, catálogo e disponibilidade gratuitos; criação de solicitação pelo tomador exige acesso vigente. AVULSO: R$ 8,00 / 7 dias; MENSAL: R$ 25,00 / 30 dias. Ambos `one_time`, Checkout `payment`. Não há plano experimental ativo, assinatura, renovação automática, split ou comissão sobre o serviço. Histórico e continuidade das negociações anteriores não exigem nova compra. Fonte: `docs/wizard-commander/STATUS-4.8.25-POLITICA-AVULSA.md`, migrações WC013–WC015, `acesso-comercial.ts`.

**Fronteira funcional:** não presumir avaliações bilaterais ou confirmação da execução implementadas apenas porque constam de `docs/requisitos/escopo-inicial.md`. O inventário deste commit não apresenta rotas específicas para esses módulos. Prisma e Stripe Connect constam do planejamento antigo em `docs/arquitetura/decisoes-tecnicas.md`; o runtime efetivo usa SQL parametrizado com Neon serverless e Stripe Checkout direto. Não introduzir ORM nem Connect por inferência.

**Estado homologado registrado:** WC48.26 declara aprovação Sandbox/HML no commit `79028bdd23d56e383c7262d6b529f9b171a74da1`, deployment Preview `dpl_443nGokipkZRVSvBPkR8XtSiVVhu`; D4 pagamento, assinatura, concessão e reentrega; D5 interface e criação de solicitação. A produção não foi liberada nesse registro. O commit auditado é posterior e distinto; verificar diferenças e fingerprints antes de reutilizar evidências. Fonte: `docs/wizard-commander/STATUS-4.8.26-ENCERRAMENTO-HML.md`.

## 3. Arquitetura, componentes e fronteiras

Aplicação modular em um repositório Next.js App Router: navegador → páginas/componentes → Route Handlers HTTP → bibliotecas de domínio e segurança → Neon PostgreSQL (`str_servicos`). Integrações servidor → Resend para e-mails; servidor → Stripe API para Checkout; Stripe → webhook assinado → validação pela API Stripe → função transacional de concessão no banco. O navegador nunca deve receber credenciais nem decidir papel, propriedade ou pagamento. O Wizard Commander coordena mudanças e evidências externas; não é substituto para autorização no runtime.

| Componente | Tecnologia observada | Fonte |
|---|---|---|
| Aplicação | Next 16.4.6; React / React DOM 19.3.0 | package.json |
| Linguagem / UI | TypeScript ^5; Tailwind 4.3.3; shadcn ^4.23.0; Base UI ^1.9.0 | package.json |
| Dados | @neondatabase/serverless ^1.2.1; SQL parametrizado | package.json; database.ts |
| Runtime alvo | Node 22.x registrado; confirmar instalado | docs/operacao/vercel-primeiro-deploy.md |
| Testes | Playwright ^1.65.1; testes MJS e Python | package.json; tests/ |
| Orquestração | Python 3, manifesto Wizard | tools/str_wizard/ |

Versões com `^` são faixas declaradas, não garantia de versão instalada. Para reprodução usar `package-lock.json`; não atualizar dependências incidentalmente. `next.config.ts` usa `cacheComponents`, `partialPrefetching` e regra CSS Turbopack; não alterar por conveniência. `AGENTS.md` exige leitura dos guias da versão instalada em `node_modules/next/dist/docs/` antes de editar código.

### 3.1 Mapa de manutenção

| Diretório | Responsabilidade |
|---|---|
| src/app | Páginas, layouts, handlers API; roteamento por arquivos |
| src/lib/wizard | Sessão, segurança, perfil, documentos, agenda, negociação, pagamentos |
| src/lib/admin | Validação do catálogo administrativo |
| db/migrations | Histórico incremental SQL; preservar migrações homologadas |
| tests | Testes de estrutura, administração, runtime e E2E |
| tools/str_wizard | Módulos de automação, manifesto e verificações |
| docs | Requisitos, arquitetura, histórico, homologação, operação e status |
| public | Recursos estáticos; não armazenar documentos pessoais/segredos |

### 3.2 Interfaces de usuário versionadas

- `/contratar` — `src/app/contratar/page.tsx`

- `/` — `src/app/page.tsx`

- `/planos` — `src/app/planos/page.tsx`

- `/servicos` — `src/app/servicos/page.tsx`

- `/str` — `src/app/str/page.tsx`

- `/str/planos` — `src/app/str/planos/page.tsx`

- `/wizard/acordos` — `src/app/wizard/acordos/page.tsx`

- `/wizard/cadastro` — `src/app/wizard/cadastro/page.tsx`

- `/wizard/confirmar-email` — `src/app/wizard/confirmar-email/page.tsx`

- `/wizard/conta` — `src/app/wizard/conta/page.tsx`

- `/wizard/documentos` — `src/app/wizard/documentos/page.tsx`

- `/wizard/entrar` — `src/app/wizard/entrar/page.tsx`

- `/wizard/orcamentos` — `src/app/wizard/orcamentos/page.tsx`

- `/wizard/profissionais` — `src/app/wizard/profissionais/page.tsx`

- `/wizard/profissional` — `src/app/wizard/profissional/page.tsx`

- `/wizard/recuperar-senha` — `src/app/wizard/recuperar-senha/page.tsx`

- `/wizard/redefinir-senha` — `src/app/wizard/redefinir-senha/page.tsx`

- `/wizard/solicitacoes` — `src/app/wizard/solicitacoes/page.tsx`

## 4. Inventário operacional e isolamento de ambientes

| Item | Identificação registrada |
|---|---|
| Repositório | `strsitemas/STR--Servicos` |
| Branch de trabalho | `feat/str-025-modelagem-neon` |
| Raiz local | `~/Projetos/STR--Servicos` |
| Vercel | equipe `str-software`, projeto `str-servicos-domesticos` |
| Neon projeto | `jolly-bread-07744005` |
| HML branch | `homologacao` / `br-late-glitter-b60qopbx` |
| Produção branch | `production` / `br-hidden-cloud-b663doq8` |
| HML hostname | `ep-shiny-glade-b6bdf08p.c-2.sa-east-1.aws.neon.tech` |
| Produção hostname | NÃO LOCALIZADO na base auditada; não presumir |
| Banco / papel observado | `neondb` / `neondb_owner` |
| HML URL registrada | `https://str-servicos-hml-6b68f5c62adbf819-str-software.vercel.app` |

Fontes: manual operacional, `docs/operacao/vercel-primeiro-deploy.md`, `src/lib/wizard/database.ts` e registros HML. A URL produtiva deve ser confirmada no inventário Vercel atual, não deduzida do nome do projeto. Interfaces administrativas: GitHub `https://github.com/strsitemas/STR--Servicos`, Vercel `https://vercel.com/str-software/str-servicos-domesticos`, Neon `https://console.neon.tech/`, Stripe `https://dashboard.stripe.com/`, Resend `https://resend.com/`. Endereços são pontos de entrada, não comprovação de permissão ou estado atual.

**Procedimento proposto de identificação:** confirmar identidade do projeto e da branch no console/API Neon; listar endpoints vinculados à branch; obter hostname da URI de conexão sem imprimir a URI; confrontar ID do endpoint e branch, banco, SSL, papel e hostname com a configuração Vercel do ambiente correto; registrar somente metadados não secretos e data da verificação. A automação WC49 externa citada no histórico não integra este ZIP; localizar seu arquivo e versão antes de reutilizar. Nunca selecionar uma branch por semelhança de nome nem usar HML como fallback de produção.

**Comportamento atual:** `bancoWizard()` retorna `null` fora de `preview`, projeto/branch/host aprovados, URI unpooled PostgreSQL, usuário `neondb_owner`, banco `/neondb`, porta padrão/5432, senha e `sslmode=require`. Os demais gates também restringem HML. Isso protege o commit contra promoção acidental, mas impede a operação comercial em produção. Não remover gates para fazer uma página responder. Duas rotas diagnósticas e catálogo admin têm caminhos de conexão diferentes (ver DT-002).

### 4.1 Variáveis de ambiente (contrato, nunca valores secretos)

| Variável | Uso / condição |
|---|---|
| VERCEL_ENV | preview exigido no runtime Wizard atual |
| NEON_PROJECT_ID, NEON_BRANCH, NEON_BRANCH_ID | identidade do banco, não credenciais |
| DATABASE_URL_UNPOOLED | URI secreta, bancoWizard e caminhos admin/health/db |
| DATABASE_URL | URI secreta, health/database |
| STR_DB_HEALTHCHECK | `enabled` ativa health/database; caso contrário 404 |
| STR_ADMIN_API_TOKEN | Bearer secreto, mínimo 43 caracteres |
| STR_PROFILE_LINKS_ENABLED | `true`, gate de perfis e módulos dependentes |
| STR_DOCUMENTS_ENCRYPTION_KEY | chave secreta AES-256, 64 hex; dossiês e painel STR |
| STR_RATE_LIMIT_ENABLED | `true` habilita antiabuso; desligado permite bypass intencional do limitador |
| STR_RATE_LIMIT_SECRET | segredo HMAC com pelo menos 32 caracteres |
| STR_EMAIL_WORKFLOWS_ENABLED | `true`, gate de confirmação/recuperação |
| STR_EMAIL_ANTIABUSE_READY | `true`, condição do gate de e-mail |
| RESEND_API_KEY | segredo do provedor de e-mail |
| STR_EMAIL_FROM | remetente autorizado |
| STR_PUBLIC_BASE_URL | URL HTTPS sem credenciais, query, hash ou caminho extra; e-mail exige .vercel.app |
| STR_PAYMENTS_ENABLED | `true` habilita Stripe, sujeito aos demais gates |
| STRIPE_SECRET_KEY | segredo; código aceita somente sk_test_ neste commit |
| STRIPE_WEBHOOK_SECRET | segredo de assinatura, prefixo whsec_ |
| STRIPE_PRICE_SINGLE / STRIPE_PRICE_MONTHLY | IDs price_ do ambiente correto |

Fonte: referências `process.env` no código de `src/`. Não implica que estejam configuradas remotamente. Configurar por ambiente com privilégio mínimo; chaves Live e Sandbox diferentes; nenhum segredo em Git, documentação, saída de terminal, artefatos ou navegador. Registrar presença, escopo, responsável e data, nunca valor. Em rotação de chave documental, garantir capacidade de decifrar registros anteriores antes de trocar.

## 5. Modelo de segurança transversal

- **Identidade:** `security.ts` usa scrypt síncrono com salt aleatório de 16 bytes, hash de 64 bytes e comparação em tempo constante. Senha nova de 12–128 caracteres, maiúscula, minúscula e dígito. Tokens aleatórios de 32 bytes (64 hex); hashes SHA-256 armazenados.
- **Sessão:** `session.ts` consulta hash e expiração no banco. Cookie `str_wc_session` com HttpOnly, Secure, SameSite=Lax, Path=/, validade 7 dias. Logout remove sessão e expira cookie; redefinição revoga todas as sessões da conta. Papel e conta são derivados do banco, não do corpo. Não presumir MFA, revogação por inatividade ou renovação automática: não demonstrados.
- **Autorização:** CLIENTE e PROFISSIONAL; administração individual com `administradores_str.ativo`, e-mail confirmado e verificação de alteração da senha inicial, em `dossie-seguranca.ts`. APIs administrativas legadas usam Bearer compartilhado, separado do painel. Consultas privadas devem restringir proprietário/participante e não confiar em UUID como autorização.
- **Origem:** `mesmaOrigem` exige Origin compatível com URL da requisição ou STR_PUBLIC_BASE_URL e rejeita `Sec-Fetch-Site: cross-site`. Aplicação não é uniforme; ver catálogo. Não confundir SameSite com cobertura CSRF integral. Webhook externo usa assinatura em vez de cookie/Origin.
- **Antiabuso:** `rate-limit.ts` mantém contadores SQL atômicos por IP e identidade, HMAC, janela 900 s; 30/IP por operação e 5 por identidade para cadastro/confirmação/recuperação, 10 para login. 429 com Retry-After 900. Quando gate desligado, retorna null (sem limitar); e-mail exige gate ativo. IP de `x-vercel-forwarded-for`; confirmar confiança apenas na borda correta.
- **Entrada:** `lerJson` limita 8192 bytes depois de ler corpo (também verifica content-length); `jsonLimitado` usa leitura em fluxo até 16000 bytes; anexos até 1 MiB. SQL com templates parametrizados no código examinado. Revisões numéricas e transações protegem concorrência em módulos específicos.
- **Documentos:** `dossie-seguranca.ts` cifra AES-256-GCM com IV aleatório de 12 bytes, AAD contextual e tag; identifica JPEG/PNG/PDF por estrutura mínima, PDF não aceito para FOTO. Download como attachment, nosniff, CSP sandbox e cache privado. Não equivale a verificação antivírus ou política completa de LGPD.
- **Resposta:** predominam `Cache-Control: no-store` ou `private, no-store` e erros genéricos. Não afirmar cabeçalhos globais uniformes. Nunca registrar token, senha, URI, conteúdo de dossiê, endereço residencial ou payload sensível em logs de erro.

## 6. Catálogo de APIs — contrato observado no commit

As 28 rotas abaixo são o inventário de `src/app/api/**/route.ts`. Caminho de código = `src/app` + rota + `/route.ts`. Os métodos são exports explícitos; HEAD/OPTIONS automáticos do framework não foram auditados. As entradas descrevem campos operacionais principais, não são OpenAPI validado. HTTP 200 é sucesso habitual salvo indicação; 400 validação, 401 sessão/credencial, 403 autorização/origem, 404 ausência, 409 conflito, 402 acesso comercial, 413 tamanho, 429 antiabuso e 503 indisponibilidade conforme rota. Não automatizar retry de mutação sem reconciliar estado. Gates: **B** = bancoWizard HML; **V** = gate de vínculos + B quando utilizado; **E** = gate de e-mail + B; **D** = gate de documentos + V/B; **P** = Stripe Sandbox + B (e V para pagamentos de usuário). "Origem" indica checagem explícita por mesmaOrigem; ausência desta indicação não comprova exploração.

### API-01 · /api/admin/servicos

**Métodos:** GET, POST. **Contrato:** GET lista até 100 serviços, inclusive inativos; POST {nome, descricao?} cria serviço (201). Nome 3–120, descrição até 1000.

**Proteções:** Bearer STR_ADMIN_API_TOKEN, comparação constante; preview + branch HML ID/nome; SQL parametrizado; cache privado.

**Falhas e observações:** 403 gate/token; 400 validação; 413 tamanho; 409 nome duplicado; 503 SQL. Conexão direta sem validação completa de B.

**Evidência:** `src/app/api/admin/servicos/route.ts` (linhas 1–146).

### API-02 · /api/catalogo

**Métodos:** GET. **Contrato:** GET público → {servicos, profissionais: []}; até 100 serviços ativos, id/nome/descricao.

**Proteções:** B; sem sessão por design; no-store, nosniff; não devolve perfis.

**Falhas e observações:** 503 banco indisponível; sem paginação neste contrato.

**Evidência:** `src/app/api/catalogo/route.ts` (linhas 1–11).

### API-03 · /api/health/database

**Métodos:** GET. **Contrato:** GET diagnóstico SELECT 1 → status/database.

**Proteções:** Gate STR_DB_HEALTHCHECK=enabled; não exige sessão; DATABASE_URL direta.

**Falhas e observações:** 404 desligado; 503 falha. Não valida branch como B; não comprova schema.

**Evidência:** `src/app/api/health/database/route.ts` (linhas 1–33).

### API-04 · /api/health/db

**Métodos:** GET. **Contrato:** GET verifica presença de cinco tabelas-base → status/database/schema.

**Proteções:** Preview + ID/nome HML; URI unpooled direta; sem sessão; erros genéricos.

**Falhas e observações:** 503 qualquer falha. Não verifica host/projeto/papel nem schema WC001–015 completo.

**Evidência:** `src/app/api/health/db/route.ts` (linhas 1–71).

### API-05 · /api/wizard/acordos

**Métodos:** GET, POST. **Contrato:** GET acordos/itens dos participantes; POST id, revisao, revisaoOrcamento, acao, aceite; proposta inclui responsabilidades/cancelamento. Ações propor, confirmar, recusar.

**Proteções:** V/B, sessão confirmada CLIENTE ou PROFISSIONAL, exclui admin ativo; origem; JSON limitado; proposta prestador, resposta cliente; wc46_acordo com ator e revisão.

**Falhas e observações:** 400,401,403,404,409,503; aceite expresso; não requer novo pagamento.

**Evidência:** `src/app/api/wizard/acordos/route.ts` (linhas 1–33).

### API-06 · /api/wizard/admin/candidaturas

**Métodos:** GET, PATCH. **Contrato:** GET últimas 100 candidaturas e dados de conta; PATCH não aprova, orienta painel STR.

**Proteções:** B no GET; Bearer isAdmin; cache privado; PATCH sempre bloqueado após autenticação.

**Falhas e observações:** 403 token; GET 503; PATCH 409. Dados pessoais acessíveis por credencial compartilhada.

**Evidência:** `src/app/api/wizard/admin/candidaturas/route.ts` (linhas 1–26).

### API-07 · /api/wizard/agenda

**Métodos:** GET, PUT. **Contrato:** GET agenda própria ou vazia; PUT revisao, janelas, bloqueios, pausa → agenda atualizada. Cada janela contém id inteiro positivo único, dia 0–6 (domingo a sábado), inicio e fim HH:mm; até 56 janelas sem sobreposição; até 366 datas ISO válidas em bloqueios; pausa booleana. Revisão 0 cria, demais atualizam por compare-and-swap. Fonte adicional: `agenda.ts`.

**Proteções:** V/B; sessão PROFISSIONAL, exclui admin ativo; origem; validação agenda; INSERT/UPDATE por conta e revisão.

**Falhas e observações:** 400,401,403,409,503. Não exige e-mail confirmado no handler.

**Evidência:** `src/app/api/wizard/agenda/route.ts` (linhas 1–18).

### API-08 · /api/wizard/apresentacao-profissional

**Métodos:** GET, PUT. **Contrato:** GET perfil; PUT apresentacao (até 2000) e revisão hash de 64 hex → perfil atualizado.

**Proteções:** V/B via funções; sessão PROFISSIONAL; origem no PUT; identidade da sessão; controle revisão.

**Falhas e observações:** 400,401,403,404,409,503.

**Evidência:** `src/app/api/wizard/apresentacao-profissional/route.ts` (linhas 1–31).

### API-09 · /api/wizard/cadastrar

**Métodos:** POST. **Contrato:** POST nome,email,senha,papel; PROFISSIONAL exige cidade,uf,especialidade. 201 criado, aguardando confirmação; cria candidatura e conta em CTE.

**Proteções:** B, validação de papel, senha forte, hash scrypt; limiter CADASTRO condicional; lerJson.

**Falhas e observações:** 400,409 existente,429 se limiter ativo,503. Sem origem explícita; resposta duplicado revela existência.

**Evidência:** `src/app/api/wizard/cadastrar/route.ts` (linhas 1–63).

### API-10 · /api/wizard/confirmar-email

**Métodos:** POST. **Contrato:** POST token 64 hex → {confirmado:true}; consome token e confirma conta atomicamente.

**Proteções:** E/B; hash, finalidade CONFIRMAR_EMAIL, prazo, uso único; lerJson.

**Falhas e observações:** 400 token inválido/expirado; 503. Sem sessão por design; sem limiter específico na rota.

**Evidência:** `src/app/api/wizard/confirmar-email/route.ts` (linhas 1–25).

### API-11 · /api/wizard/disponibilidade

**Métodos:** GET. **Contrato:** GET query id,servico UUID e data YYYY-MM-DD → data,horarios,fuso America/Sao_Paulo.

**Proteções:** V/B; sessão CLIENTE confirmada, elegibilidade e cadastro ativo; exclui horários aceitos, pausas, bloqueios e passado.

**Falhas e observações:** 400,401,403,404,503. Consulta gratuita; não revela endereço.

**Evidência:** `src/app/api/wizard/disponibilidade/route.ts` (linhas 1–24).

### API-12 · /api/wizard/dossie

**Métodos:** GET, PUT, POST, DELETE. **Contrato:** GET dossie ou ?anexo=TIPO (binário); PUT {dados,revisao}; POST ?anexo=TIPO corpo binário, x-str-revisao; POST {acao:ENVIAR,revisao}; DELETE ?anexo=TIPO e revisao.

**Proteções:** D/B; sessão PROFISSIONAL, conta própria; origem nas mutações; AES-GCM, tamanho/assinatura arquivo, revisão; attachment e auditoria na biblioteca.

**Falhas e observações:** 400,401,403,413,503 e recusas de domínio. Tipos FOTO, IDENTIDADE_FRENTE, IDENTIDADE_VERSO, ANTECEDENTES. A biblioteca exige todos os anexos, ficha válida, e-mail confirmado e ao menos um serviço para envio; controla 12 envios por janela de 15 minutos. Evidência complementar: `dossie.ts`.

**Evidência:** `src/app/api/wizard/dossie/route.ts` (linhas 1–30).

### API-13 · /api/wizard/entrar

**Métodos:** POST. **Contrato:** POST email,senha → autenticado,papel,emailConfirmado e cookie.

**Proteções:** B; limiter LOGIN condicional; scrypt e comparação constante; lerJson; sessão aleatória 7 dias.

**Falhas e observações:** 400,401 credenciais,429 se ativo,503; sem origem explícita.

**Evidência:** `src/app/api/wizard/entrar/route.ts` (linhas 1–23).

### API-14 · /api/wizard/eu

**Métodos:** GET. **Contrato:** GET → {conta: id,nome,email,papel,email_confirmado}.

**Proteções:** Sessão/B; privado no-store.

**Falhas e observações:** 401 sem sessão (inclusive bancoWizard nulo); 503 exceção.

**Evidência:** `src/app/api/wizard/eu/route.ts` (linhas 1–9).

### API-15 · /api/wizard/meus-servicos

**Métodos:** GET, POST. **Contrato:** GET seleção do profissional; POST {servico_id,selecionado} → atualizado.

**Proteções:** V/B; sessão PROFISSIONAL; UUID/boolean; operações por conta, serviço ativo.

**Falhas e observações:** 400,401,403,404,409,503; sem mesmaOrigem explícita.

**Evidência:** `src/app/api/wizard/meus-servicos/route.ts` (linhas 1–18).

### API-16 · /api/wizard/orcamentos

**Métodos:** GET, POST. **Contrato:** GET solicitações e histórico; POST id,revisao,revisaoSolicitacao,acao,observacao; enviar inclui mao_obra,materiais,deslocamento,adicionais,desconto,validade. Ações enviar,aceitar,recusar,alterar.

**Proteções:** V/B, sessão confirmada, exclui admin, origem, inteiro/validade, prestador envia/cliente responde; wc45_orcamento com ator/revisões.

**Falhas e observações:** 400,401,403,404,409,503; valores inteiros; preservar centavos e regras SQL.

**Evidência:** `src/app/api/wizard/orcamentos/route.ts` (linhas 1–32).

### API-17 · /api/wizard/pagamentos

**Métodos:** GET, POST. **Contrato:** GET acesso vigente e até 100 pagamentos próprios; POST {id UUID, plano AVULSO|MENSAL} → {url} Checkout.

**Proteções:** P/V/B; CLIENTE confirmado, exclui admin; origem POST; preço ativo BRL 800/2500, one_time, livemode=false; UUID e idempotency wc48-ID, propriedade da conta, prazo de 1h.

**Falhas e observações:** 400,401,403,409,503. Não concede acesso por redirect; somente webhook/SQL. URL hostname checkout.stripe.com.

**Evidência:** `src/app/api/wizard/pagamentos/route.ts` (linhas 1–35).

### API-18 · /api/wizard/pagamentos/webhook

**Métodos:** POST. **Contrato:** POST corpo original Stripe; eventos checkout.session.completed, checkout.session.async_payment_succeeded, checkout.session.expired.

**Proteções:** P/B; HMAC SHA-256 stripe-signature, tolerância 300s, livemode=false; reconcilia checkout/id, moeda, valor, modo, preço e quantidade pela API; wc48_confirmar_pagamento.

**Falhas e observações:** 400 assinatura/contrato,413 >262144 caracteres,503 falha/reconciliação; 200 eventos ignorados ou aceitos. Sem sessão por design.

**Evidência:** `src/app/api/wizard/pagamentos/webhook/route.ts` (linhas 1–19).

### API-19 · /api/wizard/perfil

**Métodos:** GET, POST. **Contrato:** GET consulta vínculo próprio; POST cria vínculo a partir da identidade da sessão, sem confiar em identidade do corpo.

**Proteções:** V/B; CLIENTE/PROFISSIONAL; cliente deve confirmar e-mail para criar; validação e constraints de vínculo.

**Falhas e observações:** 401,403,404,409,503; sem origem explícita no POST.

**Evidência:** `src/app/api/wizard/perfil/route.ts` (linhas 1–26).

### API-20 · /api/wizard/planos

**Métodos:** GET. **Contrato:** GET público → planos e cobrancaDisponivel; catálogo AVULSO/MENSAL.

**Proteções:** V/B; cobrança sinalizada por configuracaoStripe; sem sessão por design.

**Falhas e observações:** 503 indisponível; não equivale a autorização de cobrar.

**Evidência:** `src/app/api/wizard/planos/route.ts` (linhas 1–11).

### API-21 · /api/wizard/profissionais

**Métodos:** GET. **Contrato:** GET query id/cursor/servico UUID opcionais; um id ou cursor, sem duplicatas; até 20 e proximoCursor ou profissional único.

**Proteções:** V/B; CLIENTE confirmado, elegibilidade e cadastro ativo; projeção de dados públicos (id do perfil, nome, cidade, uf, apresentacao, especialidade); privado no-store, nosniff.

**Falhas e observações:** 400,401,403,404,503. Sem cobrança por pesquisa.

**Evidência:** `src/app/api/wizard/profissionais/route.ts` (linhas 1–28).

### API-22 · /api/wizard/redefinir-senha

**Métodos:** POST. **Contrato:** POST token,senha → redefinida; consome token, troca hash e revoga sessões em uma sentença.

**Proteções:** E/B; hash, finalidade REDEFINIR_SENHA, expiração, uso único, senha forte; lerJson.

**Falhas e observações:** 400,503. Sem sessão por design; sem limiter específico.

**Evidência:** `src/app/api/wizard/redefinir-senha/route.ts` (linhas 1–33).

### API-23 · /api/wizard/sair

**Métodos:** POST. **Contrato:** POST encerra sessão pelo hash do cookie e expira cookie → saiu.

**Proteções:** B; cookie válido se presente; revogação servidor e atributos seguros.

**Falhas e observações:** 503 banco/falha; 200 mesmo sem sessão; sem origem explícita.

**Evidência:** `src/app/api/wizard/sair/route.ts` (linhas 1–13).

### API-24 · /api/wizard/solicitacoes

**Métodos:** GET, POST. **Contrato:** GET solicitações dos participantes; POST id,acao. Criar: profissional,servico,data,inicio,fim,endereco,detalhes. Demais: revisao e período se contrapropor. Ações criar,aceitar,recusar,contrapropor,confirmar,cancelar.

**Proteções:** V/B; sessão confirmada, exclui admin; origem; validação UUID/revisão/horário; gate de acesso só na criação CLIENTE; wc42_criar/wc42_responder com ator.

**Falhas e observações:** 400,401,402 sem acesso,403,404,409 conflito/indisponível,503. Continuidade sem cobrança.

**Evidência:** `src/app/api/wizard/solicitacoes/route.ts` (linhas 1–43).

### API-25 · /api/wizard/solicitar-confirmacao

**Métodos:** POST. **Contrato:** POST solicita link de confirmação para conta da sessão; mensagem se já confirmado.

**Proteções:** E/B; sessão; limiter CONFIRMACAO; token 24h, intervalo 15 min, Resend.

**Falhas e observações:** 401,429,503; sem origem explícita.

**Evidência:** `src/app/api/wizard/solicitar-confirmacao/route.ts` (linhas 1–18).

### API-26 · /api/wizard/solicitar-recuperacao

**Métodos:** POST. **Contrato:** POST email → mensagem neutra mesmo sem conta ou erro após consulta.

**Proteções:** E/B; limiter RECUPERACAO, token 30 min, uso único, intervalo 15 min; Resend.

**Falhas e observações:** 400,429,503 no gate/banco; resposta neutra não comprova entrega.

**Evidência:** `src/app/api/wizard/solicitar-recuperacao/route.ts` (linhas 1–20).

### API-27 · /api/wizard/str/planos

**Métodos:** GET, PATCH. **Contrato:** GET catálogo admin; PATCH {codigo,preco_centavos,dias,ativo,beneficios,revisao} → plano. Valores/dias fixos por modalidade.

**Proteções:** D/B, admin individual ativo confirmado e senha inicial alterada; origem PATCH; lock/revisão e histórico em CTE.

**Falhas e observações:** 400,403,409,503; cobrancaDisponivel=false nessa rota não é estado global do Stripe.

**Evidência:** `src/app/api/wizard/str/planos/route.ts` (linhas 1–20).

### API-28 · /api/wizard/str

**Métodos:** GET, PATCH. **Contrato:** GET fila/cursor, ?conta=UUID para dossiê, ?conta=UUID&anexo=TIPO para arquivo; PATCH ?conta=UUID, corpo acao,revisao,nota,tipo opcional.

**Proteções:** D/B, admin individual; origem PATCH, UUID, revisão, nota até 1000, regras e auditoria em dossie.ts; download protegido.

**Falhas e observações:** 400,403,503 e recusas de domínio. Nunca usar Bearer legado para aprovar documentos. Ações: ACEITAR_ANEXO, RECUSAR_ANEXO, APROVADO, REJEITADO, SUSPENSO, CORRECAO. Autoavaliação proibida; aceitação de anexo requer download/conferência da versão; aprovação requer todos os anexos aceitos. Evidência: `dossie.ts`.

**Evidência:** `src/app/api/wizard/str/route.ts` (linhas 1–23).

## 7. Persistência, migrações e invariantes

Modelo SQL em schema `str_servicos`. As contas representam identidade; clientes/profissionais são perfis vinculados; sessões e tokens são recursos de identidade. Candidatura, dossiê, anexos e eventos sustentam validação; serviços e profissional_servicos sustentam elegibilidade; agendas, solicitacoes_servico, orcamentos_servico e acordos_servico representam o fluxo negocial. Planos, pagamentos, eventos e acessos representam a cobrança pelo portal, não pelo serviço. `solicitacoes` (modelagem inicial) e `solicitacoes_servico` (WC008) coexistem; não assumir equivalência nem excluir tabela sem análise.

### 7.1 Registro de migrações (ordem cronológica do pacote)

- `20261123_025_modelagem_inicial.sql` — Modelo base: clientes, profissionais, serviços, vínculos, solicitações.

- `20261124_wc_001_identidade.sql` — Identidade: contas, sessões, candidaturas, auditoria.

- `20261127_wc_003_email_tokens.sql` — Tokens de e-mail/recuperação.

- `20261127_wc_004_antiabuso.sql` — Contadores de antiabuso.

- `20261128_wc_005_vinculos_perfis.sql` — Vínculo de perfis e triggers de integridade.

- `20261128_wc_006_dossies.sql` — Dossiês, anexos, eventos, administradores STR.

- `20261128_wc_007_agenda.sql` — Agenda profissional.

- `20261128_wc_008_solicitacoes.sql` — Solicitações e eventos; wc42_disponivel/criar/responder.

- `20261129_wc_009_orcamentos.sql` — Orçamentos; wc45_orcamento.

- `20261129_wc_010_acordos.sql` — Acordos; wc46_acordo.

- `20261129_wc_011_planos.sql` — Planos e histórico.

- `20261129_wc_012_pagamentos.sql` — Pagamentos e eventos.

- `20261203_wc_013_politica_comercial.sql` — Política comercial semanal; ajuste de constraints.

- `20261203_wc_014_acessos_pagamentos.sql` — Acessos e wc48_confirmar_pagamento.

- `20261204_wc_015_planos_avulsos.sql` — Política avulsa; desativa experimental e fixa modalidades.

Não existe arquivo WC002 nesta sequência; não inventar migração faltante: investigar histórico e manifesto se necessário. Preservar SHA-256 das migrações aprovadas; nova mudança recebe nova migração. Antes de DDL: conferir destino, backup e recuperação, ensaio representativo, estrutura e versão; depois comparar constraints, índices, funções, triggers e catálogo. Não usar criação de tabela como prova suficiente de equivalência. Não repetir DDL após resultado incerto. Consultar manual operacional.

### 7.2 Regras de integridade a preservar

- Identidade vinculada a sessão e papel; não aceitar ator enviado pelo cliente como autoridade. Filtros de propriedade nas consultas e funções SQL para transições negociais.
- Revisões monotônicas impedem sobrescritas concorrentes; 409 exige releitura e decisão do usuário, não retry cego.
- Disponibilidade é consultiva; criação e resposta devem respeitar regras SQL WC008. Validar agenda, elegibilidade, horário, sobreposição e estado no backend; fuso America/Sao_Paulo.
- Financeiro: não liberar por redirect ou sucesso de criação de Checkout; função WC014 `wc48_confirmar_pagamento` é ponto de confirmação idempotente, vincula evento/pagamento e vigência. WC015 preserva histórico e desativa experimental. Não editar retroativamente pagamentos ou acessos para corrigir divergência.
- Preservar evidência de decisões administrativas e anexos; revisar criptografia, autorização e auditoria antes de migrar documentos.

### 7.3 Máquinas de estado e dependências do domínio

| Entidade | Transição observada | Autoridade / fonte |
|---|---|---|
| Solicitação | PENDENTE → ACEITA, RECUSADA ou CONTRAPROPOSTA pelo prestador; CONTRAPROPOSTA → ACEITA (confirmar) ou RECUSADA pelo cliente; cancelamento dos estados PENDENTE, CONTRAPROPOSTA e ACEITA por participante | WC008 `wc42_responder`; `solicitacoes.ts` |
| Orçamento | ENVIADO pelo prestador → ACEITO, RECUSADO ou ALTERACAO_SOLICITADA pelo cliente; nova revisão mediante regras de vigência e estado | WC009 `wc45_orcamento` |
| Acordo | PROPOSTO pelo prestador → FORMALIZADO ou RECUSADO pelo cliente; requer solicitação aceita e orçamento aceito da revisão correspondente | WC010 `wc46_acordo` |
| Pagamento | PENDENTE → EXPIRADO ou PAGO; evento pago pode reconciliar um expirado; PAGO não regride por expiração | WC014 `wc48_confirmar_pagamento` |
| Dossiê | RASCUNHO/CORRECAO permite edição; ENVIADO exige condições e documentos; avaliação individual pode aprovar, rejeitar, suspender ou solicitar correção conforme guards | `dossie.ts`, WC006 |

WC008 usa constraint de exclusão GiST para intervalos aceitos sobrepostos, além de validação da agenda e travas. `wc42_criar` serializa por identificador de solicitação e aceita repetição compatível, não um novo conteúdo para o mesmo ID. WC009 e WC010 preservam histórico por revisão; não substituir uma proposta passada. WC014 bloqueia o pagamento, registra evento com unicidade, serializa concessões por conta e calcula início como o maior entre o momento atual e o último fim registrado; soma 7 ou 30 intervalos de 24 horas. Uma compra adicional pode produzir vigência futura; não calcular acesso apenas pelo último pagamento. A função rejeita preço/modalidade divergentes. Fontes: arquivos SQL listados na seção 7.1.

### 7.4 Dependências funcionais para manutenção

Identidade → vínculo de perfil → cadastro ativo/triagem → elegibilidade → disponibilidade → solicitação → orçamento → acordo. Em paralelo: catálogo de planos → Checkout → webhook → acesso comercial → criação de solicitação. A administração mantém catálogo e validação documental, não participa da negociação como substituta dos usuários. Alterações a perfil, status de profissional ou agenda devem considerar as consultas de elegibilidade e as regras SQL; alterações de preço e vigência devem considerar catálogo, Stripe e WC014/WC015 conjuntamente. Um novo módulo não pode contornar a política de acesso existente.

## 8. Integrações externas e contratos de adaptação

### 8.1 Stripe

`src/lib/wizard/pagamentos.ts` usa fetch HTTPS à API `/v1/`, Bearer, timeout 15 s, `application/x-www-form-urlencoded` e idempotency key nas operações que a recebem. Runtime aceita apenas Preview e sk_test_. A rota de pagamento verifica catálogo local e preço remoto antes de criar sessão; persiste UUID de pagamento e checkout_id. A resposta de Checkout é navegação, não confirmação. Webhook usa corpo original assinado, rejeita modo divergente e consulta sessão Stripe com line_items antes de chamar WC014. Não substituir preço existente por outro sem reconciliar catálogo, ambiente, modalidade e pagamentos pendentes. Não compartilhar chave de webhook entre endpoints.

**Adaptação Live proposta, ainda não executada:** identificar conta/estado e permissões, preços one_time BRL 800/2500, endpoint `/api/wizard/pagamentos/webhook` e segredo próprios, URL canônica confirmada, host de banco vinculado ao projeto/branch; validar gates fechados, esquema e rollback. WC49-E deve adaptar código e proteção por ambiente, não simplesmente aceitar todo prefixo de chave ou remover `livemode` checks. HML deve rejeitar Live e produção rejeitar Test. Testar em ambiente isolado; cobrança real somente com autorização específica. Não presumir que WC49-D foi concluído com base no ZIP.

### 8.2 Resend

`email-workflow.ts` POST `https://api.resend.com/emails`, timeout 10 s. Links de confirmação 24h e redefinição 30 min; supressão de novo token pendente em janela de 15 min; token armazenado por hash; envio falho remove token criado. Base HTTPS validada, .vercel.app obrigatório nesse commit. Ao migrar domínio, adaptar allowlist explicitamente, verificar remetente e entrega; manter antiabuso e não logar link/token. Monitorar falhas sem informar ao usuário se uma conta existe. Resposta neutra não comprova entrega.

### 8.3 Neon e Vercel

Neon serverless é adaptador SQL existente; não trocar por Prisma sem ADR, comparação de compatibilidade e autorização. Vercel Preview tem proteção registrada; acesso por bypass deve ser restrito e segredo nunca exposto. Separação deve validar identidade real do recurso, não apenas variáveis autodeclaradas. Para mudanças de rede, diagnosticar DNS/IPv4/IPv6 e erro concreto antes de alterar configuração; não recriar branches ou usar produção como teste.

### 8.4 Contrato para integrações futuras

Não há API pública versionada documentada para terceiros. As APIs atuais são internas ao aplicativo e muitas dependem de cookie, Origin e gates HML. Proposta: contrato OpenAPI por operação com esquema de entrada/saída, autenticação, escopos, erros, limites, idempotência e versionamento; manter compatibilidade ou criar nova versão mediante ADR. Integração de máquina não deve reutilizar cookie de usuário, token administrativo global ou credencial de banco. Definir autenticação de serviço de escopo mínimo, auditoria, rotatividade, ambientes separados e testes de contrato. Não implementar endpoint novo sem requisito aprovado.

## 9. Runbook de manutenção, evolução e recuperação

### 9.1 Retomada por outro mantenedor (somente leitura primeiro)

1. Obter acesso autorizado ao repositório, Vercel, Neon e provedores via contas individuais. Não solicitar senha de outro operador. Confirmar repositório e branch antes de executar scripts.
2. No terminal local, inventariar `git status --short`, `git branch --show-current`, `git rev-parse HEAD` e `git remote -v` (não compartilhar URL que contenha token). Comparar com checkpoint e commit aprovados. Não usar reset/clean, pull automático ou rebase para "limpar" divergências.
3. Ler `AGENTS.md`, manual operacional, status mais recente pertinente, manifesto e checkpoints. Diretórios externos registrados: `~/Projetos/str-servicos-logs/wizard-commander/core/state/` e `core/runs/`. Confirmar existência e identidade das evidências; eles não estão no ZIP.
4. Verificar Node, npm e Python instalados; `npm ci` apenas em cópia de trabalho autorizada e após conferir dependências/lockfile. Não executar scripts recuperados sem revisão. `npm run dev` inicia interface local; gates podem impedir operações reais (não simular preview apontando a produção). Testes isolados devem usar fixtures e configuração autorizada.
5. Descrever mudança mínima, arquivos afetados, contrato, riscos, testes e recuperação; aguardar autorização. Usar branch/estratégia aprovada, não duplicar projeto ou deploy paralelo unilateralmente.
6. Verificar apenas testes afetados, registrar outputs, diff, fingerprint e decisão. Integrar documentação no mesmo ciclo aprovado. Commit/push/deploy exigem escopo autorizado distinto quando não contemplados.

### 9.2 Diagnóstico por sintoma

| Sintoma | Primeira verificação / decisão |
|---|---|
| 503 geral no Wizard | VERCEL_ENV e identidade do banco; código retorna null fora do HML. Não abrir gates. |
| 401 em /eu | cookie, expiração, hash e sessão; confirmar disponibilidade B; não criar admin substituto. |
| 403 painel STR | sessão confirmada, administrador ativo, senha inicial alterada, chave documental; verificar autorização, não desativar. |
| 402 criar solicitação | vigência em acessos_pagamentos; reconciliar pagamento, não conceder acesso manual sem autorização. |
| 409 agenda/negociação/plano | recarregar estado e revisão, confirmar ação; não sobrescrever. |
| 429 | aguardar janela/Retry-After; verificar contador sem desabilitar limiter. |
| E-mail não chega | gates, remetente, base, Resend e janela do token; resposta neutra não é confirmação de entrega. |
| Checkout não abre | gate, ambiente, preço, modalidade, conta e pagamento UUID; não criar duplicata. |
| Pagamento sem acesso | consultar evento, checkout, pagamento, WC014 e vigência; reentrega autorizada e idempotente, não fabricar evento. |
| Webhook 400/503 | assinatura, timestamp, ambiente, contrato e correspondência IDs; falha pode exigir reconciliação, não aceitar evento sem assinatura. |
| Deploy divergente | commit/deployment/alias e projeto; interromper novas mutações; recuperar versão anterior autorizada. |

### 9.3 Liberação controlada e rollback

O manual original define WC49 A–F. Preparação: confirmar inventário e reconciliação; backup e ensaio/migração autorizados; Stripe Live verificado; implantação imutável de commit aprovado; smoke tests com gates fechados; ativação financeira apenas após autorização expressa e pré-condições. A presença dos arquivos não demonstra que essas etapas estejam concluídas. Antes de promover, registrar deployment anterior recuperável, commit, branch, backup, escopo de variáveis e estado de gates. Verificar catálogo, login, papel/IDOR, SQL, webhook, pagamento e fluxo negocial, com evidência separada por ambiente. Não abrir financeiramente por conveniência.

Em incidente: conter entrada/cobranças por medida especificamente autorizada; preservar evidência, identificar transação efetiva e impacto; restaurar alias/deployment anterior somente após confirmar compatibilidade de schema; não restaurar banco automaticamente (perda de dados posteriores); recuperação de SQL requer plano, backup e autorização próprios. Registrar causa, impacto, recuperação, testes, dono e pendências. Nenhuma estimativa de RTO/RPO foi comprovada; definir e testar com o responsável.

## 10. Estratégia de testes e critérios de aceitação

`package.json` fornece `npm run lint`, `npm run build`, `npm run dev`, `npm start`; não há script agregador `test`. Comandos candidatos, somente em cópia autorizada após leitura dos arquivos: `npx tsc --noEmit`, `node --test <arquivo.test.mjs>`, `python3 -m unittest discover -s tests/estrutura`, `npx playwright test --config=<config-do-WC>`. Alguns testes/configs podem depender de ambiente/fixture e comandos específicos; consultar o módulo e não executar suíte indiscriminadamente em produção. A auditoria não executou estes comandos de teste.

| Alteração | Cobertura mínima proposta |
|---|---|
| Identidade e sessão | credenciais inválidas, sessão expirada/revogada, confirmação, reset, limite, logout |
| Autorização | anônimo, papel errado, conta alheia, admin ativo/inativo, senha inicial, origem cruzada |
| Banco/gates | matriz ambiente × projeto × branch × host × SSL, falha fechada; nenhuma conexão cruzada |
| Dossiê | tamanho, tipo, revisão, arquivo próprio/alheio, auditoria, chave errada; dados fictícios |
| Agenda/solicitação | janela, bloqueio, fuso, concorrência, conflitos, acesso expirado só na criação |
| Orçamento/acordo | ator, revisão, valores, validade, transições, aceite, histórico após expiração |
| Stripe | preço errado, moeda, modo, assinatura, relógio, replay, duplicata, checkout divergente, falha transitória, vigência |
| Resend | token inválido/expirado/reutilizado, envio falho, neutralidade, limite e domínio |
| Interface | E2E afetado, estados vazio/erro, redirecionamento, acessibilidade básica, regressão de contrato |

### 10.1 Inventário de testes versionados

**administracao** — `servicos.test.mjs`.

**estrutura** — `test_str_025.py`.

**wizard** — `wc22-runtime.test.mjs`, `wc29-perfil.test.mjs`, `wc31-profissionais.test.mjs`, `wc32-integracao.test.mjs`, `wc35-apresentacao.test.mjs`, `wc35-dossie.test.mjs`, `wc36-fila.test.mjs`, `wc37-retomada.test.mjs`, `wc41-agenda.test.mjs`, `wc42-solicitacoes.test.mjs`, `wc45-orcamentos.test.mjs`, `wc46-acordos.test.mjs`, `wc47-planos.test.mjs`, `wc48-pagamentos.test.mjs`, `wc48-politica-avulsa.test.mjs`, `wizard-001.test.mjs`, `wizard-002.test.mjs`, `wizard-003.test.mjs`, `wizard-004.test.mjs`.

**e2e** — `ui-001.spec.ts`, `ui-002.spec.ts`, `wc22-email.spec.ts`, `wc29-perfil.spec.ts`, `wc31-profissionais.spec.ts`, `wc32-integracao.spec.ts`, `wc33-visual.spec.ts`, `wc35-apresentacao.spec.ts`, `wc35-dossie.spec.ts`, `wc36-painel.spec.ts`, `wc37-retomada.spec.ts`, `wc38-logout.spec.ts`, `wc39-tomador.spec.ts`, `wc40-agenda.spec.ts`, `wc43-vitrine.spec.ts`.

## 11. Registro de dívidas técnicas e riscos

Itens abaixo são achados de revisão estática e propostas, não autorização de alteração. Dono sugerido: responsável de engenharia STR; para privacidade, responsável designado pelo tratamento de dados. Estimar esforço após escopo aprovado; fechar somente com diff, teste, documentação e aprovação vinculados ao commit. Não atribuir CVSS nem alegar exploração sem validação.

### DT-001 · P0 — Runtime restrito a HML/Sandbox

**Evidência:** database.ts, perfil.ts, email-workflow.ts, rate-limit.ts, pagamentos.ts e rotas Stripe. **Impacto:** WC49-E pendente na base: produção comercial indisponível por design.

**Tratamento e aceite propostos:** Adaptar matriz explícita de ambiente sem enfraquecer isolamento; verificar Test/Live e gates fechados; testes negativos cruzados.

### DT-002 · P0 — Conexão SQL não uniforme

**Evidência:** api/admin/servicos e api/health/db usam neon direto; api/health/database usa DATABASE_URL. **Impacto:** Configuração divergente pode consultar ambiente incorreto; não há prova de conexão cruzada.

**Tratamento e aceite propostos:** Unificar ou formalizar política de binding em todas as rotas, provar rejeição de host/branch divergentes e health sem segredos.

### DT-003 · P0 — Inventário produtivo incompleto

**Evidência:** manual operacional, deploy.md, database.ts. **Impacto:** Hostname produtivo não localizado; operador depende de informação externa.

**Tratamento e aceite propostos:** Registrar metadados verificados, procedimento de recuperação, alias, deployment/rollback e responsável; não gravar URI ou segredo.

### DT-004 · P0 — Antiabuso condicional e cobertura parcial

**Evidência:** rate-limit.ts; cadastrar, entrar, redefinir-senha, confirmar-email. **Impacto:** Gate false não limita login/cadastro; consumo de tokens sem limiter específico.

**Tratamento e aceite propostos:** Exigir gate ativo em ambiente liberado, validar borda, testar abuso e limites por operação; avaliar limpeza de contadores.

### DT-005 · P1 — Proteção de origem heterogênea

**Evidência:** perfil POST, meus-servicos POST, sair POST, entrar POST, solicitar-confirmacao POST não chamam mesmaOrigem. **Impacto:** Diferença de política CSRF; SameSite ajuda mas não substitui análise.

**Tratamento e aceite propostos:** Inventariar mutações cookie e auth pública, aplicar controles proporcionais e testar origens externas. Preservar webhook assinado.

### DT-006 · P1 — Credencial administrativa compartilhada

**Evidência:** security.ts isAdmin; admin/servicos; wizard/admin/candidaturas. **Impacto:** Bearer não identifica operador individual; acesso a dados de candidatura.

**Tratamento e aceite propostos:** Definir escopo, rotação e auditoria; migrar para identidade individual mediante aprovação ou justificar automação de máquina; testes de privilégio.

### DT-007 · P1 — Papel owner no runtime

**Evidência:** database.ts requer neondb_owner. **Impacto:** Maior impacto potencial de comprometimento do backend.

**Tratamento e aceite propostos:** Mapear privilégios necessários e projetar papel mínimo, separado de migração/admin; validar funções e grants antes de troca.

### DT-008 · P1 — Leitura de corpo antes do limite

**Evidência:** security.ts lerJson, admin/servicos POST, webhook POST. **Impacto:** Limites após buffering; admin/webhook usam comprimento em caracteres.

**Tratamento e aceite propostos:** Limitar bytes em streaming mantendo corpo original para HMAC; testar sem Content-Length e excesso.

### DT-009 · P1 — Proteção documental e privacidade operacional

**Evidência:** dossie-seguranca.ts e dossie.ts. **Impacto:** Validação de assinatura básica não substitui análise de malware; ciclo de retenção/rotação não demonstrado.

**Tratamento e aceite propostos:** Política LGPD, minimização, prazo, descarte, acesso auditado e rotação/recuperação de chave; validar arquivos malformados.

### DT-010 · P1 — Contratos HTTP não formalizados

**Evidência:** 28 handlers; README e docs. **Impacto:** Integrações e mudanças dependem de leitura de código; formatos e erros heterogêneos.

**Tratamento e aceite propostos:** OpenAPI e testes de contrato gerados/revisados sem alterar URLs existentes; versão e compatibilidade documentadas.

### DT-011 · P1 — Observabilidade e recuperação insuficientemente especificadas

**Evidência:** catch genérico em handlers; docs/operacao/deploy.md. **Impacto:** 503 não distingue causa para operador; RTO/RPO não comprovados.

**Tratamento e aceite propostos:** Logs estruturados sanitizados, correlation ID, alertas por integração, SLO e ensaio de recuperação; não expor dados ao cliente.

### DT-012 · P1 — Concorrência e reconciliação financeira externa

**Evidência:** pagamentos/route.ts; pagamentos/webhook; WC014. **Impacto:** Criação externa e persistência checkout_id não são transação distribuída; falhas intermediárias exigem reconciliação.

**Tratamento e aceite propostos:** Testar timeout após criação, corrida de webhook, replay, sessão expirada e divergência de ID; manter idempotência.

### DT-013 · P1 — Verificação comercial em duas operações

**Evidência:** solicitacoes/route.ts chama bloquearSemAcesso antes de wc42_criar. **Impacto:** Janela entre validação de vigência e criação; avaliar exigência de atomicidade.

**Tratamento e aceite propostos:** Definir semântica de expiração concorrente; teste de fronteira; se exigido, validar no mesmo fluxo SQL autorizado sem reescrever WC homologada.

### DT-014 · P1 — Requisitos e arquitetura desatualizados

**Evidência:** escopo-inicial.md, decisoes-tecnicas.md versus WC48.25. **Impacto:** Prisma/Connect e funcionalidades planejadas podem induzir implementação errada.

**Tratamento e aceite propostos:** ADR de supersessão; índice de requisitos, status e fontes vigentes; não apagar histórico.

### DT-015 · P2 — README genérico e documentação dispersa

**Evidência:** README.md, docs/. **Impacto:** Onboarding e transferência dependem de contexto tácito.

**Tratamento e aceite propostos:** README com mapa, setup seguro, fontes, runbook e referência a este manual; índice e revisão por commit.

### DT-016 · P2 — Comandos de teste fragmentados

**Evidência:** package.json, tests/, playwright.*.config.ts. **Impacto:** Difícil reproduzir seleção de cobertura; sem script test agregador.

**Tratamento e aceite propostos:** Manifesto de suites, ambiente e fixtures; comando de validação seletiva e relatórios versionados; não repetir testes aprovados sem necessidade.

### DT-017 · P1 — Enumeração e custo de autenticação

**Evidência:** cadastrar 409 existente; entrar scryptSync; security.ts. **Impacto:** Resposta de cadastro informa existência; trabalho síncrono pode pressionar runtime.

**Tratamento e aceite propostos:** Avaliar neutralidade de cadastro, latência comparativa, carga e custo do hash; validar antiabuso antes de modificar.

### DT-018 · P2 — Paginação e limites fixos

**Evidência:** catalogo, admin/candidaturas, solicitacoes, orcamentos, pagamentos. **Impacto:** Listas limitadas podem omitir histórico antigo; profissionais já usa cursor.

**Tratamento e aceite propostos:** Definir contratos de paginação e ordenação estável; testar volume e índices sem vazar dados.

### DT-019 · P1 — Domínio de e-mail restrito a Vercel

**Evidência:** email-workflow.ts baseSegura. **Impacto:** Domínio próprio não passa na validação atual.

**Tratamento e aceite propostos:** Allowlist canônica por ambiente e validação de origem; testar links e entrega antes de ativar.

### DT-020 · P2 — Cobertura de saúde parcial

**Evidência:** health/db verifica 5 tabelas iniciais; health/database SELECT 1. **Impacto:** Saúde positiva não garante estrutura e funções completas.

**Tratamento e aceite propostos:** Readiness por versão de migração e dependências, sem dados sensíveis; liveness separado.

### 11.1 Quadro de priorização consolidado

| Prioridade | Quantidade | Decisão de tratamento sugerida |
|---|---:|---|
| P0 | 4 | Antes da liberação comercial: DT-001 a DT-004 |
| P1 | 12 | Planejar por risco e dependência, especialmente segurança, dados e pagamento |
| P2 | 4 | Organização, testes, escala e diagnóstico |

Este registro não é uma lista de 20 vulnerabilidades comprovadas. Inclui limitações de operação, lacunas documentais e riscos a validar. Para cada item, registrar responsável nominal, prazo aprovado, estado (aberto/em análise/em implementação/validado/aceito) e evidência de fechamento em backlog separado. O conjunto original permanece aberto até decisão e validação.

## 12. Governança de evolução e entrega

Adotar este manual como referência somente após revisão do responsável. Toda solicitação de mudança deve informar: requisito e justificativa; estado/commit; APIs e consumidores; migrações; controles de acesso e ameaças; plano de teste; compatibilidade; rollback; arquivos e escopo autorizado. Para decisão arquitetural, produzir ADR numerado com contexto, alternativas, decisão, consequências e versão. Para contrato, identificar rota/método e alterações de payload, erros, autenticação e efeitos. Para integração, identificar responsável, ambiente, permissões, timeout, retry/idempotência, dados pessoais e contingência.

**Critério de pronto:** código e documentação coerentes, diff mínimo, validações afetadas aprovadas, checkpoints preservados, evidência sanitizada e commit identificado; homologação e produção são estados distintos. Não classificar como aprovado só por build. Não excluir logs ou backups sem autorização. Bloqueios externos são registrados como bloqueios, não como defeitos de código presumidos. O próximo mantenedor deve conseguir reproduzir o diagnóstico com os documentos e evidências, sem acesso à conversa original.

**Sequência recomendada:** (1) aprovar este manual e consolidar inventário real/endpoint; (2) fechar impedimentos P0 antes de liberação; (3) adequar WC49-E somente com autorização e sem romper evidências WC49-D; (4) tratar P1 por risco e dependência; (5) evoluir contratos e documentação P2. Não há alteração implementada por este documento.

### 12.1 Modelo de registro de mudança

`ID / data / responsável / autorização / commit-base / requisito / escopo / arquivos / riscos / evidências anteriores preservadas / testes afetados / resultado / commit-final / checkpoint / rollback / pendências / aprovação`.

### 12.2 Fontes primárias e localização

- `AGENTS.md`, `package.json`, `package-lock.json`, `next.config.ts` — dependências e runtime.
- `docs/requisitos/escopo-inicial.md`, `docs/arquitetura/decisoes-tecnicas.md`, `docs/arquitetura/str-025-modelagem.md` — requisitos e arquitetura histórica.
- `docs/wizard-commander/STR_WIZARD_MANUAL_OPERACIONAL.md` — ordem de evidência e procedimento WC49; status 4.8.25 e 4.8.26 — política e homologação.
- `docs/operacao/vercel-primeiro-deploy.md`, `docs/operacao/deploy.md` — implantação registrada/proposta.
- `src/app/api/`, `src/lib/wizard/`, `src/lib/admin/` — contratos e controles efetivos; catálogo §6.
- `db/migrations/` — schema, regras e funções; `tests/` — cobertura versionada; `tools/str_wizard/package-manifest.json` — orquestração.

## Apêndice A. Índice dos documentos versionados

Índice extraído dos caminhos reais do ZIP. Documentos históricos não substituem estado vigente.

- `docs/arquitetura/decisoes-tecnicas.md`

- `docs/arquitetura/str-025-modelagem.md`

- `docs/historico/alteracoes.md`

- `docs/homologacao/bootstrap-001.md`

- `docs/homologacao/checkpoint-ui-001.md`

- `docs/homologacao/neon-004-correcao.md`

- `docs/homologacao/neon-005.md`

- `docs/homologacao/neon-012.md`

- `docs/homologacao/neon-026.md`

- `docs/homologacao/str-027a.md`

- `docs/homologacao/str-028.md`

- `docs/homologacao/str-029.md`

- `docs/homologacao/ui-001.md`

- `docs/homologacao/ui-003.md`

- `docs/homologacao/vercel-014.md`

- `docs/homologacao/vercel-023.md`

- `docs/homologacao/vercel-024.md`

- `docs/interface/ui-001.md`

- `docs/operacao/deploy.md`

- `docs/operacao/vercel-primeiro-deploy.md`

- `docs/requisitos/escopo-inicial.md`

- `docs/wizard-commander/CORE-1.0.md`

- `docs/wizard-commander/CORE-1.1-HML.md`

- `docs/wizard-commander/CORE-1.1.2-IMAGENS.md`

- `docs/wizard-commander/PESQUISA-SERVICOS-2026-11-28.md`

- `docs/wizard-commander/STATUS-1.2.md`

- `docs/wizard-commander/STATUS-1.9.md`

- `docs/wizard-commander/STATUS-2.0.md`

- `docs/wizard-commander/STATUS-2.2.md`

- `docs/wizard-commander/STATUS-2.4.md`

- `docs/wizard-commander/STATUS-2.5.md`

- `docs/wizard-commander/STATUS-2.6.md`

- `docs/wizard-commander/STATUS-2.7.md`

- `docs/wizard-commander/STATUS-2.8.md`

- `docs/wizard-commander/STATUS-2.9.md`

- `docs/wizard-commander/STATUS-3.0.md`

- `docs/wizard-commander/STATUS-3.1-LOCAL.md`

- `docs/wizard-commander/STATUS-3.2-INTEGRACAO.md`

- `docs/wizard-commander/STATUS-3.3-VISUAL.md`

- `docs/wizard-commander/STATUS-3.4-CATALOGO.md`

- `docs/wizard-commander/STATUS-3.5-CANDIDATURAS.md`

- `docs/wizard-commander/STATUS-3.6-PAINEL.md`

- `docs/wizard-commander/STATUS-3.7-CONFIRMACAO.md`

- `docs/wizard-commander/STATUS-3.8-LOGOUT.md`

- `docs/wizard-commander/STATUS-3.9-TOMADOR.md`

- `docs/wizard-commander/STATUS-4.0-AGENDA.md`

- `docs/wizard-commander/STATUS-4.1-AGENDA.md`

- `docs/wizard-commander/STATUS-4.2-SOLICITACOES-LOCAL.md`

- `docs/wizard-commander/STATUS-4.3-VITRINES.md`

- `docs/wizard-commander/STATUS-4.4-INTEGRACAO.md`

- `docs/wizard-commander/STATUS-4.5-ORCAMENTOS.md`

- `docs/wizard-commander/STATUS-4.6-ACORDOS.md`

- `docs/wizard-commander/STATUS-4.7-PLANOS.md`

- `docs/wizard-commander/STATUS-4.8-PAGAMENTOS.md`

- `docs/wizard-commander/STATUS-4.8.22-ACESSOS.md`

- `docs/wizard-commander/STATUS-4.8.25-POLITICA-AVULSA.md`

- `docs/wizard-commander/STATUS-4.8.26-ENCERRAMENTO-HML.md`

- `docs/wizard-commander/STATUS.md`

- `docs/wizard-commander/STR_WIZARD_MANUAL_OPERACIONAL.md`

## Apêndice B. Integridade de arquivos de API e migração

SHA-256 para rastreabilidade da base auditada; recalcular em mudança autorizada. Esta lista não substitui a assinatura/verificação do commit no Git remoto.

- `src/app/api/admin/servicos/route.ts`
  SHA-256: `0e8fcb1e7db1b8b743f5469b114893e0131bbae70b529bd2e50eb68e505b039d`

- `src/app/api/catalogo/route.ts`
  SHA-256: `96d8515a955e999d5ffb9a06a84eb8410eb543ebd82267d0453c266d2760a3ec`

- `src/app/api/health/database/route.ts`
  SHA-256: `b0c5e13fea1efc92d3db92c62ee50dc262cd1c64b4ea06a46a4b68dfc578f2ba`

- `src/app/api/health/db/route.ts`
  SHA-256: `e7b83eb7c4a480de541c0b758912a2101d0fdd46a6f8f5ee3ce8caf0adea1a43`

- `src/app/api/wizard/acordos/route.ts`
  SHA-256: `ece2c18c52d6bae9454ee2650a226fa4b3e377cb0e10f9340406f6340460d948`

- `src/app/api/wizard/admin/candidaturas/route.ts`
  SHA-256: `f229c92845640bab4f1ffa66b7d55868aef5f16f1b101aaddaab2925fb4a9991`

- `src/app/api/wizard/agenda/route.ts`
  SHA-256: `e864872b4c4316ae946a9ea2b4650bc1aabe5fdb97c8f202c531594145e9ce3b`

- `src/app/api/wizard/apresentacao-profissional/route.ts`
  SHA-256: `6ff5c5ebba3b3b942f49ec6923849267dfb9c40d032e61f332f4f6ec0de5a285`

- `src/app/api/wizard/cadastrar/route.ts`
  SHA-256: `64a89265f93e72d6b7efa4b417d0fc2740f5b48ed689625af19b1578420ba4e2`

- `src/app/api/wizard/confirmar-email/route.ts`
  SHA-256: `08354364984a52d718735d169ec07cfe610c0c79113c1dc665323ca0fcca1d42`

- `src/app/api/wizard/disponibilidade/route.ts`
  SHA-256: `608d8b66486ef2aef9db4e07427840bd50a86095f39e3b47a1c9c382c14727b8`

- `src/app/api/wizard/dossie/route.ts`
  SHA-256: `0607d8136b0b50fd66981b48ea4a8fa585d26d1c7489a3bcc9830e863206feac`

- `src/app/api/wizard/entrar/route.ts`
  SHA-256: `4c97a98c0311588b803cb6448c1a4ad56695ab6b8340e69d44f7905b22e32bd4`

- `src/app/api/wizard/eu/route.ts`
  SHA-256: `988750c3af53167d3714b71ec880d88912f10569a7e89f0893eb559f39d747fa`

- `src/app/api/wizard/meus-servicos/route.ts`
  SHA-256: `445b4e596297360f40218d53db7937465b45a7de78cd776042653094d441f87c`

- `src/app/api/wizard/orcamentos/route.ts`
  SHA-256: `392247748deae069ece7426810fd545427b90902c2c4ff36066c4205068fd5e7`

- `src/app/api/wizard/pagamentos/route.ts`
  SHA-256: `dc904cfacf15202f286e3eca868c4928daf6d64c062838c66f7624658d852a85`

- `src/app/api/wizard/pagamentos/webhook/route.ts`
  SHA-256: `fd3a35ef51cdce3390ac0d92c9f306186c030adc65b812ca8910f51e4ea4c046`

- `src/app/api/wizard/perfil/route.ts`
  SHA-256: `dfaf8d205404c79ce9e06a1356fcbc1912a31e856edcfc8a4feea66b49ebe9d3`

- `src/app/api/wizard/planos/route.ts`
  SHA-256: `501c3c5a60e49886d7d7d3947995a1570f9bcede4e337aa1cbf771f23ba7452f`

- `src/app/api/wizard/profissionais/route.ts`
  SHA-256: `67ef1f1e078760d86f92705d8f7e0a7b303bfaf40f1bc24f181b843e74a705af`

- `src/app/api/wizard/redefinir-senha/route.ts`
  SHA-256: `06f98104cdbb47fc16ef7e254dd64ec3ef89682a119c618a41e54186c04e412f`

- `src/app/api/wizard/sair/route.ts`
  SHA-256: `496cab50074b9600767a8d015a5648edd630d2c2de7a1124626c7e43f351698c`

- `src/app/api/wizard/solicitacoes/route.ts`
  SHA-256: `7518fe97e50d4c90d2beafa296e1165e0c38953fdf9ebee2ddad3a4dc9edf5e1`

- `src/app/api/wizard/solicitar-confirmacao/route.ts`
  SHA-256: `b2549c292d57e733dcc559b77166e841b1191a1ad5df1519cdfeb4ee832e689a`

- `src/app/api/wizard/solicitar-recuperacao/route.ts`
  SHA-256: `04ec4796901e2b902ad9d5a464c9cb3bf93ef27210bbe1c9f8155b114fbc7cf1`

- `src/app/api/wizard/str/planos/route.ts`
  SHA-256: `b3c94969896673f43d3123f68e4df528af32e19b317ab45ceaf93c6f137798ee`

- `src/app/api/wizard/str/route.ts`
  SHA-256: `b9ea802071b8ba24066cefc614796f8e8938d64dbbe0a26bc2779ee3ff00d1a3`

- `db/migrations/20261123_025_modelagem_inicial.sql`
  SHA-256: `39222e8ec642b509fc3ff6a57dc7fb5c6f7680156037c1596002f49aace91667`

- `db/migrations/20261124_wc_001_identidade.sql`
  SHA-256: `fdc951306632194e76a46cb50d87bdd801522b118ebeef27b45c1033a182870a`

- `db/migrations/20261127_wc_003_email_tokens.sql`
  SHA-256: `f8ed3892534fc6bdb68f74d8738f9fc8dbb86459ebe9457a1311d92672bca9af`

- `db/migrations/20261127_wc_004_antiabuso.sql`
  SHA-256: `ac208fccabc300f1b41db0cb4f4953454fbf0c572fb366950dc58c75efb04f17`

- `db/migrations/20261128_wc_005_vinculos_perfis.sql`
  SHA-256: `938a81c8246ccc082b3d7196141e2b5a33c83879ea879ac77f447f2d0743ff4d`

- `db/migrations/20261128_wc_006_dossies.sql`
  SHA-256: `5931d65750eb0552248ece022ac43b109804315932b612f1691b74a26bf2d240`

- `db/migrations/20261128_wc_007_agenda.sql`
  SHA-256: `65f00b2add6c934ca63c01c3cd8b58382e170c90c65cd712e455b209a44f1e5b`

- `db/migrations/20261128_wc_008_solicitacoes.sql`
  SHA-256: `73165a2878c992df8be37ba114645601a41b4b0b0fd109e1a747c95371cad91c`

- `db/migrations/20261129_wc_009_orcamentos.sql`
  SHA-256: `1dbd5aff7632cecd94996695af729b33827deedb1351b65ece4fa915a3f5be74`

- `db/migrations/20261129_wc_010_acordos.sql`
  SHA-256: `1b220f4216e4152baf7d70c378d526038e0d559650aedfb751d9b9c5a3f2265b`

- `db/migrations/20261129_wc_011_planos.sql`
  SHA-256: `80a0274e9aa211aed9df06db8640a6496f846d3f7491e74271d8b87b6e2d2702`

- `db/migrations/20261129_wc_012_pagamentos.sql`
  SHA-256: `2ccf767a41e06287c6ff9ea1c25fb10e644da4c5ce7f1ca31e4b56c55006e4e4`

- `db/migrations/20261203_wc_013_politica_comercial.sql`
  SHA-256: `68967d354d9426dd627ef588c8f7f5241de2fc4247d22967a539a9c1f34453e8`

- `db/migrations/20261203_wc_014_acessos_pagamentos.sql`
  SHA-256: `d6654750c8e5c9e4b4a09066ef1ab3853ab329fb76962a03bd4d2368cd1edd71`

- `db/migrations/20261204_wc_015_planos_avulsos.sql`
  SHA-256: `e8cfe1443a416fb0526bc45fa986abbf65872d8ff4d81a83b2b6263719b26c19`

**Fim do documento — STR-ENG-MAN-001 v1.0.**
