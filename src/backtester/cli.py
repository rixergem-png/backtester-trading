"""python -m backtester [--demo] [--simbolo BTCUSDT] [--grafico docs/resultado.png]

Compara todas las estrategias sobre los mismos datos. Solo simulación: no opera con dinero real.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .datos import descargar_binance, generar_sinteticos
from .estrategias import ComprarYMantener, ConStopLoss, CruceMedias, ReversionRSI
from .motor import Resultado, ejecutar


def tabla(resultados: list[Resultado]) -> str:
    cab = f"{'Estrategia':<34}{'Retorno':>10}{'CAGR':>9}{'Máx. DD':>10}{'Sharpe':>8}{'Ops':>5}{'Acierto':>9}{'Invertido':>11}"
    filas = [cab, "-" * len(cab)]
    for r in sorted(resultados, key=lambda r: -r.metricas["sharpe"]):
        m = r.metricas
        filas.append(
            f"{r.estrategia:<34}{m['retorno_total']:>10.1%}{m['cagr']:>9.1%}{m['max_drawdown']:>10.1%}"
            f"{m['sharpe']:>8.2f}{m['operaciones']:>5.0f}{m['acierto']:>9.0%}{m['tiempo_invertido']:>11.0%}"
        )
    return "\n".join(filas)


def grafico(resultados: list[Resultado], titulo: str, ruta: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")  # sin ventana: solo guarda el PNG
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(10, 5))
    for r in resultados:
        ax.plot(r.capital.index, r.capital.values, label=r.estrategia, linewidth=1.6)
    ax.set_title(titulo)
    ax.set_ylabel("Capital (USD)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=120)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Backtester de estrategias (solo simulación).")
    ap.add_argument("--demo", action="store_true", help="datos sintéticos, sin red")
    ap.add_argument("--simbolo", default="BTCUSDT")
    ap.add_argument("--intervalo", default="1d")
    ap.add_argument("--capital", type=float, default=1_000.0)
    ap.add_argument("--comision", type=float, default=0.001)
    ap.add_argument("--stop", type=float, help="añade versiones con stop-loss (p. ej. 0.05 = 5 %%)")
    ap.add_argument("--grafico", type=Path, help="guardar gráfico PNG en esta ruta")
    args = ap.parse_args(argv)

    precios = generar_sinteticos() if args.demo else descargar_binance(args.simbolo, args.intervalo)
    origen = "datos sintéticos" if args.demo else f"{args.simbolo} {args.intervalo} (Binance)"
    estrategias = [ComprarYMantener(), CruceMedias(20, 50), ReversionRSI(14, 30, 70)]
    if args.stop:
        estrategias += [ConStopLoss(CruceMedias(20, 50), args.stop), ConStopLoss(ReversionRSI(14, 30, 70), args.stop)]
    resultados = [ejecutar(precios, e, args.capital, args.comision) for e in estrategias]

    print(f"{origen}: {precios.index[0]:%Y-%m-%d} → {precios.index[-1]:%Y-%m-%d} · "
          f"{len(precios)} velas · capital {args.capital:,.0f} USD · comisión {args.comision:.2%}\n")
    print(tabla(resultados))
    print("\nSimulación educativa. Resultados pasados no garantizan resultados futuros.")
    if args.grafico:
        grafico(resultados, f"Capital por estrategia — {origen}", args.grafico)
        print(f"Gráfico guardado en {args.grafico}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
