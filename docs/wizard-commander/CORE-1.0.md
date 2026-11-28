# STR Wizard Core 1.0 — execução local

## Uso

`python3 tools/str_wizard/run.py wc29`

O instalador inicial coloca o núcleo no repositório e chama esse ponto de entrada. Os scripts WC-2.x entregues anteriormente permanecem intactos. O código funcional WC-2.9 é o mesmo payload já entregue; mudou sua orquestração.

## Responsabilidades

- Lock com exclusão mútua, inclusive com o instalador WC-2.9 legado.
- Checkpoints atômicos: running, passed, failed e uncertain.
- Reutilização por fingerprint de conteúdo, dependências e capacidades/runtime observado.
- Uma operação com resultado incerto exige reconciliação: confirmar seu efeito ou comprovar que pode ser tentada novamente. Não há retry cego de mutações.
- Capacidade das ferramentas usadas pelo módulo: versão consultada, ajuda conferida quando o registro de capacidades mudar. Ajuda não prova autenticação nem permissão.
- Comandos com timeout e encerramento do grupo de processos.
- Diagnóstico sanitizado ANTES de gravar. Registro explícito de segredos conhecidos e padrões complementares; não é garantia universal de detectar todo segredo desconhecido. Respostas privadas não devem ser retornadas como resultado público de etapas.
- Instalação com pré-validação de todos os arquivos, backup de substituídos, escrita atômica por arquivo e rollback em falha operacional. Após interrupção, completar apenas estados antigos/novos reconhecidos.

## Aprovações existentes

O adapter importa etapas aprovadas do checkpoint WC-2.9 somente quando fingerprint legado, payload aplicado e configurações adicionais conferirem. Checkpoints legados são lidos, não reescritos. A proveniência e o hash do checkpoint são guardados. Como o formato legado não registrava runtime, isso é informado; o runtime atual torna-se referência para mudanças futuras, sem fingir um registro histórico.

O estado atual do módulo no núcleo fica em `~/Projetos/str-servicos-logs/wizard-commander/core/state/wc29-core-v1.json`. Relatórios e diagnósticos ficam em `core/runs/`. O núcleo não invalida o WC-2.7 nem executa o E2E antigo.

## Fechamento automático local

Após validação local, faz commit somente dos arquivos listados, preservando alterações alheias no índice e no diretório de trabalho. Usa índice temporário; respeita hooks e configuração Git. Se o resultado do commit for incerto, confere parent e árvore antes de continuar. Tag local não é movida se já apontar para outro commit. O bundle é criado fora do projeto, verificado e possui SHA-256 e tamanho registrados.

O bundle contém a história Git necessária para restaurar a tag. Não contém banco, configurações não versionadas nem arquivos locais ignorados. Portanto não substitui backup do Neon. Commit, tag e backup possuem checkpoints independentes: falha no backup não repete testes, commit ou deploy.

## Limites desta entrega

O núcleo é código de execução, não sandbox para adapters Python. Este adapter só autoriza leitura, verificação, arquivos locais e Git local. Não há push, operação remota, exclusão de dados reais ou autorização de produção.

WC-2.9 continua uma entrega LOCAL validada. WC-005 está preparada, não aplicada ao Neon. A próxima entrega é aplicação única com backup e homologação no HML, usando o núcleo. O painel HTML fica para uma etapa posterior, como leitor de evidências.
