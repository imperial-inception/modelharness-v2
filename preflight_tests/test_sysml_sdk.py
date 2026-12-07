"""Smoke Test A: Open-MBEE sysml-sdk (sysml) Parser, Conjugation & Error Handling Check."""

from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path

import pytest
from sysml import (
    ConjugatedPortDefinition,
    ConjugatedPortTyping,
    FeatureTyping,
    Model,
    PartDefinition,
    PortDefinition,
    PortUsage,
    SdkError,
    UnresolvedReference,
    standard_library,
)

SMOKE_MODEL_PATH = Path("preflight_tests/smoke_model.sysml")


def _load_smoke_model() -> Model:
    return Model.from_toolkit(
        str(SMOKE_MODEL_PATH),
        library_dir=standard_library(),
    )


def test_smoke_model_part_definitions_and_conjugation() -> None:
    model = _load_smoke_model()

    part_defs = model.elements_of_type(PartDefinition)
    part_names = [p.declaredName for p in part_defs]
    print("\nDiscovered PartDefinitions:", [(p.declaredName, p.qualifiedName) for p in part_defs])
    assert {"FMC", "CAS", "AlertSystem"}.issubset(set(part_names))

    port_usages = {pu.declaredName: pu for pu in model.elements_of_type(PortUsage)}
    print(
        "Discovered PortUsages:",
        [(pu.declaredName, pu.qualifiedName) for pu in port_usages.values()],
    )
    assert "alertOut" in port_usages
    assert "alertIn" in port_usages

    alert_out = port_usages["alertOut"]
    alert_in = port_usages["alertIn"]

    # Non-conjugated port check (FMC.alertOut : AlertPort)
    assert len(alert_out.ownedTyping) == 1
    assert type(alert_out.ownedTyping[0]) is FeatureTyping
    assert type(alert_out.portDefinition[0]) is PortDefinition
    assert alert_out.portDefinition[0].declaredName == "AlertPort"

    # Conjugated port check (CAS.alertIn : ~AlertPort)
    assert len(alert_in.ownedTyping) == 1
    in_typing = alert_in.ownedTyping[0]
    in_port_def = alert_in.portDefinition[0]

    is_conjugated_typing = isinstance(in_typing, ConjugatedPortTyping)
    is_conjugated_def = isinstance(in_port_def, ConjugatedPortDefinition)
    original_def = getattr(in_port_def, "originalPortDefinition", None)

    print(
        f"Port conjugation (~AlertPort) check -> "
        f"ConjugatedPortTyping={is_conjugated_typing}, "
        f"ConjugatedPortDefinition={is_conjugated_def}, "
        f"declaredName={in_port_def.declaredName!r}, "
        f"originalPortDefinition={original_def!r}"
    )

    assert is_conjugated_typing is True
    assert is_conjugated_def is True
    assert in_port_def.declaredName == "~AlertPort"
    assert original_def is not None and original_def.declaredName == "AlertPort"


def test_deliberately_broken_sysml_caught_cleanly(tmp_path: Path) -> None:
    # 1. Bad syntax file -> rejected immediately at load time with SdkError (ToolkitError)
    bad_syntax_file = tmp_path / "broken_syntax.sysml"
    bad_syntax_file.write_text(
        "package BrokenSyntax {\n    part def Bad { port p : ; }\n}\n",
        encoding="utf-8",
    )
    with pytest.raises(SdkError) as syntax_exc:
        Model.from_toolkit(str(bad_syntax_file), library_dir=standard_library())
    print(f"\nBad syntax caught cleanly: {type(syntax_exc.value).__name__}: {syntax_exc.value}")

    # 2. Unresolved type file -> loads AST cleanly, raises UnresolvedReference on typed traversal
    bad_type_file = tmp_path / "unresolved_type.sysml"
    bad_type_file.write_text(
        "package BrokenType {\n    part def Box { port p : NonExistentPortDef; }\n}\n",
        encoding="utf-8",
    )
    unresolved_model = Model.from_toolkit(str(bad_type_file), library_dir=standard_library())
    ports = unresolved_model.elements_of_type(PortUsage)
    assert len(ports) == 1
    with pytest.raises(UnresolvedReference) as ref_exc:
        _ = ports[0].ownedTyping[0].type
    print(f"Unresolved type caught cleanly: {type(ref_exc.value).__name__}: {ref_exc.value}")


def test_thread_stack_requirement_on_windows() -> None:
    # Test 1: Subprocess running on default Windows main-thread stack
    probe_code = (
        "from sysml import Model, standard_library; "
        "m = Model.from_toolkit('preflight_tests/smoke_model.sysml', library_dir=standard_library()); "
        "assert len(m.all()) > 0"
    )
    proc = subprocess.run(
        [sys.executable, "-c", probe_code],
        capture_output=True,
        text=True,
        check=False,
    )
    main_thread_ok = proc.returncode == 0

    # Test 2: Dedicated 16 MB stack worker thread
    previous_stack = threading.stack_size(16 * 1024 * 1024)
    worker_errors: list[BaseException] = []
    loaded_count = 0

    def _worker() -> None:
        nonlocal loaded_count
        try:
            m = _load_smoke_model()
            loaded_count = len(m.all())
        except BaseException as exc:  # pragma: no cover
            worker_errors.append(exc)

    try:
        thread = threading.Thread(target=_worker, name="sysml-16mb-worker")
        thread.start()
        thread.join()
    finally:
        threading.stack_size(previous_stack)

    assert not worker_errors, f"16 MB worker failed: {worker_errors[0]}"
    assert loaded_count > 0
    print(
        f"\nThread stack check -> default main-thread returncode={proc.returncode} "
        f"(16 MB worker thread required for smoke_model+stdlib: {not main_thread_ok}; "
        f"16 MB worker loaded {loaded_count} elements)"
    )
    assert main_thread_ok, f"Main thread failed with code {proc.returncode}: {proc.stderr}"


if __name__ == "__main__":
    test_smoke_model_part_definitions_and_conjugation()
    test_thread_stack_requirement_on_windows()
    print("Smoke Test A: PASS")
