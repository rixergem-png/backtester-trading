"""Tests con valores calculados a mano. Nacieron del mutation testing:
con 99 % de cobertura sobrevivía el 39 % de los mutantes."""
import numpy as np
import pandas as pd
import pytest

from backtester import estrategias
from backtester.estrategias import ComprarYMantener, ConStopLoss, CruceMedias, ReversionRSI, rsi
from backtester.motor import calcular_metricas, ejecutar, retornos_por_operacion


def precios_de(cierres):
    idx = pd.date_range("2024-01-01", periods=len(cierres), freq="D")
    c = pd.Series(cierres, index=idx, dtype=float)
    return pd.DataFrame({"open": c, "high": c, "low": c, "close": c, "volume": 1.0})


class Fija:
    nombre = "fija"

    def __init__(self, valores):
        self.valores = valores

    def senales(self, precios):
        return pd.Series(self.valores, index=precios.index)


# ---------- métricas ----------
def test_metricas_exactas():
    capital = pd.Series([100, 110, 110, 99, 99, 108.9])
    posicion = pd.Series([0, 1, 0, 1, 0, 1])
    retorno = capital.pct_change().fillna(0)
    m = calcular_metricas(capital, posicion, retorno)
    assert m["retorno_total"] == pytest.approx(0.089)
    assert m["cagr"] == pytest.approx(1.089 ** (365 / 6) - 1)
    assert m["max_drawdown"] == pytest.approx(99 / 110 - 1)
    assert m["sharpe"] == pytest.approx(retorno.mean() / retorno.std() * np.sqrt(365))
    assert m["operaciones"] == 3
    assert m["acierto"] == pytest.approx(2 / 3)
    assert m["tiempo_invertido"] == pytest.approx(0.5)


def test_metricas_casos_limite():
    plano = pd.Series([100.0, 100.0, 100.0])
    m = calcular_metricas(plano, pd.Series([0, 0, 0]), pd.Series([0.0, 0.0, 0.0]))
    assert m["sharpe"] == 0 and m["operaciones"] == 0 and m["acierto"] == 0 and m["cagr"] == 0
    ruina = calcular_metricas(pd.Series([100.0, 0.0]), pd.Series([1, 1]), pd.Series([0.0, -1.0]))
    assert ruina["cagr"] == -1.0


def test_operacion_abierta_al_final_y_entrada_el_primer_dia():
    capital = pd.Series([100, 120, 150])
    assert retornos_por_operacion(capital, pd.Series([1, 1, 1])) == pytest.approx([0.5])
    assert retornos_por_operacion(capital, pd.Series([0, 1, 1])) == pytest.approx([0.5])
    assert retornos_por_operacion(capital, pd.Series([0, 0, 1])) == pytest.approx([150 / 120 - 1])


# ---------- motor ----------
def test_comision_por_defecto_y_cobro_exacto():
    p = precios_de([100, 110, 121])
    r = ejecutar(p, ComprarYMantener())  # comisión por defecto 0,1 %
    # Día 1: entra (paga 0,1 %) y gana 10 %; día 2: gana 10 %.
    assert r.capital.iloc[-1] == pytest.approx(1000 * (1 + 0.10 - 0.001) * 1.10)
    assert list(r.posicion) == [0, 1, 1]


def test_salida_tambien_paga_comision():
    p = precios_de([100, 110, 110, 110])
    r = ejecutar(p, Fija([1, 0, 0, 0]), comision=0.01)
    # entra el día 1 (−1 %, +10 %), sale el día 2 (−1 %)
    assert r.capital.iloc[-1] == pytest.approx(1000 * (1 + 0.10 - 0.01) * (1 - 0.01))


def test_senal_mas_corta_se_rellena_con_cero():
    class Corta:
        nombre = "corta"

        def senales(self, precios):
            return pd.Series([1], index=precios.index[:1])

    r = ejecutar(precios_de([100, 110, 121]), Corta(), comision=0)
    assert list(r.posicion) == [0, 1, 0]


# ---------- estrategias ----------
def test_cruce_exacto_e_igualdad_no_compra():
    p = precios_de([10, 10, 10, 11, 12, 11, 9])
    s = CruceMedias(rapida=1, lenta=3).senales(p)
    # medias de 3: NaN, NaN, 10, 10.33, 11, 11.33, 10.67
    assert list(s) == [0, 0, 0, 1, 1, 0, 0]


def test_rsi_coincide_con_wilder_hecho_a_mano():
    close = pd.Series([44, 44.3, 44.1, 44.6, 45.2, 44.9, 45.6, 46.0, 45.5, 46.3, 46.8])
    periodo, a = 3, 1 / 3
    delta = close.diff().tolist()
    g = p = None
    esperado = []
    for i, d in enumerate(delta):
        if i == 0:
            esperado.append(np.nan)
            continue
        gan, per = max(d, 0), max(-d, 0)
        g = gan if g is None else a * gan + (1 - a) * g
        p = per if p is None else a * per + (1 - a) * p
        esperado.append(np.nan if i < periodo else 100 - 100 / (1 + g / p))
    np.testing.assert_allclose(rsi(close, periodo).to_numpy(), np.array(esperado), equal_nan=True)


def test_rsi_bordes_exactos(monkeypatch):
    monkeypatch.setattr(estrategias, "rsi", lambda c, periodo: pd.Series([30, 29, 70, 71, 30, 29.9], index=c.index))
    s = ReversionRSI(sobreventa=30, sobrecompra=70).senales(precios_de([1] * 6))
    # 30 no es < 30 (no compra) · 70 no es > 70 (no vende)
    assert list(s) == [0, 1, 1, 0, 0, 1]


def test_stop_sale_justo_en_el_limite_y_la_base_puede_salir_antes():
    p = precios_de([100, 90, 95, 97])
    assert list(ConStopLoss(Fija([1, 1, 1, 1]), 0.10).senales(p)) == [1, 0, 0, 0]  # −10 % exacto: sale
    p2 = precios_de([100, 95, 96, 98])
    assert list(ConStopLoss(Fija([1, 1, 0, 0]), 0.10).senales(p2)) == [1, 1, 0, 0]  # sale la base, sin stop


def test_stop_recompra_y_mide_desde_la_nueva_entrada():
    p = precios_de([100, 85, 85, 200, 185, 179])
    s = ConStopLoss(Fija([1, 1, 0, 1, 1, 1]), 0.10).senales(p)
    # Salta a 85; la base sale y vuelve: entra a 200; 185 (−7,5 %) aguanta; 179 (−10,5 %) sale.
    assert list(s) == [1, 0, 0, 1, 1, 0]


@pytest.mark.parametrize("pct", [0, 1, -0.1])
def test_stop_rechaza_porcentajes_invalidos(pct):
    with pytest.raises(ValueError, match="entre 0 y 1"):
        ConStopLoss(ComprarYMantener(), pct).senales(precios_de([1, 2]))


def test_cruce_con_medias_iguales_es_error():
    with pytest.raises(ValueError, match="más corta"):
        CruceMedias(20, 20).senales(precios_de([1] * 30))


def test_operacion_en_cero_no_es_acierto():
    capital = pd.Series([100.0, 100.0, 100.0, 110.0, 110.0])
    m = calcular_metricas(capital, pd.Series([0, 1, 0, 1, 0]), capital.pct_change().fillna(0))
    assert m["operaciones"] == 2 and m["acierto"] == pytest.approx(0.5)


@pytest.mark.parametrize("estrategia", [
    ComprarYMantener(), CruceMedias(2, 3), ReversionRSI(periodo=2), ConStopLoss(CruceMedias(2, 3), 0.1)])
def test_senales_conservan_las_fechas(estrategia):
    p = precios_de([10, 9, 8, 9, 11, 12, 10, 9])
    s = estrategia.senales(p)
    assert s.index.equals(p.index) and set(s.unique()) <= {0, 1}
