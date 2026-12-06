# ADR 0003: JWT bearer e autorização por perfil

- **Status:** Aceita
- **Registrada em:** 2026-12-05 (documentação retrospectiva)

## Contexto

A API separa permissões entre visitantes, leitores, escritores e BackOffice. Requisições protegidas precisam identificar o usuário e impedir operações incompatíveis com o perfil ou com a autoria do livro.

## Decisão

- Autenticar usuários com login e senha.
- Preparar a senha com HMAC-SHA384 e um pepper obrigatório, codificar o resultado em Base64 e armazenar o hash com bcrypt e custo 12.
- Retornar tokens JWT bearer assinados com HS256, com validade de oito horas.
- Nas requisições protegidas, validar o token e carregar o usuário do banco.
- Aplicar autorização por perfil e propriedade nas rotas; escritores só alteram publicações próprias.
- Criar a conta inicial de BackOffice por seed configurável.

## Alternativas não adotadas

- Manter sessões de servidor associadas a cookies.
- Permitir que o frontend decida permissões sem validação do backend.
- Criar a conta administrativa manualmente em cada banco.

## Consequências

- Clientes podem enviar o token bearer às rotas sem manter uma sessão web no servidor.
- O usuário é consultado no banco em cada chamada protegida, permitindo rejeitar contas inativas e aplicar o perfil atual.
- Tokens expiram em oito horas e não há fluxo de renovação implementado.
- `SECRET_KEY` e `PASSWORD_PEPPER` são obrigatórias, privadas e estáveis por ambiente; os valores do `.env.example` e do Compose são somente para desenvolvimento.
- O seed evita depender de criação manual da conta administrativa, mas suas credenciais padrão devem ser substituídas fora do desenvolvimento local.
