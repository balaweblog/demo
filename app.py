"""A guided, simulated consumer shopping journey with research evidence."""
import pandas as pd
import streamlit as st
from market import (SELLERS, PAIRINGS, PRICES, CAP, MONTHS, SEQUENCES,
                    baseline_policies, solve_policy, evaluate, simulate,
                    pair_tv, sample_sequence, describe_policy, base_price,
                    history_distribution)

st.set_page_config(page_title="Coffee shopping agent | PhD research demo",
                   page_icon="☕", layout="wide", initial_sidebar_state="expanded")

@st.cache_data
def optimal(delta):
    return solve_policy(delta)

@st.cache_data
def summary(policy, increase=0):
    return evaluate(policy, adaptive_increment=increase)

def rs(value):
    return f"₹{value:,.2f}"

def pct(value):
    return f"{100*value:.1f}%"

STEPS = [
    "1. Tell your shopping agent",
    "2. Let the agent shop",
    "3. Discover the privacy problem",
    "4. Try the research solution",
    "5. Run the experiments",
]
if "stage" not in st.session_state:
    st.session_state.stage = STEPS[0]

def goto(step):
    st.session_state.stage = step

st.sidebar.title("Consumer journey")
stage = st.sidebar.radio("Walkthrough", STEPS, key="stage")
st.sidebar.divider()
st.sidebar.subheader("Your shopping preferences")
valuation = st.sidebar.radio("Private willingness to pay", [600, 500],
                             format_func=lambda v: f"₹{v} per packet",
                             help="Only the simulated buyer agent receives this value.")
st.sidebar.caption("Authorised payment cap: ₹580 per order. Three monthly orders.")
st.sidebar.subheader("Research controls")
delta_pc = st.sidebar.slider("Maximum acceptable valuation leakage (%)", 50, 100, 60, 5,
                             help="50% is the minimum feasible TV in this simplified market when every high-type order completes.")
delta = delta_pc / 100
pairs = [" + ".join(p) for p in PAIRINGS]
selected_pair = st.sidebar.selectbox("Inspect seller coalition", pairs, index=0,
                                    help="Visible to you as the experimenter, not to the simulated buyer agent.")
coalition = PAIRINGS[pairs.index(selected_pair)]
seed = int(st.sidebar.number_input("Reproducible policy sample", min_value=0, max_value=10000, value=5))
st.sidebar.caption("The policy is optimised for all possible seller pairs, not for the inspected pair.")

policies = baseline_policies()
standard = policies["Cheapest every month"]
proposed = optimal(delta)
if proposed is None:
    st.error("The selected privacy and full-completion requirements are infeasible.")
    st.stop()
policies["Proposed optimiser"] = proposed
normal = summary(standard)
private = summary(proposed)
std_path = ("A", "B", "C")
protected_path = sample_sequence(proposed, seed)
std_journey = simulate(std_path, valuation, coalition)
protected_journey = simulate(protected_path, valuation, coalition)

def eligible_label(res):
    return f'{res["completed"]}/3' if valuation == 600 else "N/A (0 eligible)"

def comparison_table():
    records = []
    for name, policy in policies.items():
        result = summary(policy)
        records.append({
            "Purchasing strategy":name,
            "Worst coalition TV (%)":round(result["worst_tv"]*100, 5),
            "Expected payment (₹)":round(result["max_payment"], 2),
            "Buyer surplus (₹)":round(result["min_surplus"], 2),
            "Completion (%)":round(result["min_completion"]*100, 2),
            "Meets δ":"Yes" if result["worst_tv"] <= delta+1e-7 else "No"})
    return pd.DataFrame(records)

def receipt_table(res):
    if res["history"]:
        st.dataframe(pd.DataFrame(res["history"], columns=["Month","Seller","Paid (₹)"]),
                     hide_index=True, width="stretch")
    else:
        st.info("No purchase receipt is visible to this seller pair in this sample.")

def trace_table(res, short=False):
    df = pd.DataFrame(res["trace"])
    if short:
        df = df[["Month","Seller","Final quote","Action","Payment","Coalition receipt"]]
    st.dataframe(df, hide_index=True, width="stretch")

def research_lens(title, body):
    with st.container(border=True):
        st.markdown(f"**Research lens — {title}**")
        st.write(body)

def kpis(res):
    a,b,c=st.columns(3)
    a.metric("Paid (sample)", rs(res["payment"]))
    b.metric("Eligible orders filled", eligible_label(res))
    c.metric("Visible receipts", len(res["history"]))

st.title("My autonomous coffee shopping agent")
st.caption("Consumer walkthrough · Hypothetical marketplace · No real orders or payments")
pos = STEPS.index(stage)
st.progress((pos + 1)/len(STEPS), text=f"Step {pos+1} of {len(STEPS)}")
st.divider()

if pos == 0:
    st.header("Tell your agent what you need")
    with st.chat_message("user"):
        st.markdown("**Buy one packet of the same coffee every month for the next three months.**")
        st.write("Find a good price from available sellers. Never spend more than ₹580 per packet including fees. Don't tell sellers my private willingness to pay.")
    with st.chat_message("assistant"):
        st.write(f"I'll handle your recurring orders. Your private willingness to pay is ₹{valuation}; your authorised cap is ₹{CAP}. I will never pay more than ₹{min(valuation,CAP)} for any packet.")
        st.write("I'll request offers from four simulated seller agents and compare their quotes.")
    a,b,c=st.columns(3)
    a.metric("Product", "Coffee")
    b.metric("Order schedule", "3 months")
    c.metric("Payment ceiling", f"₹{min(valuation,CAP)}")
    with st.container(border=True):
        st.subheader("Your information stays with your buyer agent")
        left,right=st.columns(2)
        with left:
            st.markdown("**Private buyer information**")
            st.write(f"Valuation: ₹{valuation}  \nAuthorised cap: ₹{CAP}  \nSampled purchasing plan")
        with right:
            st.markdown("**Seller-side information**")
            st.write("Product inquiry and final offer  \nOrder, payment receipt if purchased  \nPotentially shared receipt records")
        st.caption("The dialogue is illustrative; the quantitative prototype measures only settlement receipts, not the inquiry or offer messages.")
    research_lens("Spending authority does not guarantee privacy",
                  "The agent can follow every payment instruction and still reveal willingness to pay through its actions. The research protects the information revealed across repeated purchases.")
    st.button("Start shopping →", type="primary", on_click=goto, args=(STEPS[1],), width="stretch")

elif pos == 1:
    st.header("Let the ordinary buyer agent shop")
    st.write("The ordinary agent chooses the cheapest final quote each month, without planning for cumulative valuation privacy.")
    month=st.radio("Shopping month", [1,2,3], format_func=lambda x:f"Month {x}", horizontal=True, key="month")
    with st.chat_message("assistant"):
        st.write(f"Month {month}: I asked the four seller agents for a quote on the same packet of coffee. These are the final simulated offers.")
    seller_cols=st.columns(4)
    chosen=std_path[month-1]
    for i,seller in enumerate(SELLERS):
        with seller_cols[i]:
            with st.container(border=True):
                st.markdown(f"**Seller {seller}**")
                st.metric("Final offer", f"₹{base_price(seller,month)}")
                if seller == chosen:
                    st.success("Cheapest quote")
                else:
                    st.caption("Alternative seller")
    row=std_journey["trace"][month-1]
    with st.chat_message("assistant"):
        if row["Payment"]:
            st.write(f"I chose Seller {chosen} at ₹{row['Final quote']}. Checkout passed both limits. Your simulated order is complete.")
        else:
            st.write(f"The cheapest price is ₹{row['Final quote']}, above your effective ₹{min(valuation,CAP)} limit. I skipped this order.")
    st.subheader(f"Order history through month {month}")
    visible=pd.DataFrame(std_journey["trace"][:month])[["Month","Seller","Final quote","Action","Payment"]]
    st.dataframe(visible, hide_index=True, width="stretch")
    a,b=st.columns(2)
    a.metric("Total paid so far", rs(visible["Payment"].sum()))
    b.metric("Over-limit payments", "0")
    research_lens("Unprotected baseline",
                  "A price-minimising agent chooses A, B and C in sequence. It obeys both spending limits, but successive settlements may expose the consumer's private valuation.")
    st.button("See what the sellers learned →", type="primary", on_click=goto, args=(STEPS[2],), width="stretch")

elif pos == 2:
    st.header("Discover the hidden privacy problem")
    st.write("Switch perspective from the buyer agent to two sellers that pool the records they observe.")
    left,right=st.columns([1,1])
    with left:
        with st.container(border=True):
            st.subheader("Buyer-side view")
            st.write(f"The ordinary agent follows the cheapest plan **{' → '.join(std_path)}**.")
            kpis(std_journey)
            st.success("Every payment respects both authorised limits.")
    with right:
        with st.container(border=True):
            st.subheader(f"Seller coalition {selected_pair}")
            receipt_table(std_journey)
            if std_journey["history"]:
                st.warning("At least one receipt is above ₹500. Under the two-valuation model, the coalition can rule out the ₹500-valued buyer and infer the ₹600 type.")
            else:
                st.info("This sampled history is empty. No receipt alone does not prove a low valuation, because an alternative policy may also hide purchases from this pair.")
    st.markdown("### What makes this a research problem?")
    p1,p2,p3=st.columns(3)
    with p1:
        st.markdown("**1. Settlement disclosure**")
        st.write("A completed payment can reveal information even without disclosing a private valuation explicitly.")
    with p2:
        st.markdown("**2. Coalition exposure**")
        st.write("Different sellers can pool receipts from several orders and distinguish the two buyer types.")
    with p3:
        st.markdown("**3. Future price adaptation**")
        st.write("Sellers may use the shared records to adjust their next quote. This is a hypothetical risk, demonstrated later.")
    st.markdown("### A seller adapts the next offer (hypothetical)")
    risk = simulate(std_path, valuation, coalition, adaptive_increment=20)
    changed = next((row for row in risk["trace"] if row["Final quote"] != row["Reference quote"]), None)
    if changed:
        with st.chat_message("assistant"):
            st.write(f"Month {changed['Month']}: Seller {changed['Seller']} has access to a previous coalition receipt. In the illustrative adaptive rule it increases the offer from ₹{changed['Reference quote']} to ₹{changed['Final quote']}.")
            if changed["Payment"]:
                st.write(f"The new quote still fits your payment ceiling, so the ordinary agent settles at ₹{changed['Payment']}. You pay more because of the hypothetical price adaptation.")
            else:
                st.write("The adjusted quote now exceeds the authorised payment ceiling, so I skip the checkout.")
        rr1,rr2=st.columns(2)
        rr1.metric("Original offer", f"₹{changed['Reference quote']}")
        rr2.metric("Hypothetical adaptive offer", f"₹{changed['Final quote']}", delta="+₹20", delta_color="inverse")
    else:
        st.info("No later coalition offer changes for this selected pair and valuation under the illustrative +₹20 rule. Choose valuation ₹600 and coalition A + B to see the scenario.")
    st.caption("A deliberately specified price-response rule, not evidence that any real seller increases prices.")
    st.error("The ordinary cheapest-seller plan has 100% worst-case receipt-only valuation leakage in this specific market: every possible pair observes at least one receipt when the high-valued buyer completes all orders.")
    research_lens("Research gap / E1",
                  "Measure the incremental disclosure from negotiation and settlement, including cumulative observations by adaptive coalitions. This simplified prototype measures receipt-only leakage; negotiation attribution is planned research.")
    st.button("Try the proposed privacy-aware buyer →", type="primary", on_click=goto, args=(STEPS[3],), width="stretch")

elif pos == 3:
    st.header("Try the proposed privacy-aware buyer agent")
    with st.chat_message("user"):
        st.write(f"Keep buying my coffee, but limit what any two cooperating sellers can infer. I accept a maximum leakage of {delta_pc}% in the specified model.")
    with st.chat_message("assistant"):
        st.write("Instead of choosing only the cheapest seller today, I'll plan all three purchases together. I will optimise a distribution over seller sequences, verify the receipt-only privacy limit across all possible pairs, sample one plan privately and check each checkout.")
    st.subheader("Same customer request, two purchasing approaches")
    baseline,solution=st.columns(2)
    with baseline:
        with st.container(border=True):
            st.markdown("### Ordinary shopping agent")
            st.caption("Cheapest seller every month")
            st.markdown("**" + " → ".join(std_path) + "**")
            trace_table(std_journey, True)
            kpis(std_journey)
            st.error(f"Worst-case TV: {pct(normal['worst_tv'])}")
    with solution:
        with st.container(border=True):
            st.markdown("### Research shopping agent")
            st.caption("One private sample from the optimised purchasing policy")
            st.markdown("**" + " → ".join(protected_path) + "**")
            trace_table(protected_journey, True)
            kpis(protected_journey)
            st.success(f"Worst-case TV: {pct(private['worst_tv'])} (limit {delta_pc}%)")
    st.caption("The two traces are individual illustrative outcomes, not expected values. Change the reproducible sample seed or coalition in the sidebar to explore alternatives.")
    st.subheader("What the proposed policy achieves across all possible journeys")
    m1,m2,m3,m4=st.columns(4)
    m1.metric("Worst-case leakage", pct(private["worst_tv"]), delta=f"{(private['worst_tv']-normal['worst_tv'])*100:.1f} pp", delta_color="inverse")
    m2.metric("Expected payment",rs(private["max_payment"]))
    m3.metric("Expected buyer surplus",rs(private["min_surplus"]))
    m4.metric("Privacy cost",rs(private["max_payment"]-normal["max_payment"]))
    st.caption("Expected payment, surplus and privacy cost are conditional on the ₹600-valued buyer. The fixed-price model satisfies all three of its eligible orders.")
    research_lens("Proposed solution / E2 and E3",
                  "The optimiser balances discount opportunities and information exposure by choosing a probability distribution over all 64 possible three-month seller paths. This is a model-specific, numerically solved linear programme; the full PhD proposes richer negotiation policies and an adaptive verifier.")
    st.button("Show the experiments and evidence →", type="primary", on_click=goto, args=(STEPS[4],), width="stretch")

else:
    st.header("Research experiments: show the evidence")
    st.write("Keep the same shopping task and compare the research outputs against matched baselines.")
    e1,e2,e3,e4=st.tabs(["E1 · Disclosure","E2 · Privacy feasibility","E3 · Economic optimisation","E4 · Adaptive pricing"])
    with e1:
        st.subheader("Does a receipt reveal the buyer's valuation?")
        st.write(f"Inspect coalition **{selected_pair}** under the receipt-only observation model. The low-valued buyer cannot pay any offered quote; its visible receipt history is always empty.")
        records=[]
        for name,policy in [("Ordinary cheapest",standard),("Privacy-aware",proposed)]:
            for val in (500,600):
                d=history_distribution(policy,val,coalition)
                records.append({"Policy":name,"Private valuation (₹)":val,
                                "P(no observed receipt) (%)":round(100*d.get((),0),2),
                                "P(at least one receipt) (%)":round(100*(1-d.get((),0)),2),
                                "TV for selected pair (%)":round(pair_tv(policy,coalition)*100,2)})
        st.dataframe(pd.DataFrame(records),hide_index=True,width="stretch")
        st.caption("Because the low-type receipt history is always empty, total variation (TV) equals the high buyer's probability that the pair sees at least one receipt.")
        research_lens("Experiment 1", "Quantify disclosure from settlement. Full attribution of negotiation, pooling timing and adaptive replies remains planned research.")
    with e2:
        st.subheader("Can coordinated purchases reduce leakage?")
        st.write("Both uniform policies give each seller a 25% monthly selection probability. Only the dependence across repeated purchases changes.")
        comp=comparison_table()
        st.dataframe(comp,hide_index=True,width="stretch")
        st.bar_chart(comp.set_index("Purchasing strategy")["Worst coalition TV (%)"], color="#147D73")
        st.success("In this finite model: independent uniform = 87.5% leakage; same-seller uniform = 50%. Both have equal expected high-buyer payment ₹1,687.50.")
        st.download_button("Download comparison CSV",comp.to_csv(index=False).encode(),"policy_comparison.csv","text/csv")
        research_lens("Experiment 2", "Study feasible privacy levels and the effect of linked instead of independent purchasing at a matched service requirement.")
    with e3:
        st.subheader("What is the minimum economic cost of privacy?")
        a,b,c,d=st.columns(4)
        a.metric("Privacy limit δ", f"{delta_pc}%")
        b.metric("Worst-case TV", pct(private["worst_tv"]))
        c.metric("Optimal expected surplus", rs(private["min_surplus"]))
        d.metric("Cost of privacy", rs(private["max_payment"]-normal["max_payment"]))
        st.caption("Conditional high-buyer economic quantities. Fixed-price completion is 100%.")
        checks=pd.DataFrame(private["pairs"])[["Coalition","TV"]]
        checks["TV (%)"]=checks.pop("TV")*100
        checks["Meets limit"]=checks["TV (%)"].map(lambda t:"Pass" if t<=delta_pc+1e-5 else "Fail")
        p,q=st.columns(2)
        with p:
            st.markdown("**Check all six seller pairs**")
            st.dataframe(checks.round(3),hide_index=True,width="stretch")
            st.markdown("**Non-zero probability plans**")
            plan=pd.DataFrame(describe_policy(proposed))
            plan["Probability (%)"]=plan.pop("Probability")*100
            st.dataframe(plan.round(4),hide_index=True,width="stretch")
            st.download_button("Download optimised plans CSV",plan.to_csv(index=False).encode(),"optimised_plans.csv","text/csv")
        with q:
            st.markdown("**Privacy–surplus frontier**")
            data=[]
            for dlt in range(50,101,5):
                p_opt=optimal(dlt/100)
                data.append({"Permitted leakage (%)":dlt,"Expected buyer surplus (₹)":summary(p_opt)["min_surplus"]})
            st.line_chart(pd.DataFrame(data).set_index("Permitted leakage (%)"),color="#147D73")
            st.caption("Lower permitted leakage means stronger privacy; higher surplus means more economic value for the buyer.")
        research_lens("Experiment 3", "A linear programme minimises expected payment subject to full eligible completion and coalition privacy constraints. The optimum and verified bound apply only to the defined fixed-price receipt model.")
    with e4:
        st.subheader("What if the seller adapts its next price?")
        st.write("Freeze the optimised policy. In this illustrative stress rule a coalition member adds a surcharge to its later offer after observing any pooled receipt. The buyer agent skips a checkout if the new quote exceeds either limit.")
        inc=st.slider("Simulated adaptive quote increase (₹)",0,60,20,5)
        stress_seed=int(st.number_input("Stress-test sample seed",0,10000,1))
        adaptive_seq=sample_sequence(proposed,stress_seed)
        case=simulate(adaptive_seq,valuation,coalition,inc)
        st.markdown(f"**Consumer view against coalition {selected_pair}** · {' → '.join(adaptive_seq)}")
        trace_table(case)
        p,q=st.columns(2)
        with p:
            st.markdown("**Ordinary cheapest policy**")
            n=summary(standard,inc)
            st.metric("Worst-case receipt TV",pct(n["worst_tv"]))
            st.metric("Worst-case eligible completion",pct(n["min_completion"]))
            st.metric("Worst-case expected surplus",rs(n["min_surplus"]))
        with q:
            st.markdown("**Frozen privacy-aware policy**")
            v=summary(proposed,inc)
            st.metric("Worst-case receipt TV",pct(v["worst_tv"]))
            st.metric("Worst-case eligible completion",pct(v["min_completion"]))
            st.metric("Worst-case expected surplus",rs(v["min_surplus"]))
        st.caption("Across all six coalitions, conditional on high valuation for surplus and service. A lower TV after checkout failures does not automatically constitute an acceptable policy.")
        if v["min_completion"] < 1-1e-7:
            st.warning("Completion falls below full service for at least one coalition under this rule. A privacy-aware verifier must check service independently.")
        else:
            st.success("Full service holds under the selected stress rule.")
        vv=pd.DataFrame(v["pairs"])
        vv["TV (%)"]=vv.pop("TV")*100
        vv["Expected eligible completion (%)"]=vv.pop("Expected orders")/MONTHS*100
        st.dataframe(vv.round(3),hide_index=True,width="stretch")
        st.download_button("Download stress-test CSV",vv.to_csv(index=False).encode(),"stress_test.csv","text/csv")
        research_lens("Experiment 4", "This is a parameterised stress test of one pricing rule, not a worst-case verifier over every permissible adaptive seller strategy. The full verifier is a planned scientific contribution.")
    st.divider()
    st.subheader("Expected research contributions")
    st.markdown("""
- A formal valuation-leakage model and mathematical bounds for repeated purchasing.
- A privacy-constrained optimiser for seller selection, negotiation and settlement.
- A verifier for all admissible adaptive seller strategies in the defined model.
- Reproducible experiments measuring leakage, surplus, completion and verification scalability.
""")
    st.caption("The first two are illustrated by the restricted model above. The general adaptive verification and full experimental programme remain proposed.")
    st.button("Restart the consumer walkthrough",type="primary",on_click=goto,args=(STEPS[0],),width="stretch")

st.divider()
nav1,nav2=st.columns(2)
if pos > 0:
    nav1.button("← Previous step",key="back",on_click=goto,args=(STEPS[pos-1],))
if pos < len(STEPS)-1:
    nav2.button("Next step →",key="next",on_click=goto,args=(STEPS[pos+1],))
with st.expander("Scientific scope and validity"):
    st.markdown("""
- **Reference illustration:** four sellers, three identical coffee purchases, two fixed valuations (₹500 or ₹600) and one authorised ₹580 payment cap. No real orders, sellers, money, or customer information are used.
- **Receipt-only observation:** the experiment models receipts, not dialogue, timing, refusals or silence as separate disclosures. Scripted shopping chat explains the scenario; no live LLM negotiation happens.
- **Guarantee:** at fixed prices, exact discrete history distributions give TV for every seller pair. The finite LP checks all six pairs; single-seller coalitions are covered by their pair supersets in this specific model.
- **Adaptive stress test:** deterministic quote increases after observed receipts, without re-optimising. The proposal's three-seller structured-negotiation reference market and full worst-case verifier are separate future implementation work.
- **Interpretation:** this is a reproducible teaching prototype, not completed adaptive-market research or empirical evidence of real-world seller behaviour.
""")
