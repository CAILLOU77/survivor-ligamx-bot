"""Casos límite del decorador, sin proveedores externos ni esperas reales."""

from unittest.mock import patch

from src.cache_ttl import ttl_cache


def test_distingue_tipos_anidados() -> None:
    @ttl_cache(30)
    def tipo(config):
        return type(config["valor"])

    assert tipo({"valor": True}) is bool
    assert tipo({"valor": 1}) is int
    assert tipo({"valor": 1.0}) is float
    assert tipo({"valor": {1}}) is set
    assert tipo({"valor": frozenset({1})}) is frozenset


def test_expira_en_el_limite_exacto() -> None:
    @ttl_cache(10)
    def dato():
        return object()

    with patch("src.cache_ttl.time.monotonic", side_effect=[10.0, 19.99, 20.0]):
        inicio = dato()
        assert dato() is inicio
        assert dato() is not inicio


def test_ttl_cero_no_reutiliza_el_resultado() -> None:
    @ttl_cache(0)
    def dato():
        return object()

    with patch("src.cache_ttl.time.monotonic", return_value=10.0):
        assert dato() is not dato()
