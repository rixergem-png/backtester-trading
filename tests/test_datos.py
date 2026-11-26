import io
import json

import pandas as pd

from backtester import datos

VELAS = [
    [1700000000000, "10", "12", "9", "11", "100", 0, "0", 0, "0", "0", "0"],
    [1700086400000, "11", "13", "10", "12.5", "150", 0, "0", 0, "0", "0", "0"],
]


class RespuestaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_binance_parsea_velas_y_cachea(tmp_path, monkeypatch):
    urls = []

    def urlopen_falso(peticion, timeout):
        urls.append(peticion.full_url)
        return RespuestaFalsa(json.dumps(VELAS).encode())

    monkeypatch.setattr(datos.urllib.request, "urlopen", urlopen_falso)
    df = datos.descargar_binance("ETHUSDT", "4h", limite=5000, cache_dir=tmp_path)
    assert urls == [f"{datos.URL_BINANCE}?symbol=ETHUSDT&interval=4h&limit=1000"]  # tope de la API
    assert list(df.columns) == datos.COLUMNAS and df.index.name == "fecha"
    assert df.loc[pd.Timestamp(1700086400000, unit="ms"), "close"] == 12.5
    assert df["volume"].tolist() == [100.0, 150.0]
    otra = datos.descargar_binance("ETHUSDT", "4h", limite=5000, cache_dir=tmp_path)
    assert len(urls) == 1, "la segunda vez debe salir de la caché"
    pd.testing.assert_frame_equal(df, otra, check_freq=False)
