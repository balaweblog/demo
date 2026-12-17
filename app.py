"""Conversational coffee concierge and reproducible research monitor."""
import re
from pathlib import Path
from html import escape
import pandas as pd
import streamlit as st
from market import (SELLERS, PAIRINGS, CAP, MONTHS, base_price, baseline_policies,
                    solve_policy, evaluate, simulate, sample_sequence, describe_policy,
                    history_distribution, total_variation)

st.set_page_config(page_title="Bean & Bloom · Agentic Marketplace", page_icon="☕",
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

ASSET = Path(__file__).parent / "assets" / "classic-coffee.jpg"
PRODUCT = "Bean & Bloom Classic Coffee"
SELLER_NAMES = {"A":"Roast House", "B":"Brew Bazaar", "C":"Bean Direct", "D":"Morning Market"}
PROBLEM = ("Purchase receipts can reveal a consumer's private willingness to pay even when it is never "
           "sent to a seller. Cooperating seller agents can pool receipts and distinguish buyer types.")
SOLUTION = ("The buyer agent samples a coordinated three-order policy that minimises expected payment "
            "while bounding receipt-history total variation against every seller pair. This is an exact "
            "fixed-price illustration, not a full adaptive negotiation solver.")

def hint(label, explanation):
    """Hover, focus and native title fallback; text is static and escaped."""
    return (f'<span class="hint" tabindex="0" aria-label="{escape(explanation,quote=True)}" '
            f'title="{escape(explanation,quote=True)}">{escape(label)} <span class="hint-icon">i</span>'
            f'<span class="hint-tooltip" role="tooltip">{escape(explanation)}</span></span>')

def rich(html):
    st.markdown(html, unsafe_allow_html=True)

st.markdown("""
<style>
.block-container {max-width: 1560px; padding-top: 1.35rem; padding-bottom: 2rem;}
[data-testid="stAppViewContainer"] {background: #fafbf8;}
[data-testid="stChatMessage"] {border-radius: 12px;}
[data-testid="stMetricValue"] {font-size: 1.4rem;}
[data-testid="stMetricLabel"] {font-size: .82rem;}
[data-testid="stChatInput"] {border-radius: 14px;}
.stButton > button {border-radius: 10px; font-weight: 600;}
[data-testid="stSidebar"] {border-right: 1px solid #d9e2df;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 14px;}
.brand {font-size: 1.85rem; font-weight: 850; color: #1d4435; letter-spacing: -.055em; line-height: 1.1}
.brand small {font-size: .76rem; letter-spacing: .04em; font-weight: 600; color: #6c766b; margin-left: 10px}
.breadcrumb {font-size: .82rem; color: #788276; margin: 5px 0 8px;}
.product-title {font-size: 1.55rem; font-weight: 780; color: #20392e; line-height: 1.25; margin-bottom: 4px;}
.price-large {font-size: 2rem; font-weight: 760; letter-spacing: -.045em; color: #1d4435; margin: 8px 0;}
.seller-card {background: white; border: 1px solid #dce5dc; border-radius: 12px; padding: 14px; margin: 3px 0;}
.seller-card.chosen {background: #f0f8ee; border: 1.5px solid #57916d;}
.seller-top {display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap;}
.seller-name {font-size: 1rem; font-weight: 730; color: #254335;}
.seller-code {font-size: .72rem; color:#64776c;}
.seller-price {font-size: 1.5rem; font-weight: 780; color: #20392e; margin: 8px 0 2px;}
.seller-note {font-size: .8rem; color: #607267; margin-bottom:4px;}
.seller-tag {font-size: .74rem; font-weight: 670; color:#2a724e; background:#e6f2e8; border-radius:6px; padding:4px 7px;}
.seller-tag.neutral {color:#697566; background:#f0f2ed;}
.cart-box {border:1px solid #e0e5db; border-radius: 12px; padding:13px; background:white;}
.cart-box strong {color:#254335;}
.research-head {font-size: 1.15rem; font-weight: 780; color: #284c3a;}
.research-label {display:inline-block; border:1px solid #dce7dc; background:#f2f7f0; color:#345d40; padding:8px 10px; border-radius:8px; margin-right:8px; font-size:.82rem; font-weight:650;}
.hint {display:inline-block; position:relative; color:inherit; cursor:help; outline-offset:3px; text-decoration:none;}
.hint-icon {display:inline-flex; align-items:center; justify-content:center; width:15px; height:15px; font-size:10px; border:1px solid #739381; border-radius:50%; margin-left:2px; color:#467958; font-weight:700;}
.hint-tooltip {pointer-events:none; visibility:hidden; opacity:0; position:absolute; left:0; top:calc(100% + 6px); z-index:99999; width: min(290px, 75vw); background:#183d30; color:#fff; border-radius:9px; padding:10px 12px; box-shadow:0 6px 24px #15362926; font-size: .79rem; line-height:1.45; font-weight:500; transition:opacity .15s;}
.hint:hover .hint-tooltip, .hint:focus .hint-tooltip, .hint:focus-visible .hint-tooltip {visibility:visible; opacity:1;}
.actor-row {display:flex; align-items:center; gap:8px; margin:6px 0; color:#334e3b; font-size:.82rem;}
.actor {border:1px solid #dce7dc; background:#fff; border-radius:7px; padding:6px 8px; font-weight:650;}
.actor-arrow {color:#739381; font-weight:700;}
@media (max-width: 900px) {.brand small{display:block;margin-left:0;margin-top:4px}.product-title{font-size:1.25rem}}
</style>
""", unsafe_allow_html=True)

rich('<div class="brand">bean &amp; bloom <small>AGENTIC MARKETPLACE</small></div>')
st.caption("Fictional B2C storefront • Buyer agent + four seller agents • No real transaction")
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
    st.session_state["catalog_visible"] = True
    st.session_state["search_notice"] = ""
    st.session_state["cart_month"] = None
    st.session_state["events"] = []
    st.session_state["shopping_settings"] = settings

if new_session or st.session_state.get("shopping_settings") != settings:
    reset()

for key, value in [("cart_month",None), ("catalog_visible",True), ("search_notice",""), ("events",[])]:
    if key not in st.session_state:
        st.session_state[key] = value

def event(month, source, target, message, audience):
    st.session_state.events.append({"Month":month, "From":source, "To":target,
                                    "Message":message, "Visibility":audience})

def clear_pending():
    st.session_state.searched = False
    st.session_state.cart_month = None

def add(role, content, **extras):
    st.session_state.messages.append({"role":role, "content":content, **extras})

def stage_cart():
    n = st.session_state.orders_seen
    if n >= MONTHS or not st.session_state.searched:
        add("assistant", "Search for the coffee offers first to receive a recommendation.")
        return
    if st.session_state.cart_month == n+1:
        add("assistant", "The suggested offer is already in your cart. Review it and confirm checkout.")
        return
    st.session_state.cart_month = n+1
    s = path[n]
    amount = base_price(s,n+1)
    event(n+1,"Buyer agent","Buyer",f"Prepared cart: one packet, Seller {s}, {rupees(amount)}.","Buyer only")
    if amount <= min(valuation,CAP):
        add("assistant", f"I added one packet from **{SELLER_NAMES[s]} (Seller {s})** at {rupees(amount)} to your cart. Review the cart and confirm the simulated purchase.")
    else:
        add("assistant", f"This quote of {rupees(amount)} is above your effective {rupees(min(valuation,CAP))} limit. The offer is blocked; you can record a skipped month instead.")

def order_now():
    n = st.session_state.orders_seen
    if n >= MONTHS:
        add("assistant", "All three scheduled orders have been processed. Start a new shopping session to try another policy.")
        return
    if not st.session_state.searched or st.session_state.cart_month != n+1:
        add("assistant", "Add the recommended offer to your cart first. Checkout requires explicit confirmation.")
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
    if payment:
        event(n+1,"Buyer agent",f"Seller {seller}",f"Confirmed purchase of one packet at {rupees(payment)}.","Selected seller")
        event(n+1,f"Seller {seller}","Buyer agent",f"Issued receipt SIM-{n+1:02d}; paid {rupees(payment)}.","Buyer + selected seller")
    else:
        event(n+1,"Buyer agent","Buyer","Payment limit failed; no receipt generated.","Buyer only")
    st.session_state.orders_seen += 1
    clear_pending()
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
    if q in {"buy suggested coffee", "buy this coffee", "buy it", "add to cart", "add recommended offer", "review blocked offer", "buy now"}:
        stage_cart()
    elif q in {"confirm order","place order","confirm purchase","confirm checkout","skip this month"}:
        if q == "skip this month" and n < MONTHS and journey["trace"][n]["Payment"] > 0:
            add("assistant","This is an eligible order. To cancel without recording it, remove the offer from your cart.")
        else:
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
        clear_pending()
        add("assistant", "No new order will be placed. Search again if you want to resume the simulation. Previously completed illustrative orders remain in your history.")
    elif ("coffee" in q or "next month" in q or "next order" in q or "next offer" in q or
          q in {"search", "shop", "find offers", "show offers", "compare prices"}):
        if n >= MONTHS:
            add("assistant", "Your recurring order cycle is finished. Use New shopping session to run it again.")
            return
        # Do not presume that a new chat budget is compatible with the fixed model.
        amount = re.search(r"(?:under|below|within|budget(?: of)?|maximum|max|up to)\s*(?:₹|rs\.?|inr)?\s*([0-9,]+)", q)
        if amount and int(amount.group(1).replace(",", "")) < min(valuation, CAP):
            clear_pending()
            st.session_state.catalog_visible = False
            st.session_state.search_notice = "No eligible offer for your requested lower limit in the current fixed-model settings. Review the settings or search again."
            add("assistant", "Your requested limit is lower than the current simulation settings. "
                "I will not place an order against that request. This fixed-price prototype uses a ₹580 authorised cap "
                "and ₹500/₹600 private valuations; adjust the private valuation in the settings or start a new scenario.")
            return
        st.session_state.searched = True
        st.session_state.catalog_visible = True
        st.session_state.search_notice = ""
        st.session_state.cart_month = None
        m = n+1
        event(m,"Buyer","Buyer agent",f"Private valuation {rupees(valuation)}, authorised cap {rupees(CAP)}.","Buyer only")
        event(m,"Buyer agent","All four sellers","Request identical SKU, quantity 1. Do not share private valuation.","Simulated quote exchange")
        for s in SELLERS:
            event(m,f"Seller {s}","Buyer agent",f"Fixed quote: {rupees(base_price(s,m))}.","Simulated quote exchange")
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
        event(m,"Buyer agent","Buyer",f"Recommend Seller {seller} at {rupees(quote)} using selected three-order policy.","Buyer only")
        add("assistant", text, kind="offers", month=m)
    elif any(s in q for s in ("budget", "limit", "willingness", "preferences")):
        add("assistant", f"Your private willingness to pay is {rupees(valuation)}; your authorised maximum payment is {rupees(CAP)}. "
            "The effective limit is the lower of these. Change settings in the sidebar to start a new scenario. Sellers do not receive these preferences.")
    else:
        add("assistant", "I can compare coffee offers, simulate a purchase, show your order history, or explain the privacy-aware agent. "
            "This prototype uses a fixed coffee marketplace rather than live retail search. Try “Find coffee under ₹580”.")

def search_query(query):
    q=query.strip()
    if not q:
        q="Find coffee under ₹580"
    if "coffee" in q.lower() or "bean" in q.lower():
        handle(q if "coffee" in q.lower() else q+" coffee")
    else:
        add("user",q)
        clear_pending()
        st.session_state.catalog_visible = False
        st.session_state.search_notice = "No results found. Search for Classic Coffee to view the controlled simulation."
        add("assistant","No matching product in this simulated catalogue. Try Classic Coffee. This prototype keeps one identical SKU across all sellers for a controlled research comparison.")

def offer_cards(month):
    """Actual same-SKU seller quotes; all seller names are fictional aliases."""
    cheapest = min(base_price(s,month) for s in SELLERS)
    # Two columns provide enough room for realistic price and seller details.
    cols=st.columns(2,gap="small")
    for i,s in enumerate(SELLERS):
        price=base_price(s,month)
        chosen=s==path[month-1]
        name=SELLER_NAMES[s]
        if chosen and price>min(valuation,CAP):
            status="Suggested · Over limit"
        elif chosen:
            status="Agent recommended"
        elif price==cheapest:
            status="Lowest available quote"
        else:
            status="Alternative offer"
        why = SOLUTION if chosen and mode.startswith("Privacy") else (
            "The ordinary buyer agent chooses the lowest price each month, which can create linked receipt exposure. "+PROBLEM if chosen else
            "Independent seller agent quotes the identical SKU. The benchmark uses fixed quotes, with no visibility into the buyer's valuation.")
        cols[i%2].markdown(
            f'<div class="seller-card {"chosen" if chosen else ""}">'
            f'<div class="seller-top"><div><div class="seller-name">{escape(name)}</div><div class="seller-code">Seller {s} · Independent seller agent</div></div>'
            f'<span class="seller-tag {"" if chosen else "neutral"}">{hint(status,why)}</span></div>'
            f'<div class="seller-price">{rupees(price)}</div>'
            f'<div class="seller-note">Same 250 g packet · Inclusive quote</div>'
            f'<div class="seller-note">{"Within payment limit" if price<=min(valuation,CAP) else "Exceeds payment limit"}</div></div>',
            unsafe_allow_html=True)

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

# Dispatch queued user actions before rendering.
queued = st.session_state.pop("queued_prompt", None)
if queued:
    handle(queued)

def queue(prompt):
    st.session_state["queued_prompt"] = prompt

n = st.session_state.orders_seen
rows = journey["trace"][:n]
paid = sum(r["Payment"] for r in rows)
bought = sum(r["Action"]=="Purchased" for r in rows)

# Consumer market search with independent product navigation.
with st.form("market_search",border=False):
    search_col,search_button = st.columns([5,1],vertical_alignment="bottom")
    with search_col:
        query=st.text_input("Search marketplace",placeholder="Search for coffee, e.g. classic coffee under ₹580",label_visibility="collapsed")
    with search_button:
        submitted=st.form_submit_button("Search",type="primary",width="stretch")
    if submitted:
        search_query(query)
        st.rerun()

shop, research = st.columns([2.15,1.15], gap="large")
with shop:
    marketplace,conversation,orders=st.tabs(["Marketplace","Buyer agent chat","My orders"])
    with marketplace:
        a,b,c=st.columns(3)
        a.metric("Cart", "1 item" if st.session_state.cart_month else "Empty")
        b.metric("Total paid",rupees(paid))
        c.metric("Monthly orders processed",f"{n}/3")
        st.progress(n/3)
        if n>=MONTHS:
            st.success("Your three-month shopping cycle is complete. See My orders for your receipts, or switch shopping agents for a comparison.")
        elif not st.session_state.catalog_visible:
            st.info(st.session_state.search_notice or "No matching products. Search for Classic Coffee.")
        else:
            m=n+1
            with st.container(border=True):
                rich('<div class="breadcrumb">Marketplace / Grocery / Coffee</div>')
                photo, details=st.columns([1,1.7],gap="medium")
                with photo:
                    st.image(str(ASSET),width="stretch")
                with details:
                    rich(f'<div class="product-title">{PRODUCT}</div>')
                    st.caption("Ground coffee • 250 g • Same SKU across all sellers")
                    rich(f'<div class="price-large">From {rupees(min(base_price(s,m) for s in SELLERS))}</div>')
                    rich(f'<div class="seller-note">{hint("4 competing sellers", "Each fictional seller independently returns a fixed quote for the identical product. Seller names and packaging are illustrative, not actual retailers.")}</div>')
                    st.write(f"Monthly delivery {m} of {MONTHS} · Quantity: 1")
                    st.caption("Fictional product; shipping and tax included in the illustrative quote.")
                st.markdown(f"**{hint('Buyer agent recommendation', SOLUTION if mode.startswith('Privacy') else PROBLEM)}**",unsafe_allow_html=True)
                chosen=path[n]
                if st.session_state.searched:
                    st.write(f"**{SELLER_NAMES[chosen]} (Seller {chosen})** · {rupees(base_price(chosen,m))}")
                    st.caption("Protects the selected policy; alternative offers can be compared but do not override the benchmark plan.")
                else:
                    st.caption("Search this catalogue to ask your buyer agent to compare all four sellers.")
                st.button("Search coffee" if n==0 else "Find next offer", on_click=queue,
                          args=("Find coffee under ₹580" if n==0 else "Find next month's coffee",),
                          width="stretch",type="secondary")
            if st.session_state.searched:
                rich(f'<div class="research-head">{hint("Seller offers", "Compare seller agents with the same product and fixed prices. "+PROBLEM)}</div>')
                offer_cards(m)
                st.caption("Seller quotes are synthetic, not live retail listings.")
                with st.container(border=True):
                    rich(f'<div class="research-head">{hint("Your cart & checkout", "The consumer retains explicit checkout control. The buyer agent will not settle an order above the lower of the private valuation and authorised cap.")}</div>')
                    quote=base_price(chosen,m)
                    permitted=quote<=min(valuation,CAP)
                    if st.session_state.cart_month != m:
                        st.write(f"{PRODUCT} · 1 × {rupees(quote)} · {SELLER_NAMES[chosen]}")
                        st.button("Add recommended offer" if permitted else "Review blocked offer", type="primary",
                                  on_click=queue,args=("Add recommended offer" if permitted else "Review blocked offer",),width="stretch")
                    else:
                        rich(f'<div class="cart-box"><strong>1 × {PRODUCT}</strong><br>{escape(SELLER_NAMES[chosen])} (Seller {chosen})<br>Order total: <strong>{rupees(quote)}</strong></div>')
                        if permitted:
                            st.success("Payment check passed. No real payment details are required.")
                        else:
                            st.warning("Payment check failed. The quote exceeds your effective limit. No purchase can be made.")
                        ca,cb=st.columns([2,1])
                        ca.button("Confirm checkout" if permitted else "Skip this month", type="primary",
                                  on_click=queue,args=("Confirm checkout" if permitted else "Skip this month",),width="stretch")
                        cb.button("Remove from cart",on_click=queue,args=("Cancel order",),width="stretch")
        st.caption("This marketplace models the same coffee packet for each of three months; manual seller overrides would change the evaluated policy.")
    with conversation:
        rich(f'<div class="research-head">{hint("Your buyer agent","The consumer's private willingness to pay stays with the buyer agent. It is not sent to seller agents.")}</div>')
        st.caption("Chat with the scripted shopping agent, compare sellers and confirm simulated orders.")
        with st.container(height=390,border=True):
            if not st.session_state.messages:
                with st.chat_message("assistant",avatar="☕"):
                    st.write("Hi! I can find your monthly coffee, compare seller quotes and help you check out. Try “Find coffee under ₹580”.")
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"],avatar="☕" if msg["role"]=="assistant" else None):
                    st.markdown(msg["content"])
                    if msg.get("kind")=="offers":
                        st.caption(f"Month {msg['month']} · Offers from " + ", ".join(f"Seller {s}: {rupees(base_price(s,msg['month']))}" for s in SELLERS))
                    elif msg.get("kind")=="receipt":
                        r=journey["trace"][msg["month"]-1]
                        st.caption(f"SIM-{msg['month']:02d} · {r['Action']} · Paid {rupees(r['Payment'])}")
                    elif msg.get("kind")=="history":
                        st.dataframe(ledger(msg["through"]),hide_index=True,width="stretch")
                    elif msg.get("kind")=="comparison":
                        st.dataframe(comparison_df(),hide_index=True,width="stretch")
                        st.caption("Policy expectations conditional on ₹600 valuation.")
        if prompt := st.chat_input("Ask the shopping assistant…",key="shopping_chat"):
            handle(prompt)
            st.rerun()
        st.button("Compare ordinary vs privacy-aware agents",on_click=queue,args=("Compare agents",),width="stretch")
        st.caption("Scripted conversation; no internet retail search or external AI API.")
    with orders:
        st.markdown("#### Your order history")
        a,b=st.columns(2)
        a.metric("Orders purchased",f"{bought}/3" if valuation==600 else f"{bought} (0 eligible)")
        b.metric("Total paid",rupees(paid))
        if rows:
            for r in rows:
                with st.container(border=True):
                    a,b=st.columns([3,1])
                    a.markdown(f"**Month {r['Month']} · {PRODUCT}**")
                    a.caption(f"Seller {r['Seller']} · {SELLER_NAMES[r['Seller']]} · {r['Action']}")
                    b.markdown(f"**{rupees(r['Payment'])}**")
                    if r["Payment"]:
                        a.caption(f"Receipt SIM-{r['Month']:02d} · Simulated purchase")
            csv=ledger(n).to_csv(index=False).encode("utf-8")
            st.download_button("Export simulated order history",csv,"simulated_orders.csv","text/csv",width="stretch")
        else:
            st.info("No processed orders yet. Use Marketplace to search and check out.")

with research:
    rich('<div class="research-head">Research monitor</div>')
    st.caption("Guide's view · Hover over the info icons")
    rich(f'<span class="research-label">{hint("Research problem",PROBLEM)}</span>'
         f'<span class="research-label">{hint("Proposed solution",SOLUTION)}</span>')
    rich(f'<div class="actor-row"><span class="actor">{hint("Buyer","The consumer gives private preferences and approves checkout.")}</span><span class="actor-arrow">→</span>'
         f'<span class="actor">{hint("Buyer agent",SOLUTION)}</span><span class="actor-arrow">↔</span>'
         f'<span class="actor">{hint("4 seller agents",PROBLEM)}</span></div>')
    col1,col2=st.columns(2)
    col1.metric("Worst coalition leakage (TV)",pct(active["worst_tv"]),
                delta=f"{(active['worst_tv']-normal['worst_tv'])*100:+.1f} pp vs ordinary",delta_color="inverse",
                help="Worst-case exact total variation between receipt distributions for the ₹500 and ₹600 buyer, across six seller pairs.")
    col2.metric("Expected high-type surplus",rupees(active["min_surplus"]),
                delta=f"{active['min_surplus']-normal['min_surplus']:+.0f} vs ordinary", help="Expected buyer value minus payment across completed orders, conditional on ₹600 valuation.")
    st.caption(f"Privacy target {delta_pc}% · {'Meets target' if active['worst_tv'] <= delta+1e-7 else 'Exceeds target'} · "
               f"Eligible completion {pct(active['min_completion'])} (conditional on ₹600)")
    overview,e1,e2,e3,e4=st.tabs(["Live","E1","E2","E3","E4"])
    with overview:
        with st.expander("Research problem and proposed solution"):
            st.markdown("**Research problem**")
            st.write(PROBLEM)
            st.markdown("**Proposed solution**")
            st.write(SOLUTION)
        rich(f'<div class="research-head">{hint("Agent activity", "Illustrative message routing, based on the shopper’s actions. Only purchase receipts contribute to the formal leakage model, not quote requests or internal messages.")}</div>')
        if st.session_state.events:
            last=st.session_state.events[-1]
            st.write(f"**{last['From']} → {last['To']}**")
            st.caption(f"Month {last['Month']} · {last['Message']}")
            with st.expander("View buyer and seller messages"):
                st.dataframe(pd.DataFrame(st.session_state.events),hide_index=True,width="stretch")
        else:
            st.caption("Search the marketplace to start the buyer-to-seller exchange.")
        rich(f'<div class="research-head">{hint(f"Seller coalition {pair_name}: visible receipts", PROBLEM)}</div>')
        observed=[r for r in rows if r["Coalition receipt"]=="Yes"]
        if observed:
            st.dataframe(pd.DataFrame(observed)[["Month","Seller","Payment"]],hide_index=True,width="stretch")
        else:
            st.info("No purchase receipts visible to the inspected pair so far.")
        st.caption("This is the current sampled journey, not the policy-level worst-case privacy guarantee.")
        with st.expander("Buyer authority and sampled plan"):
            st.write(f"Private valuation: {rupees(valuation)}; authorised cap: {rupees(CAP)}; three monthly orders.")
            st.write(f"Agent plan: {' → '.join('Seller '+s for s in path)}")
            st.write("The research observer can view both the buyer's confidential preferences and the seller-pair receipt projection. Sellers only observe their own coalition receipts in this model.")
        rich(f'<div class="research-head">{hint("Compare purchasing policies", "The comparison is computed over entire policy distributions; the live shopping session is just a sample.")}</div>')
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
