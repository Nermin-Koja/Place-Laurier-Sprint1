CELLS = []
def md(t): CELLS.append(("md", t))
def code(t): CELLS.append(("code", t))
def ans(t): CELLS.append(("ans", t))

md("""## 4b · SQL layer (six PostgreSQL queries)
The queries live in `sql/eda_queries.sql`. Each one rebuilds the cleaned order lines in SQL (same rules as `src/cleaning.py`) and answers one committee question. They run on Neon when `DATABASE_URL` is set, otherwise on a local SQLite mirror of the same raw tables (same SQL; only the timestamp-difference syntax is translated). Below, each result is reconciled with the pandas numbers above.""")
code("""# [AI-assisted] run the six SQL queries and reconcile them with the pandas results
import re, pathlib, src.sql_utils as su
ROOT = pathlib.Path(su.__file__).resolve().parents[1]
parts = re.split(r'-- =+\\n-- (.+)\\n-- =+\\n', (ROOT / 'sql' / 'eda_queries.sql').read_text(encoding='utf-8'))
SQLQ = dict(zip(parts[1::2], parts[2::2])); SQLR = {}
for title, q in SQLQ.items(): SQLR[title.split(' - ')[0]] = su.run_sql(q)
print('SQL engine used:', su.SOURCE); print(f'{len(SQLQ)} queries:', *SQLQ.keys(), sep='\\n  - ')
sq1, sq4, sq9, sq10, sq12, sq14 = (SQLR[k] for k in ['Q1', 'Q4', 'Q9', 'Q10', 'Q12', 'Q14'])
chk = pd.DataFrame([
    ('Q1 total GMV ($)', sq1.gmv.sum(), nc.order_value.sum()), ('Q1 orders', sq1.orders.sum(), len(nc)),
    ('Q4 Montréal GMV ($)', sq4.set_index('region').gmv['Montréal'], rg.loc['Montréal', 'gmv']), ('Q9 top-category GMV ($)', sq9.gmv.iloc[0], cat.gmv.iloc[0]),
    ('Q10 top-10 sellers cumulative share (%)', sq10.cumulative_share_pct.iloc[-1], top10 * 100),
    ('Q12 lowest regional on-time rate (%)', sq12.on_time_pct.min(), reg.on_time.min() * 100),
    ('Q14 Laurier avg days (all regions)', sq14[(sq14.region == 'ALL') & (sq14.fulfillment == 'laurier')].avg_days.iloc[0], L.delivery_days.mean()),
    ('Q14 seller avg days (all regions)', sq14[(sq14.region == 'ALL') & (sq14.fulfillment == 'seller')].avg_days.iloc[0], S.delivery_days.mean())], columns=['Check', 'SQL', 'pandas'])
chk['difference'] = chk.SQL - chk.pandas; sql_ok = bool((chk.difference.abs() / chk.pandas.abs() < 5e-3).all())   # SQL rounds on-time rates to 0.1 pp
print('all SQL results match pandas within 0.5% (SQL rounds percentages to one decimal):', sql_ok)
chk.round(2)""")
code("""# [AI-assisted] show the head of the two queries that answer the Simpson question and the regional on-time question
print(sq14[sq14.region.isin(['ALL', 'Côte-Nord', 'Montréal'])].to_string(index=False)); print(); sq12.head(5)""")

md("## 5 · Synthesis")
md("### 5.1 Findings scorecard")
code("""# [AI-assisted] scorecard: one line per theme, rating = what it means for the investment
SC = [
 ('Growth', 'Q1', f'GMV +{gmv_yoy:.0%} in 2025, orders +{ord_yoy:.0%}; all 12 months up; trend about {g_year:+.0%}/yr after removing seasonality', 'Strong'),
 ('Seasonality', 'Q2', f'Nov+Dec carry {mo_share[11]+mo_share[12]:.0%} of orders; {len(spikes)} one-day spikes (Black Friday, Cyber Monday, Boxing Day)', 'Watch'),
 ('Channel', 'Q3', f'App basket (${a.mean():.0f}) is not larger than web (${w.mean():.0f}); negligible effect', 'No effect'),
 ('Geography', 'Q4', f'Montréal = {rg.loc["Montréal","share"]:.0%} of GMV; revenue per customer uniform (${rg.gmv_per_customer.min():.0f}-${rg.gmv_per_customer.max():.0f})', 'Neutral'),
 ('Loyalty', 'Q5-Q6', f'{share_rep:.0%} of customers repeat and make {rev_rep:.0%} of revenue; monthly retention {r1:.0%} falling to {r12:.0%}', 'Risk'),
 ('Welcome promo', 'Q7', f'BIENVENUE10 customers return {abs(d7)*100:.0f} pp less ({k1/n1:.0%} vs {k0/n0:.0%} in 180 days)', 'Risk'),
 ('Customer concentration', 'Q8', f'Top 10% of customers = {top_share:.0%} of GMV; they order {prof.loc["orders per customer","ratio"]:.1f}x as often, {prof.loc["average order value ($)","ratio"]:.1f}x basket', 'Watch'),
 ('Categories', 'Q9', f'Top 3 categories = {top3:.0%} of GMV; freight > 30% of item value on {over30_all:.0%} of orders', 'Watch'),
 ('Seller dependence', 'Q10', f'Largest seller {top1:.1%}, top 10 = {top10:.0%}; very fragmented (HHI {hhi:.0f})', 'Strong'),
 ('Seller quality', 'Q11', f'Seller {ws} fell from {w_.baseline:.0%} to {w_.recent:.0%} on time since {brk} ({w_.gmv_share:.1%} of GMV)', 'Risk'),
 ('Delivery', 'Q12-Q13', f'{dm_:.1f} days on average; only {ot_all:.0%} on time; all {len(pr)} regions need a longer promise (up to +{int(pr.extra_days.max())} d)', 'Risk'),
 ('In-house fulfilment', 'Q14', f"Looks slower overall (+{ov_diff:.2f} d) but faster in {n_faster}/{len(byr)} regions: Simpson's paradox", 'Strong'),
 ('Weekend / Q4', 'Q15', f'+{res15["Weekend purchase"]["raw"]:.1f} d (weekend) and +{res15["Q4 purchase"]["raw"]:.1f} d (Q4); still there after adjusting for region', 'Watch'),
 ('Cancellations', 'Q16', f'{cr_all:.1%} of orders, ${lost/1e6:.2f}M GMV; driven by approval > 24 h (RR {rr_s[0]:.1f})', 'Watch'),
 ('Payments', 'Q17-Q18', f'Paiement en 4 "2x" basket is a selection effect (only above ${thr:.0f}); like-for-like gap ${d18[0]:.1f}', 'Neutral'),
 ('Satisfaction', 'Q19-Q20', f'Late orders {lt.review_score.mean():.1f} vs {ot.review_score.mean():.1f} stars; {w1} is the only category weak even on time', 'Risk')]
scorecard = pd.DataFrame(SC, columns=['Theme', 'Questions', 'Finding', 'Rating'])
print(scorecard.Rating.value_counts().to_dict())
scorecard""")

md("### 5.2 Recommendations, ranked by impact and effort\n*Impact and effort are scored 1 (low) to 5 (high) by the analyst's judgment; priority = impact ÷ effort. Each recommendation is tied to the question that supports it.*")
code("""# [AI-assisted] ranked recommendations
REC = [
 ('Quote region-specific delivery promises (today 5 or 7 days, not tied to real delivery time)', 'Q12, Q13', f'{1-ot_all:.0%} of orders miss their date; with promises set at the 90th percentile of real delivery time most would be kept', 5, 1),
 (f'Escalate or suspend seller {ws}; add an automatic seller on-time alert', 'Q11', f'{w_.gmv_share:.1%} of GMV now delivers {w_.recent:.0%} on time (was {w_.baseline:.0%})', 4, 1),
 ('Approve orders in under 24 hours (automate stock / fraud checks)', 'Q16', f'Slow approvals cancel at {rr_s[0]:.1f}x the rate; about ${lost_excess/1e3:,.0f}K of GMV at stake', 4, 2),
 ('Keep and extend in-house fulfilment, targeted at remote regions', 'Q14, Q12', f'Faster in all {len(byr)} regions by {abs(adj.coef):.1f} d on average; serves {mix["laurier"]:.0%} remote orders', 5, 3),
 ('Replace the blanket BIENVENUE10 offer by an A/B-tested alternative (e.g. discount on the 2nd order)', 'Q7', f'{d7*100:+.0f} pp repeat rate; {share_promo:.0%} of customers acquired this way', 4, 1),
 ('Launch a 30-90 day second-order programme (email, app push, loyalty)', 'Q5, Q6', f'{(cust.n==1).mean():.0%} buy once; repeat buyers make {rev_rep:.0%} of revenue; retention {r1:.0%} in month 1', 5, 3),
 ('Plan weekend and Q4 capacity (staffing, carrier slots) before peak', 'Q2, Q15', f'Nov+Dec = {mo_share[11]+mo_share[12]:.0%} of orders and +{res15["Q4 purchase"]["raw"]:.1f} d slower', 3, 3),
 ('A/B-test Paiement en 4 (random eligible customers) before promoting it', 'Q17, Q18', f'No basket effect like for like (${d18[0]:.1f}); conversion/retention effect unknown', 3, 1),
 ('Review shipping fees / thresholds in low-price, bulky categories', 'Q9, Q19', f'Freight > 30% of item value on {over30_all:.0%} of orders; weak link with ratings', 3, 2),
 (f'Audit the {w1} product range and its sellers', 'Q20', f'{c20.loc[w1,"score"]:.2f} stars; {c20.loc[w1,"score_ontime"]:.2f} even when on time', 3, 2),
 ('Protect the high-value segment (concierge service, early access, big-ticket bundles)', 'Q8, Q9', f'Top 10% of customers = {top_share:.0%} of GMV', 3, 3),
 ('Add validation at source (no 99 999 prices, qty 0, delivery before shipping, duplicate keys)', 'Audit', f'Raw GMV overstated by {gmv_raw/gmv_clean-1:.0%}; {len(log)} defect types found', 3, 1)]
recs = pd.DataFrame(REC, columns=['Recommendation', 'Questions', 'Evidence', 'Impact', 'Effort']); recs['Priority'] = (recs.Impact / recs.Effort).round(2)
recs = recs.sort_values(['Priority', 'Impact'], ascending=False).reset_index(drop=True); recs.insert(0, 'Rank', recs.index + 1)
fig, ax = plt.subplots(figsize=(8, 5)); rng = np.random.default_rng(3)
for _, r_ in recs.iterrows(): ax.scatter(r_.Effort + rng.uniform(-.12, .12), r_.Impact + rng.uniform(-.12, .12), s=330, color=NAVY if r_.Priority >= 2 else GREY, alpha=.9); ax.text(r_.Effort + 0.0, r_.Impact - 0.0, str(r_.Rank), color='white', ha='center', va='center', fontsize=8, fontweight='bold')
ax.set_xlim(.4, 3.8); ax.set_ylim(2.4, 5.6); ax.set_xlabel('effort (1 = low, 5 = high)'); ax.set_ylabel('impact (1 = low, 5 = high)'); ax.set_title('Recommendation priority matrix (numbers = rank)')
callout(ax, 'Top-left = quick wins: do these first.', (0.02, 0.97)); ax.invert_xaxis() if False else None
recs[['Rank', 'Recommendation', 'Questions', 'Evidence', 'Impact', 'Effort', 'Priority']]""")

md("### 5.3 Data Place Laurier should start collecting")
code("""# [AI-assisted] data wishlist: each item says which question it would unlock
WISH = [
 ('Unit cost and gross margin per product / seller', 'Q9, Q10', 'We can say what sells and what ships badly, not what is profitable.'),
 ('Marketing channel and acquisition cost per customer', 'Q6, Q7', 'Needed to turn retention into lifetime value and judge BIENVENUE10 economics.'),
 ('Carrier and warehouse scan events (handed to carrier, out for delivery)', 'Q12-Q15', 'Shows where days are lost (warehouse, carrier, last mile) instead of only the total.'),
 ('Reason codes for slow approval and for cancellation (fraud, stock, payment)', 'Q16', 'We found that slow approval predicts cancellation but not why approvals stall.'),
 ('Addressable population (households) by region', 'Q4', 'Revenue per customer says nothing about penetration; per-capita would show headroom.'),
 ('Randomisation flags for promotions and payment options (A/B experiments)', 'Q7, Q18', 'Only experiments can separate cause (discount, Paiement en 4) from who chooses it.'),
 ('Returns and refunds by order line', 'Q9, Q20', 'GMV and ratings ignore returned goods; Meubles may be returned often.'),
 ('Seller stock-outs and capacity (open orders per seller)', 'Q11, Q16', 'Would explain a sudden seller breakdown such as the one found and help predict cancellations.'),
 ('Reliable signup date and seller onboarding date', 'Q6, Q10, Q11', 'signup_date contradicts order history for about half of customers; seller_since for over a third of sellers.'),
 ('Structured review reason tags (product, delivery, packaging, service)', 'Q20', 'Free-text comments did not distinguish categories; tags would settle product vs delivery.'),
 ('Written eligibility rules for Paiement en 4 (minimum, credit check)', 'Q18', 'We inferred a roughly $150 minimum from the data; the rule should be confirmed.')]
wish = pd.DataFrame(WISH, columns=['Data to collect', 'Unlocks question', 'Why it matters']); wish.index = wish.index + 1; print(len(wish), 'items'); wish""")

md("### 5.4 Limitations and honesty notes")
code("""# [AI-assisted] sensitivity of the headline GMV to the cleaning choices (dead end documented below)
ri_ = T['order_items'].drop_duplicates(); ri_ = ri_[(ri_.quantity > 0) & (ri_.unit_price < 99999)].merge(nc[['order_id']], on='order_id')
gmv_drop = (ri_.unit_price * ri_.quantity + ri_.freight_value.abs()).sum(); n_unav = int((F.order_status == 'unavailable').sum()); rev_rate = F[F.delivery_days.notna()].review_score.notna().mean()
print(f'GMV if bad lines were dropped instead of repaired: ${gmv_drop:,.0f} vs ${nc.order_value.sum():,.0f} ({gmv_drop/nc.order_value.sum()-1:+.2%})')
print(f"orders with status 'unavailable' kept in GMV (brief excludes only canceled): {n_unav:,} ({n_unav/len(F):.1%} of orders) | reviews exist for {rev_rate:.0%} of delivered orders")""")
ans("""**What the data cannot tell us.**
- **Causality.** Everything is observational. Q7 (BIENVENUE10), Q14 (fulfilment), Q17-Q18 (payments) and Q15 compare groups that are not randomly assigned; adjusting for region helps but cannot remove all differences. Only experiments settle cause.
- **Short history.** 24 months. Seasonality and growth are estimated from two Novembers and two Decembers; retention beyond month 12 is unknown for 2024 cohorts and incomplete for 2025.
- **Cleaning choices matter a little, not a lot.** Setting quantity 0 to 1 (confirmed by payments) and replacing 24 placeholder prices by 0.975 × list price matters little: dropping those lines instead would lower GMV by only {abs(gmv_drop/nc.order_value.sum()-1):.2%}. The repaired figure is the better one but remains an estimate.
- **Committee definition of GMV** counts every order that is not canceled, which keeps {n_unav:,} 'unavailable' orders ({n_unav/len(F):.1%}); excluding them would lower GMV slightly.
- **Reviews are partial.** Only {rev_rate:.0%} of delivered orders have a review, and customers who write one may differ from those who do not. Free-text comments did not separate categories (Q20).
- **Attribution simplifications.** Region is the customer's region; an order's category is that of its highest-value line; the payment method of an order is the one carrying the largest amount. Unreliable fields (`signup_date`, `seller_since`) were not used.
- **Margins and acquisition cost are absent.** We show growth, loyalty and service quality; we cannot say whether the business is profitable.

**Negative results and dead ends (reported, not hidden).**
- No difference in basket size between app and web (Q3) and no meaningful regional difference in revenue per customer (Q4).
- Retention is the same across all twelve 2024 cohorts (Q6); we looked for a seasonal bump and found none.
- Channel and fulfilment mode do not affect cancellations (Q16); the effect sits entirely in approval delay.
- Review comment text does not single out the worst category (Q20).
- First attempt at the seller control chart reported the break in June 2024; that was a single noisy month. We changed the rule to the start of the unbroken run below the limit, which gives July 2025. A looser rule (2 months below the limit) also flagged two sellers with a 2-point dip that is statistically detectable but not material.
- First cleaning plan dropped the 40 lines with quantity 0; payments showed those customers had been charged about one unit, so we repaired instead.""")

md("### 5.5 Reproducibility and personal data (Law 25)\nRun order: `src/run_audit.py` (optional audit tables) → this notebook (top to bottom) → `tools/make_exec_summary.py` (PDF). The customer table was used only to attach region and city to orders; every table and chart in this notebook is aggregated and no customer-level row is displayed, saved or committed. See the README.")
code("""# [AI-assisted] key figures for the executive summary (every number printed in the PDF comes from this dictionary)
import json, os
KEY = {'gmv_2024': tot.gmv[2024], 'gmv_2025': tot.gmv[2025], 'gmv_yoy': gmv_yoy, 'orders_2025': int(tot.orders[2025]), 'ord_yoy': ord_yoy, 'trend_year': g_year,
  'gmv_raw': gmv_raw, 'gmv_clean': gmv_clean, 'aov_clean': aov_clean, 'novdec_share': mo_share[11] + mo_share[12], 'repeat_share': share_rep, 'repeat_rev': rev_rep,
  'ret_m1': r1, 'ret_m12': r12, 'bv_back': k1 / n1, 'org_back': k0 / n0, 'bv_gap_pp': d7 * 100, 'bv_share': share_promo, 'top_decile': top_share, 'top3_cat': top3, 'top10_sellers': top10, 'top1_seller': top1,
  'bad_seller': ws, 'bad_seller_base': w_.baseline, 'bad_seller_recent': w_.recent, 'bad_seller_share': w_.gmv_share, 'delivery_days': dm_, 'on_time': ot_all, 'max_extra_days': int(pr.extra_days.max()), 'max_extra_region': pr.extra_days.idxmax(),
  'laurier_days': L.delivery_days.mean(), 'seller_days': S.delivery_days.mean(), 'laurier_adj_days': adj.coef, 'regions_faster': n_faster, 'n_regions': len(byr), 'remote_laurier': mix['laurier'], 'remote_seller': mix['seller'],
  'weekend_days': res15['Weekend purchase']['raw'], 'q4_days': res15['Q4 purchase']['raw'], 'cancel_rate': cr_all, 'lost_gmv': lost, 'slow_rr': rr_s[0], 'lost_excess': lost_excess,
  'p4_naive': naive_ratio, 'p4_threshold': thr, 'p4_gap': d18[0], 'late_score': lt.review_score.mean(), 'ontime_score': ot.review_score.mean(), 'low_late': low_l / len(lt), 'low_ontime': low_o / len(ot),
  'worst_cat': w1, 'worst_cat_score': c20.loc[w1, 'score'], 'worst_cat_ontime': c20.loc[w1, 'score_ontime'], 'defect_types': int((log.rows > 0).sum()), 'sql_ok': sql_ok,
  'recs': recs[['Rank', 'Recommendation', 'Questions']].head(6).values.tolist(), 'wish': wish['Data to collect'].head(4).tolist()}
os.makedirs(ROOT / 'reports', exist_ok=True); json.dump({k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in KEY.items()}, open(ROOT / 'reports' / 'key_figures.json', 'w'), ensure_ascii=False, indent=1, default=str)
print(len(KEY), 'key figures saved to reports/key_figures.json')""")
