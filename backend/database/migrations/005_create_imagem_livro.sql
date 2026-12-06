CREATE TABLE "ImagemLivro" (
    "IDImagemLivro" INTEGER GENERATED ALWAYS AS IDENTITY,
    "IDLivro" INTEGER NOT NULL,
    "Caminho" TEXT NOT NULL,
    "Ordem" INTEGER NOT NULL,

    CONSTRAINT "PK_ImagemLivro"
        PRIMARY KEY ("IDImagemLivro"),

    CONSTRAINT "FK_ImagemLivro_Livro"
        FOREIGN KEY ("IDLivro")
        REFERENCES "Livro" ("IDLivro")
        ON DELETE CASCADE,

    CONSTRAINT "UK_ImagemLivro_Ordem"
        UNIQUE ("IDLivro", "Ordem")
);
