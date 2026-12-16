"""MUG tensor geometry laboratory. Numerical experiments are not formal proofs."""
from __future__ import annotations

import hashlib
import json
import math
import sqlite3
from fractions import Fraction
from pathlib import Path
from typing import Iterable, Sequence

VERSION = "0.1.0"
MAX_POINTS = 4096
MAX_DIMENSION = 10**12
MAX_MATRIX_ENTRIES = 4096


def _point(p: Sequence[float]) -> tuple[float, float]:
    if len(p) != 2:
        raise ValueError("planar point must have two coordinates")
    x, y = map(float, p)
    if not all(math.isfinite(v) and abs(v) <= MAX_DIMENSION for v in (x, y)):
        raise ValueError("coordinate outside supported finite range")
    return x, y


def convex_hull(points: Iterable[Sequence[float]]) -> list[tuple[float, float]]:
    """Monotone chain; exact orientation of represented binary floats."""
    pts = set()
    for i, point in enumerate(points):
        if i >= MAX_POINTS:
            raise ValueError("point budget exceeded")
        pts.add(_point(point))
    ordered = sorted(pts)
    if not ordered:
        raise ValueError("at least one point required")
    if len(ordered) == 1:
        return ordered

    def cross(o, a, b):
        ox, oy = map(Fraction, o)
        ax, ay = map(Fraction, a)
        bx, by = map(Fraction, b)
        return (ax - ox) * (by - oy) - (ay - oy) * (bx - ox)

    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and cross(h[-2], h[-1], p) <= 0:
                h.pop()
            h.append(p)
        return h

    return half(ordered)[:-1] + half(reversed(ordered))[:-1]


def planar_width(points: Iterable[Sequence[float]]) -> float:
    """Half perimeter of convex hull, with segment and singleton conventions."""
    hull = convex_hull(points)
    return math.fsum(math.dist(p, hull[(i + 1) % len(hull)])
                     for i, p in enumerate(hull)) / 2


def shared_index_price(points: Iterable[Sequence[float]], q: int) -> float:
    """Experimental normalized planar shared-index functional W(S)*log2(q)."""
    if type(q) is not int or not 1 <= q <= MAX_DIMENSION:
        raise ValueError("q must be a positive bounded integer")
    return planar_width(points) * math.log2(q)


def _prime(p: int) -> bool:
    if type(p) is not int or not 2 <= p <= 10**7:
        return False
    return all(p % k for k in range(2, math.isqrt(p) + 1))


def valuation(x: Fraction | int, p: int) -> int:
    """Exact rational p-adic valuation, excluding zero."""
    if not _prime(p):
        raise ValueError("p must be prime in the supported range")
    x = Fraction(x)
    if not x:
        raise ValueError("zero has infinite valuation")
    a, b = abs(x.numerator), x.denominator
    v = 0
    while a % p == 0:
        a //= p
        v += 1
    while b % p == 0:
        b //= p
        v -= 1
    return v


def product_formula(x: Fraction | int) -> dict:
    """Exact rational product formula; factorization budget is deliberately bounded."""
    x = Fraction(x)
    if not x:
        raise ValueError("product formula excludes zero")
    n, d = abs(x.numerator), x.denominator
    if max(n, d) > MAX_DIMENSION:
        raise ValueError("factorization budget exceeded")
    primes = set()
    for m in (n, d):
        k = 2
        while k * k <= m:
            if m % k == 0:
                primes.add(k)
                while m % k == 0:
                    m //= k
            k = 3 if k == 2 else k + 2
        if m > 1:
            primes.add(m)
    # Factorization already certifies primality, including primes above 10**7.
    finite = {}
    product = abs(x)
    for p in sorted(primes):
        a, b, v = n, d, 0
        while a % p == 0:
            a //= p
            v += 1
        while b % p == 0:
            b //= p
            v -= 1
        finite[str(p)] = v
        product *= Fraction(p) ** (-v)
    return {"x": str(x), "valuations": finite, "product": str(product),
            "exact_identity": product == 1}


def flattening_rank(shape: Sequence[int], entries: Sequence[tuple[Sequence[int], int]],
                    left_axes: Sequence[int]) -> int:
    """Exact rank over Q of a sparse tensor flattening; lower bound on tensor rank.

    Duplicate coordinates are summed. Bounded dense elimination, not a rank oracle.
    """
    shape = tuple(shape)
    if not 2 <= len(shape) <= 8 or any(type(s) is not int or s < 1 for s in shape):
        raise ValueError("invalid tensor shape")
    left = tuple(left_axes)
    if (not left or len(set(left)) != len(left) or len(left) >= len(shape)
        or any(type(i) is not int or not 0 <= i < len(shape) for i in left)):
        raise ValueError("invalid flattening partition")
    right = tuple(i for i in range(len(shape)) if i not in left)
    rows, cols = (math.prod(shape[i] for i in axes) for axes in (left, right))
    if rows * cols > MAX_MATRIX_ENTRIES or len(entries) > MAX_MATRIX_ENTRIES:
        raise ValueError("matrix budget exceeded")
    matrix = [[Fraction(0) for _ in range(cols)] for _ in range(rows)]

    def index(coord, axes):
        out = 0
        for i in axes:
            out = out * shape[i] + coord[i]
        return out

    for coord, value in entries:
        if (len(coord) != len(shape) or any(type(c) is not int or not 0 <= c < s
            for c, s in zip(coord, shape)) or type(value) is not int
            or abs(value) > MAX_DIMENSION):
            raise ValueError("invalid sparse entry")
        matrix[index(coord, left)][index(coord, right)] += value
    rank = 0
    for c in range(cols):
        pivot = next((r for r in range(rank, rows) if matrix[r][c]), None)
        if pivot is None:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        for r in range(rank + 1, rows):
            if matrix[r][c]:
                f = matrix[r][c] / matrix[rank][c]
                for j in range(c, cols):
                    matrix[r][j] -= f * matrix[rank][j]
        rank += 1
        if rank == rows:
            break
    return rank


def _canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def evaluate(kind: str, inputs: dict) -> dict:
    """Allowlisted deterministic experiments; never execute submitted code."""
    if kind == "planar_price":
        value = shared_index_price(inputs["points"], inputs["q"])
        output = {"value": value, "classification": "numerical_experiment"}
    elif kind == "rational_product":
        output = {**product_formula(Fraction(inputs["x"])),
                  "classification": "exact_instance_check"}
    elif kind == "flattening_rank":
        value = flattening_rank(inputs["shape"], inputs["entries"], inputs["left_axes"])
        output = {"rank": value, "tensor_rank_lower_bound": value,
                  "classification": "exact_instance_check"}
    else:
        raise ValueError("unsupported experiment")
    payload = {"version": VERSION, "kind": kind, "inputs": inputs,
               "output": output, "proof_status": "not_formally_verified"}
    return {**payload, "id": hashlib.sha256(_canonical(payload).encode()).hexdigest()}


class ResearchLedger:
    """Content-addressed experiment records. Integrity is not theorem verification."""
    def __init__(self, path: str | Path):
        self.path = str(path)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS tensor_experiments "
                       "(id TEXT PRIMARY KEY, record TEXT NOT NULL)")

    def run(self, kind: str, inputs: dict) -> dict:
        record = evaluate(kind, inputs)
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT OR IGNORE INTO tensor_experiments VALUES (?, ?)",
                       (record["id"], _canonical(record)))
        return self.load(record["id"])

    def load(self, record_id: str) -> dict:
        with sqlite3.connect(self.path) as db:
            row = db.execute("SELECT record FROM tensor_experiments WHERE id=?",
                             (record_id,)).fetchone()
        if row is None:
            raise KeyError(record_id)
        record = json.loads(row[0])
        payload = {k: v for k, v in record.items() if k != "id"}
        if (record.get("id") != record_id or
                hashlib.sha256(_canonical(payload).encode()).hexdigest() != record_id):
            raise ValueError("experiment integrity check failed")
        return record

    def replay(self, record_id: str) -> bool:
        record = self.load(record_id)
        return evaluate(record["kind"], record["inputs"]) == record


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["planar_price", "rational_product", "flattening_rank"])
    parser.add_argument("inputs", help="JSON input object")
    parser.add_argument("--db", default="tensor-research.sqlite3")
    args = parser.parse_args()
    inputs = json.loads(args.inputs)
    if not isinstance(inputs, dict):
        parser.error("inputs must be a JSON object")
    print(json.dumps(ResearchLedger(args.db).run(args.kind, inputs), indent=2))


if __name__ == "__main__":
    main()
