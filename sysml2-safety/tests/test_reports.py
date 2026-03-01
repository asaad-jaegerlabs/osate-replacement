"""Tests for report generators."""

import json
import pytest

from sysml2_safety.model.loader import load_safety_model
from sysml2_safety.model.graph import build_connection_graph
from sysml2_safety.analysis.fha import run_fha
from sysml2_safety.analysis.fta import run_fta
from sysml2_safety.analysis.fmea import run_fmea
from sysml2_safety.analysis.latency import run_latency_analysis
from sysml2_safety.analysis.resource_budget import run_resource_budget
from sysml2_safety.reports.json_export import export_json
from sysml2_safety.reports.markdown import generate_summary_markdown
from sysml2_safety.reports.mil_std_882e import generate_mil_std_882e_report
from sysml2_safety.reports.arp4761 import generate_arp4761_report
from sysml2_safety.reports.do178c import generate_do178c_report


@pytest.fixture
def all_results(models_dir):
    model = load_safety_model(models_dir / "flight_control.sysml")
    graph = build_connection_graph(model)
    return {
        "fha": run_fha(model, graph),
        "fta": run_fta(model, graph),
        "fmea": run_fmea(model, graph),
        "latency": run_latency_analysis(model, graph),
        "resource_budget": run_resource_budget(model),
    }


def test_json_export(all_results, tmp_path):
    output = tmp_path / "results.json"
    export_json(all_results, output)
    data = json.loads(output.read_text())
    assert "fha" in data
    assert "fta" in data
    assert "fmea" in data
    assert "latency" in data
    assert "resource_budget" in data


def test_markdown_summary(all_results, tmp_path):
    output = tmp_path / "summary.md"
    generate_summary_markdown(all_results, output)
    content = output.read_text()
    assert "# Safety Analysis Report" in content
    assert "FHA" in content
    assert "FTA" in content


def test_mil_std_882e(all_results, tmp_path):
    output = tmp_path / "mil_std_882e.md"
    generate_mil_std_882e_report(all_results["fha"], output)
    content = output.read_text()
    assert "MIL-STD-882E" in content
    assert "Risk" in content


def test_arp4761(all_results, tmp_path):
    output = tmp_path / "arp4761.md"
    generate_arp4761_report(all_results, output)
    content = output.read_text()
    assert "ARP4761" in content


def test_do178c(all_results, tmp_path):
    output = tmp_path / "do178c.md"
    generate_do178c_report(all_results["fha"], output)
    content = output.read_text()
    assert "DO-178C" in content or "DAL" in content
