"""Cabeçalhos de segurança aplicados a todas as respostas da API."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adiciona cabeçalhos que reduzem o risco de ataques no navegador.

    - ``X-Content-Type-Options`` evita que o navegador interprete respostas como
      outro tipo de conteúdo (sniffing).
    - ``X-Frame-Options``/``frame-ancestors`` impedem o embedding da API em
      frames de terceiros (clickjacking).
    - ``Referrer-Policy`` evita o vazamento de URLs da API em requisições
      externas.
    - ``Permissions-Policy`` desliga recursos do navegador não utilizados.
    """

    def __init__(self, app, *, enable_hsts: bool = False) -> None:
        super().__init__(app)
        self._enable_hsts = enable_hsts

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "accelerometer=(), camera=(), geolocation=(), gyroscope=(), microphone=(), payment=()",
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-site")

        if self._enable_hsts:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )

        return response
