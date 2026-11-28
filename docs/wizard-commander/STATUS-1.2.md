# STR Wizard Commander 1.2 — Changelog e gates

## Alterações entregues
- Corrigido cadastro de profissional para não deixar conta órfã (uma sentença SQL atômica).
- Corrigida triagem administrativa para registrar mudança e auditoria atomicamente.
- Mantidos os controles do Wizard Commander 1.1, sem substituição das rotas legadas.
- Adicionados testes de regressão estrutural e execução de lint/build.

## Não declarar homologado
- Migração WC-001 **não aplicada** automaticamente.
- Nenhuma operação real de cadastro/login foi testada no Neon.
- Confirmação de e-mail, recuperação de senha, controle anti-abuso e verificação documental pendentes.
- Cadastro Wizard ainda não integrado às tabelas de domínio legadas.
- Catálogo público legado ainda não é protegido por sessão de cliente.
- Regras LGPD, política de privacidade e validação jurídica pendentes para dados reais.

## Próximo gate funcional
- Validar identidade do destino Neon (projeto/branch) por fonte independente.
- Aplicar somente a migration WC-001 em homologação após autorização.
- Executar testes com usuários fictícios e confirmar cadastros, sessões e triagem.
- Implementar confirmação de e-mail antes de liberar perfis aos usuários.

## Políticas
- Nunca executar migration ou deploy automaticamente em produção.
- Never overwrite files with unknown changes; manifest/hash and backup required.
