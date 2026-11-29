"""Idempotent Stripe catalog for wallet deposits (BRL)."""
import os
from pathlib import Path

import stripe
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
stripe.api_key = os.environ["STRIPE_SECRET_KEY"]

AMOUNTS = {"dep_10": 1000, "dep_25": 2500, "dep_50": 5000, "dep_100": 10000, "dep_200": 20000, "dep_500": 50000}
PID = "truco_wallet_credit"


def product():
    for p in stripe.Product.list(active=True).auto_paging_iter():
        if p.to_dict().get("metadata", {}).get("emergent_product_id") == PID:
            return p
    return stripe.Product.create(name="Crédito de carteira TrucoOnline", tax_code="txcd_10000000",
                                 metadata={"managed_by": "emergent", "emergent_product_id": PID})


prod = product()
for key, amount in AMOUNTS.items():
    lk = f"truco_{key}"
    ex = stripe.Price.list(lookup_keys=[lk], active=True, limit=1).data
    if ex and (ex[0].unit_amount != amount or ex[0].currency != "brl"):
        stripe.Price.modify(ex[0].id, active=False)
        ex = []
    if not ex:
        stripe.Price.create(product=prod.id, unit_amount=amount, currency="brl", lookup_key=lk, transfer_lookup_key=True)
    print("ok", lk)
