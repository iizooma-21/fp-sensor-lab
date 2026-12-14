# Product databases (`core/data/`)

Read by `core/databases.py` for the cavity materials and Market Validation. The source spreadsheets are in [`docs/source_data/`](../../docs/source_data/README.md); the values and their sources are documented in [`docs/MATERIAL_PROPERTY_SOURCES.md`](../../docs/MATERIAL_PROPERTY_SOURCES.md).

| File | Rows | Source | Added |
|---|---|---|---|
| `lenses_plano_convex.csv` | 1,728 | Plano-convex lenses, f = 100–500 mm (Thorlabs, Edmund Optics, Newport, OptoSigma), from *Plano-Convex Lenses 100-500 mm.xlsx* | PR #1 |
| `newport_bpf.csv` | 60 | Newport 10BPF bandpass filters: n*, CWL, FWHM, tolerances, peak T, equivalent R / finesse, thickness, price, from *Newport_BPF_effective_index.xlsx* | PR #5 |
| `fused_silica_etalons.csv` | 28 | LightMachinery off-the-shelf solid fused-silica etalons, from *fused_silica_solid_etalons_off_the_shelf.xlsx* | PR #5 |
| `andover_spacers.csv` | 39 | Andover Type 2 bandpass filters with the inferred spacer (material, index, order m, thickness, confidence), from *Andover_Type2_spacer_data.xlsx* | PR #7 |

Catalogue data were collected from public pages in Nov–Dec 2026. Confirm prices, stock and specifications with the vendor before buying.
