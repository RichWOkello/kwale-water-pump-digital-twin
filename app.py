"""Kwale field analytics and independent engineering simulations."""
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from assistant_help import answer, providers
from dashboard_labs import controls, download, maintenance, mechanics, signals
from download_data import FILES, inspect
from forecasting import forecast_report, isolation_review, pump_summary
from twin import PREVIEW, data_mode, features, load_data, review_table

ROOT = Path(__file__).resolve().parent
DOCS_URL = "https://github.com/RichWOkello/kwale-water-pump-digital-twin/blob/main/docs/"
DOCS_RAW_URL = "https://raw.githubusercontent.com/RichWOkello/kwale-water-pump-digital-twin/main/docs/"
DOC_LINK = re.compile(r"(!?\[[^\]\n]*\]\()([^\s()<>]+)(?=\))")
PALETTE = ["#096e8d", "#087f74", "#aa521c", "#545f9f", "#657785"]
WORKSPACES = {
    "Executive overview": "space_dashboard",
    "Kenya infrastructure map": "map",
    "Individual pump monitoring": "monitoring",
    "Interactive 3D twin": "view_in_ar",
    "Mechanical engineering lab": "engineering",
    "Hydraulic simulation": "water_drop",
    "Control engineering lab": "tune",
    "Vibration and groundwater": "graphic_eq",
    "Machine learning and forecasting": "query_stats",
    "Anomalies and maintenance": "build",
    "Data explorer": "table_view",
    "Engineering documentation": "description",
    "Project methodology": "menu_book",
}
st.set_page_config(page_title="Kwale Water Pump Digital Twin", page_icon="💧", layout="wide")
st.html(ROOT / "dashboard.css")
st.sidebar.title("Kwale Water Twin")
st.sidebar.caption("Kwale County · Kenya")
page = st.sidebar.radio("Workspace", list(WORKSPACES), key="workspace",
                        format_func=lambda item: f":material/{WORKSPACES[item]}:  {item}")


@st.cache_data(show_spinner=False)
def prepare(path, stamp):
    quality = {name: inspect(name, (path / name).read_bytes(), path != PREVIEW) for name in FILES}
    field, locations = load_data(path)
    locations = locations[locations.lat_wgs84.between(-90, 90) & locations.long_wgs84.between(-180, 180)]
    field = isolation_review(features(field))
    return field, locations, pump_summary(field), quality


@st.cache_data(show_spinner="Evaluating chronological models")
def assessment(frame):
    return forecast_report(frame)


def read_doc(name):
    return (ROOT / "docs" / name).read_text(encoding="utf-8-sig")


def dashboard_markdown(markdown):
    """Resolve the inline file links used by the repository documents."""
    def resolve(match):
        label, destination = match.groups()
        url = urlsplit(destination)
        if url.scheme or not url.path or destination.startswith("/"):
            return match.group()
        base = DOCS_RAW_URL if label.startswith("!") or url.path.endswith(".f3d") else DOCS_URL
        return label + urljoin(base, destination)

    return DOC_LINK.sub(resolve, markdown)


def summary_metrics(items):
    for col, (name, value) in zip(st.columns(len(items)), items):
        col.metric(name, value, border=True)


def overview(frame, locations):
    summary_metrics([("Mapped pumps", f"{len(locations):,}"), ("Volume-series IDs", f"{frame.pumpid.nunique():,}"),
                     ("Reported weeks", f"{frame.volume.count():,}"),
                     ("Missing grid slots", f"{frame.volume.isna().sum():,}")])
    weekly = frame.groupby("period").volume.agg(median="median", reporting="count").reset_index()
    a, b = st.columns(2)
    with a.container(border=True):
        st.subheader("Typical weekly production")
        st.line_chart(weekly, x="period", y="median", x_label="Source week index",
                      y_label="Volume in source units", alt="Median volume across the pumps that reported each week.")
    with b.container(border=True):
        st.subheader("Reporting availability")
        st.area_chart(weekly, x="period", y="reporting", x_label="Source week index",
                      y_label="Reporting pumps", alt="Weekly reporting counts vary throughout the archive.")
    st.caption("Weeks 1–52 belong to 2014 and weeks 53–104 to 2015. Weekly medians describe the reporting cohort.")


def infrastructure(frame, locations):
    period = st.slider("Historical week index", 1, 104, 60)
    field = locations.merge(review_table(frame, period), on="pumpid", how="left")
    field["state"] = field.state.fillna("No volume series")
    options = sorted(field.state.unique())
    states = st.multiselect("Reporting states", options, default=options)
    shown = field[field.state.isin(states)]
    if shown.empty:
        st.info("Select a reporting state to show pump locations.")
        return
    fig = px.scatter_map(shown, lat="lat_wgs84", lon="long_wgs84", color="state", hover_name="pumpid",
                         hover_data=["description", "volume"], zoom=8, height=510,
                         map_style="open-street-map", color_discrete_sequence=PALETTE)
    st.plotly_chart(fig, alt="WGS84 monitoring locations grouped by selected reporting state.")
    st.caption("Source coordinates are included in the downloadable table. Basemap tiles need internet access.")
    download(shown, "Download filtered pump coordinates", "pump-locations.csv")


def pump_monitor(frame, pumps):
    pid = st.selectbox("Pump ID", sorted(frame.pumpid.unique()))
    values = frame[frame.pumpid.eq(pid)]
    record = pumps[pumps.pumpid.eq(pid)].iloc[0]
    consistency = f"{record.consistency:.2f}" if pd.notna(record.consistency) else "Unavailable"
    summary_metrics([("Reporting fraction", f"{record.reporting_fraction:.1%}"),
                     ("Production consistency", consistency),
                     ("Rolling review flags", int(record.rolling_flags)),
                     ("Isolation Forest flags", int(record.isolation_flags))])
    fig = go.Figure()
    fig.add_scatter(x=values.period, y=values.volume, name="Reported", line_color=PALETTE[0])
    fig.add_scatter(x=values.period, y=values.past_median, name="Trailing median", line_color=PALETTE[1])
    marked = values[values.review | values.isolation_review]
    fig.add_scatter(x=marked.period, y=marked.volume, name="Review flag", mode="markers",
                    marker={"color": PALETTE[2], "size": 9})
    fig.update_layout(xaxis_title="Source week index", yaxis_title="Volume in source units")
    st.plotly_chart(fig, alt=f"Recorded volumes, trailing median and review flags for pump {pid}.")
    st.caption("Production consistency summarizes relative spread. Reporting fraction is shown separately.")
    download(values, "Download pump history", "pump-history.csv")


def forecasts(frame):
    try:
        report = assessment(frame)
    except ValueError as error:
        st.warning(str(error))
        return
    summary_metrics([("Selected by validation MAE", report.selected.replace("_", " ").title()),
                     ("2015 test observations", f"{len(report.test):,}"),
                     ("Observed interval coverage", f"{report.observed_coverage:.1%}")])
    group = st.radio("Evaluation segment", ["2015 holdout", "2014 selection"], horizontal=True)
    metrics = report.test_metrics if group == "2015 holdout" else report.validation_metrics
    st.dataframe(pd.DataFrame(metrics).T, alt="MAE, RMSE, R squared and signed bias for six candidates.")
    pid = st.selectbox("Pump with eligible test rows", sorted(report.test.pumpid.unique()))
    sample = report.test[report.test.pumpid.eq(pid)]
    fig = go.Figure()
    fig.add_scatter(x=sample.period, y=sample.lower, line={"width": 0},
                    hoverinfo="skip", showlegend=False)
    fig.add_scatter(x=sample.period, y=sample.upper, line={"width": 0}, fill="tonexty",
                    fillcolor="rgba(9,110,141,0.16)", name="Empirical interval")
    fig.add_scatter(x=sample.period, y=sample.volume, name="Reported", mode="lines+markers")
    fig.add_scatter(x=sample.period, y=sample.prediction, name="One-week forecast", mode="lines+markers")
    fig.update_layout(xaxis_title="Source week index", yaxis_title="Volume in source units")
    st.plotly_chart(fig, alt=f"2015 one-week predictions and empirical intervals for {pid}.")
    st.caption("All candidates use the same eligible rows. Four reported lags are required. "
               "The interval is sized from 2014 selection errors and assessed on the 2015 holdout.")
    if report.selected == "persistence":
        st.write("Persistence uses the previous observed week directly. Its prediction is unchanged "
                 "by the other candidate features.")
    elif report.importance:
        st.bar_chart(pd.Series(report.importance, name="MAE increase"),
                     alt="Test accuracy change after permuting each model feature.")
    download(report.test, "Download held-out predictions", "predictions.csv")
    with st.expander("One-week forecast at the end of the archive"):
        st.caption("Source slot 105 follows the final 2015 slot in sequence. Observed targets are unavailable.")
        if report.next_week.empty:
            st.info("No pump has four consecutive reported lags at the forecast origin.")
        else:
            st.dataframe(report.next_week, hide_index=True,
                         alt="One-week forecast and empirical bounds for each eligible pump.")
            download(report.next_week, "Download archive-end forecasts", "next-week.csv")


def explorer(frame, quality):
    year = st.radio("Source year", ["Both", "2014", "2015"], horizontal=True)
    rows = frame if year == "Both" else frame[frame.period.between(
        1 if year == "2014" else 53, 52 if year == "2014" else 104)]
    if st.toggle("Only missing observations"):
        rows = rows[rows.volume.isna()]
    st.dataframe(rows[["pumpid", "period", "volume", "review", "isolation_review"]],
                 hide_index=True, alt="Filtered measured and missing weekly observations.")
    download(rows, "Download filtered observations", "observations.csv")
    with st.expander("Source schema and quality"):
        st.json(quality)


field = locations = pumps = quality = None
mode = "Data unavailable"
try:
    source, mode = data_mode()
    stamp = tuple((source / name).stat().st_mtime_ns for name in FILES)
    field, locations, pumps, quality = prepare(source, stamp)
except (OSError, ValueError, KeyError) as error:
    st.sidebar.warning(str(error))

st.caption(mode)
st.title(page)
with st.container(key="project_assistant"):
    with st.popover("Engineering assistant", icon=":material/forum:"):
        provider = st.selectbox("Answer provider", providers())
        with st.form("ask_project"):
            question = st.text_input("Ask about this project", max_chars=2000)
            asked = st.form_submit_button("Ask")
        if asked and question.strip():
            context = f"Dashboard data mode: {mode}."
            if field is not None:
                context += (f" {field.volume.count():,} weekly readings, {field.volume.isna().sum():,} "
                            f"missing grid slots and {int(field.review.sum()):,} rolling review flags.")
                if any(word in question.lower() for word in ("forecast", "regression", "model", "predict")):
                    try:
                        report = assessment(field)
                        values = report.test_metrics[report.selected]
                        context += (f" The validation-selected model was {report.selected}. On "
                                    f"{len(report.test):,} holdout cases its MAE was {values['MAE']:,.1f} "
                                    f"in source units and interval coverage was {report.observed_coverage:.1%}.")
                    except ValueError:
                        pass
            st.session_state.project_answer = answer(question, context, provider)
        if "project_answer" in st.session_state:
            response, origin = st.session_state.project_answer
            st.caption(origin)
            st.markdown(response)

if page == "Interactive 3D twin":
    web = ROOT / "web"
    simulator = (web / "index.html").read_text(encoding="utf-8-sig")
    for script in ("three.min.js", "terrain-data.js", "terrain-textures.js", "terrain-profile.js",
                   "terrain-render.js", "twin-scene.js"):
        payload = (web / script).read_text(encoding="utf-8-sig").replace("</script", "<\\/script")
        simulator = simulator.replace(f'<script src="{script}"></script>', f"<script>{payload}</script>")
    st.iframe(simulator,
              height=1260, alt="Interactive Afridev-style handpump, cutaway and measured Kwale elevation profiles.")
elif page == "Mechanical engineering lab":
    mechanics()
elif page == "Hydraulic simulation":
    mechanics(hydraulic_only=True)
elif page == "Control engineering lab":
    controls()
elif page == "Vibration and groundwater":
    signals()
elif page == "Anomalies and maintenance":
    if pumps is not None:
        st.subheader("Field review priorities")
        ranked = pumps.sort_values(["rolling_flags", "isolation_flags"], ascending=False)
        st.dataframe(ranked, hide_index=True, alt="Pump-level deviation counts, availability and production spread.")
        download(ranked, "Download review priorities", "pump-review.csv")
    st.subheader("Hypothetical maintenance scenarios")
    maintenance()
elif page == "Engineering documentation":
    doc = st.selectbox("Document", ["ENGINEERING.md", "MECHANICAL.md", "USER_GUIDE.md",
                                    "TESTING.md", "MODEL_EVALUATION.md", "DATA_DICTIONARY.md",
                                    "FUSION_SITE.md", "TERRAIN.md"])
    source = read_doc(doc)
    st.markdown(dashboard_markdown(source))
    st.download_button("Download document", source, doc, "text/markdown")
elif page == "Project methodology":
    st.markdown(dashboard_markdown(read_doc("METHODOLOGY.md")))
elif field is None:
    st.error("Weekly volume data could not be loaded. Inspect the source validation error in the sidebar.")
elif page == "Executive overview":
    overview(field, locations)
elif page == "Kenya infrastructure map":
    infrastructure(field, locations)
elif page == "Individual pump monitoring":
    pump_monitor(field, pumps)
elif page == "Machine learning and forecasting":
    forecasts(field)
elif page == "Data explorer":
    explorer(field, quality)
