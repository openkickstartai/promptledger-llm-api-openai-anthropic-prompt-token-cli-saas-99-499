"""PromptLedger — LLM API call-level cost attribution & optimization engine."""
import duckdb
import json
from datetime import datetime
from difflib import SequenceMatcher

MODEL_PRICING = {  # per 1M tokens: (input_usd, output_usd)
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4-turbo": (10.00, 30.00),
    "gpt-3.5-turbo": (0.50, 1.50),
    "claude-3.5-sonnet": (3.00, 15.00),
    "claude-3-haiku": (0.25, 1.25),
    "claude-3-opus": (15.00, 75.00),
}

DOWNGRADE_MAP = {
    "gpt-4o": "gpt-4o-mini",
    "gpt-4-turbo": "gpt-4o-mini",
    "claude-3.5-sonnet": "claude-3-haiku",
    "claude-3-opus": "claude-3-haiku",
}


class PromptLedger:
    def __init__(self, db_path=":memory:"):
        self.con = duckdb.connect(db_path)
        self.con.execute("CREATE SEQUENCE IF NOT EXISTS call_seq START 1")
        self.con.execute(
            "CREATE TABLE IF NOT EXISTS calls ("
            "id INTEGER, ts TIMESTAMP, model VARCHAR, prompt TEXT,"
            "completion TEXT, tokens_in INTEGER, tokens_out INTEGER,"
            "cost_usd DOUBLE, team VARCHAR)"
        )

    def calc_cost(self, model, tokens_in, tokens_out):
        p = MODEL_PRICING.get(model, (5.0, 15.0))
        return tokens_in * p[0] / 1_000_000 + tokens_out * p[1] / 1_000_000

    def record(self, model, prompt, completion="", tokens_in=0, tokens_out=0, team="default", cost=None):
        if cost is None:
            cost = self.calc_cost(model, tokens_in, tokens_out)
        self.con.execute(
            "INSERT INTO calls VALUES (nextval('call_seq'),?,?,?,?,?,?,?,?)",
            [datetime.utcnow(), model, prompt, completion, tokens_in, tokens_out, cost, team],
        )
        return cost

    def cost_by_team(self):
        return self.con.execute(
            "SELECT team, COUNT(*) as calls, ROUND(SUM(cost_usd),6) as total_usd "
            "FROM calls GROUP BY team ORDER BY total_usd DESC"
        ).fetchdf()

    def cost_by_model(self):
        return self.con.execute(
            "SELECT model, COUNT(*) as calls, SUM(tokens_in) as total_in, "
            "SUM(tokens_out) as total_out, ROUND(SUM(cost_usd),6) as total_usd "
            "FROM calls GROUP BY model ORDER BY total_usd DESC"
        ).fetchdf()

    def find_duplicates(self, threshold=0.85):
        rows = self.con.execute("SELECT id, prompt, cost_usd FROM calls ORDER BY id").fetchall()
        dupes, seen = [], []
        for id1, p1, c1 in rows:
            matched = False
            for id2, p2, _ in seen:
                ratio = SequenceMatcher(None, p1[:500], p2[:500]).ratio()
                if ratio >= threshold:
                    dupes.append({"original_id": id2, "duplicate_id": id1,
                                  "similarity": round(ratio, 3), "saveable_usd": round(c1, 6)})
                    matched = True
                    break
            if not matched:
                seen.append((id1, p1, c1))
        return dupes

    def downgrade_candidates(self):
        rows = self.con.execute(
            "SELECT id, model, tokens_in, tokens_out, cost_usd FROM calls WHERE tokens_in < 500"
        ).fetchall()
        candidates = []
        for id_, model, tin, tout, cost in rows:
            if model in DOWNGRADE_MAP:
                cheaper = DOWNGRADE_MAP[model]
                new_cost = self.calc_cost(cheaper, tin, tout)
                candidates.append({"id": id_, "current_model": model, "suggested_model": cheaper,
                                    "current_cost": round(cost, 6), "new_cost": round(new_cost, 6),
                                    "saving_usd": round(cost - new_cost, 6)})
        return candidates

    def savings_report(self):
        total = self.con.execute("SELECT COALESCE(SUM(cost_usd),0) FROM calls").fetchone()[0]
        dupes = self.find_duplicates()
        downgrades = self.downgrade_candidates()
        cache_sav = sum(d["saveable_usd"] for d in dupes)
        down_sav = sum(d["saving_usd"] for d in downgrades)
        return {"total_spend_usd": round(total, 6), "cache_savings_usd": round(cache_sav, 6),
                "downgrade_savings_usd": round(down_sav, 6), "total_savings_usd": round(cache_sav + down_sav, 6),
                "savings_pct": round((cache_sav + down_sav) / total * 100, 1) if total > 0 else 0.0,
                "duplicate_calls": len(dupes), "downgrade_candidates": len(downgrades)}

    def export_jsonl(self, path):
        df = self.con.execute("SELECT * FROM calls").fetchdf()
        df.to_json(path, orient="records", lines=True, date_format="iso")
        return len(df)
