"""Run the audit: python -m src.run_audit  → data/cleaning_log_audit.csv, data/kpi_shift.csv (aggregates only, Law 25)."""
import numpy as np, pandas as pd
from src.data_access import load_tables
from src.cleaning import clean_all, build_fact

T = load_tables()
C, log = clean_all(T)
F = build_fact(C)

# ---- post-clean reconciliation of order value against payments ----
x = F[~F.is_canceled & F.has_payment]
r = x.paid_value / x.order_value
log = pd.concat([log, pd.DataFrame([dict(
    table="order_items vs payments", issue="post-clean check: paid_value vs items+freight (non-canceled)",
    rows=int(((r - 1).abs() > 0.02).sum()), action="documented, not changed",
    justification=f"{(r-1).abs().le(0.02).mean():.2%} of orders reconcile within 2%. Residuals: placeholder lines imputed at list×0.975 (±5%) "
                  "and 3 qty-0 lines whose true quantity was 2–3. A payment-implied price would be more exact (limitation).")])], ignore_index=True)
log.to_csv("data/cleaning_log_audit.csv", index=False)

# ---- how much do KPIs move? naive (raw) vs cleaned ----
ri, ro, rr = T["order_items"], T["orders"].copy(), T["reviews"]
for col in ["order_purchase_ts", "delivered_ts", "estimated_delivery_date"]:
    ro[col] = pd.to_datetime(ro[col])
naive_gmv = (ri.unit_price * ri.quantity + ri.freight_value).sum()
naive_orders = len(ro)
naive_dd = (ro.delivered_ts - ro.order_purchase_ts).dt.total_seconds() / 86400
naive_ot = (ro.delivered_ts.dt.normalize() <= ro.estimated_delivery_date)[ro.delivered_ts.notna()].mean()
nc = F[~F.is_canceled]
rows = [
    ("Orders (non-canceled)", naive_orders, len(nc)),
    ("GMV ($)", naive_gmv, nc.order_value.sum()),
    ("AOV ($)", naive_gmv / naive_orders, nc.order_value.mean()),
    ("Mean delivery time (days)", naive_dd.mean(), F.delivery_days.mean()),
    ("Min delivery time (days)", naive_dd.min(), F.delivery_days.min()),
    ("On-time rate", naive_ot, F.on_time.mean()),
    ("Mean review score", rr.review_score.mean(), F.review_score.mean()),
]
k = pd.DataFrame(rows, columns=["kpi", "naive_raw", "cleaned"])
k["change_%"] = (k.cleaned / k.naive_raw - 1) * 100
k.round(3).to_csv("data/kpi_shift.csv", index=False)
print(log[["table", "issue", "rows", "action"]].to_string()); print(); print(k.round(3).to_string(index=False))
