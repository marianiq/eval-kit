"""Mécanique du cours : chaque module teste TON fichier exercices.py.

    uv run pytest course/01_trajectoire          # tes réponses
    uv run pytest course --solutions             # les solutions (vérifie le cours lui-même)
"""

import importlib.util
import sys
from pathlib import Path

import pytest

COURSE = Path(__file__).resolve().parent
sys.path.insert(0, str(COURSE))                      # pour `import salles`


def pytest_addoption(parser):
    parser.addoption("--solutions", action="store_true",
                     help="tester les solutions (course/solutions/) au lieu de exercices.py")


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f"course_{path.parent.name}_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def ex(request):
    """Le module à tester : ton exercices.py, ou la solution avec --solutions."""
    folder = Path(str(request.fspath)).parent
    if request.config.getoption("--solutions"):
        return _load(COURSE / "solutions" / f"{folder.name}.py")
    return _load(folder / "exercices.py")
