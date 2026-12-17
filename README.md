# Agentic Commerce Privacy Lab — Consumer Walkthrough

A five-step, chat-style Streamlit shopping walkthrough for **Privacy-Constrained Optimal Negotiation and Settlement Against Adaptive Seller Coalitions in Agentic Commerce**.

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
2. Upload the **contents** of this folder (not the ZIP itself) to the repository root, including `app.py`, `market.py`, `requirements.txt`, README and optionally the `.streamlit` folder. Do not commit a virtual environment.
3. Go to https://share.streamlit.io/ and sign in/connect GitHub.
4. Choose **Create app** and select the repository, branch (usually `main`) and main file `app.py`.
5. In Advanced settings, select Python 3.12 if needed. Deploy, then share the generated `.streamlit.app` URL with your guide. Access and visibility are controlled by the hosting account/repository settings.

Official reference: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy

## Demonstrate the research in three minutes

Start with **₹600 private valuation, δ=60%, coalition A + B, sample seed 5** in the sidebar. Click the navigation buttons to lead your guide through the experience.

1. **Tell your shopping agent:** The consumer requests identical coffee each month and gives a private willingness to pay and a separate ₹580 payment cap. Distinguish private information from what the sellers see.
2. **Let the agent shop:** Switch between Month 1, 2 and 3. Compare the four offers, choose the cheapest, check the payment limits, and show the simulated order history.
3. **Discover the privacy problem:** Inspect the two cooperating sellers' pooled receipts. The ordinary cheapest plan reveals the high valuation in this special two-valuation receipt-only model. Show the hypothetical +₹20 adaptive quote after a previous coalition receipt.
4. **Try the research solution:** See ordinary purchasing alongside a sampled privacy-aware plan. The actual LP solves all 64 sequences, checks all seller pairs, samples a plan, and enforces payment limits. At δ=60%, expected payment is ₹1,665, surplus ₹135, and privacy costs ₹90 compared with always buying from the cheapest seller. Change the leakage slider, coalition or seed to explore.
5. **Run the experiments:** E1 measures the receipt-only disclosure illustration. E2 compares uniform independent and coordinated choices (87.5% vs 50% worst-case TV at identical expected payment). E3 shows the privacy–surplus frontier, optimiser and pairwise checks. E4 tests the frozen policy under a parameterised adaptive price rule; privacy and eligible completion are checked separately.

The chats are scripted descriptions of the simulated market and not live language model calls. All economic expectations refer to the high-valued buyer, conditional on valuation ₹600. The low-valued buyer has no eligible orders in this illustration; the full research reference market is a separate three-seller negotiation model.

## Scientific scope

- A seller's receipt record includes month, seller and paid price. The low-type history is empty. Exact TV is calculated from the two discrete history distributions. Values lie in [0,1].
- A policy is a probability distribution over all 64 possible 3-month seller sequences. The fixed-price LP minimises expected high-type payment with all six pairwise privacy constraints and full high-type completion; singles are covered by pair constraints in this model.
- Numerical LP results are independently checked against each coalition's computed TV and completion (tolerance 1e-7). The four-seller LP is globally optimal for this restricted fixed-price model, not for the full PhD problem.
- Stress test: deterministic coalition members increase future quotes after seeing any prior coalition receipt; nonmembers keep reference quotes. This is a particular model, not exhaustive adversarial verification. Negotiation messages, failed orders, silence, changing coalition membership, new products and free-form bargaining are not modelled as observations.
- All cases and prices are hypothetical. No real customer data.

## Run tests

With dependencies installed:

```bash
python -m unittest -v test_market.py
```

The tests check the baseline calculations, LP benchmark at δ=0.60, infeasibility below 0.50, monotonic frontier, payment limits and adaptive-checkout completion.

Optional Streamlit interaction smoke test:

```bash
python -m unittest -v test_app.py
```
