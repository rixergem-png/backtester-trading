"""Motor del backtest: aplica señales a precios con comisiones y calcula métricas."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .estrategias import Estrategia

DIAS_ANIO = 365  # las criptomonedas cotizan todos los días


@dataclass
class Resultado:
    estrategia: str
    capital: pd.Series        # evolución del capital
    posicion: pd.Series       # 1 comprado / 0 fuera, ya desplazada una vela
    metricas: dict[str, float]


def ejecutar(precios: pd.DataFrame, estrategia: Estrategia, capital_inicial: float = 1_000.0,
             comision: float = 0.001) -> Resultado:
    """Simula la estrategia.

    comision: fracción cobrada en cada compra o venta (0.001 = 0,1 %, típico de un exchange).
    """
    senal = estrategia.senales(precios).reindex(precios.index).fillna(0)
    # Clave contra el sesgo de anticipación: decido con el cierre de hoy, opero mañana.
    posicion = senal.shift(1).fillna(0)
    retorno_mercado = precios["close"].pct_change().fillna(0)
    cambios = posicion.diff().abs().fillna(posicion.iloc[0])
    retorno = posicion * retorno_mercado - cambios * comision
    capital = capital_inicial * (1 + retorno).cumprod()
    return Resultado(estrategia.nombre, capital, posicion, calcular_metricas(capital, posicion, retorno))


def maximo_drawdown(capital: pd.Series) -> float:
    """Mayor caída desde un máximo previo (negativo; -0.25 = -25 %)."""
    return float((capital / capital.cummax() - 1).min())


def retornos_por_operacion(capital: pd.Series, posicion: pd.Series) -> list[float]:
    """Rentabilidad de cada operación completa (o abierta al final), de entrada a salida."""
    resultados, inicio = [], None
    for i in range(len(posicion)):
        if posicion.iloc[i] == 1 and inicio is None:
            inicio = i - 1 if i > 0 else 0  # capital justo antes de entrar
        elif posicion.iloc[i] == 0 and inicio is not None:
            resultados.append(capital.iloc[i] / capital.iloc[inicio] - 1)
            inicio = None
    if inicio is not None:
        resultados.append(capital.iloc[-1] / capital.iloc[inicio] - 1)
    return resultados


def calcular_metricas(capital: pd.Series, posicion: pd.Series, retorno: pd.Series) -> dict[str, float]:
    total = capital.iloc[-1] / capital.iloc[0] - 1
    anios = len(capital) / DIAS_ANIO
    cagr = (1 + total) ** (1 / anios) - 1 if anios > 0 and total > -1 else -1.0
    std = retorno.std()
    sharpe = float(retorno.mean() / std * np.sqrt(DIAS_ANIO)) if std > 0 else 0.0
    operaciones = retornos_por_operacion(capital, posicion)
    ganadoras = [r for r in operaciones if r > 0]
    return {
        "retorno_total": float(total),
        "cagr": float(cagr),
        "max_drawdown": maximo_drawdown(capital),
        "sharpe": sharpe,
        "operaciones": float(len(operaciones)),
        "acierto": len(ganadoras) / len(operaciones) if operaciones else 0.0,
        "tiempo_invertido": float(posicion.mean()),
    }
