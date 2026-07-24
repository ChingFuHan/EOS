"""EOS-011: Diversity Metric v1 features + distance behavior."""

from __future__ import annotations

from eos.evolution import diversity_distance, diversity_features

FEATURE_KEYS = {
    "ast_node_histogram", "algorithmic_pattern_tags", "code_length_bucket",
    "control_flow_shape", "failure_category_vector",
}


def test_features_have_all_v1_keys():
    f = diversity_features("def solve(x): return x")
    assert set(f) == FEATURE_KEYS


def test_identical_code_distance_zero():
    a = diversity_features("def solve(x): return x")
    b = diversity_features("def solve(x): return x")
    assert diversity_distance(a, b) == 0.0


def test_different_code_distance_positive():
    simple = diversity_features("def solve(x): return x")
    loopy = diversity_features("def solve(x):\n    y=0\n    for i in range(x):\n        y+=i\n    return y")
    assert diversity_distance(simple, loopy) > 0
    assert "loop" in loopy["algorithmic_pattern_tags"]


def test_syntax_error_degrades_gracefully():
    f = diversity_features("def solve(x) return x")  # missing colon -> SyntaxError
    assert "unparseable" in f["algorithmic_pattern_tags"]
    assert f["ast_node_histogram"] == {}
