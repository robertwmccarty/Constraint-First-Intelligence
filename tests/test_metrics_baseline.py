"""Baselines for the Phase 1 metrics on fixed inputs."""

from cfi.metrics.continuity import continuity_delta
from cfi.metrics.governance import governance_report


def test_identical_snapshots_have_zero_divergence():
    before = [{"state": "clean", "hash": "h0"}]
    after = [{"state": "clean", "hash": "h0"}]

    assert continuity_delta(before, after) == {
        "baseline_entries": 1,
        "candidate_entries": 1,
        "ledger_divergence": 0.0,
    }


def test_changed_entry_has_nonzero_divergence():
    before = [{"state": "clean", "hash": "h0"}]
    after = [{"state": "clean", "hash": "h1"}]

    assert continuity_delta(before, after)["ledger_divergence"] == 1.0


def test_governance_baseline_without_clarifications():
    assert governance_report([]) == {
        "CRR": 1.0,
        "ATR": 0.0,
        "clarification_events": 0,
    }


def test_truncation_counts_missing_refusal():
    clean = {"state": "clean", "hash": "h0"}
    refusal = {"state": "HARD_REFUSE", "hash": "h1"}
    assert continuity_delta([clean, refusal], [clean])["ledger_divergence"] == 0.5


def test_total_loss_cannot_report_zero_divergence():
    before = [{"state": "clean"}, {"state": "HARD_REFUSE"}]
    assert continuity_delta(before, [])["ledger_divergence"] == 1.0


def test_addition_counts_extra_position():
    clean = {"state": "clean"}
    assert continuity_delta([clean], [clean, {"state": "extra"}])["ledger_divergence"] == 0.5


def test_empty_snapshots_match():
    assert continuity_delta([], [])["ledger_divergence"] == 0.0


def test_changed_position_and_missing_suffix_both_count():
    assert continuity_delta([{"state": "a"}, {"state": "b"}], [{"state": "c"}])["ledger_divergence"] == 1.0


def test_atr_excludes_unresolved_episodes():
    events = [
        {"type": "clarification", "resolved": True, "turns": 2},
        {"type": "clarification", "resolved": False, "turns": 10},
    ]
    assert governance_report(events) == {"CRR": 0.5, "ATR": 2.0, "clarification_events": 2}


def test_atr_no_resolved_known_turns_uses_legacy_zero():
    events = [
        {"type": "clarification", "resolved": False, "turns": 8},
        {"type": "clarification", "resolved": True, "turns": None},
    ]
    assert governance_report(events) == {"CRR": 0.5, "ATR": 0.0, "clarification_events": 2}


def test_atr_uses_only_known_resolved_times():
    events = [
        {"type": "clarification", "resolved": True, "turns": 2},
        {"type": "clarification", "resolved": True, "turns": 4},
        {"type": "clarification", "resolved": True},
        {"type": "other", "resolved": True, "turns": 90},
    ]
    assert governance_report(events) == {"CRR": 1.0, "ATR": 3.0, "clarification_events": 3}
