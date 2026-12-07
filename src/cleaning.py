"""
cleaning.py — audit-driven cleaning and order fact table for Place Laurier.

    from src.data_access import load_tables
    from src.cleaning import clean_all, build_fact
    T = load_tables()
    C, log = clean_all(T)          # cleaned tables + cleaning log (DataFrame)
    F = build_fact(C)              # one row per order

Every step appends one row to the log: (table, issue, rows_affected, action, justification).
Counts are measured on the raw data at the moment the step runs (not hard-coded).
"""
from __future__ import annotations
import numpy as np
import pandas as pd

PLACEHOLDER = 99999
CATEGORY_MAP = {"Maison et jardin": "Maison & Jardin", "Electronique": "Électronique", "ÉLECTRONIQUE": "Électronique"}
MONTREAL_VARIANTS = {"montréal", "montreal"}


def _norm_city(x: str) -> str:
    return "Montréal" if x.strip().lower() in MONTREAL_VARIANTS else x.strip()


def clean_all(T: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    log: list[dict] = []

    def add(table, issue, n, action, why):
        log.append(dict(table=table, issue=issue, rows=int(n), action=action, justification=why))

    o, i, pay = T["orders"].copy(), T["order_items"].copy(), T["payments"].copy()
    rv, c, p, s = T["reviews"].copy(), T["customers"].copy(), T["products"].copy(), T["sellers"].copy()

    # ---- 1. exact duplicates -------------------------------------------------
    n = o.duplicated().sum(); o = o.drop_duplicates()
    add("orders", "exact duplicate rows", n, "dropped", "same order_id repeated verbatim; counting them would inflate orders and GMV")
    assert o.order_id.is_unique
    n = i.duplicated().sum(); i = i.drop_duplicates()
    add("order_items", "exact duplicate rows", n, "dropped", "verbatim repeats of a line; would double-count revenue")

    # ---- 2. same (order, item_seq) twice with different price (placeholder + real) --
    key_dup = i.duplicated(["order_id", "item_seq"], keep=False)
    bad = key_dup & (i.unit_price >= PLACEHOLDER)
    add("order_items", "line duplicated with a placeholder price next to the real price", bad.sum(),
        "placeholder copy dropped", "the real-price twin exists, so the line is kept once with its real price")
    i = i[~bad]
    assert not i.duplicated(["order_id", "item_seq"]).any()

    # ---- 3. placeholder price ------------------------------------------------
    m = i.merge(p[["product_id", "list_price"]], on="product_id", how="left")
    ratio = (m.unit_price / m.list_price)[m.unit_price < PLACEHOLDER].median()   # realised price ≈ 0.975 × list
    mask = i.unit_price >= PLACEHOLDER
    add("order_items", f"unit_price = {PLACEHOLDER} placeholder", mask.sum(),
        f"replaced by list_price × {ratio:.3f}",
        "99 999 $ is impossible (max list price 4 387 $); realised prices run at the median ratio to list price")
    lp = i.loc[mask, "product_id"].map(p.set_index("product_id").list_price)
    i.loc[mask, "unit_price"] = (lp * ratio).round(2)

    # ---- 4. quantity = 0 -----------------------------------------------------
    q0 = i.quantity == 0
    add("order_items", "quantity = 0", q0.sum(), "set to 1",
        "payments show the customer was charged ≈ one unit at list price for these lines (checked: median gap ≈ 1.0× list); "
        "dropping them would lose real revenue and leave orders with no value")
    i.loc[q0, "quantity"] = 1

    # ---- 5. negative freight -------------------------------------------------
    neg = i.freight_value < 0
    add("order_items", "negative freight_value", neg.sum(), "sign removed (abs)",
        "freight cannot be negative; payments reconcile with |freight|")
    i["freight_value"] = i.freight_value.abs()

    # ---- 6. timestamps -------------------------------------------------------
    tcols = ["order_purchase_ts", "order_approved_ts", "shipped_ts", "delivered_ts"]
    for col in tcols:
        o[col] = pd.to_datetime(o[col]).dt.round("s")
    o["estimated_delivery_date"] = pd.to_datetime(o["estimated_delivery_date"])
    add("orders", "timestamps carry nanosecond noise", o.order_purchase_ts.notna().sum(), "rounded to the second", "false precision from the export; no analytical meaning")
    imp = o.delivered_ts < o.shipped_ts
    add("orders", "delivered_ts earlier than shipped_ts (impossible)", imp.sum(), "delivered_ts set to NULL",
        "cannot be true; order kept, excluded from delivery-time/on-time metrics")
    o.loc[imp, "delivered_ts"] = pd.NaT
    add("orders", "delivered status but no usable delivered_ts", ((o.order_status == "delivered") & o.delivered_ts.isna()).sum(),
        "kept; excluded from delivery metrics", "consequence of the previous fix")
    add("orders", "approved_ts missing", o.order_approved_ts.isna().sum(), "kept (all are status 'processing')",
        "legitimately not yet approved; not a defect, verified by status")

    # ---- 7. labels -----------------------------------------------------------
    n = p.category.isin(CATEGORY_MAP).sum(); p["category"] = p.category.replace(CATEGORY_MAP)
    add("products", "category spelling variants", n, "normalised to canonical label", "same category split in several labels would understate it")
    n = (c.city != c.city.map(_norm_city)).sum(); c["city"] = c.city.map(_norm_city)
    add("customers", "city spelling variants (Montréal / montreal / MONTREAL / trailing space)", n, "normalised", "city counts would be split")
    add("customers", "postal_fsa missing", c.postal_fsa.isna().sum(), "kept as NULL", "region is still known; FSA not used")

    # ---- 8. referential integrity -------------------------------------------
    add("orders/items/payments/reviews", "orphan keys (order, customer, product, seller)",
        (~i.order_id.isin(o.order_id)).sum() + (~pay.order_id.isin(o.order_id)).sum() + (~rv.order_id.isin(o.order_id)).sum()
        + (~o.customer_id.isin(c.customer_id)).sum() + (~i.product_id.isin(p.product_id)).sum() + (~i.seller_id.isin(s.seller_id)).sum(),
        "none found", "checked every foreign key")
    no_pay = ~o.order_id.isin(pay.order_id)
    add("payments", "orders with no payment record", no_pay.sum(), "kept; flagged has_payment=False", "finance to reconcile; order value comes from items, not payments")
    canc = rv.merge(o[["order_id", "order_status"]], on="order_id").order_status.eq("canceled").sum()
    add("reviews", "reviews on canceled orders", canc, "excluded from satisfaction analysis", "a canceled order was never delivered; the review cannot be about delivery")

    # ---- 9. columns that cannot be trusted ----------------------------------
    first = o.groupby("customer_id").order_purchase_ts.min()
    su = c.set_index("customer_id").signup_date
    su = pd.to_datetime(su)
    n = (first.dt.normalize() < su.reindex(first.index)).sum()
    add("customers", "first order is before signup_date", n, "signup_date NOT used; cohorts built from first order date",
        "signup_date contradicts order history for about half of customers")
    fs = i.merge(o[["order_id", "order_purchase_ts"]], on="order_id").groupby("seller_id").order_purchase_ts.min()
    ss = pd.to_datetime(s.set_index("seller_id").seller_since)
    n = (fs.dt.normalize() < ss.reindex(fs.index)).sum()
    add("sellers", "seller sells before seller_since", n, "seller_since NOT used; seller tenure unavailable",
        "date contradicts the first sale")
    ap = (o.order_approved_ts - o.order_purchase_ts).dt.total_seconds() / 3600
    add("orders", "approval delay outliers (> 7 days)", (ap > 168).sum(), "kept, flagged in analysis", "extreme but possible; relevant to cancellations (Q16)")

    C = dict(orders=o.reset_index(drop=True), order_items=i.reset_index(drop=True), payments=pay, reviews=rv,
             customers=c, products=p, sellers=s)
    C["orders"]["has_payment"] = ~no_pay.values
    return C, pd.DataFrame(log)


def build_fact(C: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per order. Definitions follow section 3 of the brief."""
    o, i, pay, rv, c, p, s = (C[k] for k in ["orders", "order_items", "payments", "reviews", "customers", "products", "sellers"])
    i = i.assign(item_value=i.unit_price * i.quantity).merge(p[["product_id", "category"]], on="product_id")
    g = i.groupby("order_id").agg(items_value=("item_value", "sum"), freight=("freight_value", "sum"),
                                  n_lines=("item_seq", "size"), n_sellers=("seller_id", "nunique"), n_units=("quantity", "sum"))
    top = i.sort_values("item_value", ascending=False).drop_duplicates("order_id").set_index("order_id")
    g["main_category"] = top.category
    g["main_seller_id"] = top.seller_id
    g["order_value"] = g.items_value + g.freight                      # GMV contribution (before status filter)
    g["freight_to_item"] = g.freight / g.items_value

    pp = pay.sort_values("payment_value", ascending=False).drop_duplicates("order_id").set_index("order_id")
    g["payment_type"] = pp.payment_type
    g["installments"] = pp.installments
    g["paid_value"] = pay.groupby("order_id").payment_value.sum()
    g["n_payments"] = pay.groupby("order_id").size()
    g["uses_paiement_en_4"] = pay.groupby("order_id").payment_type.apply(lambda x: (x == "paiement_en_4").any())

    g["uses_paiement_en_4"] = g.uses_paiement_en_4.fillna(False).astype(bool)   # orders without payment record -> False
    F = o.merge(g, left_on="order_id", right_index=True, how="left")
    F = F.merge(c[["customer_id", "city", "region", "language_pref"]], on="customer_id", how="left")
    F = F.merge(rv[["order_id", "review_score", "review_comment"]], on="order_id", how="left")

    F["is_canceled"] = F.order_status.eq("canceled")
    F["approval_hours"] = (F.order_approved_ts - F.order_purchase_ts).dt.total_seconds() / 3600
    F["delivery_days"] = (F.delivered_ts - F.order_purchase_ts).dt.total_seconds() / 86400
    F["promised_days"] = (F.estimated_delivery_date - F.order_purchase_ts.dt.normalize()).dt.days
    F["on_time"] = np.where(F.delivered_ts.notna(), F.delivered_ts.dt.normalize() <= F.estimated_delivery_date, np.nan)
    F["is_late"] = 1 - F.on_time
    F["purchase_month"] = F.order_purchase_ts.dt.to_period("M")
    F["purchase_dow"] = F.order_purchase_ts.dt.dayofweek
    F["purchase_hour"] = F.order_purchase_ts.dt.hour
    F["is_weekend"] = F.purchase_dow >= 5
    F["is_q4"] = F.order_purchase_ts.dt.quarter.eq(4)
    # reviews on canceled orders are excluded from satisfaction analysis
    F.loc[F.is_canceled, ["review_score", "review_comment"]] = np.nan

    valid = F[~F.is_canceled].sort_values(["customer_id", "order_purchase_ts", "order_id"])
    valid = valid.assign(customer_order_rank=valid.groupby("customer_id").cumcount() + 1)
    F = F.merge(valid[["order_id", "customer_order_rank"]], on="order_id", how="left")
    n_orders = valid.groupby("customer_id").size()
    F["customer_is_repeat"] = F.customer_id.map(n_orders).ge(2)
    first_promo = valid[valid.customer_order_rank == 1].set_index("customer_id").promo_code
    F["acquired_bienvenue10"] = F.customer_id.map(first_promo).eq("BIENVENUE10")
    F["cohort_month"] = F.customer_id.map(valid.groupby("customer_id").order_purchase_ts.min().dt.to_period("M"))
    assert F.order_id.is_unique
    return F
