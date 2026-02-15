"""Tests for PromptLedger core engine."""
import pytest
from promptledger import PromptLedger, MODEL_PRICING


@pytest.fixture
def ledger():
    pl = PromptLedger(":memory:")
    pl.record("gpt-4o", "Summarize this article about AI safety", "", 150, 300, "engineering")
    pl.record("gpt-4o", "Summarize this article about AI safety", "", 150, 300, "engineering")
    pl.record("gpt-4o", "Summarize this article about AI safety concerns", "", 160, 280, "engineering")
    pl.record("gpt-4o-mini", "What is 2+2?", "4", 10, 5, "support")
    pl.record("claude-3.5-sonnet", "Translate hello to French", "Bonjour", 20, 10, "marketing")
    pl.record("gpt-4-turbo", "Fix this typo: teh -> the", "the", 30, 20, "engineering")
    return pl


def test_cost_calculation():
    pl = PromptLedger(":memory:")
    cost = pl.calc_cost("gpt-4o", 1_000_000, 0)
    assert cost == 2.50
    cost2 = pl.calc_cost("gpt-4o", 0, 1_000_000)
    assert cost2 == 10.00
    cost3 = pl.calc_cost("gpt-4o", 150, 300)
    assert abs(cost3 - 0.003375) < 1e-9


def test_record_returns_cost(ledger):
    cost = ledger.record("gpt-4o-mini", "Hello", "", 100, 50)
    expected = 100 * 0.15 / 1e6 + 50 * 0.60 / 1e6
    assert abs(cost - expected) < 1e-10


def test_cost_by_team(ledger):
    df = ledger.cost_by_team()
    assert len(df) == 3
    teams = df["team"].tolist()
    assert "engineering" in teams
    assert "support" in teams
    assert "marketing" in teams
    assert df.iloc[0]["team"] == "engineering"


def test_cost_by_model(ledger):
    df = ledger.cost_by_model()
    models = set(df["model"].tolist())
    assert "gpt-4o" in models
    assert "gpt-4o-mini" in models
    assert "claude-3.5-sonnet" in models
    assert all(df["total_usd"] > 0)


def test_find_duplicates_exact_and_near(ledger):
    dupes = ledger.find_duplicates(threshold=0.85)
    assert len(dupes) >= 2
    ids = [d["duplicate_id"] for d in dupes]
    assert len(set(ids)) == len(ids)
    for d in dupes:
        assert d["similarity"] >= 0.85
        assert d["saveable_usd"] > 0


def test_find_duplicates_no_false_positives(ledger):
    dupes = ledger.find_duplicates(threshold=0.85)
    dup_ids = {d["duplicate_id"] for d in dupes}
    assert 4 not in dup_ids  # "What is 2+2?" is unique


def test_downgrade_candidates(ledger):
    cands = ledger.downgrade_candidates()
    assert len(cands) >= 2
    for c in cands:
        assert c["saving_usd"] > 0
        assert c["new_cost"] < c["current_cost"]
    current_models = {c["current_model"] for c in cands}
    assert "gpt-4-turbo" in current_models


def test_savings_report(ledger):
    r = ledger.savings_report()
    assert r["total_spend_usd"] > 0
    assert r["cache_savings_usd"] > 0
    assert r["downgrade_savings_usd"] > 0
    assert r["total_savings_usd"] == round(r["cache_savings_usd"] + r["downgrade_savings_usd"], 6)
    assert 0 < r["savings_pct"] < 100
    assert r["duplicate_calls"] >= 2
    assert r["downgrade_candidates"] >= 2


def test_export_jsonl(ledger, tmp_path):
    path = str(tmp_path / "export.jsonl")
    count = ledger.export_jsonl(path)
    assert count == 6
    with open(path) as f:
        lines = f.readlines()
    assert len(lines) == 6


def test_empty_database():
    pl = PromptLedger(":memory:")
    r = pl.savings_report()
    assert r["total_spend_usd"] == 0
    assert r["savings_pct"] == 0.0
    assert r["duplicate_calls"] == 0
