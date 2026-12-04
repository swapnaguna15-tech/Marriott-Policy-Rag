"""Take-home checks. These FAIL on a fresh repo and pass when Steps 5-10 of the take-home guide are done.
    pytest tests/test_takehome.py -q
"""
import json, pathlib
from rag.docs import load_corpus, load_config, ROOT
from ingest.gate import gate
from ingest.conflicts import scan_conflicts
from eval.run import evaluate

def test_step5_gate_is_clean():
    rejected = [d.slug for d in gate(load_corpus()) if d.status == "rejected"]
    assert rejected == [], f"still rejected: {rejected}"

def test_step5_no_pii_anywhere():
    for p in (ROOT / "corpus").glob("*.md"):
        assert "4111" not in p.read_text(), f"card number still in {p.name}"

def test_step6_conflict_scan_finds_undeclared_overlap():
    found = {tuple(sorted(c)) for c in scan_conflicts(gate(load_corpus()))}
    assert ("loyalty-terms#5.2", "loyalty-terms-emea-addendum#5.2") in found
    assert ("loyalty-terms#3.4", "loyalty-terms-emea-addendum#3.4") not in found  # declared override

def test_step9_threshold_chosen_from_evidence():
    cfg = load_config()
    assert cfg["abstain_threshold"] != 0.42, "choose T from python -m eval.threshold"
    m = evaluate(cfg)
    assert m["abstain_prec"] >= 0.8 and m["wrong"] <= 0.05 and m["status_acc"] >= 0.90, m

def test_step10_results_report():
    p = ROOT / "RESULTS.md"
    assert p.exists(), "create RESULTS.md from RESULTS_TEMPLATE.md"
    t = p.read_text()
    for word in ["recall@6", "nDCG@6", "abstain_prec", '"status": "grounded"', '"status": "abstain"', '"status": "conflict"', "threshold"]:
        assert word in t, f"RESULTS.md is missing: {word}"
    assert "TODO" not in t
