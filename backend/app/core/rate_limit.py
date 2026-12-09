"""Limitadores de tentativas em janela deslizante.

O estado é mantido em memória do processo. Em implantações com mais de uma
instância da API, use um armazenamento compartilhado (Redis) para que o limite
seja aplicado de forma global.
"""

import os
import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Conta tentativas em uma janela deslizante e bloqueia ao exceder o limite."""

    def __init__(self, limit: int, window_seconds: int) -> None:
        if limit < 1:
            raise ValueError("limit deve ser maior que zero")
        if window_seconds < 1:
            raise ValueError("window_seconds deve ser maior que zero")
        self._limit = limit
        self._window = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        events = self._events[key]
        while events and now - events[0] >= self._window:
            events.popleft()
        return events

    def _cleanup(self, now: float) -> None:
        """Remove chaves expiradas para não acumular memória indefinidamente."""
        if len(self._events) < 10_000:
            return
        expired = [
            key
            for key, events in self._events.items()
            if not events or now - events[-1] >= self._window
        ]
        for key in expired:
            self._events.pop(key, None)

    def hit(self, key: str) -> int:
        """Registra uma tentativa.

        Retorna 0 quando a tentativa é permitida e o número de segundos
        restantes da janela quando o limite já foi atingido.
        """
        with self._lock:
            now = time.monotonic()
            events = self._prune(key, now)
            if len(events) >= self._limit:
                return max(1, int(self._window - (now - events[0])) + 1)
            events.append(now)
            self._cleanup(now)
            return 0

    def reset(self, key: str) -> None:
        """Limpa o histórico de tentativas da chave (usado após sucesso)."""
        with self._lock:
            self._events.pop(key, None)

    def release(self, key: str) -> None:
        """Remove a última tentativa registrada (usado quando a tentativa não
        representou uma falha, por exemplo, um login bem-sucedido)."""
        with self._lock:
            events = self._events.get(key)
            if events:
                events.pop()
                if not events:
                    self._events.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._events.clear()


def _positive_int_env(name: str, default: int) -> int:
    raw_value = os.getenv(name, str(default)).strip()
    try:
        value = int(raw_value)
    except ValueError as error:
        raise RuntimeError(f"{name} deve ser um número inteiro.") from error
    if value < 1:
        raise RuntimeError(f"{name} deve ser maior que zero.")
    return value


LOGIN_ACCOUNT_LIMIT = SlidingWindowRateLimiter(
    limit=_positive_int_env("LOGIN_MAX_TENTATIVAS", 5),
    window_seconds=_positive_int_env("LOGIN_JANELA_SEGUNDOS", 900),
)
LOGIN_IP_LIMIT = SlidingWindowRateLimiter(
    limit=_positive_int_env("LOGIN_MAX_TENTATIVAS_IP", 30),
    window_seconds=_positive_int_env("LOGIN_JANELA_SEGUNDOS", 900),
)
REGISTER_LIMIT = SlidingWindowRateLimiter(
    limit=_positive_int_env("REGISTER_MAX_CADASTROS", 60),
    window_seconds=_positive_int_env("REGISTER_JANELA_SEGUNDOS", 3600),
)
