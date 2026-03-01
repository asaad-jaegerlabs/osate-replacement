"""Load SysML v2 models via SySide Automator with Safety library included."""

from __future__ import annotations

import pathlib

import syside

_SAFETY_LIBRARY = pathlib.Path(__file__).parent.parent / "safety_library" / "Safety.sysml"


def load_safety_model(
    *model_paths: str | pathlib.Path,
) -> syside.Model:
    """Load SysML v2 model files with the Safety metadata library auto-included.

    Args:
        model_paths: Paths to .sysml files or directories containing them.

    Returns:
        Parsed SySide Model object.

    Raises:
        FileNotFoundError: If a model path doesn't exist.
        RuntimeError: If the model has parse errors.
    """
    paths: list[pathlib.Path] = []

    for p in model_paths:
        p = pathlib.Path(p)
        if not p.exists():
            raise FileNotFoundError(f"Model path not found: {p}")
        if p.is_dir():
            paths.extend(p.glob("**/*.sysml"))
        else:
            paths.append(p)

    # Always include the Safety metadata library
    if _SAFETY_LIBRARY.exists() and _SAFETY_LIBRARY not in paths:
        paths.insert(0, _SAFETY_LIBRARY)

    model, diagnostics = syside.load_model(paths)

    if diagnostics.contains_errors():
        errors = [str(d) for d in diagnostics if d.severity == "error"]
        raise RuntimeError(f"Model has parse errors: {'; '.join(errors)}")

    return model
