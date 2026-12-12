"""Step 4b: download band subsets for usable dates onto a common 10 m UTM grid.

Selection rules (fixed before analysis):
  2018: study-area clear fraction >= 0.40 (primary analysis later uses >= 0.80)
  2016/2017 baselines: clear fraction >= 0.80
Saved as data/s2cache/<date>.npz with surface reflectance (float32, 0-1) and SCL.
"""

import concurrent.futures as cf

import numpy as np
import pandas as pd
import rioxarray
from pystac import Item

from common import BANDS, CACHE, CRS, DATA, href, needs_offset, search_items, utm_bounds


def read_band(url, bounds, res):
	for attempt in range(4):
		try:
			da = rioxarray.open_rasterio(url)
			assert str(da.rio.crs) == CRS
			assert abs(da.rio.resolution()[0]) == res, (url, da.rio.resolution())
			return da.rio.clip_box(*bounds).values[0]
		except Exception as e:  # noqa: BLE001
			err = e
	raise err


def fetch(source, item: Item):
	b = utm_bounds()
	nx, ny = int((b[2] - b[0]) / 10), int((b[3] - b[1]) / 10)
	out = {}
	off = 1000 if needs_offset(source, item) else 0
	for band in BANDS:
		res = 10 if band in ('B02', 'B03', 'B04', 'B08') else 20
		# clip_box includes pixels touching the edge; shrink by half a pixel to get an exact window
		arr = read_band(href(source, item, band), (b[0] + 1, b[1] + 1, b[2] - 1, b[3] - 1), res)
		if res == 20:
			arr = np.repeat(np.repeat(arr, 2, axis=0), 2, axis=1)
		assert arr.shape == (ny, nx), (band, arr.shape, (ny, nx))
		if band == 'SCL':
			out[band] = arr.astype(np.uint8)
		else:
			refl = (arr.astype(np.float32) - off) / 10000.0
			refl[arr == 0] = np.nan
			out[band] = refl
	return out


def main():
	CACHE.mkdir(parents=True, exist_ok=True)
	inv = pd.read_csv(DATA / 'scene_inventory.csv')
	keep = inv[((inv.year == 2018) & (inv.aoi_clear_frac >= 0.40)) | ((inv.year < 2018) & (inv.aoi_clear_frac >= 0.80))]
	wanted = set(keep.date)
	print(len(wanted), 'dates to fetch')
	jobs = []
	for year in (2016, 2017, 2018):
		for source, it in search_items(year):
			d = str(it.datetime.date())
			if d in wanted and not (CACHE / f'{d}.npz').exists():
				jobs.append((d, source, it))

	def run(job):
		d, source, it = job
		data = fetch(source, it)
		np.savez_compressed(CACHE / f'{d}.npz', **data)
		return d

	with cf.ThreadPoolExecutor(4) as ex:
		for d in ex.map(run, jobs):
			print('saved', d, flush=True)
	b = utm_bounds()
	(CACHE / 'grid.txt').write_text(f'{CRS} {b[0]} {b[1]} {b[2]} {b[3]} 10\n')


if __name__ == '__main__':
	main()
