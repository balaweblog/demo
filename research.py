"""Optional guide-only model: four sellers, three fixed-price receipt observations."""
from functools import lru_cache

@lru_cache(maxsize=1)
def comparison():
    # Loaded on demand; the regular shopper does not run the optimiser.
    from benchmark import solve_policy, baseline_policies, evaluate, sample_sequence
    ordinary = baseline_policies()["Cheapest every month"]
    proposed = solve_policy(.60)
    if proposed is None:
        raise RuntimeError("The specified benchmark has no feasible policy.")
    result = {"Ordinary agent": evaluate(ordinary), "Proposed agent": evaluate(proposed)}
    result["ordinary_plan"] = ("A","B","C")
    # A deterministic seed fixes the guided demonstration; its receipts are
    # one example, not the privacy guarantee over the randomised policy.
    result["proposed_plan"] = sample_sequence(proposed,5)
    return result


def visible_receipts(orders, pair):
    from shop import SELLERS
    return [o for o in orders if
            o.get("seller_code",next((k for k,v in SELLERS.items() if v == o["seller"]),None)) in pair]
