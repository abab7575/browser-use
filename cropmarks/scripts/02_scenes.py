"""Step 4a: list every scene May-Sep 2016/2017/2018 and measure cloud cover over the study area itself
(using the per-pixel scene classification layer, SCL), not just the tile-level figure."""

import concurrent.futures as cf

import numpy as np
import pandas as pd
import rioxarray
from pyproj import Transformer

from common import AOI_LONLAT, CLEAR_SCL, CRS, DATA, href, search_items, utm_bounds


def aoi_clear_fraction(source, item):
	b = utm_bounds(AOI_LONLAT)
	for attempt in range(3):
		try:
			da = rioxarray.open_rasterio(href(source, item, 'SCL'))
			assert str(da.rio.crs) == CRS, da.rio.crs
			scl = da.rio.clip_box(*b).values[0]
			break
		except Exception as e:  # noqa: BLE001
			err = e
	else:
		return {'error': str(err)[:200]}
	n = scl.size
	return {
		'aoi_clear_frac': float(np.isin(scl, CLEAR_SCL).sum() / n),
		'aoi_nodata_frac': float((scl == 0).sum() / n),
		'aoi_cloud_frac': float(np.isin(scl, (8, 9, 10)).sum() / n),
		'aoi_shadow_frac': float((scl == 3).sum() / n),
	}


def main():
	rows = []
	for year in (2016, 2017, 2018):
		items = search_items(year)
		print(year, len(items), 'dates')
		with cf.ThreadPoolExecutor(6) as ex:
			res = list(ex.map(lambda si: aoi_clear_fraction(*si), items))
		for (source, it), r in zip(items, res):
			rows.append(
				{
					'date': str(it.datetime.date()),
					'year': year,
					'source': source,
					'item_id': it.id,
					'tile_cloud_pct': round(it.properties['eo:cloud_cover'], 1),
					'processing_baseline': it.properties.get('s2:processing_baseline'),
					**r,
				}
			)
	df = pd.DataFrame(rows)
	df.to_csv(DATA / 'scene_inventory.csv', index=False)
	pd.set_option('display.width', 200)
	print(df.drop(columns=['item_id']).round(3).to_string())


if __name__ == '__main__':
	main()
