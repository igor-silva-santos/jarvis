"""HTTP local sem proxy, para OpenJarvis e OpenUltron em 127.0.0.1."""

from __future__ import annotations

import urllib.request

# urllib respeita HTTP_PROXY; o PowerShell costuma ignorar proxy em 127.0.0.1.
_ABRIDOR = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def abrir(alvo: str | urllib.request.Request, timeout: float):
    """Abre URL ou Request local, sem passar por proxy do sistema."""
    return _ABRIDOR.open(alvo, timeout=timeout)
