# East or West? Revenue-optimal orientation of fixed-tilt PV plants under price cannibalization and inter-row shading

Code and data for the paper by Ángel Arcos Vargas and Luis Galiana Fajardo (University of Seville, POWERFLEX2COST project), which finds the tilt and azimuth that maximize the day-ahead market revenue of a fixed-tilt, monofacial utility-scale PV plant, 2019–2035, with inter-row shading at a constant ground coverage ratio, and values the reorientation for a new and an existing plant. The method is developed for Spain and then applied to Greece and Italy.

The Spanish case-study plant is in Malagón, Ciudad Real (39.1717° N, 3.8547° W, 646 m), the municipality at the capacity-weighted center of gravity of the Spanish PV fleet; the Greek (39.739° N, 22.545° E) and Italian (41.932° N, 12.747° E) sites follow the same rule. Every result comes from a sweep of 21,931 tilt × azimuth orientations, evaluated hour by hour over 19 real weather years (2005–2023) against hourly day-ahead prices.

> The first version of this repository (December 2026, in the git history) used a single PVGIS typical meteorological year and an earlier price projection, and favored West. With the revised projection and 19 weather years, the revenue optimum still leaves South, but the side depends on the market: East and West almost tie in Spain, West leads in Greece and East, slightly, in Italy.

## Repository layout

```
code/                    all scripts; run them from this folder
code/cache/              inputs (weather, prices, PVGIS) and the precomputed orientation sweeps
data/paper1_inputs/      price inputs for Spain, from the authors' companion price-forecasting paper
data/paises/             observed and projected hourly prices, Greece and Italy (Centre-South zone)
results/                 results tables; figures are written here by the scripts
results/logs/            console output of the final run (2026-12-25)
```

### Inputs

| File | Content |
|---|---|
| `code/Precios_Horarios_Absolutos_2019_2035.xlsx` | Hourly day-ahead price, Spain, 2019–2035 (€/MWh). 2019–2025 observed (OMIE); 2026–2035 reconstructed (annual level → monthly level → hourly shape), with the 2030 and 2035 annual levels anchored to OMIP SPEL Base futures (59.80 and 53.00 €/MWh, 21 October 2026). |
| `code/cache/openmeteo/` | Hourly SARAH-3 irradiance and ERA5 temperature, humidity, wind and pressure, 2005–2023, for the three sites, downloaded from Open-Meteo. |
| `code/cache/malagon_tmy.csv` | PVGIS typical meteorological year at the Spanish site (PVGIS-SARAH3), used only as a check. |
| `code/cache/omie_hourly.csv`, `omie_hourly_2026.csv` | OMIE day-ahead prices, August 2025 – July 2026 and January–September 2026. |
| `code/cache/pvgis_validation_v53.json`, `pvgis_hourly_profiles_v53/` | PVGIS 5.3 results (PVcalc and seriescalc) used in Appendix C. |
| `data/paper1_inputs/` | Observed hourly prices and PV output 2016–2025, projected monthly-to-annual price ratios, and the projected hourly price as a % of the monthly mean (`proyeccion_2019_2035_v3.csv`), from the revised version of the authors' Ridge–XGBoost model (https://github.com/POWERFLEX2COST/Forecasting-Long-Term-Electricity-Market-Duck-Curves-A-Decoupled-Ridge-XGBoost-Approach). |
| `data/paises/` | `precios_*`: observed hourly prices 2019–2025 (€/MWh). `proyeccion_*`: hourly price shape 2026–2035 (`x`, % of the monthly mean) of the same model re-estimated for each zone; the re-estimation itself is not part of this repository. These are illustrative scenarios. |

Not redistributed here (large): the Global Solar Power Tracker map of Global Energy Monitor (CC BY 4.0, 147 MB) and the Natural Earth 1:10m admin boundaries (public domain), used only for the center of gravity of the PV fleet (Appendix A, Fig. A.1). To regenerate Fig. A.1, download
- https://publicgemdata.nyc3.cdn.digitaloceanspaces.com/interim_maps/gspt_map_2026-02.geojson → `code/cache/gem/gspt_map_2026-02.geojson`
- Natural Earth `ne_10m_admin_0_countries` and `ne_10m_admin_1_states_provinces` (GeoJSON, https://www.naturalearthdata.com) → `code/cache/naturalearth/`

### Precomputed orientation sweeps (`code/cache/`)

Each row is one orientation (tilt 0–90°, azimuth −120° to +120° relative to South) with its annual energy and revenue, averaged over the 19 weather years. All are written by `barrido19.py`.

| File | Content |
|---|---|
| `barrido_multiyear_gcr0.439.csv` | Spain, 2019–2035, inter-row shading at the reference GCR (**base case**) |
| `barrido_multiyear_gcr0.350.csv`, `_gcr0.550.csv` | Same, other GCRs |
| `barrido_multiyear.csv` | Same, isolated unshaded array |
| `barrido_multiyear_{S0,S1,S2,C24}_gcr0.439.csv` | Counterfactual price scenarios (Section 4.3, Appendix E) |
| `barrido_{GR,IT}_{con,sin}_sombras.csv` | Greece and Italy, with and without shading |
| `barrido_tilt_azimut_gcr0.439.csv` | Observed prices, August 2025 – July 2026 |
| `barrido_contraste_2026_gcr0.439.csv` | January–September 2026, projected vs observed prices |

`barrido19.py` also writes the revenue of each weather year separately (`por_anio_*.npy`, 230 MB in total). They are not in the repository; run the script once to create them.

## Where each result of the paper comes from

| Paper | Script |
|---|---|
| All sweeps | `barrido19.py` (PV model in `motor19.py`; running `motor19.py` checks it against pvlib) |
| Tables 5 and 7, lifecycle values by side, weather-year counts, Greece and Italy (Table 11) | `resumen19.py` |
| Daylight prices before and after solar noon (Table 7), shading losses at the 2035 optimum, Table C.1, other single figures of the text | `cifras19.py`, `mecanismo19.py` |
| Table 6 (duck curve vs seasonal effect) | `barrido19.py` → `code/configs_optimas_{S1,S2,S0}_gcr0.439.csv` |
| Section 4.4 (effect of inter-row shading, GCR) | `malagon_resultados_sombras.py` |
| Tables 8–9 (new plant: fixed and adjustable mounting) | `malagon_financiero_ciclo_vida.py` |
| Table 10 (existing plant: rebuild) | `malagon_financiero_planta_existente.py` |
| Section 4.5, single PVGIS typical year | `comprobacion_tmy_pvgis.py` |
| Figures 2–5, D.1 (and A.1) | `figuras_publicacion.py` (needs `por_anio_*.npy`) |
| Appendix A (center of gravity) | `malagon_centro_gravedad.py` (needs the GEM and Natural Earth files) |
| Table D.1 (one-axis sensitivity) | `malagon_sensibilidad_ejes.py` |
| Appendix E (exclusion of 2024) | `barrido19.py` → `code/configs_optimas_C24_gcr0.439.csv` |
| Table F.1 (price anchors ±20 %) | `malagon_financiero_anclas.py --base-anclas 59.80 53.00` |
| Table G.1 (projected vs observed 2026) | `malagon_contraste_2026.py` |

## Reproducing the results

```bash
pip install -r requirements.txt
cd code
python generar_precios_horarios_2019_2035.py   # optional: rebuilds the Spanish price workbook
python barrido19.py                            # all sweeps; about 4 min with 10 processes
python resumen19.py
python cifras19.py
python mecanismo19.py
python malagon_resultados_sombras.py
python malagon_financiero_ciclo_vida.py
python malagon_financiero_planta_existente.py
python malagon_financiero_anclas.py --base-anclas 59.80 53.00
python malagon_contraste_2026.py
python malagon_sensibilidad_ejes.py
python comprobacion_tmy_pvgis.py
python figuras_publicacion.py
```

Do not run `malagon_anclas_omip.py`: the price workbook already uses the OMIP anchors, and the script is kept only for the functions that others import. `malagon_tilt_azimut.py` and the other `malagon_*` modules hold shared functions. If the Open-Meteo files are deleted, `recurso_openmeteo.py` downloads them again.

Results were produced with Python 3.14, pvlib 0.15, numpy 2.4, pandas 3.0, scipy 1.18 and matplotlib 3.11. Comments and some column names are in Spanish (`Anio` = year, `Ingreso` = revenue, `Azimut_rel_Sur` = azimuth relative to South, `con/sin sombras` = with/without shading).

## Data sources

Day-ahead prices: OMIE (https://www.omie.es) for Spain; Ember (https://ember-energy.org, CC BY 4.0) and Energy-Charts, Fraunhofer ISE (https://energy-charts.info) for Greece and Italy. Weather: EUMETSAT CM SAF SARAH-3 irradiance and ECMWF ERA5 reanalysis, through Open-Meteo (https://open-meteo.com, CC BY 4.0). Check of the PV model: PVGIS, European Commission Joint Research Centre (https://re.jrc.ec.europa.eu/pvg_tools/). Futures prices: OMIP (https://www.omip.pt). PV plant locations: Global Solar Power Tracker, Global Energy Monitor (CC BY 4.0). Boundaries: Natural Earth.

## Citation

If you use this code or data, please cite the paper.
