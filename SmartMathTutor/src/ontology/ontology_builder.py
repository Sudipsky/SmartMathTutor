"""Builds the SmartMath Tutor OWL 2 ontology (smartmath_ontology.owl).

The ontology is authored programmatically with Owlready2 so that every class,
property, restriction and individual is reproducible and version-controlled.
The output is standard RDF/XML OWL 2 and opens directly in Protégé 5.x.

Run from the project root:
    python src/ontology/ontology_builder.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from owlready2 import (
    AllDisjoint, ConstrainedDatatype, DataProperty, FunctionalProperty,
    ObjectProperty, SymmetricProperty, Thing, World,
)

ONTO_IRI = "http://www.semanticweb.org/smartmath/smartmath_ontology.owl"
DEFAULT_PATH = Path(__file__).resolve().parents[2] / "ontology" / "smartmath_ontology.owl"


def build_ontology(output_path: Path = DEFAULT_PATH) -> Path:
    world = World()
    onto = world.get_ontology(ONTO_IRI)

    with onto:
        # ------------------------------------------------------------------
        # CLASS HIERARCHY
        # ------------------------------------------------------------------
        class Learner(Thing): pass
        class MathematicsTopic(Thing): pass
        class LinearEquation(MathematicsTopic): pass
        class OneStepEquation(LinearEquation): pass
        class TwoStepEquation(LinearEquation): pass
        class MathematicalConcept(Thing): pass
        class MathematicalOperation(MathematicalConcept): pass
        class Addition(MathematicalOperation): pass
        class Subtraction(MathematicalOperation): pass
        class Multiplication(MathematicalOperation): pass
        class Division(MathematicalOperation): pass
        class Question(Thing): pass
        class QuestionTemplate(Question): pass
        class LearningResource(Thing): pass
        class Explanation(LearningResource): pass
        class Hint(LearningResource): pass
        class WorkedExample(LearningResource): pass
        class Misconception(Thing): pass
        class SignError(Misconception): pass
        class InverseOperationError(Misconception): pass
        class ArithmeticError(Misconception): pass
        class OperationOrderError(Misconception): pass
        class IncompleteSolutionError(Misconception): pass
        class Assessment(Thing): pass
        class LearningProgress(Thing): pass

        # ------------------------------------------------------------------
        # OBJECT PROPERTIES
        # ------------------------------------------------------------------
        class hasTopic(ObjectProperty):
            domain = [Question | LearningResource]
            range = [MathematicsTopic]
        class containsQuestion(ObjectProperty):
            domain = [Assessment]
            range = [Question]
        class testsConcept(ObjectProperty):
            domain = [Question]
            range = [MathematicalConcept]
        class coversConcept(ObjectProperty):
            domain = [MathematicsTopic]
            range = [MathematicalConcept]
        class identifiesError(ObjectProperty):
            domain = [Assessment]
            range = [Misconception]
        class recommendsHint(ObjectProperty):
            domain = [Misconception | MathematicsTopic]
            range = [Hint]
        class hasExplanation(ObjectProperty):
            domain = [Misconception | MathematicsTopic | Question]
            range = [Explanation]
        class hasProgress(ObjectProperty):
            domain = [Learner]
            range = [LearningProgress]
        class progressForTopic(ObjectProperty, FunctionalProperty):
            domain = [LearningProgress]
            range = [MathematicsTopic]
        class requiresPractice(ObjectProperty):
            domain = [Misconception]
            range = [MathematicalConcept]
        class addressesMisconception(ObjectProperty):
            domain = [LearningResource]
            range = [Misconception]
        class isAddressedBy(ObjectProperty):
            inverse_property = addressesMisconception
        class involvesOperation(ObjectProperty):
            domain = [LinearEquation]
            range = [MathematicalOperation]
        class hasInverseOperation(ObjectProperty, SymmetricProperty):
            domain = [MathematicalOperation]
            range = [MathematicalOperation]
        class isPrerequisiteOf(ObjectProperty):
            domain = [MathematicsTopic]
            range = [MathematicsTopic]
        class commonMisconception(ObjectProperty):
            domain = [MathematicsTopic]
            range = [Misconception]

        # ------------------------------------------------------------------
        # DATA PROPERTIES
        # ------------------------------------------------------------------
        class questionText(DataProperty, FunctionalProperty):
            domain = [Question]; range = [str]
        class correctAnswer(DataProperty, FunctionalProperty):
            domain = [Question]; range = [float]
        class difficultyLevel(DataProperty, FunctionalProperty):
            domain = [Question | MathematicsTopic]; range = [int]
        class explanationText(DataProperty, FunctionalProperty):
            domain = [Explanation]; range = [str]
        class hintText(DataProperty, FunctionalProperty):
            domain = [Hint]; range = [str]
        class hintLevel(DataProperty, FunctionalProperty):
            domain = [Hint]; range = [int]
        class masteryScore(DataProperty, FunctionalProperty):
            domain = [LearningProgress]; range = [float]
        class attemptCount(DataProperty, FunctionalProperty):
            domain = [LearningProgress]; range = [int]
        class accuracyPercentage(DataProperty, FunctionalProperty):
            domain = [LearningProgress]; range = [float]
        class equationPattern(DataProperty, FunctionalProperty):
            domain = [QuestionTemplate | MathematicsTopic]; range = [str]
        class ruleDescription(DataProperty, FunctionalProperty):
            domain = [Misconception]; range = [str]
        class sequenceOrder(DataProperty, FunctionalProperty):
            domain = [MathematicsTopic]; range = [int]
        class learnerAlias(DataProperty, FunctionalProperty):
            domain = [Learner]; range = [str]

        # ------------------------------------------------------------------
        # RESTRICTIONS AND AXIOMS
        # ------------------------------------------------------------------
        OneStepEquation.is_a.append(involvesOperation.exactly(1, MathematicalOperation))
        TwoStepEquation.is_a.append(involvesOperation.min(2, MathematicalOperation))
        LinearEquation.is_a.append(commonMisconception.some(Misconception))
        Misconception.is_a.append(recommendsHint.some(Hint))
        Misconception.is_a.append(hasExplanation.some(Explanation))
        Misconception.is_a.append(requiresPractice.some(MathematicalConcept))
        Hint.is_a.append(hintLevel.exactly(1, int))
        Question.is_a.append(hasTopic.some(MathematicsTopic))
        Question.is_a.append(testsConcept.some(MathematicalConcept))
        Learner.is_a.append(hasProgress.only(LearningProgress))
        LearningProgress.is_a.append(progressForTopic.exactly(1, MathematicsTopic))

        class MasteredProgress(LearningProgress):
            equivalent_to = [LearningProgress & masteryScore.some(
                ConstrainedDatatype(float, min_inclusive=0.85))]
        class StrugglingProgress(LearningProgress):
            equivalent_to = [LearningProgress & masteryScore.some(
                ConstrainedDatatype(float, max_exclusive=0.4))]
        class RemediationQuestion(Question):
            equivalent_to = [Question & testsConcept.some(MathematicalConcept)
                             & hasTopic.some(OneStepEquation)]

        AllDisjoint([Addition, Subtraction, Multiplication, Division])
        AllDisjoint([SignError, InverseOperationError, ArithmeticError,
                     OperationOrderError, IncompleteSolutionError])
        AllDisjoint([OneStepEquation, TwoStepEquation])
        AllDisjoint([MasteredProgress, StrugglingProgress])
        AllDisjoint([Learner, MathematicsTopic, MathematicalConcept, Question,
                     LearningResource, Misconception, Assessment, LearningProgress])
        AllDisjoint([Explanation, Hint, WorkedExample])

        # ------------------------------------------------------------------
        # INDIVIDUALS — operations and concepts
        # ------------------------------------------------------------------
        add_op = Addition("AdditionOperation", label=["addition"])
        sub_op = Subtraction("SubtractionOperation", label=["subtraction"])
        mul_op = Multiplication("MultiplicationOperation", label=["multiplication"])
        div_op = Division("DivisionOperation", label=["division"])
        add_op.hasInverseOperation = [sub_op]
        mul_op.hasInverseOperation = [div_op]

        c_inverse = MathematicalConcept("InverseOperations", label=["Inverse operations"])
        c_negative = MathematicalConcept("NegativeNumbers", label=["Negative numbers"])
        c_balance = MathematicalConcept("EquationBalancing", label=["Balancing an equation"])
        c_order = MathematicalConcept("OrderOfSolvingSteps", label=["Order of solving steps"])
        c_fluency = MathematicalConcept("ArithmeticFluency", label=["Arithmetic fluency"])
        c_isolation = MathematicalConcept("VariableIsolation", label=["Isolating the variable"])

        # ------------------------------------------------------------------
        # Misconceptions (each linked to hints, explanation and practice)
        # ------------------------------------------------------------------
        misc_specs = [
            (SignError, "NegativeSignFlip", "Sign error",
             "The answer has the correct size but the wrong sign (+/-).",
             "Student answer equals the negative of the correct solution, or the "
             "constant was moved across the equals sign without changing its sign.",
             "A sign error happens when the size of a number is right but its sign is "
             "wrong. When a term moves to the other side of the equation it is really "
             "being removed by the inverse operation, so +3 becomes -3 on the other side. "
             "Check signs at every step and substitute your answer back to verify it.",
             [c_negative, c_balance],
             ["Look carefully at the sign of your answer. Is the solution positive or negative?",
              "When you subtract or add the constant on both sides, keep track of negatives: "
              "subtracting a negative is the same as adding.",
              "Substitute your answer into the original equation. If the two sides differ only "
              "by sign, flip the sign of your answer."]),
            (InverseOperationError, "WrongInverseOperation", "Inverse operation error",
             "The same operation was applied instead of its inverse.",
             "Student answer equals the result of applying the operation shown in the "
             "equation (e.g. adding when the equation adds) rather than its inverse.",
             "To undo an operation you must apply its inverse to both sides: addition is "
             "undone by subtraction and multiplication is undone by division. Applying the "
             "same operation again moves the variable further away from being isolated.",
             [c_inverse, c_balance],
             ["What operation is being done to x? What undoes it?",
              "Addition is undone by subtraction; multiplication is undone by division. "
              "Apply the inverse to BOTH sides.",
              "Write the inverse operation explicitly, e.g. 'subtract 4 from both sides', "
              "then simplify each side."]),
            (OperationOrderError, "ReversedSolvingOrder", "Operation order error",
             "In a two-step equation the coefficient was divided out before the constant was removed.",
             "Student answer equals c/a - b (or the equivalent) for ax + b = c, i.e. the "
             "division was applied only to one term before removing the constant.",
             "Solve two-step equations by undoing operations in reverse order: first remove "
             "the constant term by adding or subtracting, then remove the coefficient by "
             "dividing or multiplying. Dividing first is only valid if every term is divided.",
             [c_order, c_isolation],
             ["Which operation is 'closest' to x, and which is furthest away?",
              "Undo the addition/subtraction first, then undo the multiplication/division.",
              "For ax + b = c: subtract b from both sides to get ax = c - b, then divide by a."]),
            (IncompleteSolutionError, "IncompleteIsolation", "Incomplete solution",
             "Only the first step was carried out; x is not yet isolated.",
             "Student answer equals the intermediate value after the first inverse "
             "operation (e.g. c - b for ax + b = c).",
             "The answer is an intermediate result. After the first step the equation still "
             "contains a coefficient attached to x. Keep applying inverse operations until "
             "x stands alone on one side.",
             [c_isolation, c_order],
             ["Is x completely on its own yet?",
              "You have finished step one. What is still attached to x?",
              "Divide (or multiply) both sides by the coefficient to finish isolating x."]),
            (ArithmeticError, "CalculationSlip", "Arithmetic error",
             "The method looks right but a calculation slip produced a nearby wrong value.",
             "Student answer is within 2 of the correct solution and matches no "
             "conceptual misconception pattern.",
             "Your method may be correct, but a calculation went wrong. Recheck each "
             "addition, subtraction, multiplication or division separately.",
             [c_fluency],
             ["Your answer is close. Recheck your arithmetic one step at a time.",
              "Write out each intermediate value and recompute it.",
              "Substitute your answer back into the equation to locate the slip."]),
        ]
        misconceptions = {}
        for cls, name, label, comment, rule, expl, concepts, hints in misc_specs:
            m = cls(name, label=[label], comment=[comment])
            m.ruleDescription = rule
            e = Explanation(f"Explanation_{name}", label=[f"Explanation: {label}"])
            e.explanationText = expl
            e.addressesMisconception = [m]
            m.hasExplanation = [e]
            m.requiresPractice = concepts
            hint_objs = []
            for level, text in enumerate(hints, start=1):
                h = Hint(f"Hint_{name}_{level}")
                h.hintText = text
                h.hintLevel = level
                h.addressesMisconception = [m]
                hint_objs.append(h)
            m.recommendsHint = hint_objs
            misconceptions[name] = m

        # ------------------------------------------------------------------
        # Topics (learning modules)
        # ------------------------------------------------------------------
        topic_specs = [
            ("OneStepAddition", OneStepEquation, "One-step: addition", "x + b = c", 1,
             [add_op], [c_inverse, c_balance, c_negative],
             "In x + b = c, b is added to x. Undo it by subtracting b from both sides so the "
             "equation stays balanced: x = c - b.",
             ["What number is added to x?", "Subtract that number from both sides."],
             ["NegativeSignFlip", "WrongInverseOperation", "CalculationSlip"]),
            ("OneStepSubtraction", OneStepEquation, "One-step: subtraction", "x - b = c", 2,
             [sub_op], [c_inverse, c_balance, c_negative],
             "In x - b = c, b is subtracted from x. Undo it by adding b to both sides: x = c + b.",
             ["What number is subtracted from x?", "Add that number to both sides."],
             ["NegativeSignFlip", "WrongInverseOperation", "CalculationSlip"]),
            ("OneStepMultiplication", OneStepEquation, "One-step: multiplication", "ax = c", 3,
             [mul_op], [c_inverse, c_balance, c_negative],
             "In ax = c, x is multiplied by a. Undo it by dividing both sides by a: x = c / a.",
             ["What is x multiplied by?", "Divide both sides by the coefficient of x."],
             ["NegativeSignFlip", "WrongInverseOperation", "CalculationSlip"]),
            ("OneStepDivision", OneStepEquation, "One-step: division", "x / a = c", 4,
             [div_op], [c_inverse, c_balance, c_negative],
             "In x / a = c, x is divided by a. Undo it by multiplying both sides by a: x = a * c.",
             ["What is x divided by?", "Multiply both sides by that number."],
             ["NegativeSignFlip", "WrongInverseOperation", "CalculationSlip"]),
            ("TwoStepMultiplyAdd", TwoStepEquation, "Two-step: ax + b = c", "ax + b = c", 5,
             [mul_op, add_op], [c_order, c_inverse, c_isolation, c_negative],
             "In ax + b = c, x is first multiplied by a and then b is added. Undo in reverse "
             "order: subtract b from both sides, then divide both sides by a.",
             ["Remove the constant term first.", "Then divide by the coefficient."],
             ["ReversedSolvingOrder", "IncompleteIsolation", "WrongInverseOperation",
              "NegativeSignFlip", "CalculationSlip"]),
            ("TwoStepMultiplySubtract", TwoStepEquation, "Two-step: ax - b = c", "ax - b = c", 6,
             [mul_op, sub_op], [c_order, c_inverse, c_isolation, c_negative],
             "In ax - b = c, undo the subtraction first by adding b to both sides, then divide "
             "both sides by a.",
             ["Add the constant to both sides first.", "Then divide by the coefficient."],
             ["ReversedSolvingOrder", "IncompleteIsolation", "WrongInverseOperation",
              "NegativeSignFlip", "CalculationSlip"]),
            ("TwoStepDivideAdd", TwoStepEquation, "Two-step: x/a + b = c", "x / a + b = c", 7,
             [div_op, add_op], [c_order, c_inverse, c_isolation, c_negative],
             "In x/a + b = c, subtract b from both sides first, then multiply both sides by a.",
             ["Remove the constant term first.", "Then multiply by the divisor."],
             ["ReversedSolvingOrder", "IncompleteIsolation", "WrongInverseOperation",
              "NegativeSignFlip", "CalculationSlip"]),
        ]
        topics = {}
        for (name, cls, label, pattern, order, ops, concepts, expl, hints, miscs) in topic_specs:
            t = cls(name, label=[label])
            t.equationPattern = pattern
            t.sequenceOrder = order
            t.involvesOperation = ops
            t.coversConcept = concepts
            t.commonMisconception = [misconceptions[m] for m in miscs]
            e = Explanation(f"Explanation_{name}", label=[f"Concept explanation: {label}"])
            e.explanationText = expl
            e.hasTopic = [t]
            t.hasExplanation = [e]
            topic_hints = []
            for level, text in enumerate(hints, start=1):
                h = Hint(f"Hint_{name}_{level}")
                h.hintText = text
                h.hintLevel = level
                h.hasTopic = [t]
                topic_hints.append(h)
            t.recommendsHint = topic_hints
            qt = QuestionTemplate(f"Template_{name}", label=[f"Template {pattern}"])
            qt.equationPattern = pattern
            qt.hasTopic = [t]
            qt.testsConcept = concepts[:2]
            topics[name] = t

        # prerequisite chain
        chain = ["OneStepAddition", "OneStepSubtraction", "OneStepMultiplication",
                 "OneStepDivision", "TwoStepMultiplyAdd", "TwoStepMultiplySubtract",
                 "TwoStepDivideAdd"]
        for a, b in zip(chain, chain[1:]):
            topics[a].isPrerequisiteOf.append(topics[b])
        topics["OneStepMultiplication"].isPrerequisiteOf.append(topics["TwoStepMultiplyAdd"])
        topics["OneStepDivision"].isPrerequisiteOf.append(topics["TwoStepDivideAdd"])

        # ------------------------------------------------------------------
        # Seed questions (diagnostic assessment)
        # ------------------------------------------------------------------
        seeds = [
            ("Q01", "x + 7 = 12", 5, 1, "OneStepAddition", [c_inverse]),
            ("Q02", "x - 4 = -9", -5, 2, "OneStepSubtraction", [c_inverse, c_negative]),
            ("Q03", "6x = 42", 7, 1, "OneStepMultiplication", [c_inverse]),
            ("Q04", "x / 3 = -4", -12, 2, "OneStepDivision", [c_inverse, c_negative]),
            ("Q05", "3x + 5 = 20", 5, 1, "TwoStepMultiplyAdd", [c_order, c_inverse]),
            ("Q06", "4x - 7 = 9", 4, 2, "TwoStepMultiplySubtract", [c_order, c_inverse]),
            ("Q07", "x / 2 + 3 = -1", -8, 3, "TwoStepDivideAdd", [c_order, c_negative]),
            ("Q08", "-5x + 2 = 17", -3, 3, "TwoStepMultiplyAdd", [c_negative, c_order]),
        ]
        diag = Assessment("DiagnosticAssessment", label=["Diagnostic assessment"])
        for qid, text, ans, diff, topic, concepts in seeds:
            q = Question(qid)
            q.questionText = text
            q.correctAnswer = float(ans)
            q.difficultyLevel = diff
            q.hasTopic = [topics[topic]]
            q.testsConcept = concepts
            diag.containsQuestion.append(q)
        diag.identifiesError = list(misconceptions.values())

        # worked example resource
        we = WorkedExample("WorkedExample_TwoStep", label=["Worked example: 3x + 5 = 20"])
        we.hasTopic = [topics["TwoStepMultiplyAdd"]]
        we.addressesMisconception = [misconceptions["ReversedSolvingOrder"]]

        # ------------------------------------------------------------------
        # Demonstration learner (pseudonymous) with progress records.
        # These allow the reasoner to classify Mastered/Struggling progress.
        # ------------------------------------------------------------------
        demo = Learner("DemoLearner", label=["Pseudonymous demonstration learner"])
        demo.learnerAlias = "Learner-001"
        for topic, score, attempts, acc in [("OneStepAddition", 0.93, 12, 91.7),
                                            ("OneStepMultiplication", 0.62, 9, 66.7),
                                            ("TwoStepMultiplyAdd", 0.27, 7, 28.6)]:
            lp = LearningProgress(f"Progress_Demo_{topic}")
            lp.masteryScore = score
            lp.attemptCount = attempts
            lp.accuracyPercentage = acc
            lp.progressForTopic = topics[topic]
            demo.hasProgress.append(lp)

        onto.metadata.comment.append(
            "SmartMath Tutor ontology: one-variable linear equations, misconceptions, "
            "hints, explanations and learner progress. Authored with Owlready2; "
            "Protégé-compatible OWL 2 (RDF/XML).")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    onto.save(file=str(output_path), format="rdfxml")
    return output_path


if __name__ == "__main__":
    out = build_ontology(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH)
    print(f"Ontology written to {out}")
