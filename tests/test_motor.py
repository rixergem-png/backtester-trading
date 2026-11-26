import numpy as np
import pandas as pd
import pytest

from backtester.datos import generar_sinteticos
from backtester.estrategias import ComprarYMantener, CruceMedias, ReversionRSI, rsi
from backtester.motor import ejecutar, maximo_drawdown, retornos_por_operacion


def precios_de(cierres):
    idx = pd.date_range("2024-01-01", periods=len(cierres), freq="D")
    c = pd.Series(cierres, index=idx, dtype=float)
    return pd.DataFrame({"open": c, "high": c, "low": c, "close": c, "volume": 1.0})


def test_sinteticos_reproducibles():
    a, b = generar_sinteticos(semilla=1), generar_sinteticos(semilla=1)
    pd.testing.assert_frame_equal(a, b)
    assert (a["high"] >= a[["open", "close"]].max(axis=1)).all()
    assert (a["low"] <= a[["open", "close"]].min(axis=1)).all()


def test_mantener_sin_comision_sigue_al_mercado():
    p = precios_de([100, 110, 99, 120])
    r = ejecutar(p, ComprarYMantener(), capital_inicial=1000, comision=0)
    # Compra con el cierre del día 0 (señal desplazada): gana desde el día 1.
    assert r.capital.iloc[-1] == pytest.approx(1000 * 120 / 100)


def test_comision_reduce_el_resultado():
    p = generar_sinteticos(n=300)
    sin = ejecutar(p, CruceMedias(5, 20), comision=0).metricas["retorno_total"]
    con = ejecutar(p, CruceMedias(5, 20), comision=0.01).metricas["retorno_total"]
    assert con < sin


def test_sin_sesgo_de_anticipacion():
    """Cambiar el precio de la vela k no puede alterar el capital antes de k."""
    p = generar_sinteticos(n=200)
    k = 150
    alterado = p.copy()
    alterado.iloc[k:, alterado.columns.get_loc("close")] *= 3
    for est in (CruceMedias(5, 20), ReversionRSI()):
        a = ejecutar(p, est).capital.iloc[:k]
        b = ejecutar(alterado, est).capital.iloc[:k]
        pd.testing.assert_series_equal(a, b)


def test_maximo_drawdown():
    capital = pd.Series([100, 120, 90, 130, 65])
    assert maximo_drawdown(capital) == pytest.approx(65 / 130 - 1)


def test_retornos_por_operacion():
    capital = pd.Series([100, 100, 110, 110, 110, 99, 99])
    posicion = pd.Series([0, 1, 1, 0, 1, 1, 0])
    assert retornos_por_operacion(capital, posicion) == pytest.approx([0.10, 99 / 110 - 1])


def test_cruce_exige_rapida_menor():
    with pytest.raises(ValueError):
        CruceMedias(50, 20).senales(generar_sinteticos(n=100))


def test_rsi_en_rango_y_extremos():
    valores = rsi(generar_sinteticos(n=300)["close"]).dropna()
    assert ((valores >= 0) & (valores <= 100)).all()
    solo_sube = rsi(pd.Series(np.arange(1, 50, dtype=float)))
    assert solo_sube.dropna().iloc[-1] == pytest.approx(100)


def test_rsi_compra_en_sobreventa_y_vende_en_sobrecompra():
    caida = list(np.linspace(100, 60, 30))
    subida = list(np.linspace(60, 120, 30))
    senal = ReversionRSI(periodo=5).senales(precios_de(caida + subida))
    assert senal.iloc[25] == 1   # tras la caída, comprado
    assert senal.iloc[-1] == 0   # tras la subida fuerte, fuera
