# Source spreadsheets

The spreadsheets the website's databases and material values were built from. The app reads the CSV copies in [`core/data/`](../../core/data/README.md), not these files.

| File | Used for | CSV in the app |
|---|---|---|
| `Plano-Convex_Lenses_100-500mm.xlsx` | Viewing-lens database (Market Validation, lens focal lengths) | `lenses_plano_convex.csv` |
| `Newport_BPF_effective_index.xlsx` | Newport 10BPF composites: effective index, reflectivity, temperature-shift assumptions | `newport_bpf.csv` |
| `Andover_Type2_spacer_data.xlsx` | Andover n_eff 1.45 / 2.05 composites: inferred spacer design | `andover_spacers.csv` |
| `fused_silica_solid_etalons_off_the_shelf.xlsx` | LightMachinery fused-silica etalons (Market Validation) | `fused_silica_etalons.csv` |
