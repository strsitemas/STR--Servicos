# WC42 — solicitações: preparação local

- A agenda é definida exclusivamente pelo prestador. O tomador escolhe um subperíodo oferecido e envia uma solicitação, não uma contratação.
- O prestador decide aceitar, recusar ou propor outro período. A contraproposta depende da confirmação do tomador; ambas as partes podem cancelar antes da formalização.
- Solicitações pendentes e contrapropostas não bloqueiam agenda. O aceite de uma solicitação bloqueia o período para evitar outro aceite conflitante, até cancelamento ou futuro fluxo de formalização.
- O banco revalida vínculo, aprovação, agenda, horário futuro, pausa, bloqueios e titularidade; usa revisão concorrente, restrição de exclusão GiST, identificador idempotente e histórico de transições. Endereço compartilhado apenas entre participantes, para avaliação da solicitação, com aviso na interface.
- A lista inicial mostra até 100 solicitações recentes. Não há notificação externa, cobrança, reserva comercial definitiva ou contratação automática.

## Gates pendentes
- Backup e migração WC-008 exclusivamente no Neon HML. Verificar disponibilidade e schema da extensão btree_gist, permissões das funções, compatibilidade SQL e registro da migração.
- Testar de ponta a ponta com fixtures: sessão ausente, administrador e terceiro bloqueados, cliente e prestador distintos, criação idempotente, alteração de agenda entre consulta e criação, contraproposta, confirmação, recusa, cancelamento e aceites paralelos em períodos sobrepostos. Confirmar limpeza das fixtures e verificar privacidade.
- Validar interface real no Preview; só então atualizar alias HML. Sem deploy ou acesso ao banco nesta etapa local.
- Antes de uso público: definir expiração de negociações aceitas, retenção e descarte de dados pessoais, limites antiabuso e formalização comercial.
