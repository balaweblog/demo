"""Exact finite receipt-only benchmark; no real transactions or live agents."""
from collections import defaultdict
from itertools import combinations, product
from math import isclose
from random import Random
import numpy as np
from scipy.optimize import linprog

SELLERS = ("A", "B", "C", "D")
MONTHS = 3
VALUATIONS = (500, 600)
CAP = 580
PAIRINGS = tuple(combinations(SELLERS, 2))
SEQUENCES = tuple(product(SELLERS, repeat=MONTHS))
# The discounted seller changes from A to B to C. No extra fees.
PRICES = {seller: tuple(525 if seller == SELLERS[m] else 575
                        for m in range(MONTHS)) for seller in SELLERS}

def base_price(seller, month):
    return PRICES[seller][month - 1]

def simulate(sequence, valuation, coalition=(), adaptive_increment=0):
    """A fixed checkout plan; coalition can increase later quotes after a receipt.

    Only receipts at coalition member shops enter the adversary's history.
    Increased quotes are illustrative, not an exhaustive admissible adversary.
    The buyer skips if a quote exceeds either private valuation or cap.
    """
    receipts = []
    rows = []
    paid = 0
    completed = 0
    for m, seller in enumerate(sequence, 1):
        original = base_price(seller, m)
        adjusted = bool(seller in coalition and receipts and adaptive_increment)
        offer = original + (adaptive_increment if adjusted else 0)
        accept = offer <= min(valuation, CAP)
        payment = offer if accept else 0
        if accept and seller in coalition:
            receipts.append((m, seller, offer))
        paid += payment
        completed += int(accept)
        status = "Purchased" if accept else "Skipped: exceeds payment limit"
        rows.append({"Month": m, "Seller": seller, "Reference quote": original,
                     "Final quote": offer, "Action": status, "Payment": payment,
                     "Buyer surplus": valuation - payment if accept else 0,
                     "Coalition receipt": "Yes" if accept and seller in coalition else "No"})
    return {"trace": rows, "history": tuple(receipts), "payment": paid,
            "completed": completed, "surplus": valuation * completed - paid}

def baseline_policies():
    return {
        "Cheapest every month": {("A", "B", "C"): 1.0},
        "Independent uniform": {s: 1.0 / len(SEQUENCES) for s in SEQUENCES},
        "Same seller, uniform": {tuple([s] * MONTHS): 1.0 / len(SELLERS) for s in SELLERS},
    }

def history_distribution(policy, valuation, coalition, adaptive_increment=0):
    dist = defaultdict(float)
    for sequence, probability in policy.items():
        history = simulate(sequence, valuation, coalition, adaptive_increment)["history"]
        dist[history] += float(probability)
    return dict(dist)

def total_variation(p, q):
    return min(1.0, max(0.0, 0.5 * sum(abs(p.get(h, 0.0) - q.get(h, 0.0))
                                     for h in p.keys() | q.keys())))

def pair_tv(policy, coalition, adaptive_increment=0):
    return total_variation(history_distribution(policy, 500, coalition, adaptive_increment),
                           history_distribution(policy, 600, coalition, adaptive_increment))

def evaluate(policy, adaptive_increment=0):
    """Conditional ₹600 metrics. Max/min across fixed coalitions separately."""
    pairs = []
    for coalition in PAIRINGS:
        expected = defaultdict(float)
        for sequence, weight in policy.items():
            res = simulate(sequence, 600, coalition, adaptive_increment)
            for metric in ("payment", "surplus", "completed"):
                expected[metric] += weight * res[metric]
        pairs.append({"Coalition": " + ".join(coalition),
                      "TV": pair_tv(policy, coalition, adaptive_increment),
                      "Expected payment": expected["payment"],
                      "Expected surplus": expected["surplus"],
                      "Expected orders": expected["completed"]})
    return {
        "worst_tv": max(row["TV"] for row in pairs),
        "min_surplus": min(row["Expected surplus"] for row in pairs),
        "max_payment": max(row["Expected payment"] for row in pairs),
        "min_completion": min(row["Expected orders"] for row in pairs) / MONTHS,
        "pairs": pairs
    }

def solve_policy(delta):
    """Globally optimal (floating-point LP) for the finite fixed-price benchmark.

    Variables: probabilities on all 4^3 paths. Every high-valued buyer buys
    all 3 orders, and the low-valued buyer buys none. For a given pair,
    TV = P_high(at least one coalition receipt), exactly. Since every
    single-seller adversary is contained in a pair, pair constraints suffice
    here. Optimise expected *conditional high-buyer* payment.
    """
    if not 0 <= delta <= 1:
        raise ValueError("delta must be between 0 and 1")
    costs = np.asarray([sum(base_price(seller, m) for m, seller in enumerate(seq, 1))
                        for seq in SEQUENCES], dtype=float)
    exposure = np.asarray([[float(bool(set(seq).intersection(pair))) for seq in SEQUENCES]
                           for pair in PAIRINGS])
    result = linprog(costs, A_ub=exposure, b_ub=np.full(len(PAIRINGS), delta),
                     A_eq=np.ones((1, len(SEQUENCES))), b_eq=[1.0],
                     bounds=(0, None), method="highs")
    if not result.success:
        if result.status == 2:  # mathematically infeasible for this model
            return None
        raise RuntimeError("Optimisation did not complete: " + result.message)
    policy = {seq: float(w) for seq, w in zip(SEQUENCES, result.x) if w > 1e-10}
    z = sum(policy.values())
    policy = {seq: w / z for seq, w in policy.items()}
    check = evaluate(policy)
    if check["worst_tv"] > delta + 1e-7 or check["min_completion"] < 1 - 1e-7:
        raise RuntimeError("Solver returned a policy failing the independent checks.")
    return policy

def sample_sequence(policy, seed):
    rng = Random(int(seed))
    seqs = list(policy)
    return rng.choices(seqs, weights=[policy[s] for s in seqs], k=1)[0]

def describe_policy(policy):
    return [{"Three-month plan": " → ".join(seq), "Probability": p}
            for seq, p in sorted(policy.items(), key=lambda x: (-x[1], x[0]))]
