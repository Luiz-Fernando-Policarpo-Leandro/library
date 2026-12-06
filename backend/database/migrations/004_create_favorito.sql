CREATE TABLE "Favorito" (
    "IDUsuario" INTEGER NOT NULL,
    "IDLivro" INTEGER NOT NULL,
    "CriadoEm" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "PK_Favorito"
        PRIMARY KEY ("IDUsuario", "IDLivro"),

    CONSTRAINT "FK_Favorito_Usuario"
        FOREIGN KEY ("IDUsuario")
        REFERENCES "Usuario" ("IDUsuario"),

    CONSTRAINT "FK_Favorito_Livro"
        FOREIGN KEY ("IDLivro")
        REFERENCES "Livro" ("IDLivro")
);
