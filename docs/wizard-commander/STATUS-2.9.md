# WC-2.9 — Vínculo de contas com perfis

## Implementação preparada
- API GET/POST /api/wizard/perfil: usa exclusivamente identidade/papel da sessão. Corpo e URL não podem escolher outra conta.
- Cliente precisa de e-mail confirmado para criar seu vínculo. Criação idempotente por conta.
- Profissional depende da candidatura existente; perfil inicia pendente/inativo quando ainda não aprovado. O vínculo não aprova a candidatura.
- Tela Minha conta permite completar o próprio cadastro e consultar a situação.
- Migração WC-005 adiciona conta_id único a clientes/profissionais. Dados legados permanecem sem vínculo; não são associados por nome/e-mail. Conflito de e-mail exige conferência pela STR.
- Triggers impedem vínculo entre papéis incompatíveis, transferência de perfil e troca do papel de conta já vinculada. Aprovação, rejeição, suspensão e confirmação de contato sincronizam o profissional. Locks na criação preservam a ordem com mudanças de triagem.
- Exclusão de conta vinculada exige tratamento explícito do perfil e do histórico; FK RESTRICT.

## Evidências da preparação
- Oito testes novos de API aprovados (sessão, autorização, isolamento, contato confirmado, feature flag, conflito e falha segura).
- PostgreSQL isolado via PGlite: migração e queries do helper executadas; testados legado intacto, idempotência, papéis, vínculo imutável, sincronização de triagem/contato, conflito de e-mail e proteção referencial. Não equivale a aplicação no Neon; concorrência entre conexões não foi exercitada nesse engine.
- TypeScript e build aprovados. ESLint específico sem erros; aviso anterior de navegação em Minha conta permanece.
- Três novos testes de interface incluídos; precisam passar no navegador do notebook. O instalador executa somente essa suíte.

## Ativação e próximo passo
STR_PROFILE_LINKS_ENABLED fica ausente/desativado por padrão. O instalador WC-2.9 aplica código local, valida e gera checkpoint. Não aplica WC-005, não altera env remoto e não publica Preview.
Depois da validação local: aplicar a migração UMA vez no Neon HML com backup e checkpoint; publicar Preview isolado com STR_PROFILE_LINKS_ENABLED=true; homologar vínculos e sincronização reais antes de mover o alias. Manter os gates globais e produção preservados. Reutilizar as homologações WC-2.7 e o commit WC-2.8.

A rota pública legada de profissionais ainda mantém seu contrato de IDs de conta. Sua integração com IDs de perfil pertence à etapa seguinte de triagem/seleção, antes de contratação.
