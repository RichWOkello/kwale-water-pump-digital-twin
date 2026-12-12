# Kwale data dictionary

| Source or field | Meaning | Units or coding |
| --- | --- | --- |
| `location.csv` · `pumpid`, `description` | Publisher record key and location label | Text |
| `x_arc1960`, `y_arc1960` | Arc 1960 / UTM zone 37S easting and northing | metres |
| `lat_wgs84`, `long_wgs84` | Publisher WGS84 coordinates | Decimal degrees |
| `weeklyvol2014.csv`, `weeklyvol2015.csv` · columns 1–52 | Reported production by pump and source week | Source units |
| `period` | Continuous index retaining source week order | 1–52 for 2014, 53–104 for 2015 |
| `volume`, `lag1`–`lag4` | Current reading and exact preceding slots | Source units; missing fields are blank |
| `history_mean`, `past_median`, `past_mad` | Statistics derived from observations available before the target week | Source units |
| `score`, `review` | Rolling absolute scaled deviation and threshold flag | Dimensionless and Boolean |
| `isolation_score`, `isolation_review` | Isolation Forest score and review flag, evaluated for 2015 | Score above zero flags review |
| `reporting_fraction` | Observed weeks divided by the complete 104-slot grid | Fraction |
| `consistency` | 1 / (1 + IQR / median) with at least eight reports and a positive median | Dimensionless |

The publisher dictionary describes the measurements as weekly volume and leaves the exact units unspecified. The source documents approximately ±20% accuracy. The week columns have no confirmed ISO-calendar mapping. Data transforms reshape the source columns without filling gaps. [Openwashdata Kwale package and dictionary](https://github.com/openwashdata/waterpumpkwale) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Greeff, Manandhar and Thomson (2020) describe a separate 2017–2018 collection of daily accelerometer CSVs, per-borehole water-level files, and a monitoring log. The catalogue specifies Open Government Licence terms and NERC attribution. Review the original logger metadata for each file's time and measurement units. [British Geological Survey catalogue](https://doi.org/10.5285/2a7ed1a6-4749-457b-86a3-e876d849338d)
