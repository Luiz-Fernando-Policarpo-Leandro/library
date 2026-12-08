# ADR 0003: JWT em cookie HttpOnly e autorização por perfil

- **Status:** Aceita
- **Registrada em:** 2026-12-05 (documentação retrospectiva)

## Contexto

A API separa permissões entre visitantes, leitores, escritores e BackOffice. Requisições protegidas precisam identificar o usuário e impedir operações incompatíveis com o perfil ou com a autoria do livro.

## Decisão

- Autenticar usuários com login e senha e manter a sessão do navegador em um cookie HttpOnly.
- Preparar a senha com HMAC-SHA384 e um pepper obrigatório, codificar o resultado em Base64 e armazenar o hash com bcrypt e custo 12.
- Assinar JWTs com HS256, com validade de oito horas, e definir o token em cookie HttpOnly, `Path=/api` e expiração correspondente.
- Nas requisições protegidas, validar o token de cookie (ou bearer para compatibilidade de clientes existentes) e carregar o usuário do banco.
- Aplicar `Secure` e `SameSite` via configuração de ambiente, CORS com origens explícitas e validação de `Origin` nas mutações autenticadas por cookie.
- Expor `/api/auth/me` para restauração da sessão e `/api/auth/logout` para apagar o cookie.
- Aplicar autorização por perfil e propriedade nas rotas; escritores só alteram publicações próprias.
- Criar a conta inicial de BackOffice por seed configurável.

## Alternativas não adotadas

- Manter sessões de servidor associadas a cookies.
- Permitir que o frontend decida permissões sem validação do backend.
- Criar a conta administrativa manualmente em cada banco.

## Consequências

- O JavaScript do navegador não acessa o JWT; o browser o envia automaticamente em requisições com credenciais.
- O usuário é consultado no banco em cada chamada protegida, permitindo rejeitar contas inativas e aplicar o perfil atual.
- Cookies e tokens expiram em oito horas; logout remove o cookie do browser. Como a autenticação é stateless, um token copiado permanece válido até expirar.
- Não há refresh token nem revogação individual do JWT; o prazo máximo de exposição é limitado pela validade de oito horas.
- `SECRET_KEY` e `PASSWORD_PEPPER` são obrigatórias, privadas e estáveis por ambiente; os valores do `.env.example` e do Compose são somente para desenvolvimento.
- `AUTH_ALLOWED_ORIGINS` deve conter origens explícitas. Para sites distintos, `SameSite=None` requer `AUTH_COOKIE_SECURE=true`; o backend valida a origem das operações autenticadas por cookie.
- O seed evita depender de criação manual da conta administrativa, mas suas credenciais padrão devem ser substituídas fora do desenvolvimento local.
