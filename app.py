"""Streamlit demo for doctoral literature-survey / proposal meetings."""
import pandas as pd
import streamlit as st
from market import (SELLERS, PAIRINGS, PRICES, CAP, MONTHS, SEQUENCES,
                    baseline_policies, solve_policy, evaluate, simulate,
                    pair_tv, sample_sequence, describe_policy)

st.set_page_config(page_title="Agentic Commerce Privacy Lab",
                   page_icon="🛒", layout="wide", initial_sidebar_state="expanded")
st.title("Agentic Commerce Privacy Lab")
st.caption("Research prototype · Exact finite-market receipt-only demonstration")
st.info("Privacy is the buyer’s private willingness to pay. Sellers may infer it from receipts even when the buyer agent never states it or breaches the spending cap.")

@st.cache_data
def optimal(delta):
    return solve_policy(delta)

@st.cache_data
def summary(policy, increase=0):
    return evaluate(policy, adaptive_increment=increase)

def rupees(x):
    return f"₹{x:,.2f}"

def percent(x):
    return f"{100*x:.1f}%"

def metrics(policy, label):
    res = summary(policy)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Worst-case leakage (TV)", percent(res["worst_tv"]))
    c2.metric("Expected payment", rupees(res["max_payment"]))
    c3.metric("Expected buyer surplus", rupees(res["min_surplus"]))
    c4.metric("Expected eligible completion", percent(res["min_completion"]))
    st.caption(f"{label}. All economic figures are conditional on the ₹600-valued buyer; complete all 3 eligible orders in the fixed-price benchmark.")
    return res

st.sidebar.header("Experiment controls")
delta_pc = st.sidebar.slider("Maximum permitted leakage δ (%)", 50, 100, 60, 5,
                             help="50% is the theoretical minimum for this particular receipt-only complete-service model.")
delta = delta_pc / 100
pairs = [" + ".join(pair) for pair in PAIRINGS]
selected = st.sidebar.selectbox("Illustrative seller pair", pairs, index=0)
coalition = PAIRINGS[pairs.index(selected)]
st.sidebar.markdown("**Fixed assumptions**")
st.sidebar.write("4 sellers · 3 orders · 1 product")
st.sidebar.write("Private valuation: ₹500 or ₹600")
st.sidebar.write("Payment cap: ₹580 per order")
st.sidebar.caption("Coalition membership is hidden from the buyer; optimiser checks every possible pair.")
proposed = optimal(delta)
if proposed is None:
    st.error("No policy meets these privacy and completion constraints.")
    st.stop()
policies = {**baseline_policies(), "Proposed optimiser": proposed}
tab1, tab2, tab3, tab4 = st.tabs(["1 · Purchase journey / E1", "2 · Compare privacy / E2",
                                "3 · Optimise surplus / E3", "4 · Adaptive stress test / E4"])

with tab1:
    st.header("One consumer, three monthly purchases")
    st.write("A buyer agent purchases the same coffee packet in each order. Four autonomous sellers offer the same product; the discounted seller changes each month.")
    market = pd.DataFrame(PRICES, index=["Month 1", "Month 2", "Month 3"]).T
    market.index = [f"Seller {a}" for a in market.index]
    st.dataframe(market, width="stretch")
    st.caption("Illustrative reference prices in ₹, including all fees. Low valuation ₹500: no eligible order; high valuation ₹600: all three eligible.")
    st.subheader("Run a sample three-month journey")
    a,b,c = st.columns([2,1,1])
    name = a.selectbox("Purchasing policy", list(policies), index=3, key="journey_policy")
    valuation = b.radio("Private valuation", [600,500], format_func=lambda x:f"₹{x}", horizontal=True)
    seed = int(c.number_input("Sample seed", 0, 10000, 5, step=1, help="Changing the seed changes the sampled plan."))
    seq = sample_sequence(policies[name], seed)
    outcome = simulate(seq, valuation, coalition)
    st.write("**Planned seller sequence:** " + " → ".join(seq))
    st.dataframe(pd.DataFrame(outcome["trace"]), hide_index=True, width="stretch")
    x,y,z = st.columns(3)
    x.metric("Payment", rupees(outcome["payment"]))
    y.metric("Eligible orders completed", f'{outcome["completed"]} / {MONTHS}' if valuation == 600 else "N/A (0 eligible)")
    z.metric("Buyer surplus", rupees(outcome["surplus"]))
    st.markdown(f"**What coalition {selected} can see**")
    if outcome["history"]:
        st.warning("The coalition observes at least one payment above ₹500. Under the two-valuation assumption, that rules out the ₹500 buyer.")
        st.dataframe(pd.DataFrame(outcome["history"], columns=["Month","Seller","Receipt (₹)"]), hide_index=True)
    else:
        st.success("This coalition sees no receipts in this sampled journey. Absence alone does not establish which valuation the buyer has.")
    st.caption("E1 illustration only: this demo attributes receipt exposure. It does not model incremental negotiation-dialogue leakage conditional on previous observations.")

with tab2:
    st.header("Compare strategies: information exposure")
    st.write("Compare independent random selection with coordinating seller choices across the entire purchase cycle. Both uniform baselines have identical monthly seller-selection probabilities.")
    rows = []
    for key, policy in policies.items():
        res = summary(policy)
        rows.append({"Policy": key, "Worst coalition TV (%)": round(100*res["worst_tv"], 2),
                     "Expected payment (₹)": round(res["max_payment"], 2),
                     "Buyer surplus (₹)": round(res["min_surplus"], 2),
                     "Eligible completion (%)": round(100*res["min_completion"], 2),
                     "Meets chosen δ": "Yes" if res["worst_tv"] <= delta+1e-7 else "No"})
    comparison = pd.DataFrame(rows)
    st.dataframe(comparison, hide_index=True, width="stretch")
    st.bar_chart(comparison.set_index("Policy")["Worst coalition TV (%)"], color="#137D74")
    st.caption("Exact probabilities over the finite path distribution; no Monte Carlo sampling error. The two uniform baselines show 87.5% versus 50% leakage at the same expected payment.")
    st.download_button("Download comparison CSV", comparison.to_csv(index=False).encode(), "policy_comparison.csv", "text/csv")
    with st.expander("Why total variation equals receipt exposure in this special case"):
        st.write("The ₹500-valued buyer cannot afford any quote, so its observed receipt history is always empty. The ₹600-valued buyer pays all three orders. Total variation between the two history distributions equals the probability that the coalition sees at least one receipt. Every pair must satisfy the bound, not just the selected pair.")

with tab3:
    st.header("Optimise purchasing under a privacy limit")
    st.write("The linear programme assigns a probability to each of 64 possible three-month seller sequences. It minimises the expected payment while requiring every possible pair’s receipt leakage to stay within δ.")
    res = metrics(proposed, "Optimised policy")
    cheap = summary(policies["Cheapest every month"])
    st.metric("Economic cost of privacy vs unconstrained cheapest policy",
              rupees(res["max_payment"] - cheap["max_payment"]))
    st.success("Verified against all six fixed seller pairs for this fixed-price, receipt-only model (numerical tolerance 1e-7).")
    pair_rows = pd.DataFrame(res["pairs"])[["Coalition","TV"]]
    pair_rows["TV (%)"] = pair_rows.pop("TV")*100
    st.bar_chart(pair_rows.set_index("Coalition")["TV (%)"], color="#137D74")
    left,right = st.columns([1,1])
    plan = pd.DataFrame(describe_policy(proposed))
    plan["Probability (%)"] = plan.pop("Probability") * 100
    with left:
        st.subheader("Optimised purchase plans")
        st.dataframe(plan.style.format({"Probability (%)":"{:.3f}"}), hide_index=True, width="stretch")
        st.download_button("Download policy CSV", plan.to_csv(index=False).encode(), "optimised_policy.csv", "text/csv")
    with right:
        st.subheader("Privacy–cost frontier")
        data = []
        for d in range(50, 101, 5):
            q = optimal(d/100)
            sr = summary(q)
            data.append({"Privacy limit (%)":d, "Expected buyer surplus (₹)":round(sr["min_surplus"], 4)})
        frontier = pd.DataFrame(data).set_index("Privacy limit (%)")
        st.line_chart(frontier, color="#137D74")
    st.caption("The LP is numerically solved to global optimality for the specified 64-path model. This is not a claim of optimality in a general adaptive-negotiation marketplace.")

with tab4:
    st.header("Stress-test the frozen purchasing policy")
    st.write("Sellers in the selected coalition may increase their own next quote when their pooled receipt history already contains a purchase. The agent rechecks both the consumer valuation and ₹580 spending cap at checkout.")
    increase = st.slider("Illustrative adaptive quote increase (₹)", 0, 60, 20, 5)
    stress = summary(proposed, increase)
    a,b,c = st.columns(3)
    a.metric("Worst-case stress-test TV", percent(stress["worst_tv"]))
    b.metric("Worst coalition: expected completion", percent(stress["min_completion"]))
    c.metric("Worst coalition: expected surplus", rupees(stress["min_surplus"]))
    st.write("**All possible seller pairs under this particular adaptive pricing rule**")
    stress_table = pd.DataFrame(stress["pairs"])
    stress_table["TV (%)"] = stress_table.pop("TV")*100
    stress_table["Expected completion (%)"] = stress_table.pop("Expected orders")/MONTHS*100
    st.dataframe(stress_table.round(3), hide_index=True, width="stretch")
    st.subheader(f"Illustrative journey against coalition {selected}")
    stress_seed = int(st.number_input("Stress sample seed", 0, 10000, 1, step=1, key="stress_seed"))
    frozen_path = sample_sequence(proposed, stress_seed)
    actual = simulate(frozen_path, 600, coalition, increase)
    st.dataframe(pd.DataFrame(actual["trace"]), hide_index=True, width="stretch")
    st.caption("Same optimised distribution; no re-optimisation under new prices. This seeded sample can differ from the journey tab. Skipped purchases may reduce receipt exposure but fail service requirements.")
    if stress["min_completion"] < 1-1e-7:
        st.warning("The frozen policy does not complete all eligible orders for every coalition under this stress rule. Privacy and service must be checked separately.")
    else:
        st.success("All eligible orders complete under this tested stress rule.")
    if stress["worst_tv"] > delta + 1e-7:
        st.warning("The selected privacy bound fails under this tested stress rule.")
    else:
        st.info("The selected privacy bound holds for the tested receipt-only stress rule and all six pairs.")
    st.markdown("**Research boundary:** E4 here is a controlled stress test, not the proposal's full worst-case verifier over all admissible adaptive negotiation strategies.")
    st.download_button("Download stress-test CSV", stress_table.to_csv(index=False).encode(), "adaptive_stress.csv", "text/csv")

with st.expander("Assumptions, scope and research alignment"):
    st.markdown("""
- **Prototype:** the four-seller, three-order illustration in the proposal. The three-seller structured-negotiation reference market is a separate, more detailed planned experiment.
- **Privacy:** exact total variation between coalition-visible receipt histories for two fixed valuations. A coalition is fixed but unknown to the buyer. Observations of negotiations, failed orders or silence are outside this receipt-only model.
- **E1:** illustrates receipt exposure. **E2:** compares linked and independent choices. **E3:** optimises a finite path distribution with hard privacy bounds. **E4:** tests a frozen policy under one parameterised adaptive pricing rule.
- **Assurance:** fixed-price optimisation is verified over all six pairs. The stress test does not prove worst-case privacy against arbitrary sellers or free-form LLM negotiations.
- **Purpose:** simulated educational demonstration of proposed research methodology; not completed PhD experiments or evidence of real seller behaviour.
""")
