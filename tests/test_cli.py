from backtester import cli


def test_cli_demo_con_grafico(tmp_path, capsys):
    ruta = tmp_path / "g.png"
    assert cli.main(["--demo", "--grafico", str(ruta)]) == 0
    salida = capsys.readouterr().out
    assert "Comprar y mantener" in salida and "Sharpe" in salida
    assert ruta.stat().st_size > 10_000
