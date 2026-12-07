"""Builds reports/executive_summary.pdf (one page) from reports/key_figures.json written by the notebook. AI-assisted (Claude)."""
import json, pathlib
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT = pathlib.Path(__file__).resolve().parents[1]; K = json.load(open(ROOT / "reports" / "key_figures.json", encoding="utf-8"))
NAVY = colors.HexColor("#1F3864"); GOLD = colors.HexColor("#D4A017")
st = lambda n, **k: ParagraphStyle(n, fontName=k.pop("font", "Helvetica"), **k)
H1 = st("h1", fontSize=15, leading=18, textColor=NAVY, font="Helvetica-Bold"); SUB = st("sub", fontSize=8, leading=10, textColor=colors.grey)
H2 = st("h2", fontSize=9.5, leading=12, textColor=NAVY, font="Helvetica-Bold", spaceBefore=5, spaceAfter=1.5)
B = st("b", fontSize=8.3, leading=10.4); BUL = st("bul", fontSize=8.3, leading=10.4, leftIndent=9, bulletIndent=0); SMALL = st("sm", fontSize=7.2, leading=9, textColor=colors.HexColor("#444444"))
M = lambda v: f"${v/1e6:.1f}M"; P = lambda v, d=0: f"{v*100:.{d}f}%"
b = lambda t: Paragraph(t, BUL, bulletText="-")

story = [Paragraph("Place Laurier: due-diligence summary for the Investment Committee", H1),
 Paragraph("Marché Nordique Capital · Deal-team analyst: Nermin Koja · Data: Jan 2024 to Dec 2025 (75 000 orders, 32 000 customers, 1 200 sellers), cleaned and audited · Every figure traces to a cell of notebooks/eda_place_laurier.ipynb (question number in brackets)", SUB),
 Spacer(1, 4), Paragraph("Bottom line", H2),
 Paragraph(f"Place Laurier is <b>growing fast and broadly</b> (GMV {M(K['gmv_2024'])} to {M(K['gmv_2025'])}, <b>+{P(K['gmv_yoy'])}</b>) with no dependence on any single seller. "
           f"Its weaknesses are <b>service quality and loyalty</b>: only <b>{P(K['on_time'])}</b> of orders arrive on time, and only <b>{P(K['repeat_share'])}</b> of customers come back. "
           f"These problems are operational and look fixable. This export has no margin or acquisition-cost data, so <b>profitability cannot be judged</b>; we recommend making those data a condition of the deal.", B),
 Paragraph("What we found", H2),
 b(f"<b>Growth is real.</b> Orders +{P(K['ord_yoy'])}, every month above last year, underlying trend about +{P(K['trend_year'])} a year after removing seasonality. November and December bring {P(K['novdec_share'])} of orders [Q1, Q2]."),
 b(f"<b>Delivery is the main weakness.</b> {K['delivery_days']:.1f} days on average, {P(K['on_time'])} on time. Late orders average {K['late_score']:.1f} stars versus {K['ontime_score']:.1f} on time ({P(K['low_late'])} vs {P(K['low_ontime'])} give 1 to 2 stars). Every region needs a longer promise, up to +{K['max_extra_days']} days in {K['max_extra_region']} [Q12, Q13, Q19]."),
 b(f"<b>Keep in-house fulfilment.</b> It looks {K['laurier_days']-K['seller_days']:.2f} days slower overall but is faster in {K['regions_faster']} of {K['n_regions']} regions (about {abs(K['laurier_adj_days']):.1f} days): it handles {P(K['remote_laurier'])} remote-region orders against {P(K['remote_seller'])} for sellers (Simpson's paradox) [Q14]."),
 b(f"<b>Loyalty is thin.</b> Repeat buyers are {P(K['repeat_share'])} of customers but {P(K['repeat_rev'])} of revenue; only {P(K['ret_m1'])} reorder in month 1 and {P(K['ret_m12'])} by month 12. Customers acquired with BIENVENUE10 return {abs(K['bv_gap_pp']):.0f} points less often ({P(K['bv_back'])} vs {P(K['org_back'])} within 180 days) [Q5 to Q7]."),
 b(f"<b>One large seller has broken down:</b> {K['bad_seller']} fell from {P(K['bad_seller_base'])} to {P(K['bad_seller_recent'])} on time since July 2025 ({P(K['bad_seller_share'],1)} of GMV) [Q11]. <b>Cancellations</b> are {P(K['cancel_rate'],1)} of orders ({M(K['lost_gmv'])} of GMV); orders approved after 24 hours cancel {K['slow_rr']:.1f} times as often [Q16]."),
 b(f"<b>Two apparent wins are not.</b> Paiement en 4 users spend {K['p4_naive']:.1f}x more, but the option only exists above about ${K['p4_threshold']:.0f}; like for like the gap is ${K['p4_gap']:.1f} [Q18]. App baskets are no larger than web baskets [Q3]."),
 b(f"<b>Concentration is low.</b> Ten largest sellers = {P(K['top10_sellers'])} of GMV (largest {P(K['top1_seller'],1)}); the top 10% of customers = {P(K['top_decile'])} [Q8, Q10]."),
 Paragraph("Key figures / Chiffres clés", H2)]
rows = [["Indicator", "Indicateur", "Value / Valeur", "Q"],
 ["GMV 2025", "GMV 2025", M(K['gmv_2025']), "Q1"], ["GMV growth", "Croissance du GMV", f"+{P(K['gmv_yoy'])}", "Q1"],
 ["On-time delivery", "Livraison à temps", P(K['on_time']), "Q12"], ["Average delivery time", "Délai moyen de livraison", f"{K['delivery_days']:.1f} days / jours", "Q12"],
 ["Customers who reorder", "Clients qui recommandent", P(K['repeat_share']), "Q5"], ["Cancellation rate", "Taux d'annulation", P(K['cancel_rate'], 1), "Q16"],
 ["Stars: late vs on time", "Étoiles : retard vs à temps", f"{K['late_score']:.1f} vs {K['ontime_score']:.1f}", "Q19"]]
half = 4; left, right = rows[:half + 1], [rows[0]] + rows[half + 1:]
def tbl(r): 
    t = Table(r, colWidths=[3.1*cm, 3.5*cm, 2.5*cm, .8*cm])
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.4), ("FONT", (0, 1), (-1, -1), "Helvetica", 7.6), ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), .25, colors.lightgrey), ("TOPPADDING", (0, 0), (-1, -1), 1.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.6), ("ALIGN", (2, 0), (2, -1), "RIGHT")])); return t
outer = Table([[tbl(left), tbl(right)]], colWidths=[9.9*cm, 9.9*cm]); outer.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
story += [outer, Paragraph("What to fix first (ranked by impact and effort)", H2)]
for i, (rank, rec, q) in enumerate(K["recs"][:4], 1): story.append(Paragraph(f"<b>{i}.</b> {rec} <font color='#666666'>[{q}]</font>", st("r", fontSize=8.3, leading=10.4, leftIndent=11, firstLineIndent=-11)))
story += [Paragraph("Data to request before closing", H2),
 Paragraph("Unit cost and margin by product; acquisition cost by marketing channel; reason codes for slow approvals and cancellations; carrier scan events (to see where delivery days are lost). Full list of 11 items in the notebook (section 5.3).", B),
 Paragraph("Limits", H2),
 Paragraph(f"Observational data: comparisons show association, not proof of cause (only A/B tests can). 24 months of history. The raw export overstated GMV by {P(K['gmv_raw']/K['gmv_clean']-1)} (duplicates, 99 999 placeholder prices, canceled orders); all figures use the cleaned data ({K['defect_types']} defect types documented in the cleaning log). Reviews exist for 70% of delivered orders.", SMALL)]
out = ROOT / "reports" / "executive_summary.pdf"
SimpleDocTemplate(str(out), pagesize=letter, leftMargin=1.4*cm, rightMargin=1.4*cm, topMargin=1.1*cm, bottomMargin=1.0*cm, title="Place Laurier - Executive summary", author="Nermin Koja").build(story)
print("wrote", out)
