"""Bean & Bloom — simple conversational B2C shopping demo."""
from pathlib import Path
import streamlit as st
from shop import ShoppingSession, PRODUCT, SIZE, SELLERS, money
from research import comparison, visible_receipts

st.set_page_config(page_title="Bean & Bloom | Shopping assistant", page_icon="☕",
                   layout="wide", initial_sidebar_state="expanded")

PHOTO = Path(__file__).parent / "assets" / "classic-coffee.jpg"

st.markdown("""
<style>
.block-container {max-width: 920px; padding-top: 2.2rem; padding-bottom: 2.5rem;}
[data-testid="stAppViewContainer"] {background:#FCFCFA;}
[data-testid="stSidebar"] {border-right:1px solid #e0e6dc;}
[data-testid="stChatMessage"] {border-radius:14px; padding: 12px 14px;}
[data-testid="stChatMessage"] [data-testid="stVerticalBlock"] {gap:.65rem;}
[data-testid="stChatInput"] {border-radius:16px;}
.stButton > button {border-radius:10px; font-weight:600;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:14px;}
.brand {font-size:1.45rem; font-weight:850; color:#244b39; letter-spacing:-.04em;}
.brand-caption {font-size:.85rem; color:#6b786e; margin:2px 0 18px;}
.welcome {text-align:center; padding-top:5vh; color:#203b2f;}
.welcome h1 {font-size:clamp(1.7rem,3vw,2.45rem); font-weight:730; letter-spacing:-.045em; margin-bottom:.35rem;}
.welcome p {color:#69766a; font-size:1rem; margin-top:.3rem;}
.seller {font-weight:750;font-size:.98rem; color:#254536;}
.price {font-size:1.5rem;font-weight:750;letter-spacing:-.04em;color:#24563e;}
.best {color:#28785c;background:#e9f4eb;border-radius:5px;font-size:.74rem;padding:3px 6px;font-weight:650;}
@media (max-width:760px) {.block-container{padding-top:1.2rem}.welcome{padding-top:1.5vh}}
</style>
""", unsafe_allow_html=True)

if "shopping_session" not in st.session_state:
    st.session_state.shopping_session = ShoppingSession()
shop = st.session_state.shopping_session


def action(prompt):
    shop.handle(prompt)


def add_offer(seller, search_id):
    # The explicit button action is shown in the conversation.
    from shop import SELLERS
    shop.user(f"Add the offer from {SELLERS[seller]}.")
    shop.add_to_cart(seller, search_id)


def confirm(cart_id):
    shop.user("Confirm my order.")
    shop.checkout(cart_id)


def reset_chat():
    shop.new_chat()


def offer_results(msg):
    photo_col, detail_col = st.columns([1, 3], vertical_alignment="center")
    with photo_col:
        st.image(str(PHOTO), width=132)
    with detail_col:
        st.markdown(f"**{PRODUCT}**")
        st.caption(f"{SIZE} • Delivery included in each demo quote")
        st.caption(f"Shopping limit: {money(msg['budget'])}")
    best = next((q["id"] for q in msg["quotes"] if q["price"] <= msg["budget"]), None)
    recommended = msg.get("recommended",best)
    guided = bool(msg.get("policy_name"))
    active = shop.latest_search == msg["search_id"] and shop.month == msg["month"]
    for i in range(0, len(msg["quotes"]), 2):
        cols = st.columns(2, gap="small")
        for col, quote in zip(cols, msg["quotes"][i:i+2]):
            with col:
                with st.container(border=True):
                    st.markdown(f"<div class='seller'>{quote['seller']}</div>", unsafe_allow_html=True)
                    st.markdown(f"<div class='price'>{money(quote['price'])}</div>", unsafe_allow_html=True)
                    eligible = quote["price"] <= msg["budget"]
                    if guided and quote["id"] == recommended:
                        st.markdown("<span class='best'>Agent recommended</span>", unsafe_allow_html=True)
                        if quote["id"] == best:
                            st.caption("Lowest price")
                    elif quote["id"] == best:
                        st.markdown("<span class='best'>Lowest price</span>", unsafe_allow_html=True)
                    elif eligible:
                        st.caption("Within your budget")
                    else:
                        st.caption("Above your budget")
                    if active:
                        if guided and quote["id"] != recommended:
                            st.caption("Other seller • compare only")
                        else:
                            st.button("Add to cart", key=f"offer-{msg['search_id']}-{quote['id']}",
                                      disabled=not eligible, width="stretch",
                                      type="primary" if quote["id"] == recommended else "secondary",
                                      on_click=add_offer, args=(quote["id"], msg["search_id"]))
    if not active:
        st.caption("Previous offers · search again to shop with current prices.")


def cart_details(msg):
    cart = msg["cart"]
    active = shop.cart is not None and shop.cart["cart_id"] == cart["cart_id"]
    with st.container(border=True):
        photo_col, detail_col = st.columns([1, 3], vertical_alignment="center")
        with photo_col:
            st.image(str(PHOTO), width=105)
        with detail_col:
            st.markdown(f"**{PRODUCT}**")
            st.caption(f"Sold by {cart['seller']} · Qty 1 · {SIZE}")
            st.markdown(f"**Order total: {money(cart['price'])}**")
            st.caption("Delivery included · simulated payment")
        if active:
            a,b = st.columns([2,1])
            a.button("Confirm order", type="primary", width="stretch",
                     key=f"checkout-{msg['message_id']}", on_click=confirm, args=(cart["cart_id"],))
            b.button("Remove", width="stretch", key=f"remove-{msg['message_id']}",
                     on_click=action, args=("Remove from cart",))
        else:
            st.caption("Previous cart review")


def receipt_card(r):
    with st.container(border=True):
        st.markdown("**✓ Order confirmed (simulated)**")
        st.caption(f"Order {r['id']} · {r['seller']}")
        a,b = st.columns([3,1])
        a.write(f"{r['product']} · 1 packet")
        b.markdown(f"**{money(r['price'])}**")
        st.caption("No real payment or delivery has been initiated.")


with st.sidebar:
    st.markdown("<div class='brand'>☕ Bean &amp; Bloom</div>", unsafe_allow_html=True)
    st.markdown("<div class='brand-caption'>Shopping assistant</div>", unsafe_allow_html=True)
    show_insights = st.toggle("Show Research Insights", value=False, key="show_research",
                              help="Reveal the research problem, proposed solution and policy comparison. Turn it off for regular shopping.")
    mode = "My shopping"
    if show_insights:
        mode = st.radio("Shopping journey", ["My shopping", "Ordinary agent", "Proposed agent"],
                        key="research_mode",
                        help="Use separate three-month journeys for a controlled comparison; your regular cart and orders are preserved.")
        if mode != "My shopping":
            key = "guided_" + ("ordinary" if mode == "Ordinary agent" else "proposed")
            if key not in st.session_state:
                result = comparison()
                path = result["ordinary_plan" if mode == "Ordinary agent" else "proposed_plan"]
                st.session_state[key] = ShoppingSession(policy_plan=path, policy_name=mode)
            shop = st.session_state[key]
            st.caption(f"Controlled three-order journey • {min(len(shop.orders),3)}/3 complete")
    st.button("Reset demo journey" if shop.guided else "＋ New chat", width="stretch", on_click=reset_chat)
    st.divider()
    st.markdown("**Your cart**")
    if shop.cart:
        st.write(PRODUCT)
        st.caption(shop.cart["seller"])
        st.markdown(f"**{money(shop.cart['price'])}**")
        st.button("Review cart", width="stretch", on_click=action, args=("Show my cart",))
        st.button("Remove item", width="stretch", on_click=action, args=("Remove from cart",))
    else:
        st.caption("Your cart is empty")
    st.divider()
    st.button(f"My orders ({len(shop.orders)})", width="stretch", on_click=action, args=("Show my orders",))
    if shop.orders:
        st.caption(f"Total simulated spend: {money(sum(o['price'] for o in shop.orders))}")
    st.caption("Fictional sellers • Simulated prices • No real payments")


def render_chat():
    if not shop.messages:
        if shop.guided:
            st.markdown(f"### {shop.policy_name} shopping journey")
            st.caption("Three monthly coffee orders • Private valuation ₹600 • Maximum payment ₹580 per order")
            st.write("Search for coffee to see which seller this agent recommends, then complete the order.")
            st.button("Find coffee within ₹580", width="stretch", type="primary", on_click=action,
                      args=("Find coffee within ₹580",))
        else:
            st.markdown("""<div class="welcome"><h1>What would you like to shop for?</h1>
            <p>Compare coffee deals from four sellers and order through chat.</p></div>""",
                        unsafe_allow_html=True)
            a,b,c = st.columns([1.1,1.1,1])
            a.button("Find coffee within ₹580", width="stretch", on_click=action,
                     args=("Find coffee within ₹580",))
            b.button("Compare seller offers", width="stretch", on_click=action,
                     args=("Compare seller offers",))
            c.button("Show my orders", width="stretch", on_click=action, args=("Show my orders",))
    else:
        st.markdown("### Your shopping conversation" if not shop.guided else f"### {shop.policy_name} shopping journey")
        if shop.guided:
            st.caption(f"Month {min(shop.month,3)} of 3 • {len(shop.orders)}/3 orders completed • ₹580 per order cap")
        for msg in shop.messages:
            with st.chat_message(msg["role"], avatar="☕" if msg["role"] == "assistant" else None):
                st.markdown(msg["content"], unsafe_allow_html=False)
                if msg["kind"] == "offers":
                    offer_results(msg)
                elif msg["kind"] == "cart":
                    cart_details(msg)
                elif msg["kind"] == "receipt":
                    receipt_card(msg["receipt"])
                    if msg["receipt"]["id"] == shop.orders[-1]["id"] and not shop.finished:
                        st.button("Find next month's offer" if shop.guided else "Shop again",
                                  key=f"again-{msg['message_id']}", on_click=action,
                                  args=("Compare seller offers",), width="stretch")
                elif msg["kind"] == "orders":
                    for order in msg["orders"]:
                        receipt_card(order)
    if prompt := st.chat_input("Ask me to find coffee, compare prices or review your cart…",key="customer_chat_input"):
        shop.handle(prompt)
        st.rerun()


def render_insights():
    from itertools import combinations
    st.markdown("### Research insights")
    st.caption("Optional guide view • Problem, solution and evidence")
    with st.container(border=True):
        st.markdown("**Research problem**")
        st.write("Purchase receipts can reveal what a customer is willing to pay. Sellers may pool records and use that information to adapt future prices.")
        st.markdown("**Proposed solution**")
        st.write("Coordinate seller choices across orders to minimise expected payment while bounding privacy leakage and completing eligible purchases.")
    data=comparison()
    ordinary=data["Ordinary agent"]; proposed=data["Proposed agent"]
    with st.container(border=True):
        st.markdown("**Ordinary agent vs proposed agent**")
        st.markdown(f"""
| Three-month benchmark | Ordinary | Proposed |
|---|---:|---:|
| Worst-pair leakage (TV) | **{ordinary['worst_tv']:.0%}** | **{proposed['worst_tv']:.0%}** |
| Expected payment | {money(round(ordinary['max_payment'],2))} | {money(round(proposed['max_payment'],2))} |
| Eligible orders completed | 100% | 100% |
""")
        increment=proposed["max_payment"]-ordinary["max_payment"]
        st.markdown(f"**{money(round(increment,2))} additional expected cost** to meet the 60% TV limit.")
        st.caption("Fixed-price, receipt-only model; expectations for a ₹600 buyer, not results from a single shopping journey.")
        if shop.guided:
            st.caption(f"Your sample: {len(shop.orders)}/3 orders · {money(sum(o['price'] for o in shop.orders))} paid")
    with st.container(border=True):
        st.markdown("**What can sellers see?**")
        pairs=list(combinations(SELLERS,2))
        pair=st.selectbox("Inspect a cooperating seller pair",pairs,
                          format_func=lambda pair: " + ".join(SELLERS[x] for x in pair),
                          key="visible_pair",help="The benchmark checks every possible pair. This selection only changes the receipt projection.")
        seen=visible_receipts(shop.orders,pair)
        if not shop.orders:
            st.caption("No completed purchases yet. Search, add to cart and confirm an order to see the receipt information sellers can observe.")
        elif not seen:
            st.success("Neither seller in this pair has a purchase receipt in this journey.")
        else:
            for order in seen:
                st.markdown(f"Month {order['month']} · **{order['seller']}** · {money(order['price'])}")
            maximum=max(o["price"] for o in seen)
            st.warning(f"These receipts reveal a willingness to pay of at least {money(maximum)}, assuming purchases never exceed the buyer's private valuation.")
        if shop.guided:
            st.caption("The reference low valuation is ₹500 and the high valuation is ₹600. A completed payment over ₹500 rules out the low type in this model.")
        elif shop.orders:
            st.caption("Your actual receipts are shown here; the demo does not know your real private valuation.")
        st.caption("Receipts only; actual seller cooperation and later repricing are not performed.")
    with st.expander("How to present this to your guide"):
        st.write("1. Select Ordinary agent and complete three monthly orders. 2. Observe receipts for Roast House + Brew Bazaar. 3. Switch to Proposed agent and repeat. 4. Compare the sampled receipts with the policy-level privacy and cost results.")
        st.caption("The proposed route is sampled from the LP-optimised policy with a fixed seed for reproducibility. A single route does not prove a privacy guarantee. Adaptive pricing and the full research verification remain outside this small illustration.")


if show_insights:
    st.markdown("<style>.block-container{max-width:1480px;padding-left:2rem;padding-right:2rem}.welcome{padding-top:2rem}</style>",unsafe_allow_html=True)
    chat_col, insights_col = st.columns([1.85, 1.05], gap="large")
    with chat_col:
        render_chat()
    with insights_col:
        render_insights()
else:
    render_chat()
