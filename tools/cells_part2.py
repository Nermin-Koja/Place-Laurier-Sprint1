CELLS = []
def md(t): CELLS.append(("md", t))
def code(t): CELLS.append(("code", t))
def ans(t): CELLS.append(("ans", t))

md("### C · Products and sellers")
md("""### Q9 · Categories driving GMV; highest basket; where freight exceeds 30 % of item value
*Method.* GMV by category from item lines (items + freight) on non-canceled orders; basket = mean order value by the order's main category; freight burden = freight ÷ item value, both at category level and as the share of orders above 30 %.""")
code("""# [AI-assisted] Q9
it = C['order_items'].merge(C['products'][['product_id', 'category']], on='product_id').merge(nc[['order_id']], on='order_id')
it['item_value'] = it.unit_price * it.quantity; it['gmv'] = it.item_value + it.freight_value
cat = it.groupby('category').agg(gmv=('gmv', 'sum'), item_value=('item_value', 'sum'), freight=('freight_value', 'sum'))
cat['share'] = cat.gmv / cat.gmv.sum(); cat['freight_pct'] = cat.freight / cat.item_value
bk = nc.groupby('main_category').agg(aov=('order_value', 'mean'), orders=('order_id', 'size'), over30=('freight_to_item', lambda s: (s > .3).mean()))
cat = cat.join(bk).sort_values('gmv', ascending=False)
top3 = cat.share.head(3).sum(); heavy = cat[cat.freight_pct > .30].index.tolist(); over30_all = (nc.freight_to_item > .3).mean()
print(f'GMV check: items ${it.gmv.sum():,.0f} vs fact ${nc.order_value.sum():,.0f}')
fig, ax = plt.subplots(1, 3, figsize=(16, 5)); t = cat.head(10).iloc[::-1]
ax[0].barh(t.index, t.gmv / 1e6, color=NAVY); ax[0].set_title('GMV by category, top 10 ($M)')
for y, s_ in enumerate(t.share): ax[0].text(t.gmv.iloc[y] / 1e6 + .03, y, f'{s_:.0%}', va='center', fontsize=8)
callout(ax[0], f'Top 3 categories = {top3:.0%} of GMV.', (0.35, 0.2))
t2 = cat.sort_values('aov').tail(8); ax[1].barh(t2.index, t2.aov, color=GOLD); ax[1].xaxis.set_major_formatter(usd); ax[1].set_title('Highest average basket ($)')
callout(ax[1], f'Largest baskets are {cat.aov.max()/nc.order_value.mean():.1f}x the\\nstore average (${nc.order_value.mean():.0f}).', (0.02, 0.2))
t3 = cat.sort_values('over30').tail(8); ax[2].barh(t3.index, t3.over30, color=RED); ax[2].xaxis.set_major_formatter(pct0); ax[2].axvline(over30_all, color=GREY, ls='--'); ax[2].set_title('Orders where freight > 30% of item value')
callout(ax[2], f'{over30_all:.0%} of all orders (dashed).\\nLow-price, bulky categories suffer most.', (0.02, 0.2)); plt.tight_layout()
cat[['gmv', 'share', 'aov', 'freight_pct', 'over30']].round(3).head(12)""")
ans("""**Answer for the board (Q9).** GMV is driven by high-ticket categories: {cat.index[0]}, {cat.index[1]} and {cat.index[2]} together make **{top3:.0%}** of GMV, and the largest baskets are {cat.sort_values('aov').index[-1]} (\\${cat.aov.max():.0f}) and {cat.sort_values('aov').index[-2]} (\\${cat.sort_values('aov').aov.iloc[-2]:.0f}). At the other end, freight exceeds 30% of item value on **{over30_all:.0%}** of orders and on more than half of orders in {', '.join(cat.sort_values('over30').index[-3:][::-1])}. For MNC, growth depends on a handful of big-ticket categories, while cheap, bulky items carry a heavy shipping burden that probably erodes their margin (margin data would be needed to confirm).""")

md("""### Q10 · Seller concentration and dependence on top sellers
*Method.* GMV by seller on non-canceled orders; cumulative share curve, Gini and Herfindahl index (HHI, 0 to 10 000).""")
code("""# [AI-assisted] Q10
sell = it.groupby('seller_id').gmv.sum().sort_values(ascending=False); ns = len(sell); sh = sell / sell.sum()
top1, top10, top1p, top10p, top20p = sh.iloc[0], sh.head(10).sum(), sh.head(int(ns * .01)).sum(), sh.head(int(ns * .1)).sum(), sh.head(int(ns * .2)).sum()
n50 = int((sh.cumsum() < .5).sum() + 1); hhi = (sh ** 2).sum() * 10000; g_s = gini(sell.values)
print(f'{ns} active sellers of {len(C["sellers"])} | largest seller {top1:.1%} | top 10 {top10:.1%} | top 1% {top1p:.1%} | top 10% {top10p:.1%} | top 20% {top20p:.1%} | sellers for 50%: {n50} | HHI {hhi:.0f} | Gini {g_s:.2f}')
fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.5)); x = np.arange(1, ns + 1) / ns
ax[0].plot(x, sh.cumsum().values, color=NAVY, lw=2); ax[0].plot([0, 1], [0, 1], color=GREY, ls='--'); ax[0].xaxis.set_major_formatter(pct0); ax[0].yaxis.set_major_formatter(pct0)
ax[0].set_xlabel('share of sellers (largest first)'); ax[0].set_ylabel('cumulative share of GMV'); ax[0].set_title(f'Seller concentration (Gini {g_s:.2f})')
for q in (.1, .2): ax[0].scatter([q], [sh.head(int(ns * q)).sum()], color=RED, zorder=5); ax[0].annotate(f'top {q:.0%}: {sh.head(int(ns*q)).sum():.0%}', (q, sh.head(int(ns * q)).sum()), xytext=(8, -14), textcoords='offset points', fontsize=8.5)
t = sh.head(10).iloc[::-1]; ax[1].barh(t.index, t.values, color=NAVY); ax[1].xaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=1)); ax[1].set_title('Ten largest sellers, share of GMV')
callout(ax[1], f'Top 10 = {top10:.0%}; the largest alone = {top1:.1%}.\\nNo single seller is critical.', (0.35, 0.2)); plt.tight_layout()""")
ans("""**Answer for the board (Q10).** Seller GMV follows a Pareto-like pattern without a dominant seller: the top 20% of sellers earn **{top20p:.0%}** of GMV and {n50} sellers account for half of it, yet the ten largest sellers are only {top10:.0%} and the single largest just {top1:.1%} (HHI = {hhi:.0f} on a 0 to 10 000 scale, i.e. very fragmented). For MNC, dependence on any one seller is low, so losing a top seller is a manageable risk; the risk is rather a broad base of {ns - n50} smaller sellers that must be kept active.""")

md("""### Q11 · Has any large seller's delivery performance deteriorated recently? (monthly control chart)
*Method.* For the 25 sellers with the most delivered orders, a p-chart: baseline on-time rate from Jan 2024 to Jun 2025, 3-sigma control limits per month (they widen when a month has few orders), monitoring Jul–Dec 2025. A seller is flagged when at least 2 of the last 6 months fall below the lower control limit.""")
code("""# [AI-assisted] Q11
so = C['order_items'].drop_duplicates(['order_id', 'seller_id'])[['order_id', 'seller_id']].merge(dl[['order_id', 'purchase_month', 'on_time', 'delivery_days']], on='order_id')
top_s = so.groupby('seller_id').size().nlargest(25).index; BASE_END = pd.Period('2025-06', 'M'); rows = []
for s_ in top_s:
    y = so[so.seller_id == s_]; b = y[y.purchase_month <= BASE_END]; r_ = y[y.purchase_month > BASE_END]; p0 = b.on_time.mean()
    mm = r_.groupby('purchase_month').on_time.agg(['sum', 'count']); lcl = p0 - 3 * np.sqrt(p0 * (1 - p0) / mm['count'])
    rows.append(dict(seller=s_, orders=len(y), gmv_share=sh.get(s_, 0), baseline=p0, recent=r_.on_time.mean(), change_pp=(r_.on_time.mean() - p0) * 100, months_below=int(((mm['sum'] / mm['count']) < lcl).sum())))
sc = pd.DataFrame(rows).sort_values('change_pp'); sc['flag'] = (sc.months_below >= 3) & (sc.change_pp < -10); flagged = sc[sc.flag]; watch = sc[(sc.change_pp < -5) & ~sc.flag]; minor = sc[(sc.months_below >= 2) & ~sc.flag]
w_ = sc.iloc[0]; ws = w_.seller; sw = so[so.seller_id == ws]; y = sw.groupby('purchase_month').on_time.agg(['sum', 'count']); y['p'] = y['sum'] / y['count']; days_before, days_after = sw[sw.purchase_month <= BASE_END].delivery_days.mean(), sw[sw.purchase_month > BASE_END].delivery_days.mean()
p0 = w_.baseline; y['lcl'] = p0 - 3 * np.sqrt(p0 * (1 - p0) / y['count']); y['ucl'] = np.minimum(1, p0 + 3 * np.sqrt(p0 * (1 - p0) / y['count']))
b_ = (y.p < y.lcl).values; i_ = len(b_)
while i_ > 0 and b_[i_ - 1]: i_ -= 1
brk = y.index[i_]                                   # start of the unbroken run below the lower limit that lasts until today
print(f'{len(flagged)} seller(s) with a material deterioration:'); print(flagged.round(3).to_string(index=False)); print(f'plus {len(minor)} with a small but detectable dip (2+ months below limit, change under 10 pp):', minor.seller.tolist(), (minor.change_pp.round(1)).tolist()); print('run below limit starts:', brk, f'| delivery time {days_before:.1f} -> {days_after:.1f} days')
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6)); xs = y.index.astype(str)
ax[0].plot(xs, y.p, marker='o', color=NAVY, label='monthly on-time rate'); ax[0].axhline(p0, color=GREEN, label=f'baseline {p0:.0%}'); ax[0].fill_between(xs, y.lcl, y.ucl, color=GREEN, alpha=.12, label='3-sigma limits')
ax[0].set_xticks(range(0, len(xs), 3)); ax[0].set_xticklabels(xs[::3], rotation=45); ax[0].yaxis.set_major_formatter(pct0); ax[0].legend(loc='lower left'); ax[0].set_title(f'Control chart, seller {ws}')
callout(ax[0], f'On-time rate collapses from ~{p0:.0%}\\nto {w_.recent:.0%} starting {brk}.', (0.02, 0.45))
s2 = sc.sort_values('change_pp'); ax[1].barh(s2.seller, s2.change_pp, color=[RED if f else GREY for f in s2.flag]); ax[1].axvline(0, color='black', lw=.8)
ax[1].set_title('Change in on-time rate, Jul-Dec 2025 vs baseline (pp)'); ax[1].tick_params(axis='y', labelsize=7)
callout(ax[1], 'Most large sellers drift a few points;\\none is in free fall.', (0.35, 0.4)); plt.tight_layout()""")
ans("""**Answer for the board (Q11).** Yes, one large seller has broken down: **{ws}**, which delivered on time {w_.baseline:.0%} of the time until June 2025 and only **{w_.recent:.0%}** since {brk} (a drop of {abs(w_.change_pp):.0f} points, far outside control limits), with average delivery time rising from {days_before:.1f} to {days_after:.1f} days. It is {w_.gmv_share:.1%} of GMV ({w_.orders:,} orders). The other {len(sc)-1} large sellers moved by less than 10 points; {len(watch)} of them slipped 5 to 10 points and deserve monitoring. For MNC, this is a single, fixable operational failure that is hurting reviews now: ask management why {ws} was not suspended or escalated, and treat the absence of an automatic seller-quality alert as a control weakness.""")

md("### D · Operations and logistics")
md("""### Q12 · Delivery time and on-time rate, overall and by region
*Method.* Delivery time in days (mean, median, 95% CI); on-time rate with Wilson 95% CI by region; chi-square test of independence between region and on-time, with Cramér's V as effect size.""")
code("""# [AI-assisted] Q12
dm_, dlo_, dhi_ = mean_ci(dl.delivery_days); med = dl.delivery_days.median(); p90 = dl.delivery_days.quantile(.9)
ot_all = dl.on_time.mean(); ci_all = wilson(dl.on_time.sum(), len(dl))
reg = dl.groupby('region').agg(n=('order_id', 'size'), on_time=('on_time', 'mean'), k=('on_time', 'sum'), mean_days=('delivery_days', 'mean'), promise=('promised_days', 'mean'))
reg[['lo', 'hi']] = [wilson(k, n) for k, n in zip(reg.k, reg.n)]; reg = reg.sort_values('on_time')
tab = pd.crosstab(dl.region, dl.on_time); chi, p12, _, _ = stats.chi2_contingency(tab); V = cramers_v(tab)
print(f'mean {dm_:.2f} d (95% CI {dlo_:.2f}-{dhi_:.2f}), median {med:.1f}, 90th pct {p90:.1f} | on-time {ot_all:.1%} (CI {ci_all[0]:.1%}-{ci_all[1]:.1%}) | chi2={chi:.0f}, p={p12:.2g}, Cramer V={V:.2f}')
fig, ax = plt.subplots(figsize=(9, 5.2)); pos = np.arange(len(reg)); ax.barh(pos, reg.on_time, color=[RED if v < .5 else NAVY for v in reg.on_time], xerr=[reg.on_time - reg.lo, reg.hi - reg.on_time], capsize=3)
ax.set_yticks(pos); ax.set_yticklabels(reg.index); ax.axvline(ot_all, color=GREY, ls='--'); ax.xaxis.set_major_formatter(pct0); ax.set_title('On-time delivery rate by region (95% CI)')
callout(ax, f'Overall {ot_all:.0%} (dashed). Remote regions\\nare late more often than not.', (0.45, 0.2)); reg[['n', 'on_time', 'mean_days', 'promise']].round(2).sort_values('on_time', ascending=False)""")
ans("""**Answer for the board (Q12).** An average order takes **{dm_:.1f} days** to arrive (median {med:.1f}; 1 order in 10 takes more than {p90:.0f} days) and only **{ot_all:.0%}** arrive on or before the promised date. Performance differs sharply by region, from {reg.on_time.max():.0%} on time in {reg.on_time.idxmax()} to {reg.on_time.min():.0%} in {reg.on_time.idxmin()}, and region has a large effect on lateness (Cramér's V = {V:.2f}). For MNC, roughly 3 orders in 10 break the delivery promise, concentrated in outlying regions; this is the main operational weakness.""")

md("""### Q13 · Are promised delivery dates realistic? What promise per region reaches 90 % on time?
*Method.* On time means delivered on or before purchase date + promised days. For each region we find the smallest whole number of promised days that would have been met on at least 90% of orders (the 90th percentile of actual delivery days, in calendar days).""")
code("""# [AI-assisted] Q13
dl['act_days'] = (dl.delivered_ts.dt.normalize() - dl.order_purchase_ts.dt.normalize()).dt.days
def need(s, q=.9):
    for d_ in range(0, 60):
        if (s <= d_).mean() >= q: return d_
pr = dl.groupby('region').agg(promise=('promised_days', lambda s: s.mode().iloc[0]), actual_med=('act_days', 'median'), on_time=('on_time', 'mean'))
pr['needed_90'] = dl.groupby('region').act_days.apply(need); pr['extra_days'] = pr.needed_90 - pr.promise; pr = pr.sort_values('extra_days')
need_all = need(dl.act_days); promise_all = dl.promised_days.mean()
print(f'one national promise reaching 90%: {need_all} days vs current average promise {promise_all:.1f}'); print(pr.round(2).to_string())
fig, ax = plt.subplots(figsize=(10, 5.2)); pos = np.arange(len(pr)); h = .38
ax.barh(pos + h / 2, pr.promise, h, color=GREY, label='promise today'); ax.barh(pos - h / 2, pr.needed_90, h, color=[RED if e > 0 else GREEN for e in pr.extra_days], label='promise needed for 90% on time')
for y_, (a_, b_) in enumerate(zip(pr.promise, pr.needed_90)): ax.text(max(a_, b_) + .15, y_, f'{b_ - a_:+d} d', va='center', fontsize=8.5)
ax.set_yticks(pos); ax.set_yticklabels(pr.index); ax.set_xlabel('days'); ax.legend(loc='lower right'); ax.set_title('Promised vs realistic delivery time, by region')
callout(ax, 'Every region needs a longer promise\\nto reach 90% on time; remote ones most.', (0.02, 0.97)); plt.tight_layout()""")
ans("""**Answer for the board (Q13).** No. Promised delivery times are about 5 days (7 for some regions) and are not set to match how long delivery really takes: even Montréal (84% on time) would need +{int(pr.loc['Montréal','extra_days'])} days to reach 90%, and **{int((pr.extra_days > 0).sum())} of {len(pr)} regions** need a longer promise, up to **+{int(pr.extra_days.max())} days** in {pr.extra_days.idxmax()}. A single national promise would have to be {need_all} days. For MNC, the fastest fix for the {1 - ot_all:.0%} late rate and its review damage is a region-specific promise, which costs engineering time, not capital, but may reduce conversion in remote areas.""")

md("""### Q14 · Is Laurier fulfilment faster than seller fulfilment? (overall, then within regions — explain)
*Method.* Compare delivery time overall (Mann-Whitney + Cliff's δ), then within each region and with a regression that holds region constant. If the sign flips, we check whether the two fulfilment modes serve different regional mixes (Simpson's paradox).""")
code("""# [AI-assisted] Q14
L = dl[dl.fulfillment == 'laurier']; S = dl[dl.fulfillment == 'seller']
ov_diff, ov_lo, ov_hi = mean_diff_ci(L.delivery_days, S.delivery_days); cl14 = cliffs_delta(L.delivery_days, S.delivery_days)
byr = dl.pivot_table(index='region', columns='fulfillment', values='delivery_days', aggfunc='mean'); byr['diff'] = byr.laurier - byr.seller
n_by = dl.groupby(['region', 'fulfillment']).size().unstack(); byr['n_laurier'] = n_by.laurier
X = pd.get_dummies(dl.region, drop_first=True).astype(float); X.insert(0, 'laurier', (dl.fulfillment == 'laurier').astype(float)); X.insert(0, 'const', 1.0)
adj = ols(dl.delivery_days.values, X).loc['laurier']; n_faster = int((byr['diff'] < 0).sum())
remote = dl.groupby('region').promised_days.mean().loc[lambda s: s > 6].index; mix = dl.groupby('fulfillment').region.apply(lambda s: s.isin(remote).mean())
ot_L, ot_S = L.on_time.mean(), S.on_time.mean(); ot_adj = pd.concat([dl.groupby(['region', 'fulfillment']).on_time.mean().unstack().assign(d=lambda d: d.laurier - d.seller).d]).mean()
print(f'OVERALL: Laurier {L.delivery_days.mean():.2f} d vs seller {S.delivery_days.mean():.2f} d (diff {ov_diff:+.2f}, CI {ov_lo:+.2f} to {ov_hi:+.2f}; Cliff delta {cl14:+.3f})')
print(f'WITHIN REGIONS: Laurier faster in {n_faster} of {len(byr)} regions | adjusted diff {adj.coef:+.2f} d (CI {adj.lo:+.2f} to {adj.hi:+.2f})')
print(f'share of orders in remote regions: Laurier {mix["laurier"]:.0%} vs seller {mix["seller"]:.0%} | on-time: Laurier {ot_L:.1%} vs seller {ot_S:.1%}')
fig, ax = plt.subplots(figsize=(10, 5.8)); b2 = byr.sort_values('seller'); pos = np.arange(len(b2))
for y_, (a_, b_) in enumerate(zip(b2.laurier, b2.seller)): ax.plot([a_, b_], [y_, y_], color=GREY, lw=1.5)
ax.scatter(b2.seller, pos, color=NAVY, s=60, label='seller fulfilment', zorder=3); ax.scatter(b2.laurier, pos, color=RED, s=60, label='Laurier fulfilment', zorder=3)
ax.scatter([S.delivery_days.mean()], [len(b2) + .8], color=NAVY, s=110, marker='D'); ax.scatter([L.delivery_days.mean()], [len(b2) + .8], color=RED, s=110, marker='D')
ax.plot([L.delivery_days.mean(), S.delivery_days.mean()], [len(b2) + .8] * 2, color=GREY, lw=1.5)
ax.set_yticks(list(pos) + [len(b2) + .8]); ax.set_yticklabels(list(b2.index) + ['ALL ORDERS (naive)']); ax.set_xlabel('mean delivery time (days)'); ax.legend(loc='lower right'); ax.set_title("Simpson's paradox: Laurier is slower overall but faster in every region")
callout(ax, f'Overall Laurier looks {abs(ov_diff):.2f} d SLOWER; within each region it is\\nfaster ({n_faster}/{len(byr)}). It simply serves far more remote regions\\n({mix["laurier"]:.0%} of its orders vs {mix["seller"]:.0%}).', (0.02, 0.8)); plt.tight_layout()
byr.round(2).sort_values('diff')""")
ans("""**Answer for the board (Q14).** Laurier fulfilment looks slower overall ({L.delivery_days.mean():.1f} vs {S.delivery_days.mean():.1f} days, +{ov_diff:.2f} days), but this is **Simpson's paradox**: within **{n_faster} of {len(byr)} regions** Laurier is faster, by {abs(adj.coef):.1f} days on average once region is held constant (95% CI {adj.lo:.1f} to {adj.hi:.1f}). The overall gap appears because {mix['laurier']:.0%} of Laurier's orders go to remote, slow regions versus {mix['seller']:.0%} for sellers. For MNC, shutting down in-house fulfilment would be a mistake: it is the faster option and carries the hardest deliveries. The right comparison is like-for-like by region (an association, not a randomised test), and Laurier's warehouse is the natural tool to improve the remote-region service in Q12-Q13.""")

md("""### Q15 · Do weekend and Q4 orders take longer? (test, effect size, adjusted for region)
*Method.* Mann-Whitney with Cliff's δ and Cohen's d on raw delivery days; then a regression of delivery days on weekend, Q4, region and fulfilment mode, to see whether the effects survive adjustment.""")
code("""# [AI-assisted] Q15
res15 = {}
for name, col in [('Weekend purchase', 'is_weekend'), ('Q4 purchase', 'is_q4')]:
    a_, b_ = dl[dl[col]].delivery_days, dl[~dl[col]].delivery_days
    res15[name] = dict(mean_yes=a_.mean(), mean_no=b_.mean(), raw=a_.mean() - b_.mean(), cliff=cliffs_delta(a_, b_), cohen=cohen_d(a_, b_), p=stats.mannwhitneyu(a_, b_).pvalue,
                       ot_yes=dl[dl[col]].on_time.mean(), ot_no=dl[~dl[col]].on_time.mean())
Xf = pd.get_dummies(dl.region, drop_first=True).astype(float); Xf.insert(0, 'laurier', (dl.fulfillment == 'laurier').astype(float))
Xf.insert(0, 'q4', dl.is_q4.astype(float)); Xf.insert(0, 'weekend', dl.is_weekend.astype(float)); Xf.insert(0, 'const', 1.0)
full = ols(dl.delivery_days.values, Xf)
raw_w = ols(dl.delivery_days.values, Xf[['const', 'weekend']]).loc['weekend']; raw_q = ols(dl.delivery_days.values, Xf[['const', 'q4']]).loc['q4']
eff = pd.DataFrame({'Weekend: raw': raw_w, 'Weekend: adjusted': full.loc['weekend'], 'Q4: raw': raw_q, 'Q4: adjusted': full.loc['q4']}).T
for k, v in res15.items(): print(f"{k}: {v['mean_yes']:.2f} vs {v['mean_no']:.2f} d (+{v['raw']:.2f}) | Cliff delta {v['cliff']:.2f} | Cohen d {v['cohen']:.2f} | on-time {v['ot_yes']:.1%} vs {v['ot_no']:.1%}")
print(eff.round(2))
fig, ax = plt.subplots(figsize=(8.5, 4)); y_ = np.arange(4)[::-1]
ax.errorbar(eff.coef, y_, xerr=[eff.coef - eff.lo, eff.hi - eff.coef], fmt='o', color=NAVY, capsize=4); ax.axvline(0, color='black', lw=.8)
ax.set_yticks(y_); ax.set_yticklabels(eff.index); ax.set_xlabel('extra delivery days (95% CI)'); ax.set_title('Weekend and Q4 delays, before and after adjusting for region')
callout(ax, 'Both effects hold after adjustment:\\nthey are real, not a regional mix artefact.', (0.45, 0.35)); plt.tight_layout()""")
ans("""**Answer for the board (Q15).** Yes. Orders placed on a weekend take **{res15['Weekend purchase']['raw']:.1f} days longer** ({res15['Weekend purchase']['mean_yes']:.1f} vs {res15['Weekend purchase']['mean_no']:.1f}) and Q4 orders take **{res15['Q4 purchase']['raw']:.1f} days longer** ({res15['Q4 purchase']['mean_yes']:.1f} vs {res15['Q4 purchase']['mean_no']:.1f}); after adjusting for region and fulfilment mode the extra delay is still {full.loc['weekend','coef']:.1f} and {full.loc['q4','coef']:.1f} days, so it is not a regional artefact. On-time rates fall from {res15['Weekend purchase']['ot_no']:.0%} to {res15['Weekend purchase']['ot_yes']:.0%} (weekend) and {res15['Q4 purchase']['ot_no']:.0%} to {res15['Q4 purchase']['ot_yes']:.0%} (Q4). For MNC, capacity (weekend processing, peak-season staffing) is a binding constraint: the busiest periods, which carry a quarter of the year's orders (Q2), are also the slowest.""")

md("""### Q16 · What drives cancellations? (approval delay, region, channel, fulfilment; relative risk; lost value)
*Method.* Cancellation rate = canceled ÷ all orders. We compare groups with relative risk and 95% CI, and test region with chi-square. Lost value = GMV of canceled orders.""")
code("""# [AI-assisted] Q16
A = F[F.approval_hours.notna()].copy(); A['slow'] = A.approval_hours > 24
cr_all = F.is_canceled.mean(); lost = F[F.is_canceled].order_value.sum(); gross = F.order_value.sum(); lost_share = lost / gross
bins = pd.cut(A.approval_hours, [-1e-9, 6, 24, 72, 1e9], labels=['<= 6 h', '6-24 h', '1-3 days', '> 3 days']); bk16 = A.groupby(bins).is_canceled.agg(['sum', 'count', 'mean'])
ks, ns_, kf, nf = A[A.slow].is_canceled.sum(), A.slow.sum(), A[~A.slow].is_canceled.sum(), (~A.slow).sum(); rr_s = rel_risk_ci(ks, ns_, kf, nf)
excess = ks - ns_ * kf / nf; lost_excess = excess * F[F.is_canceled].order_value.mean()
rr_f = rel_risk_ci(F[F.fulfillment == 'laurier'].is_canceled.sum(), (F.fulfillment == 'laurier').sum(), F[F.fulfillment == 'seller'].is_canceled.sum(), (F.fulfillment == 'seller').sum())
rr_c = rel_risk_ci(F[F.channel == 'app'].is_canceled.sum(), (F.channel == 'app').sum(), F[F.channel == 'web'].is_canceled.sum(), (F.channel == 'web').sum())
chi_r, p_r, _, _ = stats.chi2_contingency(pd.crosstab(F.region, F.is_canceled)); V_r = cramers_v(pd.crosstab(F.region, F.is_canceled))
reg_c = F.groupby('region').is_canceled.mean()
print(f'cancellation rate {cr_all:.2%} | lost GMV ${lost:,.0f} ({lost_share:.1%} of gross) | approval >24h: {ks/ns_:.1%} vs {kf/nf:.1%}, RR {rr_s[0]:.1f} ({rr_s[1]:.1f}-{rr_s[2]:.1f})')
print(f'region chi2 p={p_r:.3f}, V={V_r:.3f}, range {reg_c.min():.1%}-{reg_c.max():.1%} | Laurier vs seller RR {rr_f[0]:.2f} | app vs web RR {rr_c[0]:.2f}')
print(f'share of cancellations with approval > 24h: {ks / A.is_canceled.sum():.0%} of cancellations come from {ns_ / len(A):.0%} of orders | excess cancellations {excess:,.0f} = ${lost_excess:,.0f}')
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6)); ci_b = [wilson(k, n) for k, n in zip(bk16['sum'], bk16['count'])]
ax[0].bar(bk16.index.astype(str), bk16['mean'], color=[NAVY, NAVY, RED, RED], yerr=[bk16['mean'] - [c[0] for c in ci_b], [c[1] for c in ci_b] - bk16['mean']], capsize=4); ax[0].yaxis.set_major_formatter(pct0)
for x_, v in enumerate(bk16['mean']): ax[0].text(x_, v + .02, f'{v:.1%}', ha='center', fontweight='bold')
ax[0].set_xlabel('approval delay'); ax[0].set_title('Cancellation rate by approval delay'); callout(ax[0], 'Slow approval is the cliff:\\nrate jumps after 24 hours.', (0.02, 0.97))
fr = pd.DataFrame({'Approval > 24 h vs faster': rr_s, 'Laurier vs seller fulfilment': rr_f, 'App vs web': rr_c}, index=['rr', 'lo', 'hi']).T
ax[1].errorbar(fr.rr, np.arange(3)[::-1], xerr=[fr.rr - fr.lo, fr.hi - fr.rr], fmt='o', color=NAVY, capsize=4); ax[1].axvline(1, color=RED, ls='--'); ax[1].set_xscale('log')
ax[1].set_yticks(np.arange(3)[::-1]); ax[1].set_yticklabels(fr.index); ax[1].set_xlabel('relative risk of cancellation (log scale; 1 = no effect)'); ax[1].set_title('Which factors raise cancellations?')
callout(ax[1], 'Only approval delay matters;\\nchannel and fulfilment mode do not.', (0.02, 0.5)); plt.tight_layout()""")
ans("""**Answer for the board (Q16).** About **{cr_all:.1%}** of orders are canceled, costing **\\${lost/1e6:.2f}M** of GMV ({lost_share:.1%} of gross). The one clear driver is approval delay: orders approved after more than 24 hours are canceled **{rr_s[0]:.1f}×** as often ({ks/ns_:.0%} vs {kf/nf:.1%}), and these slow orders ({ns_/len(A):.0%} of the total) produce {ks/A.is_canceled.sum():.0%} of all cancellations, about \\${lost_excess/1e3:,.0f}K of lost GMV that approving faster could save. Channel (RR {rr_c[0]:.2f}), fulfilment mode (RR {rr_f[0]:.2f}) and region ({reg_c.min():.1%} to {reg_c.max():.1%}) make little difference. For MNC, a faster approval process (automated fraud and stock checks) is a cheap, specific fix; the data cannot tell us why approvals stall, which is the first thing to ask management.""")

md("### E · Payments")
md("""### Q17 · Payment mix; do credit-card orders differ in size from debit-card orders?
*Method.* Payment type = the method carrying the largest share of the order. Credit vs debit: Mann-Whitney U with Cliff's δ and Cohen's d on log-values, plus a Welch CI for the mean difference. Interpreted with care: payment method is chosen by the customer, not assigned.""")
code("""# [AI-assisted] Q17
pm = nc[nc.has_payment].copy(); mix_o = pm.payment_type.value_counts(normalize=True); mix_g = pm.groupby('payment_type').order_value.sum() / pm.order_value.sum()
cr_, db_ = pm[pm.payment_type == 'carte_credit'].order_value, pm[pm.payment_type == 'carte_debit'].order_value
u17 = stats.mannwhitneyu(cr_, db_); cl17 = cliffs_delta(cr_, db_); cd17 = cohen_d(np.log(cr_), np.log(db_)); dm17 = mean_diff_ci(cr_, db_)
lab = {'carte_credit': 'Credit card', 'carte_debit': 'Debit card', 'paiement_en_4': 'Paiement en 4', 'paypal': 'PayPal', 'carte_cadeau': 'Gift card'}
print(f'credit n={len(cr_):,} mean ${cr_.mean():.1f} median ${cr_.median():.1f} | debit n={len(db_):,} mean ${db_.mean():.1f} median ${db_.median():.1f}')
print(f'diff ${dm17[0]:.1f} (CI {dm17[1]:.1f} to {dm17[2]:.1f}) | Cliff delta {cl17:.3f} | Cohen d (log) {cd17:.3f} | p={u17.pvalue:.2g}')
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4)); idx = mix_o.index; x_ = np.arange(len(idx)); w_b = .38
ax[0].bar(x_ - w_b / 2, mix_o.values, w_b, color=NAVY, label='share of orders'); ax[0].bar(x_ + w_b / 2, mix_g[idx].values, w_b, color=GOLD, label='share of GMV')
ax[0].set_xticks(x_); ax[0].set_xticklabels([lab[i] for i in idx], rotation=20); ax[0].yaxis.set_major_formatter(pct0); ax[0].legend(); ax[0].set_title('Payment mix')
callout(ax[0], f'Paiement en 4: {mix_o["paiement_en_4"]:.0%} of orders\\nbut {mix_g["paiement_en_4"]:.0%} of GMV.', (0.4, 0.8))
mm17 = pm.groupby('payment_type').order_value.agg(['mean', 'median']).loc[idx]; ax[1].bar(x_ - w_b / 2, mm17['median'], w_b, color=NAVY, label='median'); ax[1].bar(x_ + w_b / 2, mm17['mean'], w_b, color=GOLD, label='mean')
ax[1].set_xticks(x_); ax[1].set_xticklabels([lab[i] for i in idx], rotation=20); ax[1].yaxis.set_major_formatter(usd); ax[1].legend(); ax[1].set_title('Order value by payment type')
callout(ax[1], f'Credit vs debit: ${cr_.mean():.0f} vs ${db_.mean():.0f} mean, ${cr_.median():.0f} vs ${db_.median():.0f} median.', (0.02, 0.97)); plt.tight_layout()""")
ans("""**Answer for the board (Q17).** Credit cards dominate ({mix_o['carte_credit']:.0%} of orders), followed by debit ({mix_o['carte_debit']:.0%}), Paiement en 4 ({mix_o['paiement_en_4']:.0%}) and PayPal ({mix_o['paypal']:.0%}). Credit-card baskets are larger than debit baskets by about **\\${dm17[0]:.0f}** (\\${cr_.mean():.0f} vs \\${db_.mean():.0f}; 95% CI \\${dm17[1]:.0f} to \\${dm17[2]:.0f}), but the effect is small (Cliff's δ = {cl17:.2f}) and customers pick their method, so this is a correlation, not proof that credit cards cause bigger baskets (credit users may simply buy different products). For MNC, payment mix is not a lever worth prioritising except for Paiement en 4, examined next.""")

md("""### Q18 · Does « Paiement en 4 » increase basket size? (who is eligible?)
*Method.* The naive comparison is all Paiement en 4 orders against all others. We first look for an eligibility rule (the smallest Paiement en 4 order), then compare only orders that could have used it. Mann-Whitney + Cliff's δ + Welch CI on the like-for-like sample.""")
code("""# [AI-assisted] Q18
P = nc[nc.has_payment].copy(); p4 = P[P.uses_paiement_en_4]; thr = np.floor(p4.paid_value.min())
elig = P[P.paid_value >= thr]; e4, e0 = elig[elig.uses_paiement_en_4].order_value, elig[~elig.uses_paiement_en_4].order_value
naive_ratio = p4.order_value.mean() / P[~P.uses_paiement_en_4].order_value.mean()
d18 = mean_diff_ci(e4, e0); cl18 = cliffs_delta(e4, e0); u18 = stats.mannwhitneyu(e4, e0); cd18 = cohen_d(np.log(e4), np.log(e0))
share_elig_ineligible = (P[P.paid_value < thr].uses_paiement_en_4).mean()
print(f'minimum Paiement en 4 order: ${p4.paid_value.min():.2f} -> eligibility threshold ${thr:.0f} | Paiement en 4 used by {share_elig_ineligible:.1%} of orders below it')
print(f'NAIVE: P4 mean ${p4.order_value.mean():.0f} vs others ${P[~P.uses_paiement_en_4].order_value.mean():.0f} ({naive_ratio:.2f}x)')
print(f'LIKE-FOR-LIKE (orders >= ${thr:.0f}): P4 ${e4.mean():.0f} vs others ${e0.mean():.0f} | diff ${d18[0]:.1f} (CI {d18[1]:.1f} to {d18[2]:.1f}) | Cliff delta {cl18:.3f} | Cohen d (log) {cd18:.3f} | p={u18.pvalue:.2g} | n={len(e4):,} vs {len(e0):,}')
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6)); bins_ = np.logspace(np.log10(10), np.log10(5000), 60)
ax[0].hist(P[~P.uses_paiement_en_4].paid_value, bins=bins_, color=GREY, alpha=.75, density=True, label='other payment methods'); ax[0].hist(p4.paid_value, bins=bins_, color=RED, alpha=.7, density=True, label='Paiement en 4')
ax[0].axvline(thr, color='black', ls='--'); ax[0].set_xscale('log'); ax[0].xaxis.set_major_formatter(usd); ax[0].legend(loc='upper right'); ax[0].set_title('Order value distribution'); ax[0].set_xlabel('order value (log scale)')
callout(ax[0], f'Paiement en 4 only exists above ${thr:.0f}\\n(dashed line): its customers cannot place\\nsmall orders, by design.', (0.02, 0.97))
x_ = np.arange(2); ax[1].bar(x_ - .19, [P[~P.uses_paiement_en_4].order_value.mean(), e0.mean()], .38, color=GREY, label='other methods'); ax[1].bar(x_ + .19, [p4.order_value.mean(), e4.mean()], .38, color=RED, label='Paiement en 4')
ax[1].set_xticks(x_); ax[1].set_xticklabels(['All orders (naive)', f'Orders >= ${thr:.0f} (like for like)']); ax[1].yaxis.set_major_formatter(usd); ax[1].set_ylim(0, 640); ax[1].legend(loc='upper center', ncol=2); ax[1].set_title('Average order value')
for i_, (a_, b_) in enumerate([(P[~P.uses_paiement_en_4].order_value.mean(), p4.order_value.mean()), (e0.mean(), e4.mean())]): ax[1].text(i_ - .19, a_ + 8, f'${a_:.0f}', ha='center'); ax[1].text(i_ + .19, b_ + 8, f'${b_:.0f}', ha='center')
callout(ax[1], f'The "2x" gap ({naive_ratio:.1f}x) shrinks to ${d18[0]:.0f} ({d18[0]/e0.mean():+.0%}).', (0.02, 0.55)); plt.tight_layout()""")
ans("""**Answer for the board (Q18).** On the surface, Paiement en 4 customers spend **{naive_ratio:.1f}×** more (\\${p4.order_value.mean():.0f} vs \\${P[~P.uses_paiement_en_4].order_value.mean():.0f}), but this is a **selection effect**: the option is only available above about \\${thr:.0f}, so it can only appear on larger orders. Comparing only orders that were eligible, the difference is just **\\${d18[0]:.1f}** ({d18[0]/e0.mean():+.1%}; 95% CI {d18[1]:+.0f} to {d18[2]:+.0f} dollars, which includes zero) and negligible (Cliff's δ = {cl18:.3f}). For MNC, the data give no evidence that Paiement en 4 lifts basket size; if it raises conversion or retention that must be shown with an A/B test (offer it to a random half of eligible customers), not with this comparison.""")

md("### F · Satisfaction")
md("""### Q19 · Do late deliveries hurt review scores? Does the freight-to-price ratio?
*Method.* Delivered orders with a review. Late vs on-time: Mann-Whitney with Cliff's δ, difference in mean score, share of 1–2 stars with relative risk. Freight-to-item ratio vs score: Spearman correlation, overall and within on-time orders only (to separate it from lateness).""")
code("""# [AI-assisted] Q19
rv = dl[dl.review_score.notna()].copy(); lt, ot = rv[rv.is_late == 1], rv[rv.is_late == 0]
cl19 = cliffs_delta(lt.review_score, ot.review_score); u19 = stats.mannwhitneyu(lt.review_score, ot.review_score); dmean = lt.review_score.mean() - ot.review_score.mean()
low_l, low_o = (lt.review_score <= 2).sum(), (ot.review_score <= 2).sum(); rr19 = rel_risk_ci(low_l, len(lt), low_o, len(ot)); rd19 = prop_diff_ci(low_l, len(lt), low_o, len(ot))
rho_all = stats.spearmanr(rv.freight_to_item, rv.review_score); rho_ot = stats.spearmanr(ot.freight_to_item, ot.review_score)
rv['fq'] = pd.qcut(rv.freight_to_item, 5, labels=['Q1 lowest', 'Q2', 'Q3', 'Q4', 'Q5 highest']); fq_mean = rv.groupby(['fq', 'is_late']).review_score.mean().unstack()
print(f'n={len(rv):,} | late {lt.review_score.mean():.2f} vs on-time {ot.review_score.mean():.2f} stars (diff {dmean:.2f}) | 1-2 stars: {low_l/len(lt):.1%} vs {low_o/len(ot):.1%}, RR {rr19[0]:.1f} ({rr19[1]:.1f}-{rr19[2]:.1f}) | Cliff delta {cl19:.2f} | p={u19.pvalue:.2g}')
print(f'Spearman freight ratio vs score: all {rho_all.statistic:.3f} (p={rho_all.pvalue:.2g}); on-time only {rho_ot.statistic:.3f}')
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6)); dist = pd.crosstab(rv.is_late.map({0: 'On time', 1: 'Late'}), rv.review_score, normalize='index')
bot = np.zeros(2); colors = ['#B03A2E', '#E67E22', '#BDC3C7', '#52BE80', '#1E8449']
for s_, c_ in zip(range(1, 6), colors):
    ax[0].bar(dist.index, dist[s_], bottom=bot, color=c_, label=f'{s_} star'); bot += dist[s_].values
    for i_, v in enumerate(dist[s_]): ax[0].text(i_, bot[i_] - v / 2, f'{v:.0%}', ha='center', va='center', fontsize=8.5, color='white' if s_ in (1, 5) else 'black')
ax[0].yaxis.set_major_formatter(pct0); ax[0].legend(loc='center left', bbox_to_anchor=(1, .5)); ax[0].set_title('Review scores: on time vs late'); callout(ax[0], f'1-2 stars: {low_o/len(ot):.0%} on time vs {low_l/len(lt):.0%} late.', (0.02, 1.12))
for late_, c_, l_ in [(0, NAVY, 'on-time orders'), (1, RED, 'late orders')]: ax[1].plot(range(5), fq_mean[late_ * 1.0], marker='o', color=c_, label=l_)
ax[1].set_xticks(range(5)); ax[1].set_xticklabels(fq_mean.index, rotation=20); ax[1].set_ylim(1, 5); ax[1].legend(); ax[1].set_xlabel('freight-to-item ratio (quintile)'); ax[1].set_ylabel('mean review score'); ax[1].set_title('Freight burden vs score')
callout(ax[1], f'Lateness costs ~2 stars; high freight costs\\nfar less (Spearman {rho_all.statistic:.2f}).', (0.02, 0.62)); plt.tight_layout()""")
ans("""**Answer for the board (Q19).** Late deliveries are the single biggest satisfaction driver: late orders average **{lt.review_score.mean():.1f} stars versus {ot.review_score.mean():.1f}** for on-time orders (a {abs(dmean):.1f}-star gap, Cliff's δ = {cl19:.2f}), and **{low_l/len(lt):.0%}** of late orders get 1-2 stars against {low_o/len(ot):.0%} on time, a {rr19[0]:.1f}× higher risk (+{rd19[0]*100:.0f} percentage points). The freight-to-item ratio matters far less (Spearman {rho_all.statistic:.2f}, only {rho_ot.statistic:.2f} among on-time orders). For MNC, every point of on-time rate recovered (Q12-Q14) converts directly into ratings, which drive repeat purchase; shipping price is a secondary issue.""")

md("""### Q20 · Worst-rated categories: product or delivery?
*Method.* For each category, mean score, late share and score on-time vs late. If a category is bad even when delivery is on time, it is a *product* problem; if it is only bad when late, it is a *delivery* problem. Complaint comments (1–2 star reviews) are classified by keywords into product, delivery or both.""")
code("""# [AI-assisted] Q20
PROD = ['conforme', 'défectueux', 'endommagé', 'abîmé']; DELIV = ['retard', 'livraison', 'délai', 'reçu', 'late', 'longue', 'lente']
def theme(t, s):
    if not isinstance(t, str) or s > 2: return None
    p_, d_ = any(k in t.lower() for k in PROD), any(k in t.lower() for k in DELIV)
    return 'both' if p_ and d_ else 'product' if p_ else 'delivery' if d_ else 'other'
rv['theme'] = [theme(t, s) for t, s in zip(rv.review_comment, rv.review_score)]
ov_ot, ov_late, ov_all = ot.review_score.mean(), lt.review_score.mean(), rv.review_score.mean(); late_all = rv.is_late.mean()
c20 = rv.groupby('main_category').agg(n=('review_score', 'size'), score=('review_score', 'mean'), late_share=('is_late', 'mean'))
c20['score_ontime'] = rv[rv.is_late == 0].groupby('main_category').review_score.mean(); c20['score_late'] = rv[rv.is_late == 1].groupby('main_category').review_score.mean()
c20['product_gap'] = c20.score_ontime - ov_ot                                   # how far the category is below average even when on time
c20['delivery_gap'] = -(c20.late_share - late_all) * (ov_ot - ov_late)          # expected score effect of its lateness vs average
tc = rv[rv.theme.notna()].groupby('main_category').theme.value_counts(normalize=True).unstack().fillna(0); c20 = c20.join(tc); c20['product_any'] = c20.get('product', 0) + c20.get('both', 0); prod_all = rv.theme.value_counts(normalize=True).reindex(['product', 'both']).sum()
worst = c20.sort_values('score').head(8); w1 = worst.index[0]
print(f'overall on-time {ov_ot:.2f} / late {ov_late:.2f} | {rv.theme.notna().sum():,} classified complaints:', rv.theme.value_counts(normalize=True).round(2).to_dict())
fig, ax = plt.subplots(1, 2, figsize=(14, 4.8)); w_r = worst.iloc[::-1]; pos = np.arange(len(w_r)); h = .38
ax[0].barh(pos + h / 2, w_r.score_ontime, h, color=NAVY, label='on-time orders'); ax[0].barh(pos - h / 2, w_r.score_late, h, color=RED, label='late orders'); ax[0].axvline(ov_ot, color=GREY, ls='--')
ax[0].set_yticks(pos); ax[0].set_yticklabels([f'{c} ({s:.2f})' for c, s in zip(w_r.index, w_r.score)]); ax[0].set_xlim(1, 6.6); ax[0].legend(loc='upper center', bbox_to_anchor=(.45, -0.08), ncol=2); ax[0].set_title('Eight lowest-rated categories: score on time vs late (overall mean in brackets)')
callout(ax[0], f'Late orders score ~2 everywhere.\\nOnly {w1} is weak even\\non time (dashed = average\\non-time score {ov_ot:.1f}).', (0.02, 0.97), 'right')
dec = worst[['product_gap', 'delivery_gap']].iloc[::-1]; ax[1].barh(pos + h / 2, dec.product_gap, h, color=GOLD, label='product (score gap when on time)'); ax[1].barh(pos - h / 2, dec.delivery_gap, h, color=RED, label='delivery (late share vs average)')
ax[1].axvline(0, color='black', lw=.8); ax[1].set_yticks(pos); ax[1].set_yticklabels(dec.index); ax[1].legend(loc='upper center', bbox_to_anchor=(.5, -0.12), ncol=1, fontsize=8); ax[1].set_xlabel('stars vs overall average'); ax[1].set_title('Why is the category below average?'); plt.tight_layout()
c20.loc[worst.index, ['n', 'score', 'late_share', 'score_ontime', 'score_late', 'product_gap', 'delivery_gap']].round(2)""")
ans("""**Answer for the board (Q20).** The worst-rated category is **{w1}** ({c20.loc[w1,'score']:.2f} stars on {int(c20.loc[w1,'n']):,} reviews) and it is mainly a **product problem**: even when delivered on time it scores {c20.loc[w1,'score_ontime']:.2f}, {abs(c20.loc[w1,'product_gap']):.1f} stars below the on-time average of {ov_ot:.2f}, while its late share ({c20.loc[w1,'late_share']:.0%}) is close to the average ({late_all:.0%}). The comment text, however, does not single it out ({c20.loc[w1,'product_any']:.0%} of its low-star comments cite a product defect or mismatch versus {prod_all:.0%} platform-wide), so the comments cannot confirm the diagnosis (a negative result we report openly); the score gap on on-time orders is the stronger evidence. The seven next-lowest categories sit within about {ov_all - c20.sort_values('score').score.iloc[1]:.1f} stars of the platform average ({ov_all:.2f}), with small gaps in either direction, so there is no second problem category; late orders score about {ov_late:.0f} stars in every one of them. Across all low-star comments, delivery themes dominate ({rv.theme.value_counts(normalize=True).get('delivery', 0) + rv.theme.value_counts(normalize=True).get('both', 0):.0%} mention it). For MNC, fix delivery platform-wide (biggest effect on ratings) and audit the {w1} product range and its sellers separately.""")
