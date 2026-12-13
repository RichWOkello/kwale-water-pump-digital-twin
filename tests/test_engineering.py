from dataclasses import replace
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from assistant_help import answer
from download_data import FILES, RAW, inspect
from engineering import (Pump, control_experiment, hydraulics, rate_options,
                         sampling_rate, signal_analysis, stroke_cycle)
from forecasting import FEATURES, forecast_report, isolation_review, pump_summary
from fusion.KwaleSite import site_geometry
from twin import PREVIEW, features, load_data

ROOT = Path(__file__).resolve().parents[1]


def test_fusion_site_grid_axes_and_delivery_phase():
    site = site_geometry.read_site(ROOT / "web" / "terrain-data.js")
    size, step = site["size"], site["step"]
    centre = size // 2 * size + size // 2
    assert site["name"] == "Mabovo Mrima" and (size - 1) * step == 1920
    assert site_geometry.sample(site, 0, 0) == 0
    assert site_geometry.sample(site, step, 0) == pytest.approx((site["height"][centre + 1] - site["center"]) / 10)
    assert site_geometry.sample(site, 0, step) == pytest.approx((site["height"][centre - size] - site["center"]) / 10)
    assert site_geometry.flow_pose(0) == (30, 0)
    assert site_geometry.flow_pose(.5) == (-30, None)
    assert site_geometry.flow_pose(.76)[1] is None
    start = site_geometry.jet_point(0)
    falling = site_geometry.jet_point(.3)
    assert falling[0] < start[0] and falling[2] < start[2]
    assert 2 < site_geometry.jet_radius(0) < 2.4
    assert site_geometry.jet_radius(.1) < site_geometry.jet_radius(0)


def test_hydraulics_against_lossless_case():
    pump = Pump(pipe_length=0, minor_k=0, friction_n=0, volumetric=1)
    result = hydraulics(pump)
    flow = np.pi * .05**2 / 4 * .18 / 2
    assert result["pressure_kpa"] == pytest.approx(147.15)
    assert result["flow_lpm"] == pytest.approx(flow * 60000)
    assert result["hydraulic_power_w"] == pytest.approx(result["estimated_input_w"])
    assert hydraulics(replace(pump, cpm=0))["flow_lpm"] == 0
    assert hydraulics(Pump(pipe_id=.026))["dynamic_head_m"] > hydraulics(Pump())["dynamic_head_m"]
    rows, chosen = rate_options(Pump(), 8)
    assert chosen["flow_lpm"] >= 8 and len(rows) == 51
    assert rate_options(Pump(), 1e4)[1] is None


def test_kinematics_and_valve_timing():
    pump = Pump()
    cycle = stroke_cycle(pump)
    assert np.ptp(cycle["rod_m"]) == pytest.approx(pump.stroke)
    assert np.max(cycle["velocity_m_s"]) == pytest.approx(np.pi * pump.stroke / 2)
    assert np.all(cycle["foot_valve_open"] ^ cycle["piston_valve_open"])
    assert np.max(np.abs(cycle["handle_degrees"])) == pytest.approx(30)


def test_controller_tracking_and_limits():
    result = control_experiment()
    assert result["locally_stable"]
    assert result["open_cpm"][-1] == pytest.approx(20, abs=.01)
    assert result["closed_cpm"][-1] == pytest.approx(25, abs=.07)
    saturated = control_experiment(setpoint=50, limit=.3, disturbance=20)
    assert saturated["closed_duty"].max() <= .3
    assert np.all(np.diff(saturated["closed_wh"]) >= 0)


def test_signal_pipeline():
    fs = 128
    time = np.arange(512) / fs
    values = 3 + np.sin(2 * np.pi * 12 * time)
    result = signal_analysis(values, sampling_rate(time), (.5, 30), (10, 13))
    assert result["statistics"]["raw_mean"] == pytest.approx(3)
    assert result["statistics"]["dominant_hz"] == pytest.approx(12)
    assert result["psd_hz"][np.argmax(result["psd"])] == pytest.approx(12)
    assert len(result["peaks"]) > 35
    assert result["spectrogram_power"].ndim == 2
    with pytest.raises(ValueError):
        sampling_rate(np.delete(time, 100))
    with pytest.raises(ValueError):
        signal_analysis(values, fs, (15, fs))


def test_source_quality_and_invalid_identifiers():
    if all((RAW / name).exists() for name in FILES):
        manifest = json.loads((RAW / "manifest.json").read_text())
        for name, count in FILES.items():
            source = (RAW / name).read_bytes()
            assert inspect(name, source)["rows"] == count
            assert hashlib.sha256(source).hexdigest() == manifest[name]["sha256"]
    contents = (PREVIEW / "location.csv").read_bytes()
    with pytest.raises(ValueError, match="duplicate pump IDs"):
        inspect("location.csv", contents + b"\n" + contents.splitlines()[1] + b"\n", full=False)


def test_selection_ignores_the_holdout_and_future_rows_remain_unobserved():
    raw, _ = load_data(PREVIEW)
    initial = features(raw)
    original = forecast_report(initial)
    raw.loc[raw.period.ge(53), "volume"] *= 3
    changed = forecast_report(features(raw))
    assert original.selected == changed.selected
    pd.testing.assert_frame_equal(pd.DataFrame(original.validation_metrics),
                                  pd.DataFrame(changed.validation_metrics), rtol=1e-12)
    assert original.test.period.min() == 53
    assert original.validation.period.between(37, 52).all()
    assert original.test[FEATURES].notna().all().all()
    assert list(original.next_week.columns) == ["pumpid", "period", "prediction", "lower", "upper"]
    assert original.next_week.period.eq(105).all()


def test_missing_telemetry_is_never_flagged():
    raw, _ = load_data(PREVIEW)
    frame = isolation_review(features(raw))
    assert not frame.loc[frame.volume.isna(), ["review", "isolation_review"]].any().any()
    assert frame.loc[frame.period.le(52), "isolation_score"].isna().all()
    assert pump_summary(frame).reporting_fraction.between(0, 1).all()


def test_assistant_returns_project_evidence(monkeypatch):
    monkeypatch.delenv("KWALE_CLOUD_KEY", raising=False)
    response, label = answer("How is hydraulic power calculated?", "Test context", "Cloud model")
    assert "Test context" in response and "ENGINEERING.md" in response
    assert "unavailable" in label


def test_dashboard_workspaces():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    for page in app.radio(key="workspace").options:
        raw_name = page.split(":  ", 1)[-1]
        app.radio(key="workspace").set_value(raw_name).run()
        assert not app.exception, (raw_name, app.exception)


def test_deployment_artifact_linkage():
    static = pd.read_json(ROOT / "web" / "field-data.json", typ="series")
    assert len(static.weekly) == 104
    assert (ROOT / "web" / "three.LICENSE.txt").is_file()
    assert "path: web" in (ROOT / ".github/workflows/pages.yml").read_text()
    assert "app.py" in (ROOT / "launch.cmd").read_text()
