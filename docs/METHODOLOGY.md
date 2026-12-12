# Project methodology

## Historical monitoring

The complete openwashdata release contains a location table and two Smart Handpump volume tables for 2014 and 2015. The publisher reports approximately ±20% volumetric accuracy and attributes some gaps to communications problems, damage and vandalism. The monitoring network covered a subset of pumps in the study area. [Publisher repository and dictionary](https://github.com/openwashdata/waterpumpkwale) · [Dataset DOI](https://doi.org/10.5281/zenodo.8399886)

The three original CSVs are preserved with their URLs and SHA-256 hashes. The data pipeline reshapes source columns to 104 slots per pump and retains reported zeros. Blank cells and absent pump-year rows stay missing. The publisher's numbered weeks provide order rather than confirmed ISO date intervals. Recorded volume uses source units. The genuine four-pump excerpt remains available for preview if the complete set is unavailable.

## Forecasting and uncertainty

Model fitting uses source slots 1–36. Selection and interval calibration use slots 37–52. Evaluation uses slots 53–104. Each forecast can use lags from measurements already available at its origin. All six candidates share a common eligible set with four observed lags and a reported target. Selection minimizes validation MAE. The interval uses an absolute-error quantile from the selection segment, with a zero floor on its lower bound. Serial dependence and year-to-year shifts limit the validity of nominal coverage. The held-out coverage is reported directly. No pump has the four consecutive final readings needed for slot 105.

## Anomaly review and maintenance

The rolling rule uses a trailing eight-slot median and median absolute deviation. It requires four earlier observations and a positive scale. The threshold is 3.5 scaled deviations. Isolation Forest fits the 2014 scores’ input features, then evaluates 2015 using a 3% reference contamination assumption. Either flag can indicate a large departure from recent production. A field review should consider demand, pump access, reporting failures and equipment condition. The available source does not supply verified failure or maintenance labels. The maintenance workspace explores hypothetical changes to geometry, speed and loss parameters.

## Distinct field cohorts and conceptual geometry

The BGS archive describes daily accelerometer CSVs, a monitoring log and per-pump groundwater files from 2017–2018. Confirm the site linkage independently before joining these measurements to any earlier records. The signal lab requires verified sampling metadata or sufficiently uniform timestamps. The reference geometry follows the RWSN standard bore, stroke and pipe OD. Scene surroundings and fault conditions are illustrative. [BGS catalogue](https://doi.org/10.5285/2a7ed1a6-4749-457b-86a3-e876d849338d) · [RWSN Afridev specification](https://rural-water-supply.net/en/resources/318)
