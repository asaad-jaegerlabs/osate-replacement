"""End-to-end integration test - runs the full pipeline."""

import json
import pytest

from click.testing import CliRunner
from sysml2_safety.cli import main


def test_full_pipeline(models_dir, tmp_path):
    """Run analyze --all on flight_control model and verify all outputs."""
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--all",
        "--format", "json,markdown",
        "--output", str(tmp_path),
    ])
    assert result.exit_code == 0

    data = json.loads((tmp_path / "results.json").read_text())
    assert "fha" in data
    assert len(data["fha"]["hazards"]) >= 2
    assert "fta" in data
    assert len(data["fta"]["fault_trees"]) >= 1
    assert "fmea" in data
    assert len(data["fmea"]["entries"]) >= 1
    assert "latency" in data
    assert len(data["latency"]["paths"]) >= 2
    assert "resource_budget" in data

    summary = (tmp_path / "summary.md").read_text()
    assert "H-1" in summary
    assert "H-2" in summary


def test_full_pipeline_with_gates(models_dir, tmp_path):
    """Test that failure gates trigger non-zero exit."""
    config = tmp_path / "config.yml"
    config.write_text("""
gates:
  fta:
    fail_on_single_point_failure: true
""")
    runner = CliRunner()
    result = runner.invoke(main, [
        "analyze", str(models_dir / "flight_control.sysml"),
        "--all",
        "--config", str(config),
        "--output", str(tmp_path / "out"),
    ])
    # ADC is a single point of failure -> should fail
    assert result.exit_code == 1
