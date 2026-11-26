"""Estrategias: cada una convierte precios en una señal por vela.

Señal = 1 (estar comprado) o 0 (estar fuera). Solo posiciones largas: no hay cortos ni apalancamiento.
La señal de la vela t se calcula con datos hasta el cierre de t; el backtester la aplica
desde t+1 para no "ver el futuro" (sesgo de anticipación).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
import pandas as pd


class Estrategia(Protocol):
    nombre: str

    def senales(self, precios: pd.DataFrame) -> pd.Series: ...


@dataclass
class ComprarYMantener:
    """Referencia: comprar el primer día y no vender nunca."""

    nombre: str = "Comprar y mantener"

    def senales(self, precios: pd.DataFrame) -> pd.Series:
        return pd.Series(1, index=precios.index)


@dataclass
class CruceMedias:
    """Comprado mientras la media rápida esté por encima de la lenta."""

    rapida: int = 20
    lenta: int = 50

    @property
    def nombre(self) -> str:
        return f"Cruce de medias {self.rapida}/{self.lenta}"

    def senales(self, precios: pd.DataFrame) -> pd.Series:
        if self.rapida >= self.lenta:
            raise ValueError("La media rápida debe ser más corta que la lenta")
        c = precios["close"]
        media_rapida = c.rolling(self.rapida).mean()
        media_lenta = c.rolling(self.lenta).mean()
        return (media_rapida > media_lenta).astype(int)  # NaN al inicio -> False -> 0


def rsi(close: pd.Series, periodo: int = 14) -> pd.Series:
    """Índice de fuerza relativa (suavizado de Wilder). Valores entre 0 y 100."""
    delta = close.diff()
    ganancias = delta.clip(lower=0).ewm(alpha=1 / periodo, adjust=False, min_periods=periodo).mean()
    perdidas = (-delta.clip(upper=0)).ewm(alpha=1 / periodo, adjust=False, min_periods=periodo).mean()
    rs = ganancias / perdidas.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(100.0).where(ganancias.notna())


@dataclass
class ReversionRSI:
    """Compra cuando el RSI cae bajo `sobreventa`; vende cuando supera `sobrecompra`."""

    periodo: int = 14
    sobreventa: float = 30
    sobrecompra: float = 70

    @property
    def nombre(self) -> str:
        return f"RSI {self.periodo} ({self.sobreventa:g}/{self.sobrecompra:g})"

    def senales(self, precios: pd.DataFrame) -> pd.Series:
        valores = rsi(precios["close"], self.periodo)
        posicion, salida = 0, []
        for v in valores:  # con estado: la señal depende de la posición anterior
            if posicion == 0 and v < self.sobreventa:
                posicion = 1
            elif posicion == 1 and v > self.sobrecompra:
                posicion = 0
            salida.append(posicion)
        return pd.Series(salida, index=precios.index)


@dataclass
class ConStopLoss:
    """Envuelve otra estrategia y le añade un stop-loss.

    Si el cierre cae más de `porcentaje` desde el precio de entrada, sale.
    Tras saltar el stop no vuelve a entrar hasta que la estrategia base dé
    señal de salida y luego otra de entrada (evita recomprar justo al día siguiente).
    """

    base: Estrategia
    porcentaje: float = 0.10  # 0.10 = 10 %

    @property
    def nombre(self) -> str:
        return f"{self.base.nombre} + stop {self.porcentaje:.0%}"

    def senales(self, precios: pd.DataFrame) -> pd.Series:
        if not 0 < self.porcentaje < 1:
            raise ValueError("El stop-loss debe estar entre 0 y 1 (p. ej. 0.10 = 10 %)")
        base = self.base.senales(precios)
        cierres = precios["close"]
        posicion, entrada, bloqueado, salida = 0, 0.0, False, []
        for senal, precio in zip(base, cierres):
            if senal == 0:
                bloqueado = False  # la base salió: el stop deja de bloquear
            if posicion == 0 and senal == 1 and not bloqueado:
                posicion, entrada = 1, precio  # se opera en la vela siguiente, a un precio ≈ este cierre
            elif posicion == 1 and senal == 0:
                posicion = 0
            elif posicion == 1 and precio <= entrada * (1 - self.porcentaje):
                posicion, bloqueado = 0, True  # salta el stop
            salida.append(posicion)
        return pd.Series(salida, index=precios.index)


ESTRATEGIAS = {
    "mantener": ComprarYMantener,
    "cruce": CruceMedias,
    "rsi": ReversionRSI,
}
