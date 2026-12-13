# Kwale Water Pump Digital Twin

An engineering study of historical handpump reporting in Kwale County, Kenya. It combines monitoring, one-week production forecasts and anomaly review with a conceptual Afridev-style mechanism, hydraulic calculations and a hypothetical motor control laboratory. It addresses a practical question for water-system operators: what can sparse production records establish, and which questions still require measurements or a site inspection?

[Open the Streamlit dashboard](https://jnerg5uiq78swctftanqhk.streamlit.app/) · [Open the standalone 3D twin](https://richwokello.github.io/kwale-water-pump-digital-twin/)

![Full-cohort overview showing weekly production and reporting availability](docs/screenshots/dashboard.png)

![Three.js underground handpump cutaway](docs/screenshots/twin-cutaway.png)

![Measured terrain and published pump coordinate at Mabovo Mrima](docs/screenshots/twin-terrain.png)

## Run the project

On Windows, run `setup.cmd` once and then `launch.cmd`. Setup uses an installed Python 3.12 or `uv`. The application default is `http://localhost:8501`.

From Windows Git Bash with a working Python 3.12 installation:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements-dev.txt
python download_data.py --validate-local
python run_analysis.py --require-full
python -m streamlit run app.py
```

On macOS or Linux use `source .venv/bin/activate`. The three unchanged source CSVs are included for offline use and can be reacquired with `python download_data.py`. The downloader then uses the official source, a validated mirror and the verified local copy. The four-pump preview is available if the full set is absent. Environment variables for optional language providers are documented in `.env.example`; configure them in the host environment before launch.

Open `analysis.ipynb` for the executed EDA and model comparison. The data-quality report, all evaluation metrics and pump summaries are under `outputs/`. Use the dashboard's CSV exports for filtered field records or simulation runs.

## Field results

The published files contain 299 location records, 326 volume-series IDs, and 20,390 reported weekly measurements across 2014–2015. Of 33,904 possible pump-week grid slots, 13,514 have no reading. The study preserves 1,076 reported zeros. Twenty-eight volume-series IDs have no matching valid coordinate. Volumes use source units because the publisher's dictionary does not explicitly specify the units. [Openwashdata source and dictionary](https://github.com/openwashdata/waterpumpkwale) · [Dataset DOI](https://doi.org/10.5281/zenodo.8399886)

Persistence had the lowest 2014 selection MAE at 1,920.27. On 7,128 2015 holdout cases it achieved MAE 3,014.33, RMSE 5,210.43 and R² 0.6939. Random Forest had the lowest holdout MAE at 2,929.92. The selected model's empirical interval covered 81.41% of holdout observations against a 90% calibration target. No pump had the four consecutive final observations required for the archive-end forecast. [Complete model comparison](docs/MODEL_EVALUATION.md) · [Data quality report](outputs/data_quality.json)

## Engineering workspaces

- The 13-workspace dashboard connects data quality, map and pump monitoring, forecast replay, review flags and downloadable engineering reports.
- The Three.js twin provides exterior, transparent, underground, exploded, component, maintenance and measured terrain modes. Four published Kwale pump locations have downloadable east–west and north–south elevation profiles. Textured exterior materials, vegetation and the shortened subsurface assembly illustrate the installation. [Terrain data and graphics methodology](docs/TERRAIN.md)
- The SI model calculates mechanism kinematics, dynamic head, delivered flow, force and power. A separate lab demonstrates PID tuning, saturation, anti-windup and load rejection for a hypothetical motorized actuator.
- The Fusion design includes a fixed structure, moving plunger and rod, a revolute and a sliding joint, and a linearized motion link. The native F3D, STEP and GLB assets are in `fusion/`. The dimensions and bill of materials describe conceptual geometry. [Mechanical specification](docs/MECHANICAL.md) · [RWSN Afridev reference](https://rural-water-supply.net/en/resources/318)
- The native Mabovo Mrima site archive includes measured elevation terrain, a ground cutaway and a synchronized water-path animation. [Open the Fusion files and playback guide](docs/FUSION_SITE.md)
- The signal lab accepts verified accelerometer and groundwater CSV uploads. The BGS accession service returned a maintenance page or HTTP 500 during acquisition, so the project contains no measured vibration or groundwater analysis. [BGS catalogue](https://doi.org/10.5285/2a7ed1a6-4749-457b-86a3-e876d849338d)
- The engineering assistant retrieves project methods and current results. Its built-in project help works offline. The dashboard server can connect to an optional local or hosted provider.

## Deployment

GitHub Pages uses the publishing workflow in `.github/workflows/pages.yml` to serve `web/`. The browser edition includes the 3D simulator, mapped WGS84 points and historical reporting charts. To preview it locally, run `python -m http.server 8000 --directory web` and open `http://localhost:8000`. Opening `web/index.html` directly also enables the simulator.

For Streamlit Community Cloud, select `RichWOkello/kwale-water-pump-digital-twin`, branch `main`, entry point `app.py`, and Python 3.12. The included dataset supports historical monitoring and the project help works without provider credentials. Optional cloud inference requires host-managed credentials and outbound access. A local inference provider uses the server's own address or a reachable host.

For Docker, build with `docker build -t kwale-twin .` and run with `docker run --rm -p 8501:8501 kwale-twin`.

## Documentation and verification

- [Technical report and architecture](docs/ENGINEERING.md)
- [Study methodology](docs/METHODOLOGY.md)
- [Dataset dictionary and attribution](docs/DATA_DICTIONARY.md)
- [Mechanical specifications and bill of materials](docs/MECHANICAL.md)
- [User guide](docs/USER_GUIDE.md)
- [Testing report](docs/TESTING.md)
- [Portfolio presentation](docs/Kwale%20Water%20Pump%20Digital%20Twin.pptx)
- [Implementation status and limitations](implementation_status.md)

Maintenance review requires local evidence. Model limitations include changing participation, an unconfirmed volume unit and a limited two-year record. The 3D animation and control plant are educational, with assumed losses, geometry and actuator characteristics. Further work depends on access to the logger files, validated cross-cohort mappings, field discharge and force measurements, and verified maintenance labels.

The local Git configuration identifies the contributor handle `RichWOkello`. Code is distributed under the MIT licence. Publisher data and the vendored Three.js renderer retain their respective licences. [Code licence](LICENSE) · [Third-party data attribution](docs/DATA_DICTIONARY.md)
