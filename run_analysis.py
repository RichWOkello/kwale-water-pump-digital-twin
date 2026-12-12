"""Build validated analytical outputs and compact browser data."""
import argparse
import json
from download_data import FILES, inspect
from forecasting import forecast_report, isolation_review, pump_summary
from twin import PREVIEW, ROOT, data_mode, features, load_data


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main(require_full=False):
    path, mode = data_mode()
    if require_full and path == PREVIEW:
        raise SystemExit("Full data requested. Run python download_data.py first.")
    full = path != PREVIEW
    source = {name: inspect(name, (path / name).read_bytes(), full) for name in FILES}
    manifest_path = path / "manifest.json"
    provenance = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    data, locations = load_data(path)
    frame = isolation_review(features(data))
    pumps = pump_summary(frame)
    valid_locations = locations[locations.lat_wgs84.between(-90, 90)
                                & locations.long_wgs84.between(-180, 180)]
    report = forecast_report(frame)
    quality = {
        "mode": mode, "source": source, "provenance": provenance,
        "weekly_volume_unit": "unconfirmed source units",
        "time_basis": "source year and numbered week columns; ISO dates unverified",
        "pump_ids": int(frame.pumpid.nunique()), "valid_location_rows": len(valid_locations),
        "unlocated_volume_ids": int((~pumps.pumpid.isin(valid_locations.pumpid)).sum()),
        "observed": int(frame.volume.notna().sum()),
        "missing_grid_slots": int(frame.volume.isna().sum()),
        "absent_pump_year_slots": len(frame) - len(data),
        "rolling_review_flags": int(frame.review.sum()),
        "isolation_review_flags": int(frame.isolation_review.sum()),
        "years": {
            str(year): {
                "observed": int(rows.volume.notna().sum()),
                "missing": int(rows.volume.isna().sum()),
            }
            for year, rows in data.groupby("year")
        },
    }
    output = ROOT / "outputs"
    output.mkdir(exist_ok=True)
    write_json(output / "data_quality.json", quality)
    summary = {
        "mode": mode, "selected_model": report.selected,
        "training_period": [1, 36], "selection_period": [37, 52], "test_period": [53, 104],
        "selection_rows": report.calibration_rows, "test_rows": len(report.test),
        "archive_end_forecasts": len(report.next_week),
        "test_coverage": report.observed_coverage, "interval_target": .9,
        "interval_radius": report.radius, "validation_metrics": report.validation_metrics,
        "test_metrics": report.test_metrics, "importance": report.importance,
    }
    write_json(output / "metrics.json", summary)
    for name, table in (("predictions", report.test), ("validation", report.validation),
                        ("observations", frame), ("pump_summary", pumps),
                        ("next_week", report.next_week)):
        table.to_csv(output / f"{name}.csv", index=False)
    weekly = frame.groupby("period").volume.agg(median="median", reporting="count").reset_index()
    browser_locations = valid_locations[["pumpid", "description", "lat_wgs84", "long_wgs84"]]
    browser = {"mode": mode, "pumps": json.loads(browser_locations.to_json(orient="records")),
               "weekly": json.loads(weekly.to_json(orient="records")), "summary": summary,
               "observed": quality["observed"], "missing": quality["missing_grid_slots"]}
    write_json(ROOT / "web" / "field-data.json", browser)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-full", action="store_true")
    main(parser.parse_args().require_full)
