#!/usr/bin/env python3
"""Caché TTL en memoria por combinación de argumentos."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
import time
from typing import Any, ParamSpec, TypeVar, cast

P = ParamSpec("P")
R = TypeVar("R")


def _congelar(valor: Any) -> Any:
    """Convierte estructuras mutables comunes en una clave hashable estable."""
    if isinstance(valor, dict):
        pares = ((_congelar(k), _congelar(v)) for k, v in valor.items())
        return ("dict", tuple(sorted(pares, key=repr)))
    if isinstance(valor, list):
        return ("list", tuple(_congelar(v) for v in valor))
    if isinstance(valor, tuple):
        return ("tuple", tuple(_congelar(v) for v in valor))
    if isinstance(valor, (set, frozenset)):
        return ("set", type(valor), tuple(sorted((_congelar(v) for v in valor), key=repr)))
    try:
        hash(valor)
    except TypeError:
        return ("repr", type(valor).__qualname__, repr(valor))
    # Python considera iguales True, 1 y 1.0, pero la función puede distinguirlos.
    return ("hash", type(valor), valor)


def ttl_cache(segundos: int = 600) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """El TTL de cada combinación de argumentos comienza al terminar el cálculo."""

    def deco(fn: Callable[P, R]) -> Callable[P, R]:
        estado: dict[Any, tuple[float, R]] = {}

        @wraps(fn)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            if segundos <= 0:
                return fn(*args, **kwargs)
            clave = (_congelar(args), _congelar(kwargs))
            entrada = estado.get(clave)
            if entrada is not None and time.monotonic() - entrada[0] < segundos:
                return entrada[1]
            valor = fn(*args, **kwargs)
            estado[clave] = (time.monotonic(), valor)
            return valor

        def cache_clear() -> None:
            estado.clear()

        setattr(wrapper, "cache_clear", cache_clear)
        return cast(Callable[P, R], wrapper)

    return deco
