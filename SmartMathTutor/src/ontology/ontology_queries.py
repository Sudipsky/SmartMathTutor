"""High-level query API over the SmartMath ontology.

Every piece of pedagogical knowledge the tutor shows (topic explanations,
misconception descriptions, rule descriptions, graded hints, practice
concepts, prerequisites) is retrieved from the OWL ontology through this
class; nothing pedagogical is hard-coded in the user interface.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from owlready2 import ThingClass, sync_reasoner

from ontology.ontology_loader import DEFAULT_OWL, java_available, load_ontology


def _first(values, default=None):
    if isinstance(values, list):
        return values[0] if values else default
    return values if values is not None else default


def _label(entity) -> str:
    return _first(list(entity.label), entity.name)


class OntologyService:
    def __init__(self, path: Path | str = DEFAULT_OWL):
        self.path = Path(path)
        self.world, self.onto = load_ontology(self.path)

    # ---------------------------------------------------------- structure
    def class_names(self) -> list[str]:
        return sorted(c.name for c in self.onto.classes())

    def class_hierarchy(self) -> list[tuple[str, str]]:
        pairs = []
        for c in self.onto.classes():
            for parent in c.is_a:
                if isinstance(parent, ThingClass):
                    pairs.append((c.name, parent.name))
        return sorted(pairs)

    def object_property_names(self) -> list[str]:
        return sorted(p.name for p in self.onto.object_properties())

    def data_property_names(self) -> list[str]:
        return sorted(p.name for p in self.onto.data_properties())

    def stats(self) -> dict[str, int]:
        return {
            "classes": len(list(self.onto.classes())),
            "object_properties": len(list(self.onto.object_properties())),
            "data_properties": len(list(self.onto.data_properties())),
            "individuals": len(list(self.onto.individuals())),
        }

    def subclasses_of(self, class_name: str) -> list[str]:
        cls = self.onto[class_name]
        if cls is None:
            raise KeyError(class_name)
        return sorted(c.name for c in cls.descendants() if c is not cls)

    # ---------------------------------------------------------- topics
    def _topic_dict(self, t) -> dict[str, Any]:
        expl = _first(t.hasExplanation)
        kind = "TwoStepEquation" if self.onto.TwoStepEquation in t.is_a else "OneStepEquation"
        return {
            "id": t.name,
            "label": _label(t),
            "kind": kind,
            "pattern": t.equationPattern,
            "order": t.sequenceOrder,
            "operations": [_label(o) for o in t.involvesOperation],
            "concepts": [c.name for c in t.coversConcept],
            "concept_labels": [_label(c) for c in t.coversConcept],
            "explanation": expl.explanationText if expl else "",
            "prerequisite_of": [x.name for x in t.isPrerequisiteOf],
            "misconceptions": [m.name for m in t.commonMisconception],
            "hints": [h.hintText for h in sorted(t.recommendsHint, key=lambda h: h.hintLevel)],
        }

    def get_topics(self) -> list[dict[str, Any]]:
        topics = list(self.onto.LinearEquation.instances())
        return sorted((self._topic_dict(t) for t in topics), key=lambda d: d["order"])

    def get_topic(self, topic_id: str) -> dict[str, Any]:
        t = self.onto[topic_id]
        if t is None or not isinstance(t, self.onto.LinearEquation):
            raise KeyError(f"Unknown topic: {topic_id}")
        return self._topic_dict(t)

    def prerequisites_of(self, topic_id: str) -> list[str]:
        return sorted(t.name for t in self.onto.LinearEquation.instances()
                      if self.onto[topic_id] in t.isPrerequisiteOf)

    def topics_covering(self, concept_id: str) -> list[str]:
        c = self.onto[concept_id]
        return [t["id"] for t in self.get_topics() if c is not None and concept_id in t["concepts"]]

    # ---------------------------------------------------------- misconceptions
    def get_misconception(self, misc_id: str) -> dict[str, Any]:
        m = self.onto[misc_id]
        if m is None or not isinstance(m, self.onto.Misconception):
            raise KeyError(f"Unknown misconception: {misc_id}")
        expl = _first(m.hasExplanation)
        cls = next(c for c in m.is_a if isinstance(c, ThingClass))
        hints = sorted(m.recommendsHint, key=lambda h: h.hintLevel)
        return {
            "id": m.name,
            "label": _label(m),
            "category": cls.name,
            "description": _first(list(m.comment), ""),
            "rule": m.ruleDescription,
            "explanation": expl.explanationText if expl else "",
            "hints": [h.hintText for h in hints],
            "requires_practice": [c.name for c in m.requiresPractice],
            "requires_practice_labels": [_label(c) for c in m.requiresPractice],
        }

    def list_misconceptions(self) -> list[dict[str, Any]]:
        return [self.get_misconception(m.name) for m in self.onto.Misconception.instances()]

    def get_hint(self, misc_or_topic: str, level: int) -> str:
        e = self.onto[misc_or_topic]
        if e is None:
            raise KeyError(misc_or_topic)
        hints = sorted(e.recommendsHint, key=lambda h: h.hintLevel)
        if not hints:
            return ""
        level = max(1, min(level, len(hints)))
        return hints[level - 1].hintText

    # ---------------------------------------------------------- questions
    def seed_questions(self) -> list[dict[str, Any]]:
        return [{
            "id": q.name, "text": q.questionText, "answer": q.correctAnswer,
            "difficulty": q.difficultyLevel, "topic": _first(q.hasTopic).name,
            "concepts": [c.name for c in q.testsConcept],
        } for q in self.onto.Question.instances() if q.questionText]

    # ---------------------------------------------------------- reasoning
    def run_reasoner(self) -> dict[str, Any]:
        """Run HermiT (bundled with Owlready2; requires Java) and report inferences."""
        if not java_available():
            return {"ran": False, "reason": "Java runtime not found; HermiT requires Java."}
        with self.onto:
            sync_reasoner(self.world, infer_property_values=True, debug=0)
        inconsistent = [c.name for c in self.world.inconsistent_classes()]
        progress = [{
            "individual": p.name, "mastery": p.masteryScore,
            "inferred_types": [c.name for c in p.is_a if isinstance(c, ThingClass)],
        } for p in self.onto.LearningProgress.instances()]
        remediation = sorted(q.name for q in self.onto.RemediationQuestion.instances())
        return {"ran": True, "consistent": not inconsistent, "inconsistent_classes": inconsistent,
                "progress_classification": progress, "remediation_questions": remediation}
