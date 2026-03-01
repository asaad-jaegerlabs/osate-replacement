"""Tests for CLI entry point."""

from click.testing import CliRunner

from sysml2_safety.cli import main


def test_cli_check(models_dir):
    runner = CliRunner()
    result = runner.invoke(main, ["check", str(models_dir)])
    assert result.exit_code == 0


def test_cli_analyze(models_dir, tmp_path):
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--all", "--format", "json,markdown",
        "--output", str(tmp_path),
    ])
    assert result.exit_code == 0
    assert (tmp_path / "results.json").exists()
    assert (tmp_path / "summary.md").exists()


def test_cli_analyze_specific(models_dir, tmp_path):
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--fha", "--fta",
        "--output", str(tmp_path),
    ])
    assert result.exit_code == 0
