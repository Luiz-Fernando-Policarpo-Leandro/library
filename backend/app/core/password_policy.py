"""Política de senha aplicada na criação e troca de credenciais."""

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_COMMON_PASSWORDS = frozenset(
    {
        "12345678",
        "123456789",
        "1234567890",
        "admin123",
        "admin1234",
        "administrador",
        "changeme",
        "default",
        "entrelinhas",
        "password",
        "password123",
        "qwerty123",
        "senha123",
        "senha1234",
        "teste123",
    }
)


def validate_password_strength(password: str) -> str | None:
    """Retorna a mensagem de erro quando a senha é fraca, ou ``None``."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"A senha deve ter ao menos {MIN_PASSWORD_LENGTH} caracteres."
    if len(password) > MAX_PASSWORD_LENGTH:
        return f"A senha deve ter no máximo {MAX_PASSWORD_LENGTH} caracteres."
    if not any(character.isalpha() for character in password):
        return "A senha deve conter ao menos uma letra."
    if not any(character.isdigit() for character in password):
        return "A senha deve conter ao menos um número."
    if password.lower() in _COMMON_PASSWORDS:
        return "Esta senha é muito comum. Escolha outra."
    return None
