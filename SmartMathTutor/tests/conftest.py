import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from database.database import Database          # noqa: E402
from engine.tutor_engine import TutorEngine      # noqa: E402
from ontology.ontology_queries import OntologyService  # noqa: E402


@pytest.fixture(scope="session")
def onto():
    return OntologyService()


@pytest.fixture()
def db():
    return Database(":memory:")


@pytest.fixture()
def engine(onto, db):
    return TutorEngine(onto, db, random.Random(42))


@pytest.fixture()
def learner(db):
    return db.get_or_create_learner("TestLearner")
