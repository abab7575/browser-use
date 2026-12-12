"""Shared settings: study area, CRS, paths, and STAC helpers."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
CACHE = DATA / 's2cache'
OUT = ROOT / 'outputs'

os.environ.setdefault('CURL_CA_BUNDLE', '/root/.ccr/ca-bundle.crt')
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
os.environ.setdefault('CPL_VSIL_CURL_ALLOWED_EXTENSIONS', '.tif,.TIF,.tiff')
os.environ.setdefault('GDAL_HTTP_MAX_RETRY', '5')
os.environ.setdefault('GDAL_HTTP_RETRY_DELAY', '2')

# Study area: user's box lat 53.67-53.72, lon -6.55 to -6.38, padded ~700 m so the
# high-pass filter has context at the edges. Analysis/random points use the unpadded box.
AOI_LONLAT = (-6.55, 53.67, -6.38, 53.72)
PAD_LONLAT = (-6.56, 53.664, -6.37, 53.726)
CRS = 'EPSG:32629'  # UTM 29N, native CRS of Sentinel-2 tile 29UPV

# band name -> (Earth Search asset key, Planetary Computer asset key)
BANDS = {
	'B02': ('blue', 'B02'),
	'B03': ('green', 'B03'),
	'B04': ('red', 'B04'),
	'B05': ('rededge1', 'B05'),
	'B06': ('rededge2', 'B06'),
	'B07': ('rededge3', 'B07'),
	'B08': ('nir', 'B08'),
	'B8A': ('nir08', 'B8A'),
	'SCL': ('scl', 'SCL'),
}
# SCL classes treated as clear: 4 vegetation, 5 bare soil, 6 water
CLEAR_SCL = (4, 5, 6)

ES_URL = 'https://earth-search.aws.element84.com/v1'
PC_URL = 'https://planetarycomputer.microsoft.com/api/stac/v1'


def utm_bounds(lonlat=PAD_LONLAT):
	from pyproj import Transformer

	t = Transformer.from_crs('EPSG:4326', CRS, always_xy=True)
	xs, ys = zip(*[t.transform(x, y) for x in (lonlat[0], lonlat[2]) for y in (lonlat[1], lonlat[3])])
	# snap to 20 m grid so 10 m and 20 m bands align exactly
	return (min(xs) // 20 * 20, min(ys) // 20 * 20, (max(xs) // 20 + 1) * 20, (max(ys) // 20 + 1) * 20)


def search_items(year: int):
	"""Return list of (source, item) for May-Sep of a year, one item per date."""
	from pystac_client import Client

	dt = f'{year}-05-01/{year}-09-30'
	bbox = list(PAD_LONLAT)
	if year == 2018:
		c = Client.open(ES_URL)
		items = list(c.search(collections=['sentinel-2-l2a'], bbox=bbox, datetime=dt).items())
		by_date = {}
		for it in items:
			d = it.datetime.date()
			# prefer the reprocessed "_1_" item if both exist for a date
			if d not in by_date or '_1_' in it.id:
				by_date[d] = it
		return [('earthsearch', by_date[d]) for d in sorted(by_date)]
	import planetary_computer as pc

	c = Client.open(PC_URL, modifier=pc.sign_inplace)
	items = list(c.search(collections=['sentinel-2-l2a'], bbox=bbox, datetime=dt).items())
	by_date = {}
	for it in items:
		by_date.setdefault(it.datetime.date(), it)
	return [('planetary', by_date[d]) for d in sorted(by_date)]


def href(source: str, item, band: str) -> str:
	key = BANDS[band][0 if source == 'earthsearch' else 1]
	return item.assets[key].href


def needs_offset(source: str, item) -> bool:
	"""Processing baseline >= 04.00 adds +1000 DN to reflectance unless already removed."""
	pb = float(item.properties.get('s2:processing_baseline', '0') or 0)
	if pb < 4.0:
		return False
	return not item.properties.get('earthsearch:boa_offset_applied', False)
