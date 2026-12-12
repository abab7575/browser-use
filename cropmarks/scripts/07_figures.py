"""Step 7: figures. Maps of best dates with known sites marked, Newgrange close-ups, and the timing chart."""

import importlib
import json

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import CACHE, DATA, OUT

A = importlib.import_module('06_analysis')
sites = pd.read_csv(DATA.parent / 'known_sites.csv')
sites = sites[sites.tier.isin(['primary', 'secondary', 'reference'])].copy()
sites[['row', 'col']] = [A.rc(lo, la) for lo, la in zip(sites.lon, sites.lat)]
wc = np.load(DATA / 'worldcover.npy')
field = np.isin(wc, (30, 40))
Z = np.load(DATA / 'zmaps.npz')
TIER_STYLE = {'primary': ('#FFD400', 'o'), 'secondary': ('#00E5FF', 's'), 'reference': ('white', '*')}


def rgb(date):
	d = np.load(CACHE / f'{date}.npz')
	return np.clip(np.dstack([d['B04'], d['B03'], d['B02']]) / 0.16, 0, 1)


def mark(ax, r0=0, c0=0, scale=1.0, labels=True):
	for _, s in sites.iterrows():
		col, m = TIER_STYLE[s.tier]
		if labels and r0 and s.site_id not in ('S01', 'S16', 'S03', 'S05', 'S15', 'S17', 'S23'):
			labels_this = False
		else:
			labels_this = labels
		ax.scatter((s.col - c0) * scale, (s.row - r0) * scale, s=60, facecolors='none', edgecolors=col, marker=m, lw=1.4)
		if labels_this:
			ax.annotate(s.site_id, ((s.col - c0) * scale, (s.row - r0) * scale), xytext=(4, 4), textcoords='offset points', color=col, fontsize=7)


def overview(key, title, fname):
	z = np.where(field, Z[key], np.nan)
	fig, ax = plt.subplots(figsize=(14, 8.5))
	ax.set_facecolor('#444444')
	im = ax.imshow(z, cmap='RdBu_r', vmin=-3, vmax=3, interpolation='nearest')
	mark(ax)
	ax.set_title(title, fontsize=11)
	ax.set_xticks([]), ax.set_yticks([])
	cb = fig.colorbar(im, ax=ax, shrink=0.7)
	cb.set_label('local anomaly z (red = greener than surroundings, blue = browner)')
	ax.text(0.01, 0.01, 'Yellow circles: 2018 discoveries (primary)  ·  cyan squares: known pre-2018, visible 2018  ·  white star: Newgrange tomb\n'
		'Grey = not cropland/grassland or cloud.  10 m grid, ~12.8 × 7.4 km, north up.', transform=ax.transAxes, color='white', fontsize=8,
		bbox=dict(facecolor='black', alpha=0.6))
	fig.tight_layout()
	fig.savefig(OUT / fname, dpi=130)
	plt.close(fig)


def closeups():
	r, c = A.rc(-6.4755, 53.6900)
	r, c, h = int(r), int(c), 70
	dates = ['2017-07-17', '2018-05-28', '2018-06-22', '2018-06-30', '2018-07-10']
	fig, axes = plt.subplots(2, len(dates), figsize=(4 * len(dates), 8.4))
	for j, d in enumerate(dates):
		axes[0, j].imshow(rgb(d)[r - h : r + h, c - h : c + h], interpolation='nearest')
		axes[0, j].set_title(f'{d}  true colour' + ('  (wet year)' if d.startswith('2017') else ''), fontsize=9)
		axes[1, j].imshow(Z[f'{d}|NDRE65'][r - h : r + h, c - h : c + h], cmap='RdBu_r', vmin=-3, vmax=3, interpolation='nearest')
		axes[1, j].set_title('red-edge ND(B06,B05), detrended', fontsize=9)
		for k in (0, 1):
			mark(axes[k, j], r - h, c - h, labels=(k == 0))
			axes[k, j].set_xlim(-0.5, 2 * h - 0.5), axes[k, j].set_ylim(2 * h - 0.5, -0.5)
			axes[k, j].set_xticks([]), axes[k, j].set_yticks([])
	fig.suptitle('Newgrange floodplain, 1.4 × 1.4 km. S01 = henge-like enclosure ("Dronehenge", ME026-033); S16 = Site P (ME026-006, known since 1953).\n'
		'Site P appears as a parched (brown) ring only at peak 2018 stress; Dronehenge\'s narrow ditches are not resolved at 10 m.', fontsize=10)
	fig.tight_layout()
	fig.savefig(OUT / 'map_newgrange_closeups.png', dpi=130)
	plt.close(fig)


def timing_chart():
	smd = pd.read_csv(OUT / 'smd_dunsany.csv', parse_dates=['date'])
	smd = smd[smd.year == 2018].set_index('date')
	win = json.loads((OUT / 'stress_window.json').read_text())
	fig, axes = plt.subplots(1, 2, figsize=(14, 4.8), sharey=True)
	for ax, suffix, title in [(axes[0], '', 'Pre-registered analysis (greener-only score)'), (axes[1], '_posthoc', 'Post-hoc sensitivity (two-sided, hedges masked, land-cover matched)')]:
		res = pd.read_csv(OUT / f'auc_by_date{suffix}.csv')
		ax2 = ax.twinx()
		ax2.fill_between(smd.index, smd.smd_model, color='#E45756', alpha=0.12)
		ax2.set_ylim(0, 130)
		ax2.set_ylabel('modelled SMD 2018 (mm)', color='#E45756')
		ax.axvspan(pd.Timestamp(win['window_start']), pd.Timestamp(win['window_end']), color='#E45756', alpha=0.08)
		for name, colr in [('NDRE65', '#1f4e9c'), ('NDRE', '#59a14f'), ('NDVI', '#9c755f')]:
			r = res[(res['index'] == name) & (res.year == 2018) & (res.date != 'DIFF')].dropna(subset=['AUC_mean_pct'])
			r = r.assign(date=pd.to_datetime(r.date))
			p = r[r.primary_date]
			ax.plot(p.date, p.AUC_mean_pct, '-o', color=colr, label=f'{name} (≥80% clear)', ms=5, lw=1.2 if name != 'NDRE65' else 2)
			q = r[~r.primary_date]
			ax.scatter(q.date, q.AUC_mean_pct, facecolors='none', edgecolors=colr, s=30)
		ax.axhline(0.5, color='k', lw=0.8, ls='--')
		ax.set_ylim(0.1, 0.75)
		ax.set_title(title, fontsize=10)
		ax.set_ylabel('mean percentile of known sites vs random fields\n(0.5 = no better than chance)')
		ax.legend(fontsize=8, loc='upper left')
	fig.suptitle('Do the 14 known 2018 sites stand out, and does it depend on the date? (open circles = partly cloudy dates, ≥40% clear)', fontsize=10)
	fig.autofmt_xdate()
	fig.tight_layout()
	fig.savefig(OUT / 'timing_test_chart.png', dpi=130)
	plt.close(fig)


def main():
	overview('2018-07-10|NDRE65', '10 July 2018 (peak modelled stress, SMD ≈ 105 mm): red-edge ND(B06,B05), field-scale trend removed', 'map_2018-07-10_NDRE65.png')
	overview('2018-06-30|NDRE65', '30 June 2018 (in stress window): red-edge ND(B06,B05), field-scale trend removed', 'map_2018-06-30_NDRE65.png')
	overview('2018-06-22|NDRE65', '22 June 2018 (in stress window): red-edge ND(B06,B05), field-scale trend removed', 'map_2018-06-22_NDRE65.png')
	overview('DIFF|NDRE65', 'Difference image: 10 Jul 2018 minus median of 6 wet-year dates (Jun–Aug 2016/2017), red-edge ND(B06,B05), detrended', 'map_difference_2018peak_minus_wet.png')
	closeups()
	timing_chart()
	# true-colour overview for orientation
	fig, ax = plt.subplots(figsize=(14, 8.5))
	ax.imshow(rgb('2018-07-10'), interpolation='nearest')
	mark(ax)
	ax.set_title('10 July 2018 true colour (Sentinel-2 L2A, Earth Search) with known sites', fontsize=11)
	ax.set_xticks([]), ax.set_yticks([])
	fig.tight_layout()
	fig.savefig(OUT / 'map_2018-07-10_truecolour.png', dpi=130)


if __name__ == '__main__':
	main()
