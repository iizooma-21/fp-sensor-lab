# FPI Temperature Sensor Lab

An interactive simulator of a Fabry-Perot interferometer (FPI) temperature sensor.

## How to run

Open `index.html` in any modern browser (Chrome, Edge, Firefox, Safari). No installation, build step or server is needed; everything is in that one file. An internet connection is only used to load the fonts.

## How to use

1. Choose the cavity material and type the FPI, laser and measurement parameters.
2. Press **Synthesize sensor**. The screen shows the fringe pattern at the reference temperature.
3. Move the **Δn slider** to change the cavity's refractive index within the temperature range. Δλ and ΔT update instantly.

## Where things are in the code

- `MAT` object (in the `<script>` block): the built-in values for each cavity material (refractive index, dn/dT, thermal expansion α, face reflectivity R), with their justification and sources.
- `synth()`: reads the form, validates it and sets up the sensor.
- `quick()`: the instant Δλ and ΔT readouts.
- `drawScreen()` / `drawProfile()`: the ring pattern and the intensity profile (Airy function).
- `readouts()`: the instrument numbers and synthesized sensor parameters.

## Model

- n(T) = n_ref + (dn/dT)·ΔT, so ΔT = Δn / (dn/dT)
- L(T) = L·(1 + α·ΔT)
- Δλ = λ[(n + Δn)(1 + αΔT)/n − 1] ≈ λ(dn/dT / n + α)·ΔT
- I = 1 / (1 + F sin²(δ/2)), F = 4R/(1 − R)², δ = 4πnL·cosθ / λ

The full justification of the material values, assumptions and references is in the project document "FPI Sensor Lab: Cavity Material Specifications".

Your last inputs are saved in the browser's local storage, so the form reopens with them.

---

## Note on this copy

This is the simulator exactly as it was supplied together with the dataset (`Dataset/FPI-Sensor-Lab/fpi-sensor-lab/`). The dataset generator uses its equations and material values. The website embeds a modified copy in `assets/fpi_simulator/index.html` (Visualization tab): it receives the synthesized design, has the custom-material fields and the composite materials, and hides its own header. The material document it refers to is in [`docs/history/`](../../docs/history/README.md).
