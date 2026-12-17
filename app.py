"""Conversational coffee concierge and reproducible research monitor."""
import re
import pandas as pd
import streamlit as st
from market import (SELLERS, PAIRINGS, CAP, MONTHS, base_price, baseline_policies,
                    solve_policy, evaluate, simulate, sample_sequence, describe_policy,
                    history_distribution, total_variation)

st.set_page_config(page_title="Coffee Concierge · Research demo", page_icon="☕",
                   layout="wide", initial_sidebar_state="collapsed")

@st.cache_data
def optimal(delta):
    return solve_policy(delta)

@st.cache_data
def summary(policy, increment=0):
    return evaluate(policy, adaptive_increment=increment)

def rupees(n):
    return f"₹{n:,.2f}" if n % 1 else f"₹{n:,.0f}"

def pct(n):
    return f"{100*n:.1f}%"

st.markdown("""
<style>
.block-container {max-width: 1440px; padding-top: 1.5rem; padding-bottom: 2rem;}
div[data-testid="stChatMessage"] {border-radius: 14px;}
div[data-testid="stMetricValue"] {font-size: 1.55rem;}
div[data-testid="stMetricLabel"] {font-size: .82rem;}
div[data-testid="stChatInput"] {border-radius: 16px;}
.stButton > button {border-radius: 10px; font-weight: 550;}
[data-testid="stSidebar"] {border-right: 1px solid #d9e2df;}
.brand {font-size: 1.45rem; font-weight: 780; color: #17493e; letter-spacing: -.04em}
.brand small {font-size: .75rem; letter-spacing: .03em; font-weight: 500; color: #667671; margin-left: 8px}
.offer {border: 1px solid #dbe5e0; border-radius: 12px; padding: 12px; height: 100%; background: #fff}
.offer.chosen {border: 2px solid #27846e; background: #f0faf5}
.offer .shop {font-size: .79rem; font-weight: 600; color: #506c62}
.offer .price {font-size: 1.55rem; font-weight: 750; color: #173c33; margin: 4px 0}
.offer .status {font-size: .75rem; color: #58736a; min-height: 2.3rem}
.research-head {font-size: 1.05rem; font-weight: 750; color: #17493e}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="brand">☕ Coffee Concierge <small>SHOPPING AGENT</small></div>', unsafe_allow_html=True)
st.caption("Interactive prototype · Synthetic marketplace · No real orders or payments")
mode = st.radio("Shopping agent", ["Ordinary (lowest price)", "Privacy-aware (proposed)"], index=1,
                horizontal=True, help="Changing agent starts a new shopping session. The proposed agent samples a coordinated optimal plan.")
with st.sidebar:
    st.header("Shopping settings")
    st.caption("A simulated recurring coffee order.")
    valuation = st.radio("Private willingness to pay per order", [600, 500], format_func=lambda v: rupees(v))
    st.caption("Authorised payment cap: ₹580 per order.")
    st.divider()
    st.subheader("Research settings")
    delta_pc = st.slider("Maximum receipt leakage (%)", 50, 100, 60, 5,
                         help="50% is the minimum feasible bound in this full-completion benchmark.")
    seed = int(st.number_input("Reproducible sample seed", 0, 10000, 5))
    pair_names = [" + ".join(p) for p in PAIRINGS]
    pair_name = st.selectbox("Inspect seller coalition", pair_names,
                             help="Observer only; the agent optimises against every pair.")
    st.caption("Changing agent, valuation, bound or seed starts a new shopping session.")
    new_session = st.button("New shopping session", width="stretch")

delta = delta_pc / 100
coalition = PAIRINGS[pair_names.index(pair_name)]
policies = baseline_policies()
standard = policies["Cheapest every month"]
proposed = optimal(delta)
if proposed is None:
    st.error("No feasible policy meets this privacy and completion requirement.")
    st.stop()
policies["Proposed optimiser"] = proposed
active_policy = proposed if mode.startswith("Privacy") else standard
path = sample_sequence(active_policy, seed)
normal, private = summary(standard), summary(proposed)
active = summary(active_policy)
journey = simulate(path, valuation, coalition)
settings = (mode, valuation, delta_pc, seed)

def reset():
    st.session_state["messages"] = []
    st.session_state["orders_seen"] = 0
    st.session_state["searched"] = False
    st.session_state["shopping_settings"] = settings

if new_session or st.session_state.get("shopping_settings") != settings:
    reset()

def add(role, content, **extras):
    st.session_state.messages.append({"role":role, "content":content, **extras})

def order_now():
    n = st.session_state.orders_seen
    if n >= MONTHS:
        add("assistant", "All three scheduled orders have been processed. Start a new shopping session to try another policy.")
        return
    if not st.session_state.searched:
        add("assistant", "Let's first compare the available coffee offers. Search for coffee and then confirm the suggested order.")
        return
    r = journey["trace"][n]
    seller, offer, payment = r["Seller"], r["Final quote"], r["Payment"]
    if payment:
        content = (f"Your simulated order for month {n+1} is confirmed. One packet of coffee from Seller {seller}, "
                   f"for **{rupees(payment)}**. The payment is within your authorised limit.")
    else:
        content = (f"I skipped month {n+1}: Seller {seller}'s quote is {rupees(offer)}, exceeding "
                   f"your effective payment limit of {rupees(min(valuation,CAP))}. Nothing was charged.")
    add("assistant", content, kind="receipt", month=n+1)
    st.session_state.orders_seen += 1
    st.session_state.searched = False
    if st.session_state.orders_seen == MONTHS:
        add("assistant", "Your three-month shopping cycle is complete. You can review your receipts or compare the two shopping agents.")
    else:
        add("assistant", f"Ready for month {n+2}. Ask me to find the next coffee offer.")

def handle(prompt):
    prompt = prompt.strip()
    if not prompt:
        return
    add("user", prompt)
    q = prompt.lower()
    n = st.session_state.orders_seen
    # In this finite demo, arbitrary input never changes authorised payment limits,
    # place orders outside the fixture, or silently authorise a transaction.
    if q in {"buy suggested coffee", "buy this coffee", "buy it", "confirm order", "place order", "confirm purchase", "buy now"}:
        order_now()
    elif any(s in q for s in ("receipt", "history", "total paid", "my orders", "order status")):
        if n == 0:
            add("assistant", "You haven't placed any simulated orders yet.")
        else:
            add("assistant", "Here is your simulated order history.", kind="history", through=n)
    elif any(s in q for s in ("compare agent", "compare the", "privacy", "coalition", "research", "experiment", "leakage", "why not cheapest", "why did")) and "coffee" not in q:
        add("assistant", "A lowest-price agent always shops at the cheapest seller, which can link your purchases across cooperating sellers. "
            "The research agent randomises a coordinated three-month plan to limit that inference. It does not send your private valuation to sellers. "
            "Here is the exact model comparison; the right panel explains the four experiments.", kind="comparison")
    elif any(s in q for s in ("cancel", "don't buy", "do not buy", "stop order", "no purchase")):
        st.session_state.searched = False
        add("assistant", "No new order will be placed. Search again if you want to resume the simulation. Previously completed illustrative orders remain in your history.")
    elif ("coffee" in q or "next month" in q or "next order" in q or "next offer" in q or
          q in {"search", "shop", "find offers", "show offers", "compare prices"}):
        if n >= MONTHS:
            add("assistant", "Your recurring order cycle is finished. Use New shopping session to run it again.")
            return
        # Do not presume that a new chat budget is compatible with the fixed model.
        amount = re.search(r"(?:under|below|within|budget(?: of)?|maximum|max|up to)\s*(?:₹|rs\.?|inr)?\s*([0-9,]+)", q)
        if amount and int(amount.group(1).replace(",", "")) < min(valuation, CAP):
            st.session_state.searched = False
            add("assistant", "Your requested limit is lower than the current simulation settings. "
                "I will not place an order against that request. This fixed-price prototype uses a ₹580 authorised cap "
                "and ₹500/₹600 private valuations; adjust the private valuation in the settings or start a new scenario.")
            return
        st.session_state.searched = True
        m = n+1
        seller = path[n]
        quote = base_price(seller, m)
        cheapest = min(SELLERS, key=lambda s: base_price(s, m))
        text = f"I found four sellers offering the same coffee for month {m}."
        if mode.startswith("Privacy") and seller != cheapest:
            text += (f" I suggest **Seller {seller} at {rupees(quote)}** rather than Seller {cheapest}, "
                     "to follow the privacy-aware purchasing plan.")
        else:
            text += f" I suggest **Seller {seller} at {rupees(quote)}**."
        if quote > min(valuation,CAP):
            text += " Your payment limit is lower than this quote, so no purchase will be made."
        else:
            text += " This is within your payment limit. Confirm to simulate checkout."
        add("assistant", text, kind="offers", month=m)
    elif any(s in q for s in ("budget", "limit", "willingness", "preferences")):
        add("assistant", f"Your private willingness to pay is {rupees(valuation)}; your authorised maximum payment is {rupees(CAP)}. "
            "The effective limit is the lower of these. Change settings in the sidebar to start a new scenario. Sellers do not receive these preferences.")
    else:
        add("assistant", "I can compare coffee offers, simulate a purchase, show your order history, or explain the privacy-aware agent. "
            "This prototype uses a fixed coffee marketplace rather than live retail search. Try “Find coffee under ₹580”.")

def offer_cards(month):
    st.caption(f"Classic coffee · identical packet · Month {month} of 3")
    cols = st.columns(4, gap="small")
    for c, seller in zip(cols, SELLERS):
        quote = base_price(seller, month)
        chosen = seller == path[month-1]
        cheapest = quote == min(base_price(s,month) for s in SELLERS)
        status = "Agent's choice" if chosen else ("Lowest quote" if cheapest else "Available")
        if quote > min(valuation,CAP):
            status += " · over limit"
        c.markdown(f'<div class="offer {"chosen" if chosen else ""}"><div class="shop">Seller {seller}</div>'
                   f'<div class="price">{rupees(quote)}</div><div class="status">{status}</div></div>', unsafe_allow_html=True)
    st.caption("Synthetic quotes, not live retailer listings.")

def comparison_df():
    rows=[]
    for name, policy in policies.items():
        s=summary(policy)
        rows.append({"Strategy":name, "Worst TV":pct(s["worst_tv"]),
                     "Expected payment":rupees(s["max_payment"]), "Expected surplus":rupees(s["min_surplus"]),
                     "Completion":pct(s["min_completion"]), "Within bound": "Yes" if s["worst_tv"] <= delta+1e-7 else "No"})
    return pd.DataFrame(rows)

def ledger(through):
    rows=journey["trace"][:through]
    return pd.DataFrame(rows)[["Month","Seller","Final quote","Action","Payment"]] if rows else pd.DataFrame()

st.divider()
shop, research = st.columns([2.0, 1.25], gap="large")

# Process clicked suggestion buttons before rendering chat on the next run.
queued = st.session_state.pop("queued_prompt", None)
if queued:
    handle(queued)

def queue(prompt):
    st.session_state["queued_prompt"] = prompt

with shop:
    st.markdown("### Your shopping assistant")
    st.caption(f"{mode} · Monthly coffee subscription · ₹580 authorised cap")
    n=st.session_state.orders_seen
    rows=journey["trace"][:n]
    paid=sum(r["Payment"] for r in rows)
    bought=sum(r["Action"] == "Purchased" for r in rows)
    a,b,c=st.columns(3)
    a.metric("Total paid",rupees(paid))
    b.metric("Orders purchased",f"{bought}/3" if valuation==600 else f"{bought} (0 eligible)")
    c.metric("Monthly orders processed",f"{n}/3")
    st.progress(n/3)
    with st.container(height=515, border=True):
        if not st.session_state.messages:
            with st.chat_message("assistant", avatar="☕"):
                st.markdown("#### What can I help you buy?")
                st.write("I can search the simulated marketplace, compare offers and handle your recurring coffee orders. You remain in control of checkout.")
                st.markdown("Try **“Find coffee under ₹580”** or choose a quick action below.")
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"], avatar="☕" if msg["role"]=="assistant" else None):
                st.markdown(msg["content"])
                if msg.get("kind")=="offers":
                    offer_cards(msg["month"])
                elif msg.get("kind")=="receipt":
                    r=journey["trace"][msg["month"]-1]
                    st.caption(f"Order SIM-{msg['month']:02d} · Month {msg['month']} · {r['Action']} · Paid {rupees(r['Payment'])}")
                elif msg.get("kind")=="history":
                    st.dataframe(ledger(msg["through"]),hide_index=True,width="stretch")
                elif msg.get("kind")=="comparison":
                    st.dataframe(comparison_df(),hide_index=True,width="stretch")
                    st.caption("Expectations conditional on ₹600 valuation; exact fixed-price receipt-only model.")
    if prompt := st.chat_input("Ask your shopping assistant…", key="shopping_chat"):
        handle(prompt)
        st.rerun()
    ca,cb,cc=st.columns(3)
    ca.button("Search coffee" if n==0 else "Find next offer", on_click=queue,
              args=("Find coffee under ₹580" if n==0 else "Find next month's coffee",),
              width="stretch", disabled=n>=MONTHS)
    cb.button("Buy suggested coffee", type="primary", on_click=queue,
              args=("Buy suggested coffee",), width="stretch",
              disabled=not st.session_state.searched or n>=MONTHS)
    cc.button("My receipts",on_click=queue,args=("Show my order history",),width="stretch")
    if st.button("Compare ordinary vs privacy-aware agents",on_click=queue,args=("Compare agents",),width="stretch"):
        pass
    st.caption("Scripted natural-language interface. To place an illustrative order, confirm the agent's suggestion; no payment details are used.")

with research:
    st.markdown('<div class="research-head">Research monitor</div>',unsafe_allow_html=True)
    st.caption("Supervisor view · Exact finite benchmark + illustrative stress case")
    col1,col2=st.columns(2)
    col1.metric("Worst coalition leakage (TV)",pct(active["worst_tv"]),
                delta=f"{(active['worst_tv']-normal['worst_tv'])*100:+.1f} pp vs ordinary",delta_color="inverse")
    col2.metric("Expected high-type surplus",rupees(active["min_surplus"]),
                delta=f"{active['min_surplus']-normal['min_surplus']:+.0f} vs ordinary")
    st.caption(f"Privacy target {delta_pc}% · {'Meets target' if active['worst_tv'] <= delta+1e-7 else 'Exceeds target'} · "
               f"Eligible completion {pct(active['min_completion'])} (conditional on ₹600)")
    overview,e1,e2,e3,e4=st.tabs(["Live","E1","E2","E3","E4"])
    with overview:
        st.markdown("**Research problem**")
        st.write("Even without direct disclosure of a buyer's valuation, cooperating seller agents may infer it from linked purchase receipts.")
        st.markdown("**Proposed solution**")
        st.write("Optimise a randomised, coordinated purchasing plan over three orders to minimise expected payment while bounding the worst seller-pair leakage.")
        st.markdown(f"**Seller coalition {pair_name}: what it can see**")
        observed=[r for r in rows if r["Coalition receipt"]=="Yes"]
        if observed:
            st.dataframe(pd.DataFrame(observed)[["Month","Seller","Payment"]],hide_index=True,width="stretch")
        else:
            st.info("No visible purchase receipts so far in this session.")
        st.caption("This is the current sampled journey, not the policy-level worst-case privacy guarantee.")
        with st.expander("Buyer authority and sampled plan"):
            st.write(f"Private valuation: {rupees(valuation)}; authorised cap: {rupees(CAP)}; three monthly orders.")
            st.write(f"Agent plan: {' → '.join('Seller '+s for s in path)}")
            st.write("The research observer can view both the buyer's confidential preferences and the seller-pair receipt projection. Sellers only observe their own coalition receipts in this model.")
        st.markdown("**Compare policies**")
        st.dataframe(comparison_df(),hide_index=True,width="stretch")
    with e1:
        st.markdown("**E1 — Receipt-based privacy leakage**")
        st.write("Can a seller pair distinguish a ₹500 buyer from a ₹600 buyer using only pooled receipts?")
        p=history_distribution(active_policy,500,coalition)
        q=history_distribution(active_policy,600,coalition)
        aa,bb=st.columns(2)
        aa.metric("Selected pair TV",pct(total_variation(p,q)))
        bb.metric("Worst pair TV",pct(active["worst_tv"]))
        st.write("A low-valued buyer buys nothing in this price regime. A high-valued buyer may leave receipts. TV is the exact distance between the two receipt-history distributions.")
        df=pd.DataFrame(active["pairs"])[["Coalition","TV"]].set_index("Coalition")
        st.bar_chart(df,height=200,y_label="TV (0–1)")
        with st.expander("Inspect history distributions"):
            histories=sorted(p.keys()|q.keys())
            st.dataframe(pd.DataFrame([{"Pooled history":str(h) if h else "No receipt", "P(history | ₹500)":p.get(h,0), "P(history | ₹600)":q.get(h,0)} for h in histories]),hide_index=True,width="stretch")
        st.caption("E1 illustrates inferability; it is not a real-world inference accuracy study.")
    with e2:
        st.markdown("**E2 — Independent vs coordinated decisions**")
        st.write("Does coordinating seller choice across monthly orders reduce linked-receipt leakage at the same average cost?")
        ind=summary(policies["Independent uniform"])
        same=summary(policies["Same seller, uniform"])
        aa,bb=st.columns(2)
        aa.metric("Independent choices",pct(ind["worst_tv"]))
        bb.metric("Persistent seller policy",pct(same["worst_tv"]))
        st.dataframe(pd.DataFrame([{"Policy":"Independent", "Expected paid":rupees(ind["max_payment"]), "Worst TV":pct(ind["worst_tv"])},
                                   {"Policy":"Same seller", "Expected paid":rupees(same["max_payment"]), "Worst TV":pct(same["worst_tv"])}]),hide_index=True,width="stretch")
        st.bar_chart(pd.DataFrame({"Strategy":["Independent","Persistent"],"Worst TV":[ind["worst_tv"],same["worst_tv"]]}).set_index("Strategy"),height=180)
        st.caption("Both complete all eligible high-type orders at identical expected payment in this restricted benchmark.")
    with e3:
        st.markdown("**E3 — Privacy-constrained optimisation**")
        st.write("Find the lowest expected payment subject to all six pairwise TV constraints and full eligible completion.")
        aa,bb=st.columns(2)
        aa.metric("Expected payment",rupees(private["max_payment"]))
        bb.metric("Optimal expected surplus",rupees(private["min_surplus"]))
        st.caption(f"At δ={delta_pc}%, privacy costs {rupees(private['max_payment']-normal['max_payment'])} relative to cheapest.")
        frontier=[]
        for d in range(50,101,5):
            s=summary(optimal(d/100))
            frontier.append({"TV bound":d/100,"Expected surplus":s["min_surplus"]})
        st.line_chart(pd.DataFrame(frontier).set_index("TV bound"),height=190,y_label="₹")
        with st.expander("Show optimiser policy and checks"):
            st.dataframe(pd.DataFrame(describe_policy(proposed)),hide_index=True,width="stretch")
            st.dataframe(pd.DataFrame(private["pairs"]),hide_index=True,width="stretch")
        st.caption("Optimal only in this 64-plan, fixed-price, receipt-only illustration.")
    with e4:
        st.markdown("**E4 — Adaptive coalition stress case**")
        st.write("What happens when a coalition increases later quotes after observing an earlier purchase receipt?")
        inc=st.slider("Later coalition quote increase (₹)",0,100,20,5,key="stress_increment")
        stressed_normal=summary(standard,inc)
        stressed_private=summary(proposed,inc)
        st.dataframe(pd.DataFrame([{"Policy":"Ordinary","Worst TV":pct(stressed_normal["worst_tv"]),"Eligible completion":pct(stressed_normal["min_completion"]),"Surplus":rupees(stressed_normal["min_surplus"])},
                                   {"Policy":"Proposed (frozen)","Worst TV":pct(stressed_private["worst_tv"]),"Eligible completion":pct(stressed_private["min_completion"]),"Surplus":rupees(stressed_private["min_surplus"])}]),hide_index=True,width="stretch")
        rr=simulate(path,valuation,coalition,inc)
        with st.expander("Inspect selected stress trajectory",expanded=True):
            st.dataframe(pd.DataFrame(rr["trace"])[["Month","Seller","Reference quote","Final quote","Action"]],hide_index=True,width="stretch")
        st.caption("Single deterministic repricing strategy, not an exhaustive adaptive adversary or robust negotiation solver. Full proposed research remains to be validated.")
    with st.expander("Model assumptions"):
        st.write("Four sellers, three months, same coffee, reference quotes ₹525 or ₹575, private valuations ₹500/₹600, ₹580 cap. Receipts only; failed offers and negotiating messages are not observations. All shown expectations are conditional on the ₹600 buyer. Synthetic data and calculated benchmark results, not empirical research evidence.")
