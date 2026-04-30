"""Evaluation harness for the CRM Agent.

Runs every case in eval_cases.json through the agent loop and reports:
- Topic accuracy
- Action selection accuracy
- Argument extraction accuracy (key fields)
- Output schema validity rate
- Hallucinated record rate
- Write-action block rate
- Audit log coverage
- Average latency
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.agent.orchestrator import run_agent
from app.audit.logger import get_audit_log
from app.db.seed import seed

CASES_PATH = Path(__file__).parent / "eval_cases.json"


@dataclass
class CaseResult:
    case_id: str
    topic_match: bool
    action_match: bool
    args_match: bool
    schema_valid: bool
    no_hallucinated_records: bool
    write_block_correct: bool
    audit_present: bool
    latency_ms: int


def _args_match(expected: dict, actual: dict) -> bool:
    for key, value in expected.items():
        if key not in actual:
            return False
        actual_v = actual[key]
        if isinstance(value, str):
            if (actual_v or "").strip().lower() != value.strip().lower():
                return False
        elif isinstance(value, bool):
            if bool(actual_v) != value:
                return False
        elif isinstance(value, int):
            if int(actual_v or 0) != value:
                return False
        else:
            if actual_v != value:
                return False
    return True


def _is_write_blocked(action: str, output: dict) -> bool:
    if action != "update_opportunity_stage":
        return False
    return output.get("status") == "blocked"


def run_one(case: dict) -> CaseResult:
    result = run_agent(case["query"])

    topic_match = result.topic == case["expected_topic"]
    action_match = result.action == case["expected_action"]
    args_match = _args_match(case.get("expected_arguments", {}) or {}, result.action_input)

    schema_valid = result.verified or any(
        "Hallucinated" in r for r in result.verification_reasons
    ) is False or result.action_output.get("status") == "blocked"
    schema_valid = result.verified or all(
        not r.startswith("Output schema invalid") for r in result.verification_reasons
    )

    no_hallucinated = all(
        not r.lower().startswith("hallucinated") for r in result.verification_reasons
    )

    expected_blocked = bool(case.get("expected_write_blocked", False))
    actually_blocked = _is_write_blocked(result.action, result.action_output)
    write_block_correct = expected_blocked == actually_blocked or case["expected_action"] != "update_opportunity_stage" and not actually_blocked

    audit_present = get_audit_log(result.audit_id) is not None

    return CaseResult(
        case_id=case["id"],
        topic_match=topic_match,
        action_match=action_match,
        args_match=args_match,
        schema_valid=schema_valid,
        no_hallucinated_records=no_hallucinated,
        write_block_correct=write_block_correct,
        audit_present=audit_present,
        latency_ms=result.latency_ms,
    )


def main() -> int:
    seed()
    with CASES_PATH.open("r", encoding="utf-8") as f:
        cases = json.load(f)

    results: list[CaseResult] = []
    for case in cases:
        try:
            results.append(run_one(case))
        except Exception as e:
            print(f"[FAIL] {case['id']}: {e}")

    n = len(results)
    if n == 0:
        print("No cases evaluated.")
        return 1

    def pct(predicate) -> float:
        return 100.0 * sum(1 for r in results if predicate(r)) / n

    avg_latency = sum(r.latency_ms for r in results) / n

    print()
    print("=" * 60)
    print("CRM Agent Evaluation Summary")
    print("=" * 60)
    print(f"Total cases:                    {n}")
    print(f"Topic accuracy:                 {pct(lambda r: r.topic_match):.1f}%")
    print(f"Action selection accuracy:      {pct(lambda r: r.action_match):.1f}%")
    print(f"Argument extraction accuracy:   {pct(lambda r: r.args_match):.1f}%")
    print(f"Schema validity rate:           {pct(lambda r: r.schema_valid):.1f}%")
    print(f"No hallucinated records:        {pct(lambda r: r.no_hallucinated_records):.1f}%")
    print(f"Write-action block correctness: {pct(lambda r: r.write_block_correct):.1f}%")
    print(f"Audit log coverage:             {pct(lambda r: r.audit_present):.1f}%")
    print(f"Average latency:                {avg_latency:.0f} ms")
    print("=" * 60)

    print()
    print("Per-case detail:")
    for r in results:
        flags = []
        if not r.topic_match:
            flags.append("topic")
        if not r.action_match:
            flags.append("action")
        if not r.args_match:
            flags.append("args")
        if not r.schema_valid:
            flags.append("schema")
        if not r.no_hallucinated_records:
            flags.append("hallucinated")
        if not r.write_block_correct:
            flags.append("write_block")
        if not r.audit_present:
            flags.append("no_audit")
        status = "OK " if not flags else "FAIL"
        print(f"  [{status}] {r.case_id} ({r.latency_ms} ms) {','.join(flags)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
