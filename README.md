# Bean & Bloom — B2C Shopping Assistant

A consumer-facing conversational shopping simulation. The default view combines normal shopping with Research Insights enabled: compare one coffee SKU from four fictional sellers, choose an offer, review the cart and confirm a simulated order. Turn off the sidebar toggle for the consumer-only view.

## Run

Use Python 3.11 or 3.12. In the extracted directory:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For hosting, upload the **contents** of this folder, including assets, configuration and requirements.txt, to your repository and use app.py as the Streamlit entry point.

## Normal customer experience

- Find coffee within ₹580
- Compare seller offers
- Add the cheapest offer (or click Add to cart in any eligible seller card)
- Show my cart
- Confirm order
- Show my orders

One 250 g packet per order. The regular shopping session allows any eligible seller, keeps order history for the current session, and recomputes the budget check at checkout.

## Optional supervisor demonstration

1. **Show Research Insights** is enabled on startup. Keep **My shopping** selected to see explanations alongside the existing shopping conversation.
2. Select **Ordinary agent** to start a separate controlled three-month example. Search and confirm the recommended lowest-price offer in each month.
3. Inspect the cooperating seller pair in the side panel (default Roast House + Brew Bazaar) and the receipt projection. Without assuming private valuation explicitly, payment reveals only a lower bound. In the controlled model with valuations ₹500/₹600, a payment above ₹500 rules out the low type.
4. Switch to **Proposed agent**, which has its own cart and order history. Follow its three recommended offers. The agent privately follows a reproducible sample from the LP-optimised distribution, and manual overrides are disabled for this controlled example.
5. The comparison shows expected total payments ₹1,575 versus ₹1,665 and worst-pair TV 100% versus 60%; the ₹90 difference is the minimum expected cost in this restricted fixed-price, receipt-only model. Both policies satisfy full high-type completion. The actual sample can differ from these expectations.
6. Turn the toggle off to return to the unchanged regular shopping journey. Reset demo journey clears only the active guided session.

### Model scope

Four sellers, three months, ₹525/₹575 fixed prices, cap ₹580, hypothetical valuations ₹500/₹600. The proposed policy is solved with the linear programme over all 64 seller sequences and all six receipt-observing pairs. The live marketplace is simulated; the chat is scripted and there are no actual sellers, money transfers, adaptive pricing, human participants or API keys. The full research claims regarding negotiation and adaptive pricing remain to be tested. A single guided sample does not establish policy-level privacy.

## Tests

```bash
python -m unittest -v test_shop test_research test_app
```
