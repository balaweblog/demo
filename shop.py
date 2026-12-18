"""A self-contained, deterministic B2C shopping simulation.

No live retailers, external model services, accounts, or payment processing.
"""
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import re

PRODUCT = "Bean & Bloom Classic Coffee"
SIZE = "250 g · ground coffee"
SELLERS = {
    "A": "Roast House",
    "B": "Brew Bazaar",
    "C": "Bean Direct",
    "D": "Morning Market",
}
DEFAULT_BUDGET = Decimal("580")
MONEY = r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)(?![0-9.])"


def money(value):
    d = Decimal(str(value))
    return f"₹{d:,.0f}" if d == d.to_integral_value() else f"₹{d:,.2f}"


def seller_quotes(month):
    # One seller rotates its introductory offer each month, as in the original demo.
    discounted = ("A", "B", "C")[(month - 1) % 3]
    return sorted([
        {"id": code, "seller": name, "price": Decimal("525" if code == discounted else "575")}
        for code, name in SELLERS.items()
    ], key=lambda offer: (offer["price"], offer["id"]))


def parse_budget(text):
    match = re.search(
        rf"(?:under|below|within|up to|maximum|max|budget(?:\s+of)?|at most|less than|no more than)\s*[:=]?\s*(?:₹|rs\.?|inr)?\s*{MONEY}",
        text, flags=re.IGNORECASE,
    )
    if not match:
        match = re.search(rf"(?:₹|rs\.?\s*|inr\s*){MONEY}", text, flags=re.IGNORECASE)
    if match:
        try:
            amount = Decimal(match.group(1).replace(",", ""))
            # Interpret a stated budget as a maximum, except for explicitly strict limits.
            if re.search(r"\b(?:under|below|less than)\s", text, flags=re.IGNORECASE):
                amount -= Decimal("0.01")
            return max(Decimal("0"), amount)
        except InvalidOperation:
            return None
    return None


def detect_seller(text):
    for code, name in SELLERS.items():
        if name.lower() in text.lower() or re.search(rf"\bseller\s+{code}\b", text, flags=re.I):
            return code
    return None


@dataclass
class ShoppingSession:
    budget: Decimal = DEFAULT_BUDGET
    messages: list = field(default_factory=list)
    orders: list = field(default_factory=list)
    cart: dict | None = None
    latest_search: int | None = None
    serial: int = 0
    # A separate guided session can follow a fixed three-order policy.
    policy_plan: tuple | None = None
    policy_name: str = ""

    @property
    def guided(self):
        return self.policy_plan is not None

    @property
    def finished(self):
        return self.guided and len(self.orders) >= len(self.policy_plan)

    @property
    def planned_seller(self):
        return self.policy_plan[self.month-1] if self.guided and not self.finished else None

    @property
    def month(self):
        return len(self.orders) + 1

    def next_id(self):
        self.serial += 1
        return self.serial

    def say(self, content, kind="text", **data):
        self.messages.append({"role": "assistant", "content": content, "kind": kind,
                              "message_id": self.next_id(), **data})

    def user(self, content):
        self.messages.append({"role": "user", "content": content, "kind": "text",
                              "message_id": self.next_id()})

    def search(self, budget=None):
        if self.finished:
            self.say("You have completed all three monthly purchases in this example. Reset the journey or select the other shopping agent.")
            return
        if self.guided and budget is not None and budget != DEFAULT_BUDGET:
            self.say("The guided comparison uses a fixed ₹580 spending cap. Use your regular shopping chat to try a different budget.")
            return
        if budget is not None:
            self.budget = budget
            if self.cart and self.cart["price"] > self.budget:
                self.cart = None
                self.say("I removed your previous cart item because it exceeded your new spending limit.")
        quotes = seller_quotes(self.month)
        eligible = [q for q in quotes if q["price"] <= self.budget]
        if self.guided:
            best = next(q for q in quotes if q["id"] == self.planned_seller)
            if self.policy_name == "Proposed agent":
                content = (f"Month {self.month}: I recommend **{best['seller']}** at **{money(best['price'])}**. "
                           "This choice follows a coordinated plan across all three purchases, rather than selecting the lowest quote each month. "
                           "Review the offers and add the recommended offer to your cart.")
            else:
                content = (f"Month {self.month}: **{best['seller']}** offers the lowest price, **{money(best['price'])}**. "
                           "This agent selects the cheapest seller independently in each month.")
        elif eligible:
            best = eligible[0]
            content = (f"I found four seller offers for **{PRODUCT}**. "
                       f"**{best['seller']}** has the lowest eligible price at **{money(best['price'])}**. "
                       "Choose any offer within your budget.")
        else:
            content = (f"The lowest available quote is **{money(quotes[0]['price'])}**, which is above "
                       f"your limit of **{money(self.budget)}**. I won't add an over-budget item to your cart.")
        self.latest_search = self.next_id()
        self.say(content, "offers", quotes=quotes, search_id=self.latest_search,
                 month=self.month, budget=self.budget,
                 recommended=self.planned_seller if self.guided else (eligible[0]["id"] if eligible else None),
                 policy_name=self.policy_name)

    def add_to_cart(self, seller, search_id=None):
        if self.finished:
            self.say("The three-month demonstration is complete. Reset the journey to begin again.")
            return
        if self.guided and seller != self.planned_seller:
            self.say("This guided example follows the selected purchasing policy. Add the agent's recommended offer, or use your regular shopping chat to choose any seller.")
            return
        if search_id is not None and search_id != self.latest_search:
            self.say("That offer is from an earlier search. Please compare the latest offers.")
            return
        if not self.latest_search:
            self.say("Please search for coffee first so I can show the available seller offers.")
            return
        quote = next((q for q in seller_quotes(self.month) if q["id"] == seller), None)
        if quote is None:
            self.say("I couldn't find that seller. Choose one of the four sellers from the offer list.")
            return
        if quote["price"] > self.budget:
            self.say(f"{quote['seller']}'s quote exceeds your spending limit. Nothing was added to your cart.")
            return
        self.cart = {**quote, "month": self.month, "cart_id": self.next_id()}
        self.show_cart("I've prepared your order. Review the details and confirm when you're ready.")

    def show_cart(self, intro="Here's your current cart. Review the order before checkout."):
        if not self.cart:
            self.say("Your cart is empty. Search for coffee and choose a seller to begin.")
            return
        self.say(intro, "cart", cart=dict(self.cart))

    def checkout(self, cart_id=None):
        if not self.cart:
            self.say("Your cart is empty. No order has been placed.")
            return
        cart = dict(self.cart)
        if cart_id is not None and cart_id != cart["cart_id"]:
            self.say("That checkout is no longer current. Please review the current cart.")
            return
        quote = next((q for q in seller_quotes(self.month) if q["id"] == cart["id"]), None)
        if (not quote or cart["month"] != self.month or cart["price"] != quote["price"]
                or cart["price"] > self.budget or (self.guided and (self.finished or cart["id"] != self.planned_seller))):
            self.cart = None
            self.say("The offer no longer meets your current order requirements. Checkout was not completed.")
            return
        receipt = {
            "id": f"BB-{len(self.orders)+1:04d}", "month": self.month,
            "seller": cart["seller"], "seller_code":cart["id"], "price": cart["price"], "product": PRODUCT,
            "quantity": 1, "status": "Simulated order confirmed",
        }
        self.orders.append(receipt)
        self.cart = None
        self.latest_search = None
        self.say("Your simulated order is confirmed. Here's your receipt.", "receipt", receipt=receipt)
        if self.finished:
            self.say("All three monthly orders are complete. Compare the receipts and the policy-level results in Research Insights.")

    def remove_cart(self):
        self.cart = None
        self.say("Your cart is now empty. No payment was made.")

    def new_chat(self):
        self.messages.clear()
        if self.guided:
            self.orders.clear()
        self.cart = None
        self.latest_search = None
        self.budget = DEFAULT_BUDGET

    def handle(self, prompt):
        """A small, transparent command parser; it does not call an external LLM."""
        prompt = prompt.strip()
        if not prompt:
            return
        self.user(prompt)
        q = re.sub(r"[^\w\s₹.,]", "", prompt.lower()).strip()
        seller = detect_seller(q)
        if re.search(r"\b(?:cancel|remove|clear cart|dont buy|do not buy)\b", q):
            self.remove_cart()
        elif q in {"confirm", "confirm order", "confirm checkout", "place order", "confirm purchase", "yes confirm"}:
            self.checkout()
        elif re.search(r"\b(?:order history|my orders|past orders|receipt|receipts)\b", q):
            self.say("Here are your simulated orders." if self.orders else "You haven't placed any orders yet.",
                     "orders", orders=[dict(o) for o in self.orders])
        elif re.search(r"\b(?:two|three|four|[2-9]|[1-9][0-9]+)\s+(?:packets|packs|bags|items)\b",q):
            self.say("This demo handles one 250 g coffee packet per order. You can place another order after checkout.")
        elif re.search(r"\b(?:add|choose|select)\b", q) or (seller and re.search(r"\b(?:buy|purchase)\b",q)):
            budget = parse_budget(prompt)
            if budget is not None:
                self.search(budget)
            if seller:
                self.add_to_cart(seller)
            elif re.search(r"\b(?:best|cheapest|recommended|lowest)\b", q):
                offers = [o for o in seller_quotes(self.month) if o["price"] <= self.budget]
                if not self.latest_search:
                    self.search()
                if self.guided and re.search(r"\b(?:recommended|best)\b",q):
                    if not self.finished:
                        self.add_to_cart(self.planned_seller)
                elif offers:
                    self.add_to_cart(offers[0]["id"])
                else:
                    self.say("There aren't any offers within your current budget.")
            else:
                self.say("Choose a seller from the offer cards, or say “Add the cheapest offer”.")
        elif re.search(r"\b(?:cart|checkout|check out)\b", q):
            self.show_cart()
        elif re.search(r"\b(?:coffee|compare|offers|cheapest|best deal|budget|next month|next order)\b", q):
            self.search(parse_budget(prompt))
        elif q in {"hi", "hello", "hey", "good morning", "good evening"}:
            self.say("Hello! I can compare coffee from four simulated sellers, prepare your cart and help you check out.")
        elif re.search(r"\b(?:thank you|thanks)\b",q):
            self.say("You're welcome! Ask me for another coffee deal whenever you're ready.")
        else:
            self.say("This demo marketplace currently offers one product: Bean & Bloom Classic Coffee. "
                     "Try “Find coffee under ₹580”, “Compare sellers”, or “Show my orders”.")
