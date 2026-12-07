"""Smoke Test B: GoRules zen-engine Deterministic Decision Table Check."""

from __future__ import annotations

import json
from typing import Any

import zen


def build_verb_routing_jdm() -> dict[str, Any]:
    """Minimal 2-row GoRules JSON Decision Model (JDM)."""
    return {
        "contentType": "application/vnd.gorules.decision",
        "nodes": [
            {
                "id": "input_1",
                "name": "Request",
                "type": "inputNode",
            },
            {
                "id": "dt_verb_router",
                "name": "VerbRoutingDecisionTable",
                "type": "decisionTableNode",
                "content": {
                    "hitPolicy": "first",
                    "inputs": [
                        {
                            "id": "in_verb",
                            "name": "Verb",
                            "field": "verb",
                        }
                    ],
                    "outputs": [
                        {
                            "id": "out_pattern",
                            "name": "ModelPattern",
                            "field": "pattern",
                        }
                    ],
                    "rules": [
                        {
                            "_id": "rule_1",
                            "in_verb": '"transmit"',
                            "out_pattern": '"DATA_FLOW"',
                        },
                        {
                            "_id": "rule_2",
                            "in_verb": '"contain"',
                            "out_pattern": '"DECOMPOSITION"',
                        },
                    ],
                },
            },
            {
                "id": "output_1",
                "name": "Response",
                "type": "outputNode",
            },
        ],
        "edges": [
            {"id": "edge_1", "sourceId": "input_1", "targetId": "dt_verb_router"},
            {"id": "edge_2", "sourceId": "dt_verb_router", "targetId": "output_1"},
        ],
    }


def test_zen_engine_deterministic_decision_table() -> None:
    jdm_json = json.dumps(build_verb_routing_jdm())
    engine = zen.ZenEngine()
    decision = engine.create_decision(jdm_json)

    transmit_runs: list[str] = []
    contain_runs: list[str] = []
    for _ in range(5):
        res_tx = decision.evaluate({"verb": "transmit"})
        res_ct = decision.evaluate({"verb": "contain"})
        assert res_tx["result"] == {"pattern": "DATA_FLOW"}
        assert res_ct["result"] == {"pattern": "DECOMPOSITION"}
        transmit_runs.append(json.dumps(res_tx["result"], sort_keys=True))
        contain_runs.append(json.dumps(res_ct["result"], sort_keys=True))

    # Verify 100% identical deterministic output across all 5 evaluations
    assert len(set(transmit_runs)) == 1
    assert len(set(contain_runs)) == 1

    # Verify clean handling of an unmapped verb ("unknown_verb") without unhandled crash
    unmapped = decision.evaluate({"verb": "unknown_verb"})
    print("\nzen-engine transmit result:", transmit_runs[0])
    print("zen-engine contain result:", contain_runs[0])
    print("zen-engine unknown_verb result:", unmapped)
    assert "result" in unmapped
    assert unmapped["result"].get("pattern") is None


if __name__ == "__main__":
    test_zen_engine_deterministic_decision_table()
    print("Smoke Test B: PASS")
