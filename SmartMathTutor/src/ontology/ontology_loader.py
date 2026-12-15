"""Loads the SmartMath OWL ontology with Owlready2 into an isolated World."""
from __future__ import annotations

import shutil
from functools import lru_cache
from pathlib import Path

from owlready2 import World

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OWL = PROJECT_ROOT / "ontology" / "smartmath_ontology.owl"


class OntologyLoadError(RuntimeError):
    """Raised when the OWL file is missing or cannot be parsed."""


def load_ontology(path: Path | str = DEFAULT_OWL):
    """Return (world, ontology). A fresh World avoids cross-test contamination."""
    path = Path(path)
    if not path.exists():
        raise OntologyLoadError(f"Ontology file not found: {path}")
    world = World()
    try:
        onto = world.get_ontology(path.resolve().as_uri()).load()
    except Exception as exc:  # parsing errors from owlready2
        raise OntologyLoadError(f"Could not parse ontology: {exc}") from exc
    return world, onto


def java_available() -> bool:
    return shutil.which("java") is not None


@lru_cache(maxsize=4)
def cached_service(path: str = str(DEFAULT_OWL)):
    from ontology.ontology_queries import OntologyService
    return OntologyService(path)
