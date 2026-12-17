# Bean & Bloom — Agentic Commerce Privacy Lab

A B2C-style Streamlit marketplace with product search, multiple simulated seller agents, buyer-agent chat, cart, checkout, order history, and a live side research monitor for **Privacy-Constrained Optimal Negotiation and Settlement Against Adaptive Seller Coalitions in Agentic Commerce**.

This is an educational simulation, not completed research or a live purchasing system. It uses the four-seller, three-month, two-valuation **receipt-only** illustration in the proposal. No API keys, account credentials, real transactions, databases, or external LLM services are required.

## Run locally

Install Python 3.11 or 3.12. Open a terminal in this extracted folder:

```bash
python -m venv .venv
```

Activate the environment (macOS/Linux: `source .venv/bin/activate`; Windows PowerShell: `.venv\Scripts\Activate.ps1`), then:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually http://localhost:8501.

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository, for example `agentic-commerce-privacy-lab`.
2. Upload the **contents** of this folder (not the ZIP itself) to the repository root, including `app.py`, `market.py`, `requirements.txt`, README, the `assets` folder, and the `.streamlit` folder. Do not commit a virtual environment.
3. Go to https://share.streamlit.io/ and sign in/connect GitHub.
4. Choose **Create app** and select the repository, branch (usually `main`) and main file `app.py`.
5. In Advanced settings, select Python 3.12 if needed. Deploy, then share the generated `.streamlit.app` URL with your guide. Access and visibility are controlled by the hosting account/repository settings.

Official reference: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Demonstrate the research in three minutes

Choose **Privacy-aware (proposed)** or **Ordinary (lowest price)** at the top of the page. Use the collapsible settings sidebar for valuation, the privacy bound, coalition observer and sample seed. Default: ₹600 private valuation, δ=60%, coalition A + B, seed 5.

1. In the marketplace search bar, type **“Find coffee under ₹580”** and click **Search**. The product card and four fictional sellers (Roast House A, Brew Bazaar B, Bean Direct C, Morning Market D) offer the same 250 g coffee packet. Hover or keyboard-focus information icons to explain the buyer agent, seller agents, privacy problem, solution and recommendation.
2. Click **Add recommended offer** to stage the suggested offer in the cart, and **Confirm checkout** to simulate settlement. The buyer's private valuation and authorised cap remain buyer-side. For an ineligible quote, review and record a skipped month; no checkout is permitted. Repeat for the three monthly orders.
3. Select **Buyer agent chat** to read the conversation and ask for explanations. The **My orders** tab shows itemised fictional receipts and permits CSV export of the processed history.
4. In the right-hand **Research monitor**, hover the Research problem and Proposed solution labels; the adjacent information icons explain the live components. The **Live** tab separates the illustrative buyer-seller message exchange from the selected coalition's observed purchase receipts. The formal leakage metric is exact worst-case TV over all six pairs, not one sampled journey. A click-to-expand text explanation is also provided for touch devices.
5. Switch to **Ordinary (lowest price)**, repeat and compare results. Open **E1** for receipt history distributions, **E2** for correlated vs independent seller selection, **E3** for the privacy–surplus frontier and LP checks, and **E4** for the adaptive repricing stress test.

At δ=60%, expected high-type payment is ₹1,665, surplus ₹135 and privacy costs ₹90 relative to always buying from the cheapest seller. The side research metrics are expectations over policy distributions, separate from the sampled consumer's actual receipts. Change the privacy bound and sample seed to explore.

The chat uses scripted intent matching (not a live LLM or internet retail search); the supported market is the same coffee product. Adding to cart never executes checkout; a separate confirmation simulates only the next suggested order. The alternative seller cards are for comparison, not manual policy overrides. The illustrative message log is not input to the formal receipt-only leakage calculation. Arbitrary free-form requests cannot expand authorised payments. A smaller requested budget is refused when incompatible with the current model settings. Changing mode, private valuation, privacy bound or seed resets the shopping session; changing the observer coalition or the separate E4 stress slider does not change the live shopping plan. All economic expectations refer to the high-valued buyer, conditional on valuation ₹600. The low-valued buyer has no eligible orders in this illustration; the full research reference market is a separate three-seller negotiation model.

## Scientific scope

- A seller's receipt record includes month, seller and paid price. The low-type history is empty. Exact TV is calculated from the two discrete history distributions. Values lie in [0,1].
- A policy is a probability distribution over all 64 possible 3-month seller sequences. The fixed-price LP minimises expected high-type payment with all six pairwise privacy constraints and full high-type completion; singles are covered by pair constraints in this model.
- Numerical LP results are independently checked against each coalition's computed TV and completion (tolerance 1e-7). The four-seller LP is globally optimal for this restricted fixed-price model, not for the full PhD problem.
- Stress test: deterministic coalition members increase future quotes after seeing any prior coalition receipt; nonmembers keep reference quotes. This is a particular model, not exhaustive adversarial verification. Negotiation messages, failed orders, silence, changing coalition membership, new products and free-form bargaining are not modelled as observations.
- All cases and prices are hypothetical. No real customer data. The included `assets/classic-coffee.jpg` is built-in AI-generated illustrative product photography of fictional packaging; it is not an actual SKU or seller listing.

## Run tests

With dependencies installed:

```bash
python -m unittest -v test_market.py
```

The tests check the baseline calculations, LP benchmark at δ=0.60, infeasibility below 0.50, monotonic frontier, payment limits and adaptive-checkout completion.

Streamlit interaction smoke tests for search, cart, checkout, cancellation, low-valued buyer, and switching research controls:

```bash
python -m unittest -v test_app.py
```
