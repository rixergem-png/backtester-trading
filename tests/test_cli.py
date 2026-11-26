from backtester import cli


def test_cli_demo_con_grafico(tmp_path, capsys):
    ruta = tmp_path / "g.png"
    assert cli.main(["--demo", "--grafico", str(ruta)]) == 0
    salida = capsys.readouterr().out
    assert "Comprar y mantener" in salida and "Sharpe" in salida
    assert ruta.stat().st_size > 10_000


def test_cli_stop_anade_versiones_con_stop(capsys):
    assert cli.main(["--demo", "--stop", "0.05"]) == 0
    salida = capsys.readouterr().out
    assert "Cruce de medias 20/50 + stop 5%" in salida and "RSI 14 (30/70) + stop 5%" in salida
