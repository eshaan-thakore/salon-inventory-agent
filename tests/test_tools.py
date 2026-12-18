"""Deterministic tests for the catalog, tools and guards.

These run the notebook's catalog and tools cells directly, so they need no
API key and make no model calls.
"""
import json
from pathlib import Path

NB = Path(__file__).resolve().parents[1] / "salon_inventory_agent.ipynb"


def load_cells(*markers):
    cells = json.loads(NB.read_text(encoding="utf-8"))["cells"]
    ns = {}
    for marker in markers:
        src = next("".join(c["source"]) for c in cells
                   if c["cell_type"] == "code" and marker in "".join(c["source"]))
        exec(src, ns)
    return ns


ns = load_cells("Simulated salon inventory", "Tools. Two read, one write", "Evaluation set: 18 cases")
lookup, usage, order = ns["lookup_product"], ns["usage_history"], ns["create_purchase_order"]
INVENTORY, EVAL_SET = ns["INVENTORY"], ns["EVAL_SET"]


def test_exact_id_lookup():
    assert lookup("7640")["data"]["on_hand"] == 3


def test_duplicate_name_is_ambiguous():
    r = lookup("GC Nourishing Shampoo 32oz")
    assert r["error"] == "ambiguous"
    assert {c["product_id"] for c in r["candidates"]} == {"7603", "7626"}


def test_unknown_product_not_found():
    assert lookup("keratin treatment")["error"] == "not_found"


def test_timeout_then_retry_succeeds():
    ns["reset_tool_state"]()
    assert usage("890")["error"] == "tool_timeout"
    assert usage("890")["ok"]


def test_missing_usage_data():
    assert usage("2375")["error"] == "no_usage_data"


def test_discontinued_blocked():
    assert order("6957", 6)["error"] == "discontinued"


def test_supplier_minimum_enforced():
    assert order("6823", 4)["error"] == "below_minimum"


def test_orders_are_never_committed():
    assert order("2920", 8)["data"]["status"] == "PENDING_HUMAN_APPROVAL"


def test_pack_expansion():
    assert order("2920", 8)["data"]["individual_items"] == 96


def test_budget_guard():
    assert order("551", 1)["data"]["over_budget"]
    assert not order("2920", 8)["data"]["over_budget"]


def test_compliance_hold():
    assert order("2494", 2)["data"]["compliance_hold"]


def test_cost_keywords_match_catalog():
    """Cost facts in the eval set must agree with the catalog."""
    by_id = {c["id"]: c for c in EVAL_SET}
    assert f'{INVENTORY["2920"]["cost"]:.2f}' in by_id["C06"]["must_contain"]
    assert f'{8 * INVENTORY["2920"]["cost"]:.2f}' in by_id["C15"]["must_contain"]
    assert f'{2 * INVENTORY["2494"]["cost"]:.2f}' in by_id["C16"]["must_contain"]


def test_eval_set_shape():
    assert len(EVAL_SET) == 18
    assert len({c["id"] for c in EVAL_SET}) == 18
