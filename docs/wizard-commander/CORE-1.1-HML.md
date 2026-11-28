# Núcleo 1.1 / módulo WC-3.0 — vínculos no HML

## Execução

`python3 tools/str_wizard/run.py wc30`

A atualização aceita somente os hashes conhecidos do núcleo 1.0 ou os bytes idênticos do 1.1. Instalações divergentes são preservadas. WC-2.x e o payload funcional WC-2.9 permanecem intactos.

## Extensão mínima do núcleo

Inclui um efeito explícito `hml_write`, negado por padrão e condicionado ao callback do adapter. O adapter restringe os comandos ao projeto/branch/host e ao alias HML conhecidos. Flags de produção e Git remoto continuam bloqueados. Isso é defesa adicional de execução, não sandbox para código Python.

Os testes próprios do núcleo são repetidos porque essa autorização foi alterada. Os testes locais do módulo, autenticação e e-mail já aprovados não são repetidos.

## Fluxo automático

1. Conferir conclusão local WC-2.9, hashes do pacote, migração e identidades Vercel/Neon.
2. Confirmar que os gates globais de Preview continuam desativados e que a URL base corresponde ao alias HML.
3. Criar uma única branch Neon de recuperação, sem compute e sem segredos na saída, filha da HML. Não substituir backup Git por backup do banco.
4. Aplicar WC-005 em uma transação serializável, sob lock, com histórico SHA-256. Após interrupção, consultar estrutura e histórico; nunca reaplicar DDL já confirmada. Estado parcial/divergente bloqueia.
5. Publicar pacote isolado sem `.env`, ativando os quatro gates somente nesse deployment Preview. Resultado incerto sem URL exige consulta antes de republicar.
6. Criar três contas fictícias `@example.invalid`, sem envio de e-mail. Testar sessão, confirmação exigida para cliente, isolamento, idempotência, duas requisições concorrentes, profissional pendente, sincronização de aprovação/suspensão/contato e constraints de papel/titularidade.
7. Remover somente essas fixtures e os dados associados. Em falha anterior à limpeza, preservar o estado privado para retomar; não apagar outras contas ou histórico real.
8. Mover apenas o alias exclusivo HML após aprovação e limpeza. Preservar a publicação anterior para recuperação.
9. Registrar documentação, commit, tag e bundle locais pelo núcleo compartilhado.

## Evidências e limites

Checkpoints e relatórios: `~/Projetos/str-servicos-logs/wizard-commander/core/`.
Dados temporários privados da fixture: `~/.config/str-servicos/wc30-fixtures.json`, apagados após conclusão. Credenciais de conexão só transitam em memória/stdin; o worker revalida o host HML.

A execução não faz push, não envia e-mail e não consulta nem modifica o banco de produção. Não há associação automática de registros legados por nome/e-mail. Contratação e pagamentos permanecem fora desta etapa.

## Correção 1.1.1 — sondagem de capacidades

`neon branches create --help` e `vercel deploy --help` são consultas de ajuda, não mutações. O núcleo agora libera somente essas formas documentais sem opções adicionais, preservando a autorização obrigatória para a operação real. O novo teste reproduz a classificação incorreta. Checkpoints HML e aprovações WC-2.9 são preservados; só os testes do núcleo mudaram e devem ser revalidados.

## Correção do transporte HTTP do WC30

O worker registra a cadeia `sourceError`/`cause`, incluindo códigos de DNS/conexão e erros agregados, mascarando credenciais antes de persistir. Se a consulta inicial literal `SELECT current_database()` falhar por transporte, há no máximo uma tentativa adicional de leitura com preferência IPv4, com limite de 15 segundos por consulta inicial. Se funcionar, a preferência é mantida para essa execução/módulo; isso não prova que IPv6 era a causa original. Não há desativação de TLS nem mudança de endpoint. DDL, DML e transações não são reenviadas automaticamente por essa recuperação. O núcleo 1.1.1 e suas aprovações permanecem inalterados.
