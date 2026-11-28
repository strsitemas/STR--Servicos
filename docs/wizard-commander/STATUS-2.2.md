# WC-2.2 — Implementação local, homologação remota pendente

## Entrega
Três interfaces: confirmação de e-mail, solicitação de recuperação e redefinição de senha. Acesso pela tela de login e solicitação de confirmação na conta. Token é removido da barra de endereço após hidratação e enviado por POST; confirmação depende de ação explícita, evitando consumo por scanners de links. Metadados das novas páginas impedem indexação e envio de referrer. Gate de e-mail agora exige Preview e base HTTPS válida além dos requisitos existentes.

## Evidências desta preparação
- Quatro testes comportamentais com banco/provedor simulados: aprovados. Cobrem configuração, payload Resend, armazenamento somente do hash, limpeza em falha do provedor, não reenvio de token pendente e respostas antiabuso 429/503.
- TypeScript: aprovado, após next typegen.
- Build da implementação: aprovado.
- ESLint específico: zero erros; dois avisos preexistentes de window.location.assign nas páginas conta/entrar. Usada configuração Next temporária porque o pacote enviado não trouxe eslint.config.
- Oito testes Playwright específicos incluídos, com APIs simuladas. BLOQUEADOS neste ambiente por Chromium ausente/incompleto e download HTTP 403; não homologados. O instalador os executa no notebook e registra o resultado.
- E2E 1.7, migrações e backups anteriores não repetidos.

## Configuração para homologação Preview (ainda não aplicada)
Preservar as variáveis Neon já homologadas. Configurar apenas em Preview:
RESEND_API_KEY, STR_EMAIL_FROM, STR_PUBLIC_BASE_URL (origem HTTPS exata do Preview, sem caminho), STR_RATE_LIMIT_SECRET (segredo aleatório de pelo menos 32 caracteres), STR_RATE_LIMIT_ENABLED=true, STR_EMAIL_ANTIABUSE_READY=true, STR_EMAIL_WORKFLOWS_ENABLED=true.
Usar remetente e destinatário de teste autorizados. Não copiar segredos para documentação ou conversa. Habilitar os gates apenas depois de verificar tabelas já migradas e presença do cabeçalho de IP confiável da borda Vercel. O gate fecha com 503 se esses requisitos falharem. Nenhum valor será configurado por este instalador.

## Próximo passo
Após aplicar o pacote e passar testes locais novos, configurar os requisitos no Preview e homologar envio real, confirmação, expiração/uso único, recuperação com revogação de sessões e antiabuso 429/503 contra Neon HML. Não considerar mocks ou build prova de entrega real. Produção permanece fora do escopo; sem commit/push/deploy automático. Só avançar ao vínculo contas-clientes/profissionais após concluir WC-2.2 remoto.

## Aplicação
Executar python3 ~/Downloads/str_wizard_commander_v2_2.py. Confere branch e hashes do pacote recebido antes de alterar arquivos. Salva cópia apenas dos arquivos modificados, executa testes novos e registra relatório/checkpoint sem credenciais. Reexecução com arquivos já instalados não reescreve conteúdo; testes aprovados são reaproveitados se arquivos entregues e lockfile permanecerem iguais. Em falha de teste os arquivos ficam aplicados para correção; consulte relatório e backup indicado. Não há migração, ativação de gate, envio real nem acesso a banco neste instalador.
