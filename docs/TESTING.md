# Verification

## Executed on Windows, 13 December 2026 in Nairobi time

| Check | Observed outcome |
| --- | --- |
| Python tests | 18 passed with the complete weekly-volume release. The suite covers source integrity, missing observations, forecasting causality, analytical hydraulics, control response, spectrum checks, dashboard workspaces and deployment artifact linkage. |
| Chromium | The standalone twin rendered with WebGL. Playback, inspection, lighting, seal scenario, reset, historical availability and narrow-screen width checks passed. The live Streamlit test opened the embedded simulator and asked the deterministic assistant a question. |
| Streamlit | Local health responded `ok` and the agent API returned a ready overview. AppTest visited all 13 workspace entries. |
| Notebook | `nbconvert --execute` completed. All code cells returned without an error output. |
| Environment | `uv pip check` found all 92 installed packages compatible. |
| CAD | Fusion reported one revolute joint, one slider and one motion link. A 10° rotation produced 30 mm of travel. The motion returned to zero. F3D and STEP were produced and the separate GLB reloaded with 19 named geometries. |
| Presentation | PowerPoint opened the six-slide deck and exported all slides for visual inspection. The chart contains six source-derived results. |

Run `python -m pytest -q` for the suite. Install Playwright Chromium with `python -m playwright install chromium`, or point `KWALE_CHROME` to installed Chrome. Set `KWALE_DASHBOARD_TEST_URL` to a running dashboard for the live-browser test. Set `KWALE_SCREENSHOTS` to save fresh captures. The BGS logger files, live language providers, Docker build and public hosting remain outside these checks.
