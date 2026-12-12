"""Land cover (ESA WorldCover 2021, 10 m) on the analysis grid, plus all SMR monument points in the box
(used to keep random background points away from any recorded archaeology)."""

import json
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
import rioxarray
import xarray as xr
from rasterio.enums import Resampling

from common import CRS, DATA, PAD_LONLAT, utm_bounds

WC_URL = 'https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N51W009_Map.tif'
SMR_URL = 'https://services-eu1.arcgis.com/HyjXgkV6KGMSF3jt/arcgis/rest/services/SMROpenData/FeatureServer/0/query'


def main():
	b = utm_bounds()
	nx, ny = int((b[2] - b[0]) / 10), int((b[3] - b[1]) / 10)
	xs = b[0] + 5 + 10 * np.arange(nx)
	ys = b[3] - 5 - 10 * np.arange(ny)
	template = xr.DataArray(np.zeros((ny, nx), np.uint8), coords={'y': ys, 'x': xs}, dims=('y', 'x')).rio.write_crs(CRS)
	wc = rioxarray.open_rasterio(WC_URL).rio.clip_box(PAD_LONLAT[0] - 0.01, PAD_LONLAT[1] - 0.01, PAD_LONLAT[2] + 0.01, PAD_LONLAT[3] + 0.01)
	wc = wc.rio.reproject_match(template, resampling=Resampling.nearest).values[0]
	assert wc.shape == (ny, nx)
	np.save(DATA / 'worldcover.npy', wc)
	classes = {10: 'tree', 20: 'shrub', 30: 'grassland', 40: 'cropland', 50: 'built-up', 60: 'bare', 80: 'water', 90: 'wetland'}
	u, c = np.unique(wc, return_counts=True)
	print({classes.get(k, k): round(v / wc.size, 3) for k, v in zip(u, c)})

	q = {
		'where': '1=1',
		'geometry': ','.join(map(str, PAD_LONLAT)),
		'geometryType': 'esriGeometryEnvelope',
		'inSR': '4326',
		'spatialRel': 'esriSpatialRelIntersects',
		'outFields': 'SMRS,MONUMENT_CLASS,TOWNLAND,LATITUDE,LONGITUDE',
		'returnGeometry': 'false',
		'resultRecordCount': '2000',
		'f': 'json',
	}
	with urllib.request.urlopen(SMR_URL + '?' + urllib.parse.urlencode(q), timeout=120) as r:
		feats = json.load(r)['features']
	smr = pd.DataFrame([f['attributes'] for f in feats])
	smr.to_csv(DATA / 'smr_all_in_box.csv', index=False)
	print(len(smr), 'SMR records in padded box')


if __name__ == '__main__':
	main()
