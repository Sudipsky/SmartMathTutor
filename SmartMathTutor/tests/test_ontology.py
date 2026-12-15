import pytest
from ontology.ontology_loader import OntologyLoadError, java_available, load_ontology
from ontology.ontology_queries import OntologyService

REQUIRED_CLASSES = ["Learner", "MathematicsTopic", "LinearEquation", "OneStepEquation", "TwoStepEquation",
                    "MathematicalOperation", "Addition", "Subtraction", "Multiplication", "Division",
                    "Question", "LearningResource", "Explanation", "Hint", "Misconception", "SignError",
                    "InverseOperationError", "ArithmeticError", "Assessment", "LearningProgress"]
REQUIRED_OBJ = ["hasTopic", "containsQuestion", "testsConcept", "identifiesError", "recommendsHint",
                "hasExplanation", "hasProgress", "requiresPractice", "addressesMisconception"]
REQUIRED_DATA = ["questionText", "correctAnswer", "difficultyLevel", "explanationText", "hintText",
                 "masteryScore", "attemptCount", "accuracyPercentage"]


def test_ontology_loads(onto):
    assert onto.stats()["classes"] >= 25


def test_missing_file_raises():
    with pytest.raises(OntologyLoadError):
        load_ontology("does/not/exist.owl")


def test_corrupt_file_raises(tmp_path):
    bad = tmp_path / "bad.owl"
    bad.write_text("this is not rdf/xml")
    with pytest.raises(OntologyLoadError):
        load_ontology(bad)


@pytest.mark.parametrize("name", REQUIRED_CLASSES)
def test_required_classes_present(onto, name):
    assert name in onto.class_names()


@pytest.mark.parametrize("name", REQUIRED_OBJ)
def test_required_object_properties(onto, name):
    assert name in onto.object_property_names()


@pytest.mark.parametrize("name", REQUIRED_DATA)
def test_required_data_properties(onto, name):
    assert name in onto.data_property_names()


def test_class_hierarchy(onto):
    assert "OneStepEquation" in onto.subclasses_of("LinearEquation")
    assert {"SignError", "InverseOperationError", "ArithmeticError"} <= set(onto.subclasses_of("Misconception"))
    assert {"Addition", "Subtraction", "Multiplication", "Division"} <= set(onto.subclasses_of("MathematicalOperation"))


def test_unknown_class_raises(onto):
    with pytest.raises(KeyError):
        onto.subclasses_of("Nope")


def test_topics_ordered_and_complete(onto):
    topics = onto.get_topics()
    assert len(topics) == 7
    assert [t["order"] for t in topics] == sorted(t["order"] for t in topics)
    assert all(t["explanation"] and t["hints"] for t in topics)


def test_topic_kinds(onto):
    assert onto.get_topic("OneStepAddition")["kind"] == "OneStepEquation"
    assert onto.get_topic("TwoStepMultiplyAdd")["kind"] == "TwoStepEquation"
    with pytest.raises(KeyError):
        onto.get_topic("SignError")


def test_misconception_knowledge(onto):
    m = onto.get_misconception("NegativeSignFlip")
    assert m["category"] == "SignError"
    assert len(m["hints"]) == 3 and m["explanation"] and m["rule"]
    assert "NegativeNumbers" in m["requires_practice"]


def test_every_misconception_complete(onto):
    for m in onto.list_misconceptions():
        assert len(m["hints"]) == 3 and m["explanation"] and m["requires_practice"]


def test_hint_levels_progress_and_clamp(onto):
    h1, h3 = onto.get_hint("WrongInverseOperation", 1), onto.get_hint("WrongInverseOperation", 3)
    assert h1 != h3
    assert onto.get_hint("WrongInverseOperation", 99) == h3
    assert onto.get_hint("WrongInverseOperation", 0) == h1


def test_prerequisites_and_concepts(onto):
    assert onto.prerequisites_of("OneStepSubtraction") == ["OneStepAddition"]
    assert "OneStepAddition" in onto.topics_covering("NegativeNumbers")
    assert "TwoStepMultiplyAdd" in onto.topics_covering("OrderOfSolvingSteps")
    assert "OneStepAddition" not in onto.topics_covering("OrderOfSolvingSteps")


def test_seed_questions(onto):
    q = {x["id"]: x for x in onto.seed_questions()}
    assert q["Q01"]["text"] == "x + 7 = 12" and q["Q01"]["answer"] == 5.0
    assert q["Q05"]["topic"] == "TwoStepMultiplyAdd"


@pytest.mark.skipif(not java_available(), reason="HermiT needs Java")
def test_hermit_consistency_and_classification():
    svc = OntologyService()
    out = svc.run_reasoner()
    assert out["ran"] and out["consistent"]
    types = {p["individual"]: p["inferred_types"] for p in out["progress_classification"]}
    assert "MasteredProgress" in types["Progress_Demo_OneStepAddition"]
    assert "StrugglingProgress" in types["Progress_Demo_TwoStepMultiplyAdd"]
    assert "MasteredProgress" not in types["Progress_Demo_OneStepMultiplication"]
    assert "StrugglingProgress" not in types["Progress_Demo_OneStepMultiplication"]


def test_editing_ontology_changes_tutor_feedback(tmp_path):
    """Integration: the OWL file (not code) is the source of hints -> edit it and the tutor's feedback changes."""
    import shutil
    from engine.equation import LinearEquation
    from engine.tutor_engine import TutorEngine
    from database.database import Database
    from ontology.ontology_loader import DEFAULT_OWL, load_ontology
    copy = tmp_path / "edited.owl"
    shutil.copy(DEFAULT_OWL, copy)
    world, onto = load_ontology(copy)
    new_text = "EDITED IN ONTOLOGY: check the sign of your answer."
    onto.Hint_NegativeSignFlip_1.hintText = new_text
    onto.save(file=str(copy), format="rdfxml")
    svc = OntologyService(copy)
    eng = TutorEngine(svc, Database(":memory:"))
    lid = eng.db.get_or_create_learner("t")
    eq = LinearEquation("add", 1, 7, 12, "OneStepAddition")
    r = eng.submit(lid, eq, "-5")                       # sign error
    assert r.diagnosis.misconception == "NegativeSignFlip" and r.feedback.hint == new_text
