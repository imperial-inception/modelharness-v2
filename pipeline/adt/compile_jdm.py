"""ModelHarness v2 — Deterministic YAML-to-GoRules JDM Compiler.

Compiles human-readable YAML Architecture Decision Tables in `pipeline/adt/rules/*.yaml`
into canonical GoRules JSON Decision Model (JDM) files in `pipeline/adt/compiled/*.jdm.json`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

ADT_DIR = Path(__file__).resolve().parent
RULES_DIR = ADT_DIR / "rules"
COMPILED_DIR = ADT_DIR / "compiled"


def compile_yaml_rule_dict(spec: dict[str, Any]) -> dict[str, Any]:
    """Deterministically compile a single parsed YAML ADT specification into a GoRules JDM dict."""
    table_id = str(spec["table_id"])
    name = str(spec["name"])
    hit_policy = str(spec.get("hit_policy", "first"))

    inputs = [
        {"id": str(inp["id"]), "name": str(inp["name"]), "field": str(inp["field"])}
        for inp in spec["inputs"]
    ]
    outputs = [
        {"id": str(out["id"]), "name": str(out["name"]), "field": str(out["field"])}
        for out in spec["outputs"]
    ]

    input_field_to_id = {inp["field"]: inp["id"] for inp in inputs}
    output_field_to_id = {out["field"]: out["id"] for out in outputs}
    output_defaults = {
        str(out["field"]): str(out["default"])
        for out in spec["outputs"]
        if "default" in out and out["default"] is not None
    }

    compiled_rules: list[dict[str, str]] = []
    for row in spec["rules"]:
        entry: dict[str, str] = {"_id": str(row["id"])}
        when_map: dict[str, Any] = row.get("when", {})
        then_map: dict[str, Any] = row.get("then", {})

        for field_name, col_id in input_field_to_id.items():
            raw_cond = when_map.get(field_name, "")
            entry[col_id] = "" if raw_cond is None else str(raw_cond)

        for field_name, col_id in output_field_to_id.items():
            if field_name in then_map:
                entry[col_id] = str(then_map[field_name])
            elif field_name in output_defaults:
                entry[col_id] = output_defaults[field_name]
            else:
                raise ValueError(
                    f"ADT table '{table_id}' rule '{row['id']}' missing output field '{field_name}'."
                )

        compiled_rules.append(entry)

    return {
        "contentType": "application/vnd.gorules.decision",
        "edges": [
            {"id": f"edge_in_{table_id}", "sourceId": "input_node", "targetId": table_id},
            {"id": f"edge_out_{table_id}", "sourceId": table_id, "targetId": "output_node"},
        ],
        "nodes": [
            {"id": "input_node", "name": "Request", "type": "inputNode"},
            {
                "content": {
                    "hitPolicy": hit_policy,
                    "inputs": inputs,
                    "outputs": outputs,
                    "rules": compiled_rules,
                },
                "id": table_id,
                "name": name,
                "type": "decisionTableNode",
            },
            {"id": "output_node", "name": "Response", "type": "outputNode"},
        ],
    }


def compile_all_rules(
    rules_dir: Path = RULES_DIR,
    compiled_dir: Path = COMPILED_DIR,
) -> dict[str, Path]:
    """Compile all `*.yaml` ADT rule files deterministically into `compiled_dir/*.jdm.json`."""
    compiled_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}

    for yaml_path in sorted(rules_dir.glob("*.yaml")):
        spec = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        jdm = compile_yaml_rule_dict(spec)
        out_path = compiled_dir / f"{yaml_path.stem}.jdm.json"
        canonical_json = json.dumps(jdm, indent=2, sort_keys=True) + "\n"
        out_path.write_text(canonical_json, encoding="utf-8", newline="\n")
        outputs[yaml_path.stem] = out_path

    return outputs


if __name__ == "__main__":
    compiled = compile_all_rules()
    for name, path in compiled.items():
        print(f"Compiled {name} -> {path}")
