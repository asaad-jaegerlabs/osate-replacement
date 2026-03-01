"""CLI entry point for sysml2-safety."""

from __future__ import annotations

import pathlib
import sys

import click
import yaml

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


@click.group()
def main():
    """SysML v2 Safety Analysis — inference-first safety analysis for SysML v2 models."""
    pass


@main.command()
@click.argument("path", type=click.Path(exists=True))
def check(path: str):
    """Validate safety annotations in SysML v2 models."""
    try:
        model = load_safety_model(path)
        click.echo(f"Model loaded successfully: {path}")
        from sysml2_safety.model.queries import find_hazards, find_failure_states
        hazards = find_hazards(model)
        failures = find_failure_states(model)
        click.echo(f"  Hazards found: {len(hazards)}")
        click.echo(f"  Failure states found: {len(failures)}")
        if not hazards:
            click.echo("  WARNING: No @hazard requirements found")
        if not failures:
            click.echo("  WARNING: No @failureState states found")
    except Exception as e:
        click.echo(f"ERROR: {e}", err=True)
        sys.exit(1)


@main.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--all", "run_all", is_flag=True, help="Run all analyses")
@click.option("--fha", is_flag=True, help="Run FHA")
@click.option("--fta", is_flag=True, help="Run FTA")
@click.option("--fmea", is_flag=True, help="Run FMEA")
@click.option("--latency", is_flag=True, help="Run latency analysis")
@click.option("--resource-budget", is_flag=True, help="Run resource budget analysis")
@click.option("--format", "formats", default="json,markdown", help="Output formats")
@click.option("--standard", "standards", default="", help="Standards reports")
@click.option("--output", "output_dir", default="reports", help="Output directory")
@click.option("--config", "config_path", default=None, help="Path to config file")
def analyze(path, run_all, fha, fta, fmea, latency, resource_budget, formats, standards, output_dir, config_path):
    """Run safety analyses on SysML v2 models."""
    output = pathlib.Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    config = _load_config(config_path)

    try:
        model = load_safety_model(path)
        graph = build_connection_graph(model)
    except Exception as e:
        click.echo(f"ERROR loading model: {e}", err=True)
        sys.exit(1)

    results = {}
    analyses = {
        "fha": (fha or run_all, lambda: run_fha(model, graph)),
        "fta": (fta or run_all, lambda: run_fta(model, graph)),
        "fmea": (fmea or run_all, lambda: run_fmea(model, graph)),
        "latency": (latency or run_all, lambda: run_latency_analysis(model, graph)),
        "resource_budget": (resource_budget or run_all, lambda: run_resource_budget(model)),
    }

    for name, (enabled, runner) in analyses.items():
        if enabled:
            click.echo(f"Running {name.upper()}...")
            results[name] = runner()
            click.echo(f"  {name.upper()} complete")

    fmt_list = [f.strip() for f in formats.split(",")]
    std_list = [s.strip() for s in standards.split(",") if s.strip()]

    if "json" in fmt_list:
        export_json(results, output / "results.json")
    if "markdown" in fmt_list:
        generate_summary_markdown(results, output / "summary.md")

    if "mil-std-882e" in std_list and "fha" in results:
        generate_mil_std_882e_report(results["fha"], output / "mil_std_882e.md")
    if "arp4761" in std_list:
        generate_arp4761_report(results, output / "arp4761.md")
    if "do-178c" in std_list and "fha" in results:
        generate_do178c_report(results["fha"], output / "do178c.md")

    click.echo(f"\nReports written to {output}/")

    exit_code = _check_gates(results, config)
    sys.exit(exit_code)


def _load_config(config_path: str | None) -> dict:
    if config_path:
        p = pathlib.Path(config_path)
    else:
        p = pathlib.Path("sysml2-safety.yml")
    if p.exists():
        return yaml.safe_load(p.read_text()) or {}
    return {}


def _check_gates(results: dict, config: dict) -> int:
    """Check configurable failure gates. Return 0 if pass, 1 if fail."""
    gates = config.get("gates", {})
    failed = False

    fha_gates = gates.get("fha", {})
    if "fha" in results and fha_gates:
        for h in results["fha"].hazards:
            if fha_gates.get("fail_on_new_catastrophic") and h.severity == "Catastrophic" and not h.mitigated:
                click.echo(f"GATE FAIL: Unmitigated Catastrophic hazard {h.hazard_id}", err=True)
                failed = True
            if fha_gates.get("fail_on_new_hazardous") and h.severity == "Hazardous" and not h.mitigated:
                click.echo(f"GATE FAIL: Unmitigated Hazardous finding {h.hazard_id}", err=True)
                failed = True

    fta_gates = gates.get("fta", {})
    if "fta" in results and fta_gates:
        for tree in results["fta"].fault_trees:
            if fta_gates.get("fail_on_single_point_failure") and tree.single_points_of_failure:
                click.echo(f"GATE FAIL: SPOFs in {tree.hazard_id}: {tree.single_points_of_failure}", err=True)
                failed = True
            min_order = fta_gates.get("min_cut_set_order")
            if min_order and tree.minimal_cut_sets:
                actual_min = min(len(cs) for cs in tree.minimal_cut_sets)
                if actual_min < min_order:
                    click.echo(f"GATE FAIL: Cut set order {actual_min} < {min_order} for {tree.hazard_id}", err=True)
                    failed = True

    lat_gates = gates.get("latency", {})
    if "latency" in results and lat_gates.get("fail_on_violation"):
        if results["latency"].violations:
            click.echo(f"GATE FAIL: {len(results['latency'].violations)} latency violations", err=True)
            failed = True

    rb_gates = gates.get("resource_budget", {})
    if "resource_budget" in results and rb_gates.get("fail_on_overallocation"):
        if results["resource_budget"].violations:
            click.echo(f"GATE FAIL: {len(results['resource_budget'].violations)} resource overallocations", err=True)
            failed = True

    return 1 if failed else 0
