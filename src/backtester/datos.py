"""Datos de precios (velas OHLCV).

- descargar_binance: velas reales de la API pública de Binance (sin clave), con caché CSV.
- generar_sinteticos: precios simulados (movimiento browniano geométrico) para demo y tests.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

URL_BINANCE = "https://api.binance.com/api/v3/klines"
COLUMNAS = ["open", "high", "low", "close", "volume"]


def descargar_binance(simbolo: str = "BTCUSDT", intervalo: str = "1d", limite: int = 1000,
                      cache_dir: Path = Path(".cache")) -> pd.DataFrame:
    """Descarga hasta 1000 velas. Si ya se descargaron hoy, usa la caché."""
    cache = cache_dir / f"{simbolo}_{intervalo}_{limite}_{pd.Timestamp.now(tz='UTC'):%Y%m%d}.csv"
    if cache.exists():
        return pd.read_csv(cache, index_col="fecha", parse_dates=True)

    url = f"{URL_BINANCE}?symbol={simbolo}&interval={intervalo}&limit={min(limite, 1000)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "backtester/0.1"}), timeout=30) as r:
        filas = json.load(r)
    # Cada vela: [apertura_ms, open, high, low, close, volume, cierre_ms, ...]
    df = pd.DataFrame([f[1:6] for f in filas], columns=COLUMNAS, dtype=float)
    df.index = pd.to_datetime([f[0] for f in filas], unit="ms")
    df.index.name = "fecha"
    cache_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(cache)
    return df


def generar_sinteticos(n: int = 730, precio_inicial: float = 100.0, deriva: float = 0.0003,
                       volatilidad: float = 0.03, semilla: int = 42) -> pd.DataFrame:
    """Serie diaria simulada. Misma semilla -> mismos datos (tests reproducibles)."""
    rng = np.random.default_rng(semilla)
    retornos = rng.normal(deriva, volatilidad, n)
    close = precio_inicial * np.exp(np.cumsum(retornos))
    open_ = np.concatenate([[precio_inicial], close[:-1]])
    ruido = np.abs(rng.normal(0, volatilidad / 2, n))
    df = pd.DataFrame({
        "open": open_,
        "high": np.maximum(open_, close) * (1 + ruido),
        "low": np.minimum(open_, close) * (1 - ruido),
        "close": close,
        "volume": rng.uniform(1_000, 5_000, n),
    }, index=pd.date_range("2024-01-01", periods=n, freq="D", name="fecha"))
    return df
