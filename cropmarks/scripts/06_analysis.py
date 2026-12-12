"""Steps 5-6: indices, local detrending, difference image, and validation against known sites.

Pre-registered choices (fixed before looking at any site scores):
  - primary index: NDRE65 = (B06-B05)/(B06+B05); secondary NDVI, NDRE (B8A,B05)
  - detrend: residual from a 150 m (15 px) moving median, scaled by a robust SD (1.4826*MAD) over clear
    agricultural pixels -> z
  - site score = 90th percentile of z in a disk of radius size/2 + 20 m (min 40 m); positive = greener
  - pixel valid: SCL in {4,5}, with clouds (8,9,10) and shadows (3) dilated by 50 m
  - site/point scored on a date only if >= 90% of its disk is valid
  - 300 random points: unpadded study box, WorldCover cropland or grassland, >= 250 m from every SMR record
  - primary dates: 2018 with study-area clear fraction >= 0.80; secondary: >= 0.40
  - stress window from outputs/stress_window.json; peak date = usable primary 2018 date with highest model SMD
  - wet-year reference: median of 2016/2017 dates between 1 Jun and 10 Aug
"""

import itertools
import json
import sys

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy import ndimage, stats

from common import AOI_LONLAT, CACHE, CRS, DATA, OUT, utm_bounds

# MODE 'prereg' = the pre-registered analysis. MODE 'posthoc' = sensitivity analysis chosen AFTER seeing
# prereg results: (1) two-sided score (90th pct of |z|) so parch marks (browner) count too; (2) non-field
# pixels (WorldCover tree/shrub/built-up/water/bare, +20 m) masked so hedgerows don't dominate; (3) each
# site compared only with random points of the same WorldCover class; disk validity threshold 0.6.
MODE = sys.argv[1] if len(sys.argv) > 1 else 'prereg'
assert MODE in ('prereg', 'posthoc')
SUFFIX = '' if MODE == 'prereg' else '_posthoc'
MIN_VALID = 0.9 if MODE == 'prereg' else 0.6
FIELD_MASK = None

rng = np.random.default_rng(20180710)
INDICES = ['NDRE65', 'NDVI', 'NDRE']
PRIMARY_INDEX = 'NDRE65'
N_RANDOM = 300
MEDIAN_PX = 15

B = utm_bounds()
NX, NY = int((B[2] - B[0]) / 10), int((B[3] - B[1]) / 10)
to_utm = Transformer.from_crs('EPSG:4326', CRS, always_xy=True)


def rc(lon, lat):
	x, y = to_utm.transform(lon, lat)
	return (B[3] - y) / 10 - 0.5, (x - B[0]) / 10 - 0.5  # fractional row, col of pixel centres


def load(date):
	d = np.load(CACHE / f'{date}.npz')
	return {k: d[k] for k in d.files}


def indices(d):
	nd = lambda a, b: (a - b) / (a + b)  # noqa: E731
	return {'NDRE65': nd(d['B06'], d['B05']), 'NDVI': nd(d['B08'], d['B04']), 'NDRE': nd(d['B8A'], d['B05'])}


def valid_mask(scl):
	bad = np.isin(scl, (3, 8, 9, 10))
	bad = ndimage.binary_dilation(bad, iterations=5)
	v = np.isin(scl, (4, 5)) & ~bad
	if FIELD_MASK is not None:
		v &= FIELD_MASK
	return v


def detrend(img, valid, agri):
	"""Local high-pass: subtract 150 m moving median (computed with invalid pixels filled by a smooth fill)."""
	filled = np.where(valid, img, np.nan)
	fill_val = np.nanmedian(filled)
	work = np.where(np.isnan(filled), fill_val, filled)
	bg = ndimage.median_filter(work, size=MEDIAN_PX, mode='reflect')
	r = img - bg
	sel = valid & agri & np.isfinite(r)
	med = np.median(r[sel])
	sd = 1.4826 * np.median(np.abs(r[sel] - med))
	z = (r - med) / sd
	z[~valid] = np.nan
	return z


def disk_offsets(radius_m):
	rp = radius_m / 10
	k = int(np.ceil(rp))
	dy, dx = np.mgrid[-k : k + 1, -k : k + 1]
	m = dy**2 + dx**2 <= rp**2
	return dy[m], dx[m]


def score_points(z, rows, cols, radius_m):
	dy, dx = disk_offsets(radius_m)
	out = np.full(len(rows), np.nan)
	for i, (r, c) in enumerate(zip(np.round(rows).astype(int), np.round(cols).astype(int))):
		rr, cc = r + dy, c + dx
		ok = (rr >= 0) & (rr < NY) & (cc >= 0) & (cc < NX)
		vals = z[rr[ok], cc[ok]]
		if ok.mean() < 1 or np.isfinite(vals).mean() < MIN_VALID:
			continue
		out[i] = np.nanpercentile(np.abs(vals) if MODE == 'posthoc' else vals, 90)
	return out


def site_radius(size_m):
	return max(size_m / 2 + 20, 40)


def make_random_points(agri, sites, smr):
	w, s, e, n = AOI_LONLAT
	pts = []
	smr_rc = np.array([rc(lo, la) for lo, la in zip(smr.LONGITUDE, smr.LATITUDE)])
	site_rc = np.array([rc(lo, la) for lo, la in zip(sites.lon, sites.lat)])
	excl = np.vstack([smr_rc, site_rc])
	while len(pts) < N_RANDOM:
		lon, lat = rng.uniform(w, e), rng.uniform(s, n)
		r, c = rc(lon, lat)
		if not agri[int(round(r)), int(round(c))]:
			continue
		if np.min(np.hypot(excl[:, 0] - r, excl[:, 1] - c)) * 10 < 250:
			continue
		if pts and np.min(np.hypot(np.array(pts)[:, 2] - r, np.array(pts)[:, 3] - c)) * 10 < 100:
			continue
		pts.append((lon, lat, r, c))
	return pd.DataFrame(pts, columns=['lon', 'lat', 'row', 'col'])


def auc(site_scores, rand_scores):
	a, b = site_scores[np.isfinite(site_scores)], rand_scores[np.isfinite(rand_scores)]
	if len(a) < 3 or len(b) < 50:
		return np.nan, np.nan, len(a)
	u = stats.mannwhitneyu(a, b, alternative='greater')
	return u.statistic / (len(a) * len(b)), u.pvalue, len(a)


def main():
	OUT.mkdir(exist_ok=True)
	sites_all = pd.read_csv(DATA.parent / 'known_sites.csv')
	sites = sites_all[sites_all.tier.isin(['primary', 'secondary'])].reset_index(drop=True)
	smr = pd.read_csv(DATA / 'smr_all_in_box.csv')
	wc = np.load(DATA / 'worldcover.npy')
	agri = np.isin(wc, (30, 40))
	global FIELD_MASK
	if MODE == 'posthoc':
		FIELD_MASK = ~ndimage.binary_dilation(~agri, iterations=2)
	sites[['row', 'col']] = [rc(lo, la) for lo, la in zip(sites.lon, sites.lat)]
	sites['landcover'] = [{30: 'grassland', 40: 'cropland', 10: 'tree', 50: 'built-up'}.get(int(wc[int(round(r)), int(round(c))]), 'other') for r, c in zip(sites.row, sites.col)]
	rand = make_random_points(agri, sites, smr)
	rand['landcover'] = ['cropland' if wc[int(round(r)), int(round(c))] == 40 else 'grassland' for r, c in zip(rand.row, rand.col)]
	rand.to_csv(OUT / ('random_points.csv'.replace('.', SUFFIX + '.', 1)), index=False)
	sites.to_csv(OUT / ('sites_scored_meta.csv'.replace('.', SUFFIX + '.', 1)), index=False)

	inv = pd.read_csv(DATA / 'scene_inventory.csv')
	inv = inv[[(CACHE / f'{d}.npz').exists() for d in inv.date]].copy()
	smd = pd.read_csv(OUT / 'smd_dunsany.csv', parse_dates=['date']).set_index('date')
	win = json.loads((OUT / 'stress_window.json').read_text())
	ws, we = pd.Timestamp(win['window_start']), pd.Timestamp(win['window_end'])
	inv['smd_model'] = [smd.loc[pd.Timestamp(d), 'smd_model'] if pd.Timestamp(d) in smd.index else np.nan for d in inv.date]
	inv['in_window'] = [(inv.year.iloc[i] == 2018) and ws <= pd.Timestamp(d) <= we for i, d in enumerate(inv.date)]
	inv['primary_date'] = inv.aoi_clear_frac >= 0.80

	radii = sorted({site_radius(s) for s in sites.size_m})
	site_scores, rand_scores, zstore = {}, {}, {}
	for date in inv.date:
		d = load(date)
		valid = valid_mask(d['SCL'])
		for name, img in indices(d).items():
			z = detrend(img, valid & np.isfinite(img), agri)
			if name == PRIMARY_INDEX or date.startswith('2018'):
				zstore[(date, name)] = z.astype(np.float32)
			rs = {rad: score_points(z, rand.row.values, rand.col.values, rad) for rad in radii}
			ss = np.array([score_points(z, [r], [c], site_radius(sz))[0] for r, c, sz in zip(sites.row, sites.col, sites.size_m)])
			site_scores[(date, name)] = ss
			rand_scores[(date, name)] = rs
		print('scored', date, flush=True)

	# --- difference image: 2018 peak-stress date minus wet-year median (raw index), then detrended ---
	prim18 = inv[(inv.year == 2018) & inv.primary_date & inv.in_window]
	peak_date = prim18.sort_values('smd_model').date.iloc[-1]
	wet = inv[(inv.year < 2018) & inv.primary_date & inv.date.str[5:].between('06-01', '08-10')].date.tolist()
	diff_dates = {'peak_date': peak_date, 'wet_reference_dates': wet}
	d18 = load(peak_date)
	v18 = valid_mask(d18['SCL'])
	i18 = indices(d18)
	wet_stack = {n: [] for n in INDICES}
	for wd in wet:
		dw = load(wd)
		vw = valid_mask(dw['SCL'])
		for n, img in indices(dw).items():
			wet_stack[n].append(np.where(vw, img, np.nan))
	for n in INDICES:
		ref = np.nanmedian(np.stack(wet_stack[n]), axis=0)
		diff = i18[n] - ref
		vd = v18 & np.isfinite(diff)
		z = detrend(diff, vd, agri)
		key = ('DIFF', n)
		zstore[key] = z.astype(np.float32)
		site_scores[key] = np.array([score_points(z, [r], [c], site_radius(sz))[0] for r, c, sz in zip(sites.row, sites.col, sites.size_m)])
		rand_scores[key] = {rad: score_points(z, rand.row.values, rand.col.values, rad) for rad in radii}

	# --- percentile ranks + AUC ---
	recs, per_site = [], []
	prim_mask = (sites.tier == 'primary').values
	for (date, name), ss in site_scores.items():
		pct = np.full(len(sites), np.nan)
		for i, sz in enumerate(sites.size_m):
			rsc = rand_scores[(date, name)][site_radius(sz)]
			if MODE == 'posthoc':
				rsc = rsc[(rand.landcover == sites.landcover[i]).values]
			rsc = rsc[np.isfinite(rsc)]
			if np.isfinite(ss[i]) and len(rsc) >= 40:
				pct[i] = (rsc < ss[i]).mean()
		# AUC on percentile scale = mean over sites of percentile (handles per-site radii)
		p_prim = pct[prim_mask]
		ok = np.isfinite(p_prim)
		n_ok = int(ok.sum())
		mean_pct = float(np.mean(p_prim[ok])) if n_ok >= 3 else np.nan
		# p-value: under null each site percentile ~ U(0,1); one-sided test of the mean (Irwin-Hall via normal approx)
		pval = float(1 - stats.norm.cdf((mean_pct - 0.5) / np.sqrt(1 / 12 / n_ok))) if n_ok >= 3 else np.nan
		top10 = int((p_prim[ok] >= 0.9).sum())
		row = inv[inv.date == date]
		recs.append(
			{
				'date': date,
				'index': name,
				'year': 2018 if date == 'DIFF' else int(date[:4]),
				'smd_model': float(row.smd_model.iloc[0]) if len(row) else np.nan,
				'aoi_clear': float(row.aoi_clear_frac.iloc[0]) if len(row) else np.nan,
				'primary_date': bool(row.primary_date.iloc[0]) if len(row) else True,
				'in_window': bool(row.in_window.iloc[0]) if len(row) else True,
				'n_sites_scored': n_ok,
				'AUC_mean_pct': round(mean_pct, 3),
				'p_one_sided': pval,
				'n_sites_top10pct': top10,
				'secondary_mean_pct': round(float(np.nanmean(pct[~prim_mask])), 3) if np.isfinite(pct[~prim_mask]).any() else np.nan,
			}
		)
		for i in range(len(sites)):
			per_site.append({'date': date, 'index': name, 'site_id': sites.site_id[i], 'score_z': ss[i], 'percentile_vs_random': pct[i]})
	res = pd.DataFrame(recs).sort_values(['index', 'date'])
	res.to_csv(OUT / ('auc_by_date.csv'.replace('.', SUFFIX + '.', 1)), index=False)
	ps = pd.DataFrame(per_site)
	ps.to_csv(OUT / ('site_percentiles_by_date.csv'.replace('.', SUFFIX + '.', 1)), index=False)

	# --- timing tests (2018 only) ---
	timing = {'difference_image_dates': diff_dates}
	for name in INDICES:
		r18 = res[(res['index'] == name) & (res.year == 2018) & (res.date != 'DIFF')].dropna(subset=['AUC_mean_pct'])
		for label, sub in [('primary_dates', r18[r18.primary_date]), ('all_dates_ge40pct_clear', r18)]:
			inw, outw = sub[sub.in_window].AUC_mean_pct.values, sub[~sub.in_window].AUC_mean_pct.values
			obs = inw.mean() - outw.mean() if len(inw) and len(outw) else np.nan
			allv = sub.AUC_mean_pct.values
			k = len(inw)
			if 0 < k < len(allv):
				combos = list(itertools.combinations(range(len(allv)), k))
				if len(combos) > 20000:
					combos = [tuple(rng.choice(len(allv), k, replace=False)) for _ in range(20000)]
				null = np.array([allv[list(c)].mean() - np.delete(allv, list(c)).mean() for c in combos])
				p_perm = float((null >= obs - 1e-12).mean())
			else:
				p_perm = np.nan
			rho, p_rho = stats.spearmanr(sub.smd_model, sub.AUC_mean_pct) if len(sub) > 3 else (np.nan, np.nan)
			timing[f'{name}_{label}'] = {
				'n_in_window': int(len(inw)),
				'n_outside': int(len(outw)),
				'mean_AUC_in_window': round(float(inw.mean()), 3) if len(inw) else None,
				'mean_AUC_outside': round(float(outw.mean()), 3) if len(outw) else None,
				'difference': round(float(obs), 3),
				'permutation_p_one_sided': p_perm,
				'spearman_AUC_vs_SMD': round(float(rho), 3),
				'spearman_p': float(p_rho),
			}
		# drought vs wet years: same index, primary dates
		rw = res[(res['index'] == name) & (res.year < 2018) & res.primary_date].AUC_mean_pct.dropna()
		r18w = r18[r18.primary_date & r18.in_window].AUC_mean_pct
		timing[f'{name}_2018window_vs_wetyears'] = {
			'mean_AUC_2018_window': round(float(r18w.mean()), 3),
			'mean_AUC_2016_2017': round(float(rw.mean()), 3),
			'n_wet_dates': int(len(rw)),
			'mannwhitney_p_one_sided': float(stats.mannwhitneyu(r18w, rw, alternative='greater').pvalue) if len(rw) and len(r18w) else None,
		}
	(OUT / ('timing_test.json'.replace('.', SUFFIX + '.', 1))).write_text(json.dumps(timing, indent=1))
	np.savez_compressed(DATA / f'zmaps{SUFFIX}.npz', **{f'{d}|{n}': z for (d, n), z in zstore.items()})
	pd.set_option('display.width', 220)
	print(res[res['index'] == PRIMARY_INDEX].to_string())
	print(json.dumps(timing, indent=1))
	print(sites[['site_id', 'smr', 'tier', 'landcover']].to_string())


if __name__ == '__main__':
	main()
