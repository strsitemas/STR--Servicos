# WC-3.1 — seleção por perfil: etapa local

Aprovado localmente somente quando wc31-local concluir todas as verificações.

- A API /api/wizard/profissionais agora usa o ID da entidade profissionais; nenhum consumidor de produção foi migrado implicitamente. A busca no código anterior não encontrou consumidor dessa API. A nova tela /wizard/profissionais usa o contrato abaixo.
- Lista paginada de 20 perfis com proximoCursor; GET ?id=UUID revalida a seleção. Não há gravação de escolha, reserva ou solicitação de serviço.
- Cliente autenticado, contato confirmado e vínculo ativo conferidos na mesma consulta PostgreSQL que filtra os profissionais.
- Profissional precisa de vínculo, papel compatível, contato confirmado, candidatura aprovada e perfil aprovado/ativo. Perfis legados sem conta não são exibidos.
- Retorna somente ID do perfil, nome de exibição, cidade/UF, apresentação e especialidade; não retorna e-mail, documentos, conta, senha, sessão ou candidatura.
- Tela orienta entrada/cadastro; trata vazio, erro, paginação e retirada de elegibilidade ao selecionar.
- /contratar e /api/catalogo mantêm seu comportamento anterior. O catálogo legado e seus consumidores devem ser reconciliados antes de abrir a contratação real. Não se comprova disponibilidade por data, preço, documentos, referências ou vínculo a serviços neste módulo.

Verificações específicas novas: API e contrato afetado, UI WC31, typegen, TypeScript e build. Autenticação, e-mails, antiabuso, migrações e WC30 remoto são reaproveitados, sem reexecução. Núcleo reaproveitado apenas com fingerprint idêntico.

Pendente: homologação específica em novo Preview HML, com fixtures próprias e limpeza, antes de considerar esta seleção aprovada remotamente. Sem push, deploy, migração, envio de e-mail ou acesso à produção nesta etapa local.
