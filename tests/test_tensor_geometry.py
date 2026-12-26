import math
import sqlite3
from fractions import Fraction

import pytest

from laap.tensor_geometry import (
    ResearchLedger, evaluate, convex_hull, planar_width, shared_index_price,
    valuation, product_formula, flattening_rank,
)


def test_planar_examples():
    pts = [(0, 0), (3, 0), (0, 4), (1, 1), (0, 0)]
    assert len(convex_hull(pts)) == 3
    assert planar_width(pts) == 6
    assert shared_index_price(pts, 8) == 18
    assert planar_width([(0, 0), (3, 4), (1.5, 2)]) == 5
    assert planar_width([(1, 2)]) == 0
    assert shared_index_price(pts, 1) == 0


def test_geometric_invariances():
    pts = [(0, 0), (1, 0), (1, 1), (0, 1)]
    assert planar_width(pts) == 2
    assert planar_width([(x + 8, y - 9) for x, y in pts]) == 2
    assert planar_width([(-y, x) for x, y in pts]) == 2
    assert planar_width([(3*x, 3*y) for x, y in pts]) == 6
    assert math.isclose(shared_index_price(pts, 12),
                        shared_index_price(pts, 3) + shared_index_price(pts, 4))


@pytest.mark.parametrize("points,q", [([], 2), ([(0, float("nan"))], 2),
                                      ([(0, 0)], 0), ([(0, 0)], True)])
def test_bad_geometry(points, q):
    with pytest.raises(ValueError):
        shared_index_price(points, q)


def test_exact_arithmetic():
    assert valuation(Fraction(12, 25), 2) == 2
    assert valuation(Fraction(12, 25), 5) == -2
    for x in (12, -12, Fraction(12, 25), Fraction(1, 7), 1, 10000019):
        assert product_formula(x)["product"] == "1"
        assert product_formula(x)["exact_identity"] is True
    assert product_formula(Fraction(12, 25))["valuations"] == {"2": 2, "3": 1, "5": -2}
    with pytest.raises(ValueError):
        valuation(12, 4)
    with pytest.raises(ValueError):
        product_formula(0)


def test_rank_bound_and_duplicate_cancellation():
    diagonal = [((0, 0, 0), 1), ((1, 1, 1), 1)]
    assert flattening_rank((2, 2, 2), diagonal, [0]) == 2
    assert flattening_rank((2, 2, 2), diagonal, [0, 2]) == 2
    assert flattening_rank((2, 2, 2), [((0, 0, 0), 1)], [1]) == 1
    assert flattening_rank((2, 2), [((0, 0), 4), ((0, 0), -4)], [0]) == 0
    with pytest.raises(ValueError):
        flattening_rank((100, 100), [], [0])
    with pytest.raises(ValueError):
        flattening_rank((2, 2), [((2, 0), 1)], [0])
    with pytest.raises(ValueError):
        flattening_rank((2, 2), [], [0, 0])


def test_research_ledger(tmp_path):
    path = tmp_path / "research.db"
    ledger = ResearchLedger(path)
    inputs = {"points": [[0, 0], [3, 0], [0, 4]], "q": 2}
    record = ledger.run("planar_price", inputs)
    assert record == evaluate("planar_price", inputs)
    assert record["proof_status"] == "not_formally_verified"
    assert record["output"]["classification"] == "numerical_experiment"
    assert ResearchLedger(path).replay(record["id"])
    assert ledger.run("planar_price", inputs) == record
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT COUNT(*) FROM tensor_experiments").fetchone()[0] == 1
        db.execute("UPDATE tensor_experiments SET record='{}' WHERE id=?", (record["id"],))
    with pytest.raises(ValueError):
        ledger.load(record["id"])


def test_claim_boundary():
    result = evaluate("rational_product", {"x": "12/25"})
    assert result["output"]["classification"] == "exact_instance_check"
    assert result["proof_status"] == "not_formally_verified"
    with pytest.raises(ValueError):
        evaluate("prove_riemann", {})
