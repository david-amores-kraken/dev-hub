"""The brief's overall recommendation, from each persona's call."""

from __future__ import annotations

from dev_hub.prs.assemble import recommend


def call(verdict: str, confidence: str = "high", reason: str = "Because.") -> dict:
    return {"recommendation": {"verdict": verdict, "confidence": confidence, "reason": reason}}


def finding(agent: str, severity: str) -> dict:
    return {"agent": agent, "severity": severity, "title": "Loses the payment"}


def test_the_most_cautious_call_wins_with_its_own_reasons() -> None:
    outputs = {
        "tests": call("approve", "high", "Tested."),
        "correctness": call("re-review", "medium", "The retry loop needs another look."),
        "naming": call("re-review", "high", "Rename it."),
    }
    rec = recommend(tuple(outputs), outputs, [], [])
    assert rec is not None
    assert rec["verdict"] == "re-review"
    assert rec["confidence"] == "medium"
    assert [r["agent"] for r in rec["reasons"]] == ["correctness", "naming"]
    assert len(rec["calls"]) == 3


def test_a_blocker_overrides_a_milder_call() -> None:
    problems: list[str] = []
    outputs = {"correctness": call("approve")}
    rec = recommend(("correctness",), outputs, [finding("correctness", "blocker")], problems)
    assert rec is not None
    assert rec["verdict"] == "request-changes"
    assert rec["reasons"] == [
        {"agent": "correctness", "reason": "Raised a blocker: Loses the payment"}
    ]
    assert "counted as request-changes" in problems[0]


def test_a_missing_call_is_taken_from_the_findings_with_low_confidence() -> None:
    problems: list[str] = []
    outputs: dict[str, dict | None] = {"tests": {"findings": []}}
    rec = recommend(("tests",), outputs, [finding("tests", "should-fix")], problems)
    assert rec is not None
    assert (rec["verdict"], rec["confidence"]) == ("approve-trust-fixes", "low")
    assert problems


def test_a_failed_persona_lowers_the_confidence() -> None:
    outputs: dict[str, dict | None] = {"tests": call("approve", "high"), "domain": None}
    rec = recommend(("tests", "domain"), outputs, [], [])
    assert rec is not None
    assert (rec["confidence"], rec["missing"]) == ("medium", ["domain"])


def test_nothing_to_go_on() -> None:
    assert recommend(("tests",), {"tests": None}, [], []) is None


def test_the_note_tier_is_an_approve() -> None:
    rec = recommend((), {}, [], [])
    assert rec is not None
    assert (rec["verdict"], rec["confidence"]) == ("approve", "high")
