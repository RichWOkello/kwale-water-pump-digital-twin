"""Interactive engineering workspaces for the Kwale dashboard."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from engineering import (Pump, control_experiment, hydraulics, rate_options, sampling_rate,
                         scenario_comparison, signal_analysis, stroke_cycle)


def download(frame, label, filename):
    st.download_button(label, frame.to_csv(index=False), filename, "text/csv")


def mechanics(hydraulic_only=False):
    st.caption("Conceptual Afridev simulation · calculated SI values")
    a, b, c = st.columns(3)
    head = a.slider("Static lift (m)", 0, 45, 15)
    speed = b.slider("Pump rate (cycles/min)", 5, 55, 30)
    stroke = c.slider("Piston stroke (mm)", 50, 225, 180)
    with st.expander("Loss and mechanism parameters"):
        a, b, c = st.columns(3)
        seal = a.slider("Seal factor", 0., 1., 1.)
        valve = b.slider("Foot valve factor", 0., 1., 1.)
        friction = c.slider("Rod and seal friction (N)", 0, 180, 35)
        pipe = a.slider("Rising-main inside diameter (mm)", 24, 60, 52)
        lever = b.slider("Handle leverage ratio", 2., 5., 3.)
        efficiency = c.slider("Baseline volumetric efficiency", .1, 1., .8)
    pump = Pump(head=head, cpm=speed, stroke=stroke / 1000, pipe_length=head + 2,
                pipe_id=pipe / 1000, seal=seal, foot_valve=valve, friction_n=friction,
                lever=lever, volumetric=efficiency)
    result = hydraulics(pump)
    a, b, c = st.columns(3)
    a.metric("Discharge", f"{result['flow_lpm']:.2f} L/min", border=True)
    b.metric("Estimated handle force", f"{result['handle_force_n']:.1f} N", border=True)
    c.metric("Total dynamic head", f"{result['dynamic_head_m']:.2f} m", border=True)
    table = pd.DataFrame(result.items(), columns=["Calculated quantity", "Value"])
    if hydraulic_only:
        goals = st.number_input("Required average flow (L/min)", min_value=.1, value=8.)
        rows, best = rate_options(pump, goals)
        st.line_chart(pd.DataFrame(rows), x="cycles_per_min", y="flow_lpm",
                      alt="Delivery rate rises with frequency in the conceptual model.")
        if best:
            st.write(f"Lowest modelled energy at the requested flow is "
                     f"{best['joules_per_litre']:.2f} J/L at {best['cycles_per_min']} cycles/min.")
        else:
            st.info("The model could not reach this flow within the 5–55 cycles/min search range.")
    else:
        cycle = pd.DataFrame(stroke_cycle(pump))
        channel = st.selectbox("Cycle quantity", ["rod_m", "handle_degrees", "velocity_m_s",
                                                 "acceleration_m_s2", "foot_valve_open", "piston_valve_open"])
        cycle[["foot_valve_open", "piston_valve_open"]] = cycle[
            ["foot_valve_open", "piston_valve_open"]].astype(int)
        st.line_chart(cycle, x="cycle", y=channel,
                      alt="Simulated mechanism response across one delivery and return cycle.")
        download(cycle, "Download cycle", "stroke-cycle.csv")
    st.dataframe(table, hide_index=True, alt="Calculated static and dynamic quantities in SI units.")
    download(table, "Download hydraulic results", "hydraulic-results.csv")


def controls():
    st.caption("Hypothetical motorised actuator · simulation only")
    st.latex(r"0.85dot x=-x+55u-d,quad G(s)=55/(0.85s+1)")
    a, b, c = st.columns(3)
    kp = a.slider("Proportional gain", 0., .15, .035, step=.001, format="%.3f")
    ki = b.slider("Integral gain", 0., .25, .070, step=.001, format="%.3f")
    kd = c.slider("Derivative gain", 0., .03, .002, step=.001, format="%.3f")
    target = a.slider("Rate setpoint (cycles/min)", 5, 55, 25)
    disturbance = b.slider("Equivalent rate disturbance (cycles/min)", 0, 30, 5)
    limit = c.slider("Duty limit", .1, 1., 1.)
    anti_windup = st.toggle("Back-calculation anti-windup", value=True)
    result = control_experiment(kp, ki, kd, target, disturbance, limit, 5 if anti_windup else 0)
    poles = result.pop("poles")
    stable = result.pop("locally_stable")
    a, b, c = st.columns(3)
    a.metric("Linearized PID stability", "Stable" if stable else "Marginal or unstable", border=True)
    b.metric("Open-loop estimated energy", f"{result['open_wh'][-1]:.3f} Wh", border=True)
    c.metric("Closed-loop estimated energy", f"{result['closed_wh'][-1]:.3f} Wh", border=True)
    frame = pd.DataFrame(result)
    st.line_chart(frame, x="time", y=["reference", "open_cpm", "closed_cpm"],
                  alt="Open-loop and PID actuator rates after a reference step and a load disturbance.")
    st.line_chart(frame, x="time", y=["open_duty", "closed_duty"],
                  alt="Duty commands show actuator saturation and recovery.")
    st.caption("Unconstrained poles: " + ", ".join(f"{pole:.3g}" for pole in poles)
               + ". Energy uses 100 W at full duty. Negative model speed represents back-driving.")
    download(frame, "Download control response", "control-response.csv")


def signals():
    st.caption("BGS 2017–2018 measurement cohort · separate from the weekly-volume study")
    st.markdown("Import an extracted measurement file from the [BGS catalogue]"
                "(https://doi.org/10.5285/2a7ed1a6-4749-457b-86a3-e876d849338d).")
    kind = st.radio("Measurement type", ["Acceleration", "Groundwater"], horizontal=True)
    file = st.file_uploader("Extracted measurement CSV", type="csv")
    if not file:
        return
    try:
        frame = pd.read_csv(file, sep=None, engine="python")
        st.dataframe(frame.head(10), alt="First ten uploaded source rows.")
        field = st.selectbox("Measurement column", frame.columns)
        units = st.text_input("Verified measurement units", value="source units")
        values = pd.to_numeric(frame[field], errors="coerce")
        if kind == "Groundwater":
            time = st.selectbox("Timestamp column", frame.columns)
            dates = pd.to_datetime(frame[time], errors="coerce", format="mixed", utc=True)
            series = pd.DataFrame({"timestamp": dates, units: values}).dropna().sort_values("timestamp")
            st.line_chart(series, x="timestamp", y=units, alt="Groundwater measurement history.")
            st.caption("Use source metadata for logger datum, timezone and pressure compensation.")
            return
        if len(frame) < 32:
            st.error("Acceleration analysis requires at least 32 consecutive samples.")
            return
        source = st.radio("Sampling rate source", ["Verified metadata", "Numeric timestamps", "Date/time timestamps"])
        if source == "Verified metadata":
            fs = st.number_input("Verified sample rate (Hz)", min_value=0., value=0.)
        else:
            time = st.selectbox("Timestamp column", frame.columns)
            if source == "Numeric timestamps":
                scale = st.radio("Timestamp units", ["Seconds", "Milliseconds"], horizontal=True)
        start = st.number_input("Start row", 0, len(frame) - 32, 0)
        count = st.number_input("Consecutive samples", 32, min(len(frame) - start, 100000),
                                min(4096, len(frame) - start))
        filter_on = st.checkbox("Apply a band-pass filter")
        count_cycles = st.checkbox("Mark candidate cycles in a specified frequency band")
        band = None
        if filter_on:
            a, b = st.columns(2)
            band = (a.number_input("Filter low cutoff (Hz)", value=1.0),
                    b.number_input("Filter high cutoff (Hz)", value=15.0))
        cycle_band = None
        if count_cycles:
            a, b = st.columns(2)
            cycle_band = (a.number_input("Cycle low cutoff (Hz)", value=.2),
                          b.number_input("Cycle high cutoff (Hz)", value=2.))
        if not st.button("Analyse window"):
            return
        if source == "Numeric timestamps":
            timestamps = pd.to_numeric(frame[time].iloc[start:start + count], errors="coerce")
            fs = sampling_rate(timestamps / (1000 if scale == "Milliseconds" else 1))
        elif source == "Date/time timestamps":
            timestamps = pd.to_datetime(frame[time].iloc[start:start + count], errors="coerce",
                                        format="mixed", utc=True)
            fs = sampling_rate((timestamps - timestamps.iloc[0]).dt.total_seconds())
        result = signal_analysis(values.iloc[start:start + count], fs, band, cycle_band)
        stats = result["statistics"] | {"sampling_hz": fs, "candidate_cycles": len(result["peaks"])}
        st.json(stats, expanded=True)
        seconds = np.arange(count) / fs
        plotted = pd.DataFrame({"seconds": seconds, units: result["signal"]})
        plotted["Candidate peaks"] = np.nan
        plotted.loc[result["peaks"], "Candidate peaks"] = result["signal"][result["peaks"]]
        fig = px.line(plotted, x="seconds", y=units)
        peak_rows = plotted.dropna(subset=["Candidate peaks"])
        if not peak_rows.empty:
            fig.add_scatter(x=peak_rows.seconds, y=peak_rows["Candidate peaks"],
                            name="Candidate peaks", mode="markers")
        st.plotly_chart(fig, alt="Acceleration across the contiguous analysis window.")
        spectrum = pd.DataFrame({"Hz": result["hz"], f"Amplitude ({units})": result["amplitude"]})
        st.line_chart(spectrum, x="Hz", y=spectrum.columns[1], alt="Amplitude versus frequency.")
        psd = pd.DataFrame({"Hz": result["psd_hz"], f"PSD ({units}²/Hz)": result["psd"]})
        st.line_chart(psd, x="Hz", y=psd.columns[1], alt="Welch power density shows the frequency bands that carry signal energy.")
        power = 10 * np.log10(np.maximum(result["spectrogram_power"], np.finfo(float).tiny))
        st.plotly_chart(px.imshow(power, x=result["spectrogram_time"], y=result["spectrogram_hz"],
                                  origin="lower", aspect="auto", labels={"x": "Seconds", "y": "Hz",
                                  "color": "PSD dB"}),
                        alt="Signal power distributed across frequency and time.")
        st.caption("Candidate peaks require review against the stroke cadence and logger metadata.")
        download(psd, "Download power spectrum", "power-spectrum.csv")
    except (ValueError, TypeError, KeyError) as error:
        st.error(str(error))


def maintenance():
    st.caption("Hypothetical changes applied individually to the simulated reference case")
    frame = pd.DataFrame(scenario_comparison())
    selection = st.selectbox("Compare with reference", frame.scenario.iloc[1:])
    rows = frame[frame.scenario.isin(["Reference", selection])]
    st.dataframe(rows[["scenario", "flow_lpm", "handle_force_n", "estimated_input_w", "pressure_kpa"]],
                 hide_index=True, alt="Reference and selected hypothetical maintenance scenario.")
    st.markdown("Field review should consider missing telemetry, changes in demand and sensor condition. "
                "A technician can compare measured stroke, discharge and operating force with baseline "
                "readings before choosing which assembly to inspect.")
    download(frame, "Download scenario comparison", "maintenance-scenarios.csv")
