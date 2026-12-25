"""
Aplicacion del metodo a Grecia (Tesalia) e Italia (Lacio, zona Centro-Sur), y control del recurso solar en Malagon.

Mismo modelo FV, sombras, curtailment, malla de 1 grado y supuestos financieros que Espania. Cambian:
 - recurso: TMY de SARAH-3 + ERA5 (recurso_openmeteo.py), medias horarias ya centradas en HH:30 UTC;
 - referencia: inclinacion Sur de maxima produccion sin sombras y GCR de la regla del solsticio, por emplazamiento;
 - precios 2019-2025: observados; 2026-2035: forma horaria del mismo modelo (Paper 1 R1) reestimado en cada zona,
   ratios mensuales = media 2019-2025, nivel anual = 2025 observado x la senda relativa de las anclas espaniolas
   (el nivel no afecta al optimo ni a la ganancia de cada anio).

Uso: python paises_contraste.py     Salida: results/paises/
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pvlib

import malagon_configs_2025_2035 as mc
import malagon_financiero_ciclo_vida as cv
import malagon_tilt_azimut as M

BASE = Path(__file__).parent
DATOS, OUT = BASE.parent / "data" / "paises", BASE.parent / "results" / "paises"
CASOS = {"ES": (39.1717, -3.8547, 646, "Europe/Madrid", None), "GR": (39.739, 22.545, None, "Europe/Athens", "GR"),
         "IT": (41.932, 12.747, None, "Europe/Rome", "IT-Centre-South")}
YEARS = list(range(2019, 2036))
NIVEL = dict(zip(range(2026, 2036), np.interp(range(2026, 2036), [2025, 2030, 2035], [65.2887, 59.80, 53.00]) / 65.2887))
_E = {}


def entorno(z):
    if z not in _E:
        la, lo, al, _, _ = CASOS[z]
        t = pd.read_csv(BASE / "cache" / "openmeteo" / f"tmy_{z}.csv", index_col=0)
        t.index = pd.to_datetime(t.index, utc=True)
        al = al if al is not None else pvlib.atmosphere.pres2alt(t.pressure.mean())
        sp = pvlib.solarposition.get_solarposition(t.index, la, lo, altitude=al, temperature=t["temp_air"])
        t.loc[sp.apparent_elevation <= 0, "dni"] = 0.0
        am = pvlib.atmosphere.get_absolute_airmass(pvlib.atmosphere.get_relative_airmass(sp["apparent_zenith"]), t["pressure"])
        _E[z] = (t, sp, pvlib.irradiance.get_extra_radiation(t.index), am)
    return _E[z]


def ac(z, t, a, g):
    return M.ac_power_for_orientation(t, a, *entorno(z), gcr=g).values


def precios(z):
    idx = entorno(z)[0].index
    if z == "ES":
        return mc.price_vectors_by_year(idx.tz_convert("Europe/Madrid"))
    tz, zona = CASOS[z][3:]
    h = pd.read_csv(DATOS / f"precios_{zona}_2019_2025.csv")
    h["dia"] = pd.to_datetime(h.fecha).dt.day
    r = (h.groupby(["anio", "mes"]).precio.mean() / h.groupby("anio").precio.mean() * 100).groupby("mes").mean()
    p = pd.read_csv(DATOS / f"proyeccion_{zona}_2026_2035.csv")
    p["dia"] = pd.to_datetime(p.ts).dt.day
    p25 = h[h.anio == 2025].precio.mean()
    p["precio"] = p.x / p.groupby(["anio", "mes"]).x.transform("mean") * p.mes.map(r)
    p["precio"] *= p.anio.map(NIVEL) * p25 / p.groupby("anio").precio.transform("mean")
    print(z, "ratios mensuales", r.round(0).to_dict(), "| P2025", round(p25, 2))
    q = pd.concat([h, p])
    out = {}
    for y in YEARS:
        c = pd.DatetimeIndex(pd.to_datetime(dict(year=y, month=idx.month, day=idx.day, hour=idx.hour), utc=True)).tz_convert(tz)
        lk = q[q.anio == y].groupby(["mes", "dia", "hora"]).precio.mean()
        out[y] = pd.Series([lk.get(k, np.nan) for k in zip(c.month, c.day, c.hour + 1)]).ffill().bfill()
        out[y].attrs["media"] = q[q.anio == y].precio.mean()
    return out


def tarea(a):
    z, g, t, npy = a
    AC = np.array([ac(z, t, az, g) for az in M.AZIMUTS_REL_SUR])
    return AC.sum(axis=1), AC @ np.load(npy) / 1000


def main():
    sys.stdout.reconfigure(encoding="utf-8"); OUT.mkdir(parents=True, exist_ok=True)
    resumen = []
    with ProcessPoolExecutor(10) as ex:
        for z in CASOS:
            la = CASOS[z][0]
            t0 = max(range(20, 50), key=lambda t: ac(z, t, 0, None).sum())
            t0 = 36 if z == "ES" else t0
            b = np.radians(t0); g = round(1 / (np.cos(b) + np.sin(b) / np.tan(np.radians(61 - la))), 3)
            pv = precios(z); npy = str(OUT / f"_{z}.npy")
            np.save(npy, np.column_stack([np.clip(np.asarray(pv[y]), 0, None) for y in YEARS]))
            for gcr in (g, None):
                R = list(ex.map(tarea, [(z, gcr, int(t), npy) for t in M.TILTS]))
                d = pd.DataFrame({"Tilt": np.repeat(M.TILTS, 241), "Azimut_rel_Sur": np.tile(M.AZIMUTS_REL_SUR, 91),
                                  "Energia_kWh_kWp": np.concatenate([r[0] for r in R])})
                d[[f"Ingreso_{y}" for y in YEARS]] = np.concatenate([r[1] for r in R])
                et = "sin sombras" if gcr is None else f"GCR {g}"
                d.to_csv(OUT / f"barrido_{z}_{'sin' if gcr is None else 'con'}_sombras.csv", index=False)
                ref = d[(d.Tilt == t0) & (d.Azimut_rel_Sur == 0)].iloc[0]
                print(f"\n== {z} {et} | referencia {t0}/0, E {ref.Energia_kWh_kWp:.1f}")
                for y in YEARS:
                    c = d[f"Ingreso_{y}"]; o = d.loc[c.idxmax()]; G = 100 * (c / ref[f"Ingreso_{y}"] - 1)
                    media = pv[y].attrs.get("media", np.nan)
                    capt = 1e5 * ref[f"Ingreso_{y}"] / ref.Energia_kWh_kWp / media
                    fila = dict(zona=z, sombras=et, anio=y, tilt=int(o.Tilt), az=int(o.Azimut_rel_Sur), ganancia=G.max(),
                                mejor_este=G[d.Azimut_rel_Sur < 0].max(), mejor_oeste=G[d.Azimut_rel_Sur > 0].max(),
                                captado_ref_pct=capt, ingreso_ref=ref[f"Ingreso_{y}"], h_le0=int((np.asarray(pv[y]) <= 0).sum()))
                    resumen.append(fila)
                    print("  " + " ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in fila.items() if k not in ("zona", "sombras")))
                van = cv.flujos(d).sum(axis=0); i = int(van.argmax()); vr = van[ref.name]
                print(f"  fija 2026-2050: {d.Tilt[i]}/{d.Azimut_rel_Sur[i]:+d} {100 * (van[i] / vr - 1):+.2f} % (VA ref {vr:.1f})")
            Path(npy).unlink()
    pd.DataFrame(resumen).round(3).to_csv(OUT / "resumen_paises.csv", index=False)


if __name__ == "__main__":
    main()
