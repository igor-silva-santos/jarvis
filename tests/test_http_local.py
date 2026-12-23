"""HTTP local ignora proxy do sistema."""

import urllib.request

from voice import http_local


def test_abridor_nao_usa_proxy() -> None:
    # ProxyHandler({}) não cria métodos *_open, então o urllib pode
    # omiti-lo de _ABRIDOR.handlers. Sem ProxyHandler, ou com proxies
    # vazio, a chamada local não passa pelo proxy do sistema.
    proxies = [
        handler
        for handler in http_local._ABRIDOR.handlers
        if isinstance(handler, urllib.request.ProxyHandler)
    ]
    assert all(handler.proxies == {} for handler in proxies)
