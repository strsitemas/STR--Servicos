# Wizard Commander 1.9 — módulo WC-M03A (implementação local)

## Entregue
- Migração aditiva de tokens de confirmação e redefinição de senha
- Tokens de 32 bytes aleatórios, persistidos somente como SHA-256, validade e consumo único
- APIs para solicitar confirmação, confirmar e-mail, solicitar recuperação e redefinir senha
- Redefinição revoga sessões da conta na mesma sentença SQL
- Integração opcional com Resend via env de servidor
- Respostas neutras ao pedido de recuperação

## NÃO homologado / gates obrigatórios
- Migração 003 ainda NÃO aplicada ao Neon HML
- Endpoints de e-mail NÃO publicados nem ativados
- Env: RESEND_API_KEY, STR_EMAIL_FROM, STR_PUBLIC_BASE_URL
- Antiuso abusivo distribuído (por IP/conta) ainda pendente de WC-M03B
- Habilitar somente após WC-M03B com STR_EMAIL_WORKFLOWS_ENABLED=true e STR_EMAIL_ANTIABUSE_READY=true
- Integração de envio automático após cadastro e páginas de UI ainda pendentes
- A confirmação de contato NÃO autoriza contratação isoladamente; proteger rotas de domínio
- Produção deve permanecer fechada

## Resultado
Implementação parcial do WC-M03A em código, aguardando migração controlada,
antiabuso, configuração do provedor, interfaces e E2E específico antes de homologar.
