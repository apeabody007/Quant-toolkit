"""Loads a skill script by path.

The scripts are standalone files meant to be run directly, not an importable
package, and the directories they live in are not valid module names anyway
(`kelly-sizer` has a hyphen in it). Loading by path keeps the repo laid out
the way a Claude plugin expects while still letting the math be tested.
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load(relative_path: str):
    path = ROOT / relative_path
    name = f"skill_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    # Registered before it runs: @dataclass resolves annotations through
    # sys.modules, and a module missing from there fails on import.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
