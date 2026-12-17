# Agentic Commerce Privacy Lab

A small Streamlit research demonstrator for **Privacy-Constrained Optimal Negotiation and Settlement Against Adaptive Seller Coalitions in Agentic Commerce**.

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

## Demonstrate the research in two minutes

1. Set privacy leakage δ to **60%**; select illustrative coalition **A + B**.
2. In tab 1, show the same three-month shopping task using the cheapest policy and the proposed optimiser. Change the sample seed to see different seller sequences, then change the private valuation to ₹500.
3. In tab 2, compare the two uniform policies: independent uniform choice has 87.5% worst-case receipt leakage; uniformly selecting one seller for all orders has 50%. Both cost ₹1,687.50 in expectation for the ₹600 buyer.
4. In tab 3, show the actual LP solution: at δ=60%, expected payment is ₹1,665, surplus ₹135, and privacy costs ₹90 compared with the unconstrained cheapest policy. Move the privacy slider to trace the trade-off.
5. In tab 4, apply a hypothetical adaptive quote increase to stress-test the frozen policy. A higher quote can exceed the cap, and the agent skips the purchase. Show why privacy and purchase completion must be measured separately.

All economic metrics refer to the high-valued buyer, conditional on valuation ₹600. The low-valued buyer has no eligible orders in this particular illustration; the full research reference market is a separate three-seller negotiation model.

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
