"""
Recurso solar sin PVGIS: irradiancia EUMETSAT CM SAF SARAH-3 (medias horarias) y meteorologia ERA5, 2005-2023,
servidas por Open-Meteo (https://open-meteo.com, CC BY 4.0, sin clave), y anio meteorologico tipico (TMY)
con el metodo de ISO 15927-4 (el que usa PVGIS): por mes, estadistico de Finkelstein-Schafer de GHI,
temperatura y humedad; de los tres mejores anios, el de viento medio mas cercano a la media.

Emplazamientos: Malagon (control frente al TMY de PVGIS) y centros de gravedad de la flota FV de Grecia e Italia
(Global Solar Power Tracker, febrero 2026, plantas PV en operacion ponderadas por potencia).

Uso: python recurso_openmeteo.py   (reanudable; guarda en cache/openmeteo)
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

CACHE = Path(__file__).parent / "cache" / "openmeteo"
SITIOS = {"ES": (39.1717, -3.8547), "GR": (39.739, 22.545), "IT": (41.932, 12.747)}
BLOQUES = [("2005-01-01", "2010-12-31"), ("2011-01-01", "2016-12-31"), ("2017-01-01", "2024-01-01")]
SAT = ("https://satellite-api.open-meteo.com/v1/archive", "eumetsat_sarah3",
       "shortwave_radiation,direct_normal_irradiance,diffuse_radiation")
ERA = ("https://archive-api.open-meteo.com/v1/archive", "era5",
       "temperature_2m,relative_humidity_2m,wind_speed_10m,surface_pressure")


def baja(z, nombre, url, modelo, variables):
    f = CACHE / f"{z}_{nombre}.csv"
    if f.exists():
        return pd.read_csv(f, index_col=0, parse_dates=True)
    partes = []
    for a, b in BLOQUES:
        for intento in range(8):
            r = requests.get(url, timeout=180, params=dict(latitude=SITIOS[z][0], longitude=SITIOS[z][1], start_date=a,
                             end_date=b, hourly=variables, models=modelo, timezone="GMT", wind_speed_unit="ms"))
            if r.ok:
                break
            print(z, nombre, a, r.status_code, r.text[:150], flush=True); time.sleep(65)
        r.raise_for_status()
        j = r.json(); h = j["hourly"]
        partes.append(pd.DataFrame(h).set_index("time"))
        print(z, nombre, a, len(h["time"]), "malla", j["latitude"], j["longitude"], "alt", j["elevation"], flush=True)
        time.sleep(20)
    d = pd.concat(partes); d.index = pd.to_datetime(d.index); d.to_csv(f)
    return d


def serie(z):
    """Serie horaria: cada registro es el periodo [HH, HH+1) UTC, etiquetado HH:30."""
    s, e = baja(z, "sarah3", *SAT), baja(z, "era5", *ERA)
    s = s.copy(); s.index = s.index - pd.Timedelta(minutes=30)          # media de la hora anterior -> centro
    m = ((e + e.shift(-1)) / 2); m.index = m.index + pd.Timedelta(minutes=30)
    d = s.join(m, how="inner")
    d = d[(d.index >= "2005-01-01") & (d.index < "2024-01-01")]
    d.columns = ["ghi", "dni", "dhi", "temp_air", "relative_humidity", "wind_speed", "pressure"]
    d["pressure"] *= 100
    return d


def tmy(d):
    d = d[~((d.index.month == 2) & (d.index.day == 29))].ffill()
    dia = d.groupby(d.index.normalize()).mean()
    elegidos = {}
    for m in range(1, 13):
        x = dia[dia.index.month == m]; anios = sorted(x.index.year.unique()); rangos = np.zeros(len(anios))
        for v in ("ghi", "temp_air", "relative_humidity"):
            todo = np.sort(x[v].values)
            fs = []
            for y in anios:
                q = np.sort(x[x.index.year == y][v].values)
                F = np.arange(1, len(q) + 1) / (len(q) + 1)
                fs.append(np.abs(np.searchsorted(todo, q, side="right") / (len(todo) + 1) - F).sum())
            rangos += pd.Series(fs).rank().values
        tres = [anios[i] for i in np.argsort(rangos, kind="stable")[:3]]
        w = x.wind_speed
        elegidos[m] = min(tres, key=lambda y: abs(w[w.index.year == y].mean() - w.mean()))
    t = pd.concat([d[(d.index.month == m) & (d.index.year == y)] for m, y in elegidos.items()])
    assert len(t) == 8760
    t.index = t.index.tz_localize("UTC")
    return t, elegidos


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); CACHE.mkdir(parents=True, exist_ok=True)
    for z in SITIOS:
        d = serie(z); t, e = tmy(d); t.to_csv(CACHE / f"tmy_{z}.csv")
        n = len(d) / 8766
        print(z, "nulos", d.isna().sum().to_dict(), "| GHI medio", round(d.ghi.sum() / 1000 / n), "TMY", round(t.ghi.sum() / 1000), e, flush=True)
