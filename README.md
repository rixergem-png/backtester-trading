# Backtester de estrategias de trading

![tests](https://github.com/rixergem-png/backtester-trading/actions/workflows/ci.yml/badge.svg)

> **EN:** A small, tested backtesting engine in Python/pandas. Compares trading strategies on real Binance candles (or synthetic data), with fees, no look-ahead bias, and standard risk metrics. **Simulation only — no real money.**

¿Funciona de verdad una estrategia de trading o solo lo parece? Este proyecto la **prueba con datos históricos** antes de arriesgar un peso: simula cada compra y venta, cobra comisiones y mide rentabilidad **y riesgo**.

![Capital por estrategia en BTCUSDT](docs/btc.png)

## Resultado de ejemplo — BTCUSDT diario (Binance, 2024-03-02 → 2026-11-26)

| Estrategia | Retorno | CAGR | Máx. drawdown | Sharpe | Operaciones | Acierto | Tiempo invertido |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cruce de medias 20/50 | 31,8 % | 10,6 % | −31,3 % | 0,49 | 11 | 55 % | 51 % |
| Comprar y mantener | −2,6 % | −1,0 % | −53,0 % | 0,21 | 1 | 0 % | 100 % |
| RSI 14 (30/70) | −3,0 % | −1,1 % | −30,6 % | 0,13 | 5 | 60 % | 46 % |

Capital inicial 1.000 USD, comisión 0,1 % por operación.

**Lectura:** en este periodo el cruce de medias ganó sobre todo **evitando caídas** (drawdown −31 % frente a −53 %), estando invertido solo la mitad del tiempo. Es un solo activo y un solo periodo: no demuestra que la estrategia funcione en general (ver *Limitaciones*).

## Qué hace bien

- **Sin sesgo de anticipación (look-ahead bias):** la señal se calcula con el cierre de hoy y se opera desde mañana (`senal.shift(1)`). Hay un test que lo verifica: alterar los precios futuros no cambia ningún resultado pasado.
- **Comisiones** en cada entrada y salida.
- **Métricas de riesgo**, no solo de rentabilidad.
- **Estrategias intercambiables** con una interfaz común (`Protocol`): añadir una nueva es escribir un método `senales()`.
- **Datos reales o sintéticos:** API pública de Binance (sin clave, con caché diaria) o un generador reproducible para tests y demo.

## Métricas

| Métrica | Qué significa |
|---|---|
| Retorno | Ganancia o pérdida total del periodo |
| CAGR | Rentabilidad anual compuesta equivalente |
| Máx. drawdown | Peor caída desde un máximo: cuánto dolor habrías aguantado |
| Sharpe | Rentabilidad por unidad de riesgo (anualizado, tasa libre de riesgo 0) |
| Acierto | % de operaciones cerradas con ganancia |
| Tiempo invertido | % de días con posición abierta |

## Estrategias incluidas

- **Comprar y mantener:** referencia. Toda estrategia debería compararse con ella.
- **Cruce de medias (20/50):** comprado mientras la media de 20 días esté por encima de la de 50.
- **Reversión RSI (14, 30/70):** compra cuando el RSI baja de 30 (sobreventa) y vende cuando supera 70.

## Uso

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

python -m backtester --demo                                  # datos sintéticos, sin red
python -m backtester --simbolo BTCUSDT --grafico docs/btc.png
python -m backtester --simbolo ETHUSDT --intervalo 4h --comision 0.002
pytest -q
```

## Limitaciones (honestas)

- **Sobreajuste:** probar muchos parámetros sobre los mismos datos hasta que "funcione" no predice el futuro. Siguiente paso: validación *walk-forward*.
- No modela deslizamiento de precio (slippage), liquidez ni impuestos.
- Solo posiciones largas, sin apalancamiento, un activo a la vez.
- La API pública de Binance da como máximo 1000 velas por consulta.

## Estructura

```
src/backtester/
  datos.py        Binance (con caché) y datos sintéticos
  estrategias.py  mantener, cruce de medias, RSI
  motor.py        simulación, comisiones y métricas
  cli.py          comparación, tabla y gráfico
tests/            pytest (10 tests), CI en GitHub Actions
```

---

**Aviso:** proyecto educativo. No es asesoramiento financiero ni opera con dinero real.

Hecho por **Jared Meneses** · [LinkedIn](https://www.linkedin.com/in/jared-meneses-91864444b/) · Otro proyecto: [buscador-empleo-ia](https://github.com/rixergem-png/buscador-empleo-ia)
