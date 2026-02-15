#!/usr/bin/env python3
"""PromptLedger CLI — LLM cost attribution & optimization."""
import argparse
import json
from promptledger import PromptLedger


def main():
    p = argparse.ArgumentParser(prog="promptledger", description="LLM API cost attribution & optimization")
    p.add_argument("--db", default="promptledger.duckdb", help="DuckDB database path")
    sub = p.add_subparsers(dest="cmd")

    rec = sub.add_parser("record", help="Record an LLM API call")
    rec.add_argument("--model", required=True)
    rec.add_argument("--prompt", required=True)
    rec.add_argument("--completion", default="")
    rec.add_argument("--tokens-in", type=int, default=0)
    rec.add_argument("--tokens-out", type=int, default=0)
    rec.add_argument("--team", default="default")

    sub.add_parser("cost-by-team", help="Cost breakdown by team")
    sub.add_parser("cost-by-model", help="Cost breakdown by model")
    sub.add_parser("duplicates", help="Find cacheable duplicate prompts")
    sub.add_parser("downgrades", help="Find model downgrade opportunities")
    sub.add_parser("report", help="Full savings report")

    imp = sub.add_parser("import", help="Import JSONL call logs")
    imp.add_argument("file", help="Path to JSONL file")

    args = p.parse_args()
    if not args.cmd:
        p.print_help()
        return

    ledger = PromptLedger(args.db)

    if args.cmd == "record":
        cost = ledger.record(args.model, args.prompt, args.completion, args.tokens_in, args.tokens_out, args.team)
        print(f"✅ Recorded | model={args.model} team={args.team} cost=${cost:.6f}")
    elif args.cmd == "cost-by-team":
        print(ledger.cost_by_team().to_string(index=False))
    elif args.cmd == "cost-by-model":
        print(ledger.cost_by_model().to_string(index=False))
    elif args.cmd == "duplicates":
        dupes = ledger.find_duplicates()
        print(f"🔍 Found {len(dupes)} cacheable duplicates")
        for d in dupes[:20]:
            print(f"  Call #{d['duplicate_id']} ≈ #{d['original_id']} (sim={d['similarity']}) save=${d['saveable_usd']:.6f}")
    elif args.cmd == "downgrades":
        cands = ledger.downgrade_candidates()
        print(f"⬇️  Found {len(cands)} downgrade candidates")
        for c in cands[:20]:
            print(f"  #{c['id']}: {c['current_model']} → {c['suggested_model']}  save=${c['saving_usd']:.6f}")
    elif args.cmd == "report":
        r = ledger.savings_report()
        print("💰 PromptLedger Savings Report")
        print(f"   Total spend:          ${r['total_spend_usd']:.4f}")
        print(f"   Cache savings:        ${r['cache_savings_usd']:.4f}  ({r['duplicate_calls']} duplicates)")
        print(f"   Downgrade savings:    ${r['downgrade_savings_usd']:.4f}  ({r['downgrade_candidates']} candidates)")
        print(f"   ─────────────────────────────")
        print(f"   Total potential save: ${r['total_savings_usd']:.4f}  ({r['savings_pct']}%)")
    elif args.cmd == "import":
        count = 0
        with open(args.file) as f:
            for line in f:
                row = json.loads(line.strip())
                ledger.record(row.get("model", "unknown"), row.get("prompt", ""), row.get("completion", ""),
                              row.get("tokens_in", 0), row.get("tokens_out", 0), row.get("team", "default"))
                count += 1
        print(f"✅ Imported {count} calls from {args.file}")


if __name__ == "__main__":
    main()
