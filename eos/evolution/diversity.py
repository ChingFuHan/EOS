"""Diversity Metric v1 (EOS-011; v2 §10.1).

Simplified, implementable behavioral features used ONLY for tie-break / survivor preservation —
never to override correctness. Parsing candidate code with ``ast.parse`` is safe (it does not
execute the code); syntax errors degrade gracefully to length-only features.
"""

from __future__ import annotations

import ast
from collections import Counter
from typing import Any

from eos.schemas.common import FailureCategory

_CONTROL_NODES = ("If", "For", "While", "Try", "With")
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def _length_bucket(code: str) -> int:
    return len(code) // 80  # coarse size bucket


def diversity_features(code: str, failure_categories: list[FailureCategory] | None = None) -> dict[str, Any]:
    failure_categories = failure_categories or []
    failure_vector = dict(Counter(c.value for c in failure_categories))
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return {
            "ast_node_histogram": {},
            "algorithmic_pattern_tags": ["unparseable"],
            "code_length_bucket": _length_bucket(code),
            "control_flow_shape": {},
            "failure_category_vector": failure_vector,
        }

    histogram = Counter(type(node).__name__ for node in ast.walk(tree))
    control_shape = {name: histogram.get(name, 0) for name in _CONTROL_NODES if histogram.get(name, 0)}

    tags: list[str] = []
    if any(histogram.get(n) for n in ("For", "While")):
        tags.append("loop")
    if any(isinstance(node, _COMPREHENSIONS) for node in ast.walk(tree)):
        tags.append("comprehension")
    func_names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    if func_names & called:
        tags.append("recursion")
    if histogram.get("If"):
        tags.append("branching")

    return {
        "ast_node_histogram": dict(histogram),
        "algorithmic_pattern_tags": sorted(tags),
        "code_length_bucket": _length_bucket(code),
        "control_flow_shape": control_shape,
        "failure_category_vector": failure_vector,
    }


def diversity_distance(f1: dict[str, Any], f2: dict[str, Any]) -> float:
    """A simple non-negative distance; 0 for identical feature sets."""
    h1, h2 = f1["ast_node_histogram"], f2["ast_node_histogram"]
    keys = set(h1) | set(h2)
    hist_l1 = sum(abs(h1.get(k, 0) - h2.get(k, 0)) for k in keys)
    tag_diff = len(set(f1["algorithmic_pattern_tags"]) ^ set(f2["algorithmic_pattern_tags"]))
    len_diff = abs(f1["code_length_bucket"] - f2["code_length_bucket"])
    fv1, fv2 = f1["failure_category_vector"], f2["failure_category_vector"]
    fkeys = set(fv1) | set(fv2)
    fail_l1 = sum(abs(fv1.get(k, 0) - fv2.get(k, 0)) for k in fkeys)
    return float(hist_l1 + tag_diff + len_diff + fail_l1)
