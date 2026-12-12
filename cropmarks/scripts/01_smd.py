"""Step 3: simple soil moisture deficit (SMD) model from Met Éireann daily data.

Naive model:  SMD_t = clip(SMD_{t-1} + PE_t - rain_t, 0, CAP), reset to 0 on 1 April.
Main model (FAO-56 style water stress reduction): actual ET = PE * Ks, where Ks = 1 while
SMD <= RAW (= RAW_FRAC * CAP) and falls linearly to 0 as SMD approaches CAP.
v1 (naive) saturated at CAP from mid-June, giving a useless window; switched to the main model
BEFORE any imagery was downloaded.
The stress window (pre-registered before looking at imagery) = days in 2018 where
SMD >= WINDOW_FRAC * max(SMD 2018).
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CAP = 110.0  # mm, approx. max deficit for a free-draining Irish soil
WINDOW_FRAC = 0.8
RAW_FRAC = 0.5  # readily available water fraction (FAO-56 p ~ 0.5 for cereals/grass)
YEARS = [2016, 2017, 2018]


def load_met(path: Path) -> pd.DataFrame:
	lines = path.read_text().splitlines()
	header_idx = next(i for i, l in enumerate(lines) if l.startswith('date,'))
	df = pd.read_csv(path, skiprows=header_idx, low_memory=False)
	df['date'] = pd.to_datetime(df['date'], format='%d-%b-%Y')
	for c in ['rain', 'pe', 'smd_wd', 'smd_md', 'smd_pd']:
		df[c] = pd.to_numeric(df[c], errors='coerce')
	return df.set_index('date')


def run_smd(df: pd.DataFrame, year: int) -> pd.DataFrame:
	d = df.loc[f'{year}-04-01':f'{year}-09-30', ['rain', 'pe', 'smd_wd', 'smd_md', 'smd_pd']].copy()
	n_missing = int(d[['rain', 'pe']].isna().sum().sum())
	assert n_missing < 5, f'{year}: {n_missing} missing rain/pe values'
	d[['rain', 'pe']] = d[['rain', 'pe']].fillna(0)
	raw = RAW_FRAC * CAP
	smd, smd_n, out, out_n = 0.0, 0.0, [], []
	for pe, rain in zip(d['pe'], d['rain']):
		ks = 1.0 if smd <= raw else max(0.0, (CAP - smd) / (CAP - raw))
		smd = min(max(smd + pe * ks - rain, 0.0), CAP)
		smd_n = min(max(smd_n + pe - rain, 0.0), CAP)
		out.append(smd)
		out_n.append(smd_n)
	d['smd_model'] = out
	d['smd_naive'] = out_n
	return d


def main():
	out_dir = ROOT / 'outputs'
	out_dir.mkdir(exist_ok=True)
	stations = {'Dunsany': ROOT / 'data/met/dly1375.csv', 'Dublin Airport': ROOT / 'data/met/dly532.csv'}
	results = {}
	for name, path in stations.items():
		df = load_met(path)
		results[name] = {y: run_smd(df, y) for y in YEARS}

	dun = results['Dunsany']
	all_years = pd.concat({y: dun[y] for y in YEARS}, names=['year', 'date']).reset_index(level=0)
	all_years.to_csv(out_dir / 'smd_dunsany.csv')

	d18 = dun[2018]['smd_model']
	peak_val, peak_day = float(d18.max()), d18.idxmax()
	in_win = d18 >= WINDOW_FRAC * peak_val
	win_days = d18.index[in_win]
	# take the contiguous run containing the peak day
	runs = (in_win != in_win.shift()).cumsum()
	run_id = runs.loc[peak_day]
	win = d18.index[(runs == run_id) & in_win]
	window = {
		'station': 'Dunsany (1375)',
		'cap_mm': CAP,
		'window_frac': WINDOW_FRAC,
		'raw_frac': RAW_FRAC,
		'model': 'FAO-56 style Ks reduction',
		'peak_smd_mm': round(peak_val, 1),
		'peak_day': str(peak_day.date()),
		'window_start': str(win.min().date()),
		'window_end': str(win.max().date()),
		'all_days_above_threshold': [str(x.date()) for x in win_days],
	}
	(out_dir / 'stress_window.json').write_text(json.dumps(window, indent=1))

	summary = []
	for name, res in results.items():
		for y in YEARS:
			d = res[y]
			summary.append(
				{
					'station': name,
					'year': y,
					'rain_AprSep_mm': round(d['rain'].sum()),
					'pe_AprSep_mm': round(d['pe'].sum()),
					'max_smd_model': round(d['smd_model'].max(), 1),
					'max_smd_naive': round(d['smd_naive'].max(), 1),
					'date_max_smd_model': str(d['smd_model'].idxmax().date()),
					'days_smd_model_ge_75': int((d['smd_model'] >= 75).sum()),
					'max_smd_met_wd': d['smd_wd'].max(),
					'max_smd_met_md': d['smd_md'].max(),
					'corr_model_vs_met_wd': round(d['smd_model'].corr(d['smd_wd']), 3),
				}
			)
	pd.DataFrame(summary).to_csv(out_dir / 'smd_summary.csv', index=False)
	print(pd.DataFrame(summary).to_string())
	print(json.dumps({k: v for k, v in window.items() if k != 'all_days_above_threshold'}, indent=1))

	# --- plot ---
	fig, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=True, gridspec_kw={'height_ratios': [3, 1]})
	colors = {2016: '#4C78A8', 2017: '#72B7B2', 2018: '#E45756'}
	for y in YEARS:
		d = dun[y]
		x = d.index.day_of_year
		axes[0].plot(x, d['smd_model'], color=colors[y], lw=2.2 if y == 2018 else 1.5, label=f'{y} simple model (used)')
		if y == 2018:
			axes[0].plot(x, d['smd_naive'], color=colors[y], lw=0.8, ls=':', label='2018 naive running sum (rejected)')
		axes[0].plot(x, d['smd_wd'], color=colors[y], lw=1, ls='--', alpha=0.8, label=f'{y} Met Éireann (well-drained)')
		axes[1].bar(x, d['rain'], color=colors[y], alpha=0.5, width=1, label=f'{y} rain')
	ws, we = pd.Timestamp(window['window_start']).day_of_year, pd.Timestamp(window['window_end']).day_of_year
	axes[0].axvspan(ws, we, color='#E45756', alpha=0.12, label=f'2018 stress window ({window["window_start"]} – {window["window_end"]})')
	axes[0].axhline(CAP, color='grey', lw=0.8, ls=':')
	axes[0].set_ylabel('Soil moisture deficit (mm)')
	axes[0].set_title('Soil moisture deficit, Dunsany (Met Éireann station 1375), April–September')
	axes[0].legend(fontsize=8, ncol=2, loc='upper left')
	axes[1].set_ylabel('Daily rain (mm)')
	ticks = pd.date_range('2018-04-01', '2018-10-01', freq='MS')
	axes[1].set_xticks(ticks.day_of_year, ticks.strftime('%d %b'))
	axes[1].legend(fontsize=8)
	fig.tight_layout()
	fig.savefig(out_dir / 'soil_moisture_deficit.png', dpi=150)


if __name__ == '__main__':
	main()
