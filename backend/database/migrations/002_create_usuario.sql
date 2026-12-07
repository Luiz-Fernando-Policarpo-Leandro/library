CREATE TABLE "Usuario" (
    "IDUsuario" INTEGER GENERATED ALWAYS AS IDENTITY,
    "Nome" VARCHAR(150) NOT NULL,
    "Email" VARCHAR(255) NOT NULL,
    "Login" VARCHAR(100) NOT NULL,
    "SenhaHash" VARCHAR(255) NOT NULL,
    "Perfil" "PerfilUsuario" NOT NULL,
    "Ativo" BOOLEAN NOT NULL DEFAULT TRUE,
    "CriadoEm" TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "PK_Usuario"
        PRIMARY KEY ("IDUsuario"),

    CONSTRAINT "UK_Usuario_Email"
        UNIQUE ("Email"),

    CONSTRAINT "UK_Usuario_Login"
        UNIQUE ("Login")
);
