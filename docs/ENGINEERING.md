# Engineering technical report

## Architecture

```mermaid
flowchart LR
  A[Official Kwale CSVs] --> B[Schema and provenance audit]
  B --> C[104-slot pump grid]
  C --> D[EDA and review flags]
  C --> E[Chronological forecasts]
  D --> F[Streamlit dashboard]
  E --> F
  D --> H[Static field summaries]
  I[SI pump equations] --> J[Hydraulic and mechanism labs]
  I --> K[Three.js scene]
  J --> F
  K --> H
  L[BGS CSV upload] --> M[Signal and groundwater lab]
  M --> F
```

## Hydraulic and mechanism model

At bore diameter d, piston area A = πd²/4, swept volume V = A × stroke, and mean flow Q = V × cycles/s × baseline volumetric efficiency × seal factor × valve factor. The slip estimate is ideal displacement flow less delivered flow. Mean pipe velocity during the delivery half-cycle is approximated as 2Q divided by pipe cross-section. Darcy–Weisbach and local losses use this velocity. The model uses ρ = 1,000 kg/m³, g = 9.81 m/s² and kinematic viscosity 10⁻⁶ m²/s. The Darcy factor uses 64/Re in laminar flow and a Swamee–Jain expression in turbulent flow, blended over Reynolds 2,300–4,000.

Dynamic head is static lift plus pipe and local losses. Pressure is ρg times dynamic head. Approximate handle force is piston pressure force plus assumed friction, divided by the lever ratio. Useful hydraulic power is ρg × static lift × delivered flow. Estimated mechanical input includes pressure over ideal displacement and friction on both strokes. Assumptions include incompressible water, constant friction, averaged delivery and a rigid water path. The model omits water hammer, structural stresses and column elasticity.

Rod displacement follows one sinusoidal cycle. Its derivatives yield velocity and acceleration. An arcsine maps displacement to handle angle using the short lever arm. The foot valve is open during lift and the plunger valve opens during the return stroke. Timing is an idealization of check valves responding to differential pressure.

## Control engineering laboratory

The hypothetical motor plant uses x in cycles/min, u as fractional duty and d as an equivalent load-induced rate loss. The state equation is ẋ = (−x + 55u − d)/0.85. State matrices are A = −1/0.85, B = 55/0.85, E = −1/0.85, C = 1 and D = 0. The actuator transfer function is 55/(0.85s + 1). These are scenario assumptions.

Closed-loop control combines proportional and integral errors with negative filtered derivative of the measured rate. The derivative filter time constant is 0.08 s. Back-calculation feeds the gap between saturated and requested duty into the integral state. The displayed poles describe the unsaturated linear model. The plotted trajectories include an input limit and step load. Energy integrates an assumed 100 W full-duty draw. The hydraulic rate optimizer compares calculated joules per delivered litre over 5–55 cycles/min.

## Signal processing

Numeric timestamp windows allow at most 2% deviation from median spacing. Duplicate timestamps, gaps and invalid samples are rejected. The lab removes the acceleration mean before frequency analysis and offers a zero-phase Butterworth band-pass. FFT amplitudes use one-sided Hann scaling. Welch PSD and a windowed spectrogram estimate spectral energy. The cadence-band peak detector yields candidate cycle peaks. Testing a relationship to groundwater depth requires independently aligned pump IDs and timestamps, then comparison by pumping session with time-based validation.
