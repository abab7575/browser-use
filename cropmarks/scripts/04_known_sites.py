"""Step 2: write known_sites.csv. Coordinates come from the National Monuments Service SMR open data
(verified directly via the SMROpenData ArcGIS service) or from Davis & Rassmann 2021 (PPS) Table 1.
Locations estimated from text descriptions are listed but NOT used in scoring."""

import pandas as pd
from pyproj import Transformer

from common import AOI_LONLAT, ROOT

SMR = 'NMS Sites & Monuments Record open data (services-eu1.arcgis.com/HyjXgkV6KGMSF3jt/arcgis/rest/services/SMROpenData)'
INTERIM = 'Condit & Keegan (Dec 2018) NMS interim report: Aerial investigation and mapping of the Newgrange landscape, Brú na Bóinne (mirror: voicesfromthedawn.com/wp-content/sites/newgrange/bru-na-boinne-interim-report_web.pdf; archaeology.ie original now 404)'
PPS = 'Davis & Rassmann 2021, Beyond Newgrange, Proc. Prehistoric Society 87, doi:10.1017/ppr.2021.6, Table 1'
MURPHY = 'mythicalireland.com/blogs/ancient-sites/dronehenge-huge-prehistoric-monuments-found-near-newgrange'

ing = Transformer.from_crs('EPSG:29903', 'EPSG:4326', always_xy=True)

# tier: primary = new/first resolved 2018 cropmark, exact coords; secondary = known before 2018, visible 2018;
# estimated = position from text only (not scored); reference/excluded = not a 2018 cropmark
rows = [
	# --- primary ---
	('ME026-033----', 'Newgrange henge-like enclosure ("Dronehenge", interim report site 5 "Geometric Henge")', 'Newgrange', 53.68818, -6.47920, 'SMR point; PPS Table 1 agrees within 9 m', 15, 154, 'primary', 'Drone photo A. Murphy & K. Williams, 10 Jul 2018', f'{SMR}; {INTERIM}; {PPS}; {MURPHY}'),
	('ME026-034----', 'Curvilinear enclosure overlying henge annexe (prob. interim report site 7 "Hook Enclosure")', 'Newgrange', 53.68830, -6.47768, 'SMR point', 15, 40, 'primary', 'Drone photo A. Murphy, Jul 2018', f'{SMR}; {INTERIM}'),
	('none (PPS 6)', 'Hidden Henge (interim report site 6)', 'Newgrange', None, None, 'PPS Table 1, ING 300397 271974', 15, 98, 'primary', 'NMS aerial survey Jul 2018', f'{PPS}; {INTERIM}'),
	('ME019-094002-', 'Long mortuary enclosure on NW edge of Univallate Henge', 'Newgrange', 53.68901, -6.48280, 'SMR point', 15, 33, 'primary', 'NMS aerial survey Jul 2018', f'{SMR}; {INTERIM}'),
	('ME019-067002-', 'Four-Poster enclosure (interim report site 1)', 'Newgrange', 53.69099, -6.47896, 'SMR point', 15, 32, 'primary', 'K. Williams image Jul 2018 (partly seen on 1991 OS photo)', f'{SMR}; {INTERIM}'),
	('none (PPS 20)', 'Small Enclosure, Henge Complex 2 (interim report site 20)', 'Newgrange', None, None, 'PPS Table 1, ING 301517 272254', 15, 39, 'primary', 'NMS aerial survey Jul 2018', f'{PPS}; {INTERIM}'),
	('ME020-089001-', 'Complex of three conjoined enclosures (interim report Fig. 11)', 'Stalleen', 53.69716, -6.44424, 'SMR point', 15, 37, 'primary', 'Bluesky orthophoto Jun 2018 / NMS photo 2018', f'{SMR}; {INTERIM}'),
	('ME026-035----', 'Circular enclosure', 'Gilltown', 53.68401, -6.48235, 'SMR point', 15, 50, 'primary', 'Bluesky orthophoto Jun 2018', SMR),
	('ME019-140----', 'Enclosure', 'Cashel', 53.71164, -6.51077, 'SMR point', 15, 25, 'primary', 'Bluesky orthophoto Jun 2018', SMR),
	('ME027-111----', 'Ringfort (cropmark)', 'Cruicerath', 53.68432, -6.41168, 'SMR point', 15, 35, 'primary', 'Bluesky orthophoto Jun 2018', SMR),
	('ME027-127----', 'Ringfort (cropmark)', 'Corballis', 53.67212, -6.44863, 'SMR point', 15, 27, 'primary', 'Apple Maps imagery 2018', SMR),
	('LH024-085----', 'Enclosure', 'Littlegrange (Co. Louth)', 53.71608, -6.43950, 'SMR point', 15, 35, 'primary', 'Bluesky orthophoto Jun 2018', SMR),
	('LH024-086----', 'Enclosure', 'Littlegrange (Co. Louth)', 53.71587, -6.43811, 'SMR point', 15, 45, 'primary', 'Bluesky orthophoto Jun 2018', SMR),
	('ME027-109----', 'Ringfort (cropmark)', 'Carranstown', 53.67449, -6.38969, 'SMR point', 15, 40, 'primary', 'Digitalmap 2018 imagery', SMR),
	# --- secondary: known before 2018, cropmarks visible in 2018 ---
	('ME019-094----', 'Univallate Henge (LiDAR site LP2, interim report site 4)', 'Newgrange', 53.68867, -6.48247, 'SMR point', 15, 128, 'secondary', 'Known from LiDAR 2010; detail added 2018', f'{SMR}; {INTERIM}'),
	('ME026-006----', 'Site P embanked enclosure (interim report site 10)', 'Newgrange', 53.68778, -6.47543, 'SMR point', 15, 150, 'secondary', 'Known since 1953; annexe new 2018', f'{SMR}; {INTERIM}'),
	('ME019-129----', 'Great Rectangular Palisade Enclosure / cursus (interim report site 16)', 'Newgrange', 53.69228, -6.47585, 'SMR point', 15, 190, 'secondary', 'Geophysics 2015; full length in 2018 cropmarks', f'{SMR}; {INTERIM}'),
	# --- estimated from text: listed, not scored ---
	('none', 'Riverside Henge (interim report site 22)', 'Newgrange', 53.6886, -6.4671, 'estimated from report distances', 60, 157, 'estimated', 'NMS aerial survey Jul 2018', INTERIM),
	('none', 'Small Henge around mound B1 (interim report site 21)', 'Newgrange', 53.6894, -6.4650, 'estimated (PPS gives mound point only)', 40, 120, 'estimated', 'Ditch new 2018', f'{INTERIM}; {PPS}'),
	('none', 'Oblong (long mortuary) enclosure (interim report site 13)', 'Newgrange', 53.6919, -6.4700, 'estimated from report distances', 50, 62, 'estimated', 'NMS aerial survey Jul 2018', INTERIM),
	('none', 'Double Dumbbell feature (interim report site 8)', 'Newgrange', 53.6872, -6.4773, 'estimated from report distances', 40, 60, 'estimated', 'NMS aerial survey Jul 2018', INTERIM),
	('LH024-088----', 'Ring-ditch 10 m (just N of study box)', 'Littlegrange (Co. Louth)', 53.72062, -6.44595, 'SMR point', 15, 10, 'outside_box', 'Bluesky orthophoto Jun 2018', SMR),
	# --- reference / excluded ---
	('ME019-045----', 'Newgrange passage tomb (reference only)', 'Newgrange', 53.69473, -6.47554, 'SMR point', 10, 85, 'reference', 'Known', SMR),
	('ME020-098----', 'Dowth Hall passage tomb (found by excavation, NOT a cropmark)', 'Dowth', 53.70537, -6.43998, 'SMR point', 15, 40, 'excluded', 'Excavation 2017-18', SMR),
]
cols = ['smr', 'name', 'townland', 'lat', 'lon', 'coord_source', 'position_uncertainty_m', 'size_m', 'tier', 'how_found', 'sources']
df = pd.DataFrame(rows, columns=cols)
for i, (e, n) in {2: (300397, 271974), 5: (301517, 272254)}.items():
	lon, lat = ing.transform(e, n)
	df.loc[i, ['lat', 'lon']] = round(lat, 5), round(lon, 5)
df.insert(0, 'site_id', [f'S{i + 1:02d}' for i in range(len(df))])
w, s, e, n = AOI_LONLAT
df['in_study_box'] = df.lon.between(w, e) & df.lat.between(s, n)
assert df.loc[df.tier == 'primary', 'in_study_box'].all()
df.to_csv(ROOT / 'known_sites.csv', index=False)
print(df[['site_id', 'smr', 'townland', 'lat', 'lon', 'size_m', 'tier', 'in_study_box']].to_string())
