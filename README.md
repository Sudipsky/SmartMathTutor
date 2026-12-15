# SmartMath Tutor

**An Ontology-Based Intelligent Tutoring System for Adaptive Learning and Misconception Detection in Linear Equation Solving**

A local, rule-based ITS for one-step and two-step linear equations. Pedagogical knowledge (explanations, graded hints,
misconception rules, practice concepts, prerequisites) lives in an OWL 2 ontology (`ontology/smartmath_ontology.owl`) that
the Python application loads and queries with Owlready2. No paid APIs, no generative AI, no internet needed at run time.

## Requirements
* Windows 10/11 (macOS/Linux also work), **Python 3.11+** (developed and tested on 3.12; pandas 3 requires 3.11+)
* *Optional:* Java 11+ on PATH, only for the "Run HermiT reasoner" button and one test (skipped automatically if Java is absent)

## Install and run (Windows, PowerShell or Command Prompt)
Open a terminal **in the project root folder** (the folder containing `requirements.txt`) and run:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run src/app.py
```
The app opens at http://localhost:8501. (PowerShell: if activation is blocked, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.)

## Run the automated tests
```
python -m pytest tests -v
```
Expected: `182 passed` (181 passed + 1 skipped if Java is not installed).

## Open the ontology in Protégé
1. Install Protégé 5.x (https://protege.stanford.edu/).
2. *File → Open…* → select `ontology/smartmath_ontology.owl`.
3. Explore **Entities** (classes, object/data properties, individuals) and **Window → Views → Ontology views → Class hierarchy (inferred)**.
4. *Reasoner → HermiT → Start reasoner* to reproduce the consistency check and the inferred `MasteredProgress` / `StrugglingProgress` classification.
5. Edits you save from Protégé (RDF/XML) are picked up by the app on restart.

## Using the app
Enter a pseudonym in the sidebar. **Dashboard** (mastery + recommendation) → **Learning Modules** (ontology-sourced explanations)
→ **Practice** (answer, hint, "Why this feedback?") → **Progress & Analytics** → **Ontology Explorer** → **About & Ethics** (data deletion).

Optional demo data (synthetic, clearly not real learner data): `python scripts/seed_demo_data.py` then launch with
`set SMARTMATH_DB=data\demo_learner.db` (PowerShell: `$env:SMARTMATH_DB="data\demo_learner.db"`) and the name "Demo Student".

## Project layout
```
src/app.py                      Streamlit UI
src/ontology/                   ontology_builder.py (generates OWL), ontology_loader.py, ontology_queries.py
src/engine/                     equation.py, misconception_detector.py, adaptive_learning.py, feedback_generator.py, tutor_engine.py
src/database/database.py        SQLite persistence
src/utils/math_parser.py        safe answer parser (no eval)
ontology/                       smartmath_ontology.owl, ontology_documentation.md
tests/                          pytest suite (182 tests)
scripts/                        seed data, screenshots, diagrams, ontology validation
documentation/                  figures, pytest_results.txt, ontology_validation.txt
screenshots/                    real application screenshots
FINAL_PROJECT_AUDIT.md          requirement matrix, results, limitations
```
Regenerate the OWL file: `python src/ontology/ontology_builder.py`.

## AI approach (what it is and is not)
Symbolic rule-based reasoning (bug-rule library + production rules) over an OWL ontology, plus Bayesian Knowledge Tracing
for mastery. It is **not** machine learning (parameters are fixed, not trained) and **not** generative AI.

## Licence
MIT (see `LICENSE`).
