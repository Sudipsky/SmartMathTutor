# SmartMath ontology documentation

* File: `smartmath_ontology.owl` (OWL 2, RDF/XML) — IRI `http://www.semanticweb.org/smartmath/smartmath_ontology.owl`
* Generated reproducibly by `src/ontology/ontology_builder.py` (Owlready2); opens in Protégé 5.x.
* Validation evidence: `documentation/ontology_validation.txt` (HermiT: consistent).

## Classes (28)
Learner · MathematicsTopic ▸ LinearEquation ▸ {OneStepEquation, TwoStepEquation} · MathematicalConcept ▸ MathematicalOperation ▸
{Addition, Subtraction, Multiplication, Division} · Question ▸ QuestionTemplate · LearningResource ▸ {Explanation, Hint, WorkedExample} ·
Misconception ▸ {SignError, InverseOperationError, ArithmeticError, OperationOrderError, IncompleteSolutionError} · Assessment · LearningProgress.
Defined (inferred) classes: `MasteredProgress` (masteryScore ≥ 0.85), `StrugglingProgress` (masteryScore < 0.4), `RemediationQuestion`.

## Object properties (16)
hasTopic · containsQuestion · testsConcept · coversConcept · identifiesError · recommendsHint · hasExplanation · hasProgress ·
progressForTopic (functional) · requiresPractice · addressesMisconception (inverse isAddressedBy) · involvesOperation ·
hasInverseOperation (symmetric) · isPrerequisiteOf · commonMisconception.

## Data properties (13, all functional)
questionText · correctAnswer · difficultyLevel · explanationText · hintText · hintLevel · masteryScore · attemptCount ·
accuracyPercentage · equationPattern · ruleDescription · sequenceOrder · learnerAlias.

## Key restrictions
OneStepEquation ⊑ involvesOperation exactly 1 · TwoStepEquation ⊑ involvesOperation min 2 · Misconception ⊑ recommendsHint some Hint ⊓
hasExplanation some Explanation ⊓ requiresPractice some MathematicalConcept · Hint ⊑ hintLevel exactly 1 · Question ⊑ hasTopic some … ⊓ testsConcept some … ·
Learner ⊑ hasProgress only LearningProgress. Sibling classes are declared disjoint (AllDisjoint axioms).

## How the application uses it
| Ontology element | Used by |
|---|---|
| Misconception individuals (names = rule ids), `ruleDescription` | misconception_detector rule ids; Ontology Explorer |
| `hasExplanation` / `explanationText`, `recommendsHint` / `hintText` / `hintLevel` | feedback_generator, hint button |
| `requiresPractice` + `coversConcept` | adaptive_learning rule A4 (remedial topic choice) |
| `isPrerequisiteOf`, `sequenceOrder` | adaptive_learning rule A5 and dashboard recommendation |
| Topic explanations, patterns, misconception lists | Learning Modules page |
| Defined classes + HermiT | Ontology Explorer "Run HermiT reasoner" |
