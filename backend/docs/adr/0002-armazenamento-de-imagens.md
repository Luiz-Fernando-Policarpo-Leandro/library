# ADR 0002: armazenamento de imagens no sistema de arquivos

- **Status:** Aceita
- **Registrada em:** 2026-12-05 (documentação retrospectiva)

## Contexto

Livros precisam de pelo menos três imagens. A API deve validar os arquivos, torná-los acessíveis ao catálogo e persistir a relação entre livro, caminho e ordem. O projeto precisa funcionar localmente sem credenciais de um serviço externo.

## Decisão

- Receber arquivos pela rota protegida `POST /api/books/images`.
- Validar e normalizar JPEG, PNG e WebP com Pillow; salvar os arquivos sob nomes gerados pelo servidor no diretório `UPLOAD_DIR`.
- Persistir no banco apenas `Caminho` e `Ordem`, e servir arquivos pelo endpoint estático `/media`.
- Validar na criação e edição do livro que cada caminho corresponda a arquivo existente no armazenamento e extensão permitida.
- No Compose, persistir `UPLOAD_DIR` no volume `book_images_data`.

## Alternativas não adotadas

- Guardar os bytes das imagens em colunas do banco.
- Guardar os arquivos em um serviço de objetos externo.

## Consequências

- A API pode executar sem serviço externo; o banco mantém registros pequenos e o volume persiste os binários.
- O disco/volume passa a fazer parte do estado que precisa de backup e persistência.
- A configuração atual não compartilha automaticamente arquivos entre várias réplicas.
- Arquivos substituídos ou associados a operações que falham não têm rotina automática de limpeza.
- Uma implantação distribuída pode exigir armazenamento de objetos ou volume compartilhado.
