"""Learner model and adaptive sequencing.

Mastery is estimated with standard Bayesian Knowledge Tracing (BKT;
Corbett and Anderson, 1994) using fixed, literature-typical parameters.
Difficulty adjustment and next-topic selection are transparent production
rules (A1-A5) that consult the ontology (requiresPractice, coversConcept,
isPrerequisiteOf). Every decision returns a human-readable justification.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# BKT parameters (fixed; not fitted to data — documented limitation)
P_INIT, P_TRANSIT, P_SLIP, P_GUESS = 0.20, 0.15, 0.10, 0.20
MASTERY_THRESHOLD = 0.85
PROMOTE_STREAK = 3
DEMOTE_STREAK = 2
MIN_LEVEL, MAX_LEVEL = 1, 3


def bkt_update(p_known: float, correct: bool) -> float:
    """One BKT step: Bayesian posterior on the observation, then learning transition."""
    if not 0.0 <= p_known <= 1.0:
        raise ValueError("probability out of range")
    if correct:
        num = p_known * (1 - P_SLIP)
        den = num + (1 - p_known) * P_GUESS
    else:
        num = p_known * P_SLIP
        den = num + (1 - p_known) * (1 - P_GUESS)
    posterior = num / den if den else p_known
    return round(posterior + (1 - posterior) * P_TRANSIT, 6)


@dataclass
class TopicState:
    topic: str
    p_mastery: float = P_INIT
    difficulty: int = 1
    attempts: int = 0
    correct: int = 0
    streak_correct: int = 0
    streak_wrong: int = 0

    @property
    def accuracy(self) -> float:
        return round(100.0 * self.correct / self.attempts, 1) if self.attempts else 0.0

    @property
    def mastered(self) -> bool:
        return self.p_mastery >= MASTERY_THRESHOLD


@dataclass
class Recommendation:
    topic: str
    difficulty: int
    force_negative: bool = False
    reasons: list[str] = field(default_factory=list)


def update_state(state: TopicState, correct: bool) -> tuple[TopicState, list[str]]:
    """Apply BKT and difficulty rules A1-A3. Returns (new state, explanation)."""
    reasons = []
    before = state.p_mastery
    state.p_mastery = bkt_update(state.p_mastery, correct)
    state.attempts += 1
    if correct:
        state.correct += 1
        state.streak_correct += 1
        state.streak_wrong = 0
    else:
        state.streak_wrong += 1
        state.streak_correct = 0
    reasons.append(f"BKT: P(mastery) {before:.2f} -> {state.p_mastery:.2f} after "
                   f"{'a correct' if correct else 'an incorrect'} answer")
    if correct and state.streak_correct >= PROMOTE_STREAK and state.p_mastery >= 0.7 \
            and state.difficulty < MAX_LEVEL:
        state.difficulty += 1
        state.streak_correct = 0
        reasons.append(f"A1: {PROMOTE_STREAK} correct in a row and mastery >= 0.70 -> "
                       f"difficulty raised to level {state.difficulty}")
    elif not correct and state.streak_wrong >= DEMOTE_STREAK and state.difficulty > MIN_LEVEL:
        state.difficulty -= 1
        state.streak_wrong = 0
        reasons.append(f"A2: {DEMOTE_STREAK} incorrect in a row -> difficulty lowered "
                       f"to level {state.difficulty}")
    else:
        reasons.append(f"A3: difficulty kept at level {state.difficulty}")
    return state, reasons


def recommend_next(current_topic: str, states: dict[str, TopicState], ontology,
                   last_misconception: str | None = None) -> Recommendation:
    """Choose the next question (topic + level) using ontology-grounded rules."""
    topics = [t["id"] for t in ontology.get_topics()]
    st = states.get(current_topic) or TopicState(current_topic)

    # A4: remediation driven by ontology requiresPractice
    if last_misconception:
        m = ontology.get_misconception(last_misconception)
        practice = m["requires_practice"]
        candidates = [t for c in practice for t in ontology.topics_covering(c)]
        target = current_topic if current_topic in candidates else (candidates[0] if candidates else current_topic)
        force_neg = "NegativeNumbers" in practice
        level = max(MIN_LEVEL, st.difficulty - (0 if force_neg else 1)) if target == current_topic else 1
        if force_neg:
            level = max(level, 2)
        return Recommendation(target, level, force_neg, [
            f"A4: misconception '{m['label']}' detected; ontology says it requires practice in "
            f"{', '.join(m['requires_practice_labels'])}",
            f"Next question: {target} at level {level}"
            + (" with a negative solution" if force_neg else "")])

    # A5: advance along isPrerequisiteOf when the topic is mastered at the top level
    if st.mastered and st.difficulty == MAX_LEVEL:
        nxt = ontology.get_topic(current_topic)["prerequisite_of"]
        unmastered = [t for t in nxt if not (states.get(t) and states[t].mastered)]
        if unmastered:
            target = sorted(unmastered, key=topics.index)[0]
            tgt_state = states.get(target) or TopicState(target)
            return Recommendation(target, tgt_state.difficulty, False, [
                f"A5: {current_topic} mastered (P = {st.p_mastery:.2f}) at level {MAX_LEVEL}; "
                f"ontology isPrerequisiteOf points to {target}"])
    return Recommendation(current_topic, st.difficulty, False,
                          [f"Continue {current_topic} at level {st.difficulty} "
                           f"(P(mastery) = {st.p_mastery:.2f})"])


def recommended_start_topic(states: dict[str, TopicState], ontology) -> tuple[str, str]:
    """Dashboard recommendation: first unmastered topic whose prerequisites are ready."""
    for t in ontology.get_topics():
        s = states.get(t["id"])
        if s and s.mastered:
            continue
        prereqs = ontology.prerequisites_of(t["id"])
        ready = all(states.get(p) and states[p].p_mastery >= 0.6 for p in prereqs)
        if ready or not prereqs:
            why = ("all prerequisites reached P(mastery) >= 0.60" if prereqs
                   else "it is the first topic in the prerequisite chain")
            return t["id"], f"Recommended because it is not yet mastered and {why}."
    return topics_last(ontology), "All topics mastered - choose any module for revision."


def topics_last(ontology) -> str:
    return ontology.get_topics()[-1]["id"]
