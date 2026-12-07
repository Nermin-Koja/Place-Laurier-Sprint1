CELLS = []
def md(t): CELLS.append(("md", t))
def code(t): CELLS.append(("code", t))
def ans(t): CELLS.append(("ans", t))

md("""# Place Laurier — Due-diligence EDA for Marché Nordique Capital
**420-977-VA · Sprint 1 · Data Analyst** · Student: Nermin Koja

> **AI disclosure (course rule).** Every code cell below was drafted with Claude (Anthropic) and is tagged `# [AI-assisted]`. The student must be able to explain each block line by line at the checkpoint. Numbers in every *Answer for the board* are filled automatically from the cell above it, so they are traceable.

**Contents:** 0 Setup · 1 Data-quality audit & cleaning log · 2 Order fact table · 3 EDA · 4 The 20 questions (A–F) · 5 Synthesis

**Law 25.** The customer table holds personal data (region, city, language). Nothing below shows customer-level rows: every table and chart is aggregated.""")

md("## 0 · Setup")
code("""# [AI-assisted] imports, style, load raw tables, clean, build the fact table
import sys, warnings, sqlite3; sys.path.insert(0, '..') if 'src' not in sys.modules else None
import numpy as np, pandas as pd, matplotlib.pyplot as plt, matplotlib.ticker as mtick
from scipy import stats
warnings.filterwarnings('ignore')
from src.data_access import load_tables
from src.cleaning import clean_all, build_fact
from src.stats_utils import *

NAVY, RED, GREY, GREEN, GOLD = '#1F3864', '#C0392B', '#8C8C8C', '#2E8B57', '#D4A017'
plt.rcParams.update({'figure.dpi': 100, 'axes.spines.top': False, 'axes.spines.right': False, 'font.size': 10,
                     'axes.titleweight': 'bold', 'axes.titlesize': 11, 'axes.grid': True, 'grid.alpha': .25})
def callout(ax, text, xy=(0.02, 0.97), ha='left'):
    ax.text(xy[0] if ha == 'left' else 1 - xy[0], xy[1], text, transform=ax.transAxes, va='top', ha=ha, fontsize=8.5,
            bbox=dict(boxstyle='round,pad=0.35', fc='#FFF8E1', ec=GOLD, lw=.8))
usd = mtick.FuncFormatter(lambda v, _: f'${v:,.0f}'); pct0 = mtick.PercentFormatter(1.0, decimals=0)

T = load_tables()                       # Postgres if DATABASE_URL works, else the CSVs (identical raw tables)
C, log = clean_all(T)                   # cleaned tables + cleaning log
F = build_fact(C)                       # one row per order
nc = F[~F.is_canceled].copy()           # non-canceled orders (committee definition of GMV)
dl = F[F.delivery_days.notna()].copy()  # orders with a usable delivery time
print({k: v.shape for k, v in T.items()})
print('fact table:', F.shape, '| non-canceled:', len(nc), '| with delivery time:', len(dl))""")

md("""## 1 · Data-quality audit and cleaning log
*Method.* Profile every table (duplicates, nulls, ranges, key integrity, label variants, timestamp order, payments vs items), then fix each defect with a justified action. Counts are measured on the raw data when each step runs.""")
code("""# [AI-assisted] cleaning log (one row per defect type) and chart of rows affected
pd.set_option('display.max_colwidth', 90, 'display.width', 200)
log_view = log[['table', 'issue', 'rows', 'action']]
print(f'{len(log)} audit findings, of which {(log.rows > 0).sum()} with rows affected')
fig, ax = plt.subplots(figsize=(9, 5)); d = log[log.rows > 0].sort_values('rows')
pos = np.arange(len(d)); ax.barh(pos, d.rows, color=NAVY); ax.set_yticks(pos); ax.set_yticklabels((d.table.str.split('/').str[0] + ': ' + d.issue).str[:62]); ax.set_xscale('log'); ax.set_xlabel('rows affected (log scale)'); ax.set_xlim(.6, 6e5)
for y, v in zip(pos, d.rows): ax.text(v * 1.12, y, f'{v:,}', va='center', fontsize=8)
ax.set_title('Defects found in the raw export'); callout(ax, 'Defects range from 24 placeholder prices\\nto 17 000 customers with inconsistent dates.', (0.02, 0.2), 'right')
log_view""")
code("""# [AI-assisted] how much do the headline KPIs move once the data is cleaned?
ri, ro, rr = T['order_items'], T['orders'].copy(), T['reviews']
for c_ in ['order_purchase_ts', 'delivered_ts', 'estimated_delivery_date']: ro[c_] = pd.to_datetime(ro[c_])
naive_gmv = (ri.unit_price * ri.quantity + ri.freight_value).sum(); naive_n = len(ro)
naive_dd = (ro.delivered_ts - ro.order_purchase_ts).dt.total_seconds() / 86400
kpi = pd.DataFrame({'KPI': ['GMV ($)', 'AOV ($)', 'Orders', 'Min delivery time (days)', 'On-time rate'],
                    'Raw': [naive_gmv, naive_gmv / naive_n, naive_n, naive_dd.min(), (ro.delivered_ts.dt.normalize() <= ro.estimated_delivery_date)[ro.delivered_ts.notna()].mean()],
                    'Cleaned': [nc.order_value.sum(), nc.order_value.mean(), len(nc), dl.delivery_days.min(), dl.on_time.mean()]})
kpi['Change %'] = (kpi.Cleaned / kpi.Raw - 1) * 100
gmv_raw, gmv_clean, aov_raw, aov_clean = naive_gmv, nc.order_value.sum(), naive_gmv / naive_n, nc.order_value.mean()
fig, ax = plt.subplots(figsize=(6, 3.4)); ax.bar(['Raw export', 'Cleaned'], [gmv_raw / 1e6, gmv_clean / 1e6], color=[GREY, NAVY], width=.55)
for x, v in enumerate([gmv_raw, gmv_clean]): ax.text(x, v / 1e6 + .3, f'${v/1e6:.2f}M', ha='center', fontweight='bold')
ax.set_ylabel('GMV, $ million'); ax.set_title('Cleaning removes inflated revenue'); ax.set_ylim(0, 26)
callout(ax, f'GMV falls {abs(gmv_clean/gmv_raw-1):.1%}: duplicates, 99 999 $\\nplaceholders and canceled orders.', (0.5, 0.97), 'left')
kpi.round(2)""")
ans("""**Answer for the board (audit).** The raw export overstates revenue: GMV drops from \\${gmv_raw/1e6:.1f}M to \\${gmv_clean/1e6:.1f}M ({gmv_clean/gmv_raw-1:.1%}) and AOV from \\${aov_raw:.0f} to \\${aov_clean:.0f} once duplicates, placeholder prices and canceled orders are handled. Every number below uses the cleaned tables.""")

md("## 2 · Order fact table\n*Definitions (section 3 of the brief).* GMV = Σ(unit_price × quantity) + freight on non-canceled orders · AOV = GMV ÷ orders · On time = delivered on or before `estimated_delivery_date` · Delivery time = delivered − purchase (days) · Approval delay = approved − purchase (hours) · Repeat buyer = customer with ≥ 2 non-canceled orders.")
code("""# [AI-assisted] reconciliation checks: the fact table must tie back to the cleaned raw tables
items = C['order_items']
raw_value = (items.unit_price * items.quantity + items.freight_value).sum()
checks = pd.DataFrame([
    ('One row per order', F.order_id.is_unique, f'{len(F):,} rows = {C["orders"].order_id.nunique():,} distinct orders'),
    ('Order value ties to item lines', abs(F.order_value.sum() - raw_value) < 1, f'fact ${F.order_value.sum():,.2f} vs lines ${raw_value:,.2f}'),
    ('Every order has at least one line', F.order_value.notna().all(), f'{F.order_value.isna().sum()} orders without value'),
    ('Paid value ≈ items + freight (±2%)', None, f'{((F[~F.is_canceled & F.has_payment].paid_value / F[~F.is_canceled & F.has_payment].order_value - 1).abs() <= .02).mean():.1%} of orders'),
    ('Non-canceled GMV', None, f'${nc.order_value.sum():,.0f} over {len(nc):,} orders (AOV ${nc.order_value.mean():,.2f})')],
    columns=['Check', 'Pass', 'Detail'])
print(F.dtypes.astype(str).to_string()[:1800])
checks""")

md("## 3 · Exploratory data analysis\n*Each chart carries a yellow note: what to notice.*")
code("""# [AI-assisted] EDA 1 — distributions: order value, delivery time, review score
fig, ax = plt.subplots(1, 3, figsize=(14, 3.8))
ax[0].hist(np.log10(nc.order_value), bins=50, color=NAVY); ax[0].set_xlabel('order value ($, log scale)')
ax[0].set_xticks([1, 2, 3, 4]); ax[0].set_xticklabels(['$10', '$100', '$1 000', '$10 000']); ax[0].set_title('Order value')
callout(ax[0], f'Right-skewed: median ${nc.order_value.median():,.0f}\\nvs mean ${nc.order_value.mean():,.0f}.\\nUse medians / rank tests.')
ax[1].hist(dl.delivery_days.clip(upper=20), bins=40, color=NAVY); ax[1].set_xlabel('delivery time (days, capped at 20)'); ax[1].set_title('Delivery time')
callout(ax[1], f'Median {dl.delivery_days.median():.1f} days, long tail\\nbeyond 10 days.', (0.55, 0.97))
sc = F.review_score.value_counts().sort_index(); ax[2].bar(sc.index, sc.values, color=[RED, RED, GREY, GREEN, GREEN]); ax[2].set_title('Review score'); ax[2].set_xlabel('stars')
callout(ax[2], f'Polarised: {(F.review_score<=2).sum()/F.review_score.notna().sum():.0%} give 1–2 stars,\\n{(F.review_score==5).sum()/F.review_score.notna().sum():.0%} give 5.', (0.02, 0.97))
plt.tight_layout()""")
code("""# [AI-assisted] EDA 2 — daily order series
daily = nc.groupby(nc.order_purchase_ts.dt.normalize()).size()
fig, ax = plt.subplots(figsize=(12, 3.6)); ax.plot(daily.index, daily.values, color=GREY, lw=.6, label='daily orders')
ax.plot(daily.index, daily.rolling(28, center=True).mean(), color=NAVY, lw=2, label='28-day average'); ax.legend(loc='upper left')
for d_ in daily.nlargest(3).index: ax.annotate(d_.strftime('%d %b %Y'), (d_, daily[d_]), xytext=(0, 6), textcoords='offset points', fontsize=8, ha='center')
ax.set_title('Orders per day, 2024–2025'); callout(ax, 'Steady upward trend, a Nov–Dec peak each year\\nand sharp one-day spikes (Black Friday).', (0.02, 0.8))""")
code("""# [AI-assisted] EDA 3 — correlations between numeric drivers (Spearman: robust to skew)
cols = ['order_value', 'freight_to_item', 'n_lines', 'approval_hours', 'promised_days', 'delivery_days', 'review_score']
cm = dl[cols].corr(method='spearman'); fig, ax = plt.subplots(figsize=(6.5, 5.2))
im = ax.imshow(cm, cmap='RdBu_r', vmin=-1, vmax=1); ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, rotation=45, ha='right'); ax.set_yticks(range(len(cols))); ax.set_yticklabels(cols); ax.grid(False)
for i_ in range(len(cols)):
    for j_ in range(len(cols)): ax.text(j_, i_, f'{cm.iloc[i_, j_]:.2f}', ha='center', va='center', fontsize=8, color='white' if abs(cm.iloc[i_, j_]) > .5 else 'black')
ax.set_title('Spearman correlations (delivered orders)'); plt.colorbar(im, shrink=.8)
callout(ax, 'Review score moves with delivery time,\\nnot with order value.', (0.02, -0.55))
cm.round(2)""")

md("## 4 · The 20 questions\n### A · Growth and demand")
md("""### Q1 · Monthly GMV and order volume; year-over-year growth (seasonally adjusted)
*Method.* Monthly GMV and orders on non-canceled orders. Growth is read two ways: year-over-year by calendar month (seasonality cancels out) and the trend from a log-linear model with month dummies, which strips the seasonal pattern.""")
code("""# [AI-assisted] Q1
m = nc.groupby('purchase_month').agg(orders=('order_id', 'size'), gmv=('order_value', 'sum')).reset_index()
m['year'] = m.purchase_month.dt.year; m['month'] = m.purchase_month.dt.month
piv = m.pivot(index='month', columns='year', values='gmv'); yoy = piv[2025] / piv[2024] - 1
X = pd.get_dummies(m.month, prefix='m', drop_first=True).astype(float); X.insert(0, 'trend', np.arange(len(m))); X.insert(0, 'const', 1.0)
res = ols(np.log(m.gmv.values), X)
g_year = np.exp(12 * res.loc['trend', 'coef']) - 1; g_lo, g_hi = np.exp(12 * res.loc['trend', ['lo', 'hi']]) - 1
season = np.exp(pd.Series([0] + list(res.drop(['const', 'trend']).coef.values), index=range(1, 13))); season /= season.mean()
m['gmv_sa'] = m.gmv.values / m.month.map(season).values
tot = m.groupby('year')[['orders', 'gmv']].sum(); gmv_yoy = tot.gmv[2025] / tot.gmv[2024] - 1; ord_yoy = tot.orders[2025] / tot.orders[2024] - 1
aov24, aov25 = tot.gmv[2024] / tot.orders[2024], tot.gmv[2025] / tot.orders[2025]
fig, ax = plt.subplots(figsize=(11, 4)); ax.bar(m.purchase_month.astype(str), m.gmv / 1e3, color=[GREY if y == 2024 else NAVY for y in m.year], width=.75)
ax.plot(m.purchase_month.astype(str), m.gmv_sa / 1e3, color=RED, marker='o', ms=3, label='seasonally adjusted'); ax.legend(loc='upper left')
ax.set_xticks(range(0, 24, 2)); ax.set_xticklabels(m.purchase_month.astype(str)[::2], rotation=45); ax.set_ylabel('GMV, $ thousand'); ax.set_title('Monthly GMV (grey 2024, blue 2025)')
callout(ax, f'2025 vs 2024: GMV {gmv_yoy:+.0%}, orders {ord_yoy:+.0%}, AOV {aov25/aov24-1:+.1%}.\\nEvery month is up (range {yoy.min():+.0%} to {yoy.max():+.0%}).', (0.02, 0.8))
print(f'GMV 2024 ${tot.gmv[2024]/1e6:.2f}M, 2025 ${tot.gmv[2025]/1e6:.2f}M | orders {tot.orders[2024]:,} -> {tot.orders[2025]:,} | seasonal trend {g_year:+.1%}/yr (95% CI {g_lo:+.1%} to {g_hi:+.1%})')
tot.assign(AOV=tot.gmv / tot.orders).round(1)""")
ans("""**Answer for the board (Q1).** GMV grew from \\${tot.gmv[2024]/1e6:.1f}M in 2024 to \\${tot.gmv[2025]/1e6:.1f}M in 2025 (**{gmv_yoy:+.0%}**), and growth is volume-led: orders rose {ord_yoy:+.0%} while the average basket moved only {aov25/aov24-1:+.1%}. Stripping out seasonality, the underlying trend is about **{g_year:+.0%} a year** (range {g_lo:+.0%} to {g_hi:+.0%}) and all 12 calendar months beat last year. For MNC this is real, broad-based growth rather than one strong season, but it rests on only 24 months of history.""")

md("""### Q2 · Seasonality: months, weekdays, hours; anything abnormal in the daily series
*Method.* Seasonal profile by month (share of annual orders), weekday and hour of day; a day is flagged abnormal when orders are more than 1.5× or less than 0.6× the rolling 29-day median.""")
code("""# [AI-assisted] Q2
mo = nc.groupby(nc.order_purchase_ts.dt.month).size(); mo_share = mo / mo.sum()
wd = nc.groupby('purchase_dow').size() / nc.groupby('purchase_dow').order_purchase_ts.apply(lambda s: s.dt.normalize().nunique())
hr = nc.groupby('purchase_hour').size() / nc.order_purchase_ts.dt.normalize().nunique()
ratio = daily / daily.rolling(29, center=True, min_periods=10).median()
spikes = ratio[ratio > 1.5].sort_values(ascending=False); dips = ratio[ratio < .6]
spike_tab = pd.DataFrame({'date': spikes.index.strftime('%Y-%m-%d'), 'orders': daily[spikes.index].values, 'x_normal': spikes.round(2).values})
fig, ax = plt.subplots(2, 2, figsize=(12, 7))
ax[0, 0].bar(range(1, 13), mo_share.values, color=[RED if mo_share[k] > 1.3 / 12 else NAVY for k in range(1, 13)]); ax[0, 0].axhline(1 / 12, color=GREY, ls='--'); ax[0, 0].set_title('Share of orders by month'); ax[0, 0].yaxis.set_major_formatter(pct0)
ax[0, 0].set_xticks(range(1, 13)); callout(ax[0, 0], f'Nov + Dec = {mo_share[11]+mo_share[12]:.0%} of orders\\n(a flat year would give 17%).')
ax[0, 1].bar(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], wd.values, color=NAVY); ax[0, 1].set_title('Average orders per day, by weekday'); ax[0, 1].set_ylim(0, wd.max() * 1.25)
callout(ax[0, 1], f'Fri–Mon are busiest, Sat the quietest\\n({wd.min()/wd.max()-1:+.0%} vs Sun).')
ax[1, 0].plot(range(24), hr.values, color=NAVY, marker='o', ms=3); ax[1, 0].set_title('Average orders per hour of day'); ax[1, 0].set_xlabel('hour'); callout(ax[1, 0], f'Evening peak 19h–22h; trough 2h–4h.')
ax[1, 1].plot(ratio.index, ratio.values, color=GREY, lw=.7); ax[1, 1].axhline(1.5, color=RED, ls='--'); ax[1, 1].axhline(.6, color=GOLD, ls='--'); ax[1, 1].set_title('Daily orders ÷ rolling median')
for d_ in spikes.index[:4]: ax[1, 1].annotate(d_.strftime('%d %b %y'), (d_, ratio[d_]), xytext=(0, 5), textcoords='offset points', fontsize=7.5, ha='center')
callout(ax[1, 1], f'{len(spikes)} spike days >1.5x, all around\\nBlack Friday / Cyber Monday / Boxing Day.', (0.02, 0.55))
plt.tight_layout(); print(f'{len(spikes)} spike days, {len(dips)} low days (<0.6x)'); print(nc[nc.order_purchase_ts.dt.normalize().isin(spikes.index)].promo_code.fillna('none').value_counts().head(4).to_dict())
spike_tab""")
ans("""**Answer for the board (Q2).** Demand is strongly seasonal: November and December carry **{mo_share[11]+mo_share[12]:.0%}** of the year's orders, orders run highest from Friday to Monday (Sunday is the peak day, Saturday the weakest), and activity peaks in the evening (19h–22h). The only abnormal days are {len(spikes)} one-day spikes (up to {spikes.iloc[0]:.1f}× normal on {spikes.index[0]:%d %B %Y}) tied to Black Friday, Cyber Monday and Boxing Day; we found no outage-like dips that were not ordinary low-season variation. For MNC, a quarter of annual orders land in eight weeks, so warehouse, support and delivery capacity must be sized for the peak.""")

md("""### Q3 · Is the average order bigger on the app than on the web?
*Method.* Order value is heavily right-skewed, so we use Mann-Whitney U (rank test) with Cliff's δ as effect size, plus Cohen's d on log-values and a Welch confidence interval for the difference in mean dollars.""")
code("""# [AI-assisted] Q3
a = nc[nc.channel == 'app'].order_value; w = nc[nc.channel == 'web'].order_value
u = stats.mannwhitneyu(a, w); cd = cohen_d(np.log(a), np.log(w)); cl = cliffs_delta(a, w); dm, dlo, dhi = mean_diff_ci(a, w)
print(f'app n={len(a):,} mean=${a.mean():.2f} median=${a.median():.2f} | web n={len(w):,} mean=${w.mean():.2f} median=${w.median():.2f}')
print(f'Mann-Whitney p={u.pvalue:.3f} | Cliff delta={cl:.3f} | Cohen d (log)={cd:.3f} | mean diff ${dm:.2f} (95% CI {dlo:.2f} to {dhi:.2f})')
fig, ax = plt.subplots(figsize=(7, 4.2)); bp = ax.boxplot([a, w], showfliers=False, patch_artist=True, widths=.5); ax.set_xticklabels(['App', 'Web'])
for p_, c_ in zip(bp['boxes'], [NAVY, GREY]): p_.set_facecolor(c_); p_.set_alpha(.6)
ax.scatter([1, 2], [a.mean(), w.mean()], marker='D', color=RED, zorder=5, label='mean'); ax.yaxis.set_major_formatter(usd); ax.legend(); ax.set_title('Order value by channel (outliers hidden)')
callout(ax, f'Mean: app ${a.mean():.0f} vs web ${w.mean():.0f} (diff ${dm:.1f},\\n95% CI ${dlo:.0f} to ${dhi:.0f}). Distributions overlap.', (0.02, 0.97))""")
ans("""**Answer for the board (Q3).** No: the average app order (\\${a.mean():.0f}) is not bigger than the web order (\\${w.mean():.0f}); the app basket is actually \\${abs(dm):.1f} {'smaller' if dm < 0 else 'larger'} (range {dlo:+.0f} to {dhi:+.0f} dollars, which includes zero) and the effect size is negligible (Cliff's δ = {cl:.3f}). For MNC, there is no basket-size case for investing in the app over the web; any app investment must be justified by something else (retention, cost to serve, conversion).""")

md("""### Q4 · Revenue by region; is revenue per customer uniform across Québec?
*Method.* GMV by customer region; revenue per active customer (≥ 1 non-canceled order) with 95% CI; Kruskal-Wallis across regions with ε² as effect size.""")
code("""# [AI-assisted] Q4
cu = nc.groupby('customer_id').agg(region=('region', 'first'), gmv=('order_value', 'sum'), n=('order_id', 'size'))
rg = nc.groupby('region').agg(gmv=('order_value', 'sum'), orders=('order_id', 'size')); rg['customers'] = cu.groupby('region').size()
rg['share'] = rg.gmv / rg.gmv.sum(); rg['gmv_per_customer'] = rg.gmv / rg.customers
ci = cu.groupby('region').gmv.apply(lambda s: pd.Series(mean_ci(s), index=['m', 'lo', 'hi'])).unstack(); rg = rg.join(ci).sort_values('gmv_per_customer')
H, pK = stats.kruskal(*[g.gmv.values for _, g in cu.groupby('region')]); eps2 = (H - cu.region.nunique() + 1) / (len(cu) - cu.region.nunique())
overall = cu.gmv.mean(); spread = rg.gmv_per_customer.max() / rg.gmv_per_customer.min() - 1
print(f'Kruskal-Wallis H={H:.1f} p={pK:.4f} | epsilon^2={eps2:.4f} | overall GMV per customer ${overall:.0f}')
fig, ax = plt.subplots(1, 2, figsize=(13, 5)); r2 = rg.sort_values('gmv')
ax[0].barh(r2.index, r2.gmv / 1e6, color=NAVY); ax[0].set_title('GMV by region ($M)')
for y, (v, s) in enumerate(zip(r2.gmv, r2.share)): ax[0].text(v / 1e6 + .05, y, f'{s:.0%}', va='center', fontsize=8)
ax[1].errorbar(rg.m, range(len(rg)), xerr=[rg.m - rg.lo, rg.hi - rg.m], fmt='o', color=NAVY, capsize=3); ax[1].set_yticks(range(len(rg))); ax[1].set_yticklabels(rg.index)
ax[1].axvline(overall, color=RED, ls='--'); ax[1].xaxis.set_major_formatter(usd); ax[1].set_title('GMV per active customer (95% CI)')
callout(ax[0], f'Montréal = {rg.loc["Montréal","share"]:.0%} of GMV.', (0.4, 0.2)); callout(ax[1], f'Per-customer revenue spans only\\n${rg.gmv_per_customer.min():.0f}–${rg.gmv_per_customer.max():.0f}; CIs overlap.', (0.02, 0.97))
plt.tight_layout(); rg[['gmv', 'orders', 'customers', 'share', 'gmv_per_customer']].round(2).sort_values('gmv', ascending=False)""")
ans("""**Answer for the board (Q4).** Revenue is concentrated geographically — Montréal alone is **{rg.loc['Montréal','share']:.0%}** of GMV and the top three regions about {rg.sort_values('gmv').gmv.tail(3).sum()/rg.gmv.sum():.0%} — but revenue per customer is nearly uniform (\\${rg.gmv_per_customer.min():.0f} to \\${rg.gmv_per_customer.max():.0f}, effect size ε² = {eps2:.4f}, i.e. region explains almost none of the spread). For MNC the regional story is about customer *count*, not customer *value*: growth outside Montréal means acquiring more customers, not upselling the ones already there.""")

md("### B · Customers")
md("""### Q5 · Share of repeat buyers and their share of revenue
*Method.* Repeat buyer = ≥ 2 non-canceled orders (committee definition). Because late-2025 customers have had little time to return, we also show the share among 2024-acquired customers (≥ 12 months of follow-up).""")
code("""# [AI-assisted] Q5
cust = nc.groupby('customer_id').agg(n=('order_id', 'size'), gmv=('order_value', 'sum'), cohort=('cohort_month', 'first'))
cust['repeat'] = cust.n >= 2
share_rep = cust.repeat.mean(); rev_rep = cust.gmv[cust.repeat].sum() / cust.gmv.sum(); ord_rep = cust.n[cust.repeat].sum() / cust.n.sum()
c24 = cust[cust.cohort.dt.year == 2024]; share_rep24 = c24.repeat.mean(); rev_rep24 = c24.gmv[c24.repeat].sum() / c24.gmv.sum()
print(f'repeat share {share_rep:.1%} (n={len(cust):,}) | revenue share {rev_rep:.1%} | order share {ord_rep:.1%} | 2024 cohorts: {share_rep24:.1%} of customers, {rev_rep24:.1%} of revenue')
fig, ax = plt.subplots(1, 2, figsize=(11, 4)); x = np.arange(2); wdt = .35
ax[0].bar(x - wdt / 2, [1 - share_rep, 1 - rev_rep], wdt, color=GREY, label='one-time buyers'); ax[0].bar(x + wdt / 2, [share_rep, rev_rep], wdt, color=NAVY, label='repeat buyers')
ax[0].set_xticks(x); ax[0].set_xticklabels(['share of customers', 'share of revenue']); ax[0].yaxis.set_major_formatter(pct0); ax[0].legend(); ax[0].set_title('Repeat buyers: few customers, most revenue')
for xi, (a_, b_) in enumerate([(1 - share_rep, share_rep), (1 - rev_rep, rev_rep)]): ax[0].text(xi - wdt / 2, a_ + .01, f'{a_:.0%}', ha='center'); ax[0].text(xi + wdt / 2, b_ + .01, f'{b_:.0%}', ha='center')
vc = cust.n.clip(upper=10).value_counts().sort_index(); ax[1].bar(vc.index, vc.values, color=NAVY); ax[1].set_title('Orders per customer (10 = 10 or more)'); ax[1].set_xlabel('orders')
callout(ax[1], f'{(cust.n==1).mean():.0%} buy once; the tail\\nbuys 5, 10, even more.')
plt.tight_layout()""")
ans("""**Answer for the board (Q5).** Only **{share_rep:.0%}** of customers are repeat buyers, but they generate **{rev_rep:.0%}** of revenue ({ord_rep:.0%} of orders). Looking only at 2024-acquired customers with a full year of follow-up gives {share_rep24:.0%} repeat and {rev_rep24:.0%} of their revenue, so the picture is not an artefact of recent customers. For MNC, the business is a small loyal base on top of a large one-time crowd: converting even a few one-time buyers into second-order buyers is the biggest customer-side lever.""")

md("""### Q6 · Retention by monthly acquisition cohort (2024 cohorts)
*Method.* Cohort = month of the customer's first non-canceled order (the `signup_date` column is unreliable, see audit). Retention in month *k* = share of the cohort placing at least one order *k* months after acquisition.""")
code("""# [AI-assisted] Q6
o_ = nc[['customer_id', 'purchase_month', 'cohort_month']].copy()
o_['k'] = (o_.purchase_month.dt.year - o_.cohort_month.dt.year) * 12 + (o_.purchase_month.dt.month - o_.cohort_month.dt.month)
o_ = o_[o_.cohort_month.dt.year == 2024]; size = o_[o_.k == 0].groupby('cohort_month').customer_id.nunique()
act = o_.groupby(['cohort_month', 'k']).customer_id.nunique().unstack(); ret = act.div(size, axis=0).loc[:, 0:12]
ret.index = ret.index.astype(str)
fig, ax = plt.subplots(figsize=(11, 4.8)); im = ax.imshow(ret.iloc[:, 1:].values, cmap='Blues', aspect='auto', vmin=0, vmax=ret.iloc[:, 1:].values.max())
ax.set_xticks(range(12)); ax.set_xticklabels(range(1, 13)); ax.set_yticks(range(len(ret))); ax.set_yticklabels(ret.index); ax.set_xlabel('months since first order'); ax.grid(False)
for i_ in range(len(ret)):
    for j_ in range(12): ax.text(j_, i_, f'{ret.iloc[i_, j_+1]:.0%}', ha='center', va='center', fontsize=7.5, color='white' if ret.iloc[i_, j_+1] > .1 else 'black')
ax.set_title('Share of each 2024 cohort that orders again, by months since first order'); plt.colorbar(im, shrink=.8, format=pct0)
avg = ret.mean(); r1, r3, r6, r12 = avg[1], avg[3], avg[6], avg[12]; ever12 = (act.loc[:, 1:12].fillna(0).gt(0).sum(axis=1)).mean()
cum12 = o_[(o_.k >= 1) & (o_.k <= 12)].groupby('cohort_month').customer_id.nunique().div(size).mean()
callout(ax, f'Mean retention: M1 {r1:.1%}, M3 {r3:.1%}, M6 {r6:.1%}, M12 {r12:.1%}.\\nAll twelve rows look alike: no cohort is clearly better.', (0.02, -0.18))
m3lo, m3hi, m1lo, m1hi = ret[3].min(), ret[3].max(), ret[1].min(), ret[1].max()
print(f'mean month-k retention: M1 {r1:.1%} M3 {r3:.1%} M6 {r6:.1%} M12 {r12:.1%} | ordered again within 12 months: {cum12:.1%} of a cohort')
ret.round(3)""")
ans("""**Answer for the board (Q6).** Retention is low and fades with time: in month 1 only about **{r1:.0%}** of a cohort orders again, falling to {r6:.0%} by month 6 and {r12:.0%} by month 12; over the full year, **{cum12:.0%}** of a cohort comes back at least once. The twelve 2024 cohorts are almost identical (month-3 retention between {m3lo:.0%} and {m3hi:.0%}), so acquisition quality was stable and nothing changed in 2024 that moved loyalty. For MNC, customer value depends on acquisition volume more than on retention; a retention programme has large headroom but no track record yet.""")

md("""### Q7 · Do BIENVENUE10-acquired customers return as often as organic ones?
*Method.* Customers are grouped by whether their **first** non-canceled order used BIENVENUE10. Outcome: placed a second order within 180 days (an equal observation window; only customers acquired by 30 June 2025 are included). Chi-square test, difference in proportions with 95% CI and relative risk. We also report the simpler "≥ 2 orders ever" rate.""")
code("""# [AI-assisted] Q7
first = nc[nc.customer_order_rank == 1][['customer_id', 'order_purchase_ts', 'order_value', 'acquired_bienvenue10']].copy()
nxt = nc[nc.customer_order_rank == 2].set_index('customer_id').order_purchase_ts
first['days_to_2nd'] = (first.customer_id.map(nxt) - first.order_purchase_ts).dt.total_seconds() / 86400
first['back180'] = first.days_to_2nd.le(180)
elig = first[first.order_purchase_ts <= '2025-06-30']; g1 = elig[elig.acquired_bienvenue10]; g0 = elig[~elig.acquired_bienvenue10]
k1, n1, k0, n0 = g1.back180.sum(), len(g1), g0.back180.sum(), len(g0)
chi2, p7, _, _ = stats.chi2_contingency([[k1, n1 - k1], [k0, n0 - k0]], correction=False)
d7, d7lo, d7hi = prop_diff_ci(k1, n1, k0, n0); rr7, rrlo, rrhi = rel_risk_ci(k1, n1, k0, n0)
ever1 = first[first.acquired_bienvenue10].customer_id.map(cust.n).ge(2).mean(); ever0 = first[~first.acquired_bienvenue10].customer_id.map(cust.n).ge(2).mean()
aov1, aov0 = g1.order_value.mean(), g0.order_value.mean(); share_promo = first.acquired_bienvenue10.mean()
print(f'BIENVENUE10: {k1:,}/{n1:,} = {k1/n1:.1%} | organic: {k0:,}/{n0:,} = {k0/n0:.1%} | chi2={chi2:.1f}, p={p7:.2g}')
print(f'diff {d7*100:+.1f} pp (95% CI {d7lo*100:+.1f} to {d7hi*100:+.1f}) | relative risk {rr7:.2f} (95% CI {rrlo:.2f}-{rrhi:.2f}) | ≥2 orders ever: {ever1:.1%} vs {ever0:.1%}')
fig, ax = plt.subplots(figsize=(6.5, 4.2)); ci1, ci0 = wilson(k1, n1), wilson(k0, n0)
ax.bar(['BIENVENUE10', 'Organic'], [k1 / n1, k0 / n0], color=[RED, NAVY], width=.5, yerr=[[k1 / n1 - ci1[0], k0 / n0 - ci0[0]], [ci1[1] - k1 / n1, ci0[1] - k0 / n0]], capsize=6)
for x, v in enumerate([k1 / n1, k0 / n0]): ax.text(x, v + .035, f'{v:.1%}', ha='center', fontweight='bold')
ax.yaxis.set_major_formatter(pct0); ax.set_ylabel('placed a 2nd order within 180 days'); ax.set_title('Welcome-discount customers return less'); ax.set_ylim(0, .5)
callout(ax, f'Gap {d7*100:+.1f} pp; relative risk {rr7:.2f}.\\nFirst-order AOV: promo ${aov1:.0f} vs ${aov0:.0f}.', (0.35, 0.97))""")
ans("""**Answer for the board (Q7).** No: customers acquired with BIENVENUE10 return **{abs(d7)*100:.0f} percentage points less often** ({k1/n1:.0%} vs {k0/n0:.0%} within 180 days; range {d7lo*100:+.0f} to {d7hi*100:+.0f} pp), i.e. they are only **{rr7:.2f}×** as likely to come back, and the same pattern holds for "≥ 2 orders ever" ({ever1:.0%} vs {ever0:.0%}). {share_promo:.0%} of all customers were acquired this way. For MNC, the welcome discount buys first orders, not loyal customers; each promo-acquired customer is worth materially less, so the true acquisition cost is higher than it looks. (This is an observational comparison: promo users may differ from organic ones, so only an A/B test can prove the discount causes the gap.)""")

md("""### Q8 · Concentration of customer value; what distinguishes top-decile customers
*Method.* Lorenz curve and Gini of customer GMV; top decile = customers at or above the 90th percentile of lifetime GMV. We compare their behaviour with the rest (orders, basket, category mix, channel, acquisition, lateness).""")
code("""# [AI-assisted] Q8
cv = nc.groupby('customer_id').agg(n=('order_id', 'size'), gmv=('order_value', 'sum'), app=('channel', lambda s: (s == 'app').mean()),
        late=('is_late', 'mean'), bv=('acquired_bienvenue10', 'first'), big=('main_category', lambda s: s.isin(['Électronique', 'Meubles', 'Informatique']).mean()),
        mtl=('region', lambda s: (s == 'Montréal').mean()))
cv['aov'] = cv.gmv / cv.n; cv['top'] = cv.gmv >= cv.gmv.quantile(.9)
gini_c = gini(cv.gmv); top_share = cv.gmv[cv.top].sum() / cv.gmv.sum(); top20 = cv.gmv.nlargest(int(len(cv) * .2)).sum() / cv.gmv.sum(); bot50 = cv.gmv.nsmallest(int(len(cv) * .5)).sum() / cv.gmv.sum()
prof = cv.groupby('top')[['n', 'aov', 'big', 'app', 'bv', 'late', 'mtl']].mean().T; prof.columns = ['rest', 'top_decile']; prof['ratio'] = prof.top_decile / prof.rest
prof.index = ['orders per customer', 'average order value ($)', 'share of orders in big-ticket categories', 'share of orders on app', 'acquired with BIENVENUE10', 'share of orders late', 'share of orders from Montréal']
x_, y_ = lorenz(cv.gmv.values); fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.5))
ax[0].plot(x_, y_, color=NAVY, lw=2); ax[0].plot([0, 1], [0, 1], color=GREY, ls='--'); ax[0].set_title(f'Lorenz curve of customer GMV (Gini {gini_c:.2f})')
ax[0].set_xlabel('share of customers'); ax[0].set_ylabel('share of GMV'); ax[0].xaxis.set_major_formatter(pct0); ax[0].yaxis.set_major_formatter(pct0)
callout(ax[0], f'Top 10% of customers = {top_share:.0%} of GMV;\\ntop 20% = {top20:.0%}; bottom 50% = {bot50:.0%}.')
pr = prof.loc[['orders per customer', 'average order value ($)', 'share of orders in big-ticket categories', 'acquired with BIENVENUE10', 'share of orders on app', 'share of orders late'], 'ratio']
ax[1].barh(pr.index[::-1], pr.values[::-1], color=[NAVY if v > 1.15 else GREY for v in pr.values[::-1]]); ax[1].axvline(1, color=RED, ls='--'); ax[1].set_title('Top-decile ÷ rest (1 = no difference)')
for yv, v in enumerate(pr.values[::-1]): ax[1].text(v + .04, yv, f'{v:.1f}x', va='center', fontsize=8.5)
callout(ax[1], 'Top customers order far more often and buy\\nbigger tickets; channel and lateness do not differ.', (0.3, 0.2)); plt.tight_layout()
print(f'Gini {gini_c:.3f}'); prof.round(3)""")
ans("""**Answer for the board (Q8).** Customer value is concentrated: the top 10% of customers generate **{top_share:.0%}** of GMV (top 20%: {top20:.0%}; bottom half: only {bot50:.0%}), Gini = {gini_c:.2f}. What sets them apart is behaviour, not channel or service: they place **{prof.loc['orders per customer','ratio']:.1f}×** as many orders ({prof.loc['orders per customer','top_decile']:.1f} vs {prof.loc['orders per customer','rest']:.1f}), at a **{prof.loc['average order value ($)','ratio']:.1f}×** larger basket, with more big-ticket purchases, and they are less likely to have come through BIENVENUE10. For MNC, protecting and growing this high-frequency, big-ticket segment (electronics, furniture, computing) matters more than broad discounting.""")
