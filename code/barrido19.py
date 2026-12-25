"""
Barrido tilt x azimut (91 x 241) con la produccion media de 19 anios meteorologicos (motor19.py).
Espania: todas las GCR y escenarios de precio (mismas caches que leen los demas scripts).
Grecia e Italia: con y sin sombras. Guarda ademas el ingreso de cada anio meteorologico por separado
(cache/por_anio_{zona}_{gcr}.npy, eje: orientacion x 19 anios x 17 precios).
Uso: python barrido19.py
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import malagon_configs_2025_2035 as mc
import malagon_contraste_2026 as ct
import malagon_descomposicion_precio as dp
import malagon_tilt_azimut as M
import motor19
import paises_contraste as pc

SITIO = {"ES": None, "GR": (39.739, 22.545), "IT": (41.932, 12.747)}
_m = {}


def motor(z):
    if z not in _m:
        _m[z] = motor19.espania() if z == "ES" else motor19.Motor(z, *SITIO[z])
    return _m[z]


def tarea(arg):
    z, gcrs, tilt, npy = arg
    P = np.load(npy); m = motor(z)
    n = len(M.AZIMUTS_REL_SUR)
    E = np.zeros((len(gcrs), n)); R = np.zeros((len(gcrs), n, P.shape[1])); W = np.zeros((len(gcrs), n, 19, 17), np.float32)
    EW = np.zeros((len(gcrs), n, 19), np.float32)
    for i, a in enumerate(M.AZIMUTS_REL_SUR):
        for g, ac in enumerate(m.ac(tilt, int(a), gcrs)):
            med = ac.mean(axis=0)
            E[g, i] = med.sum(); R[g, i] = med @ P / 1000; W[g, i] = ac @ P[:, :17] / 1000; EW[g, i] = ac.sum(axis=1)
    return E, R, W, EW


def barre(ex, z, gcrs, P):
    npy = str(M.CACHE_DIR / f"_p_{z}.npy"); np.save(npy, P)
    r = list(ex.map(tarea, [(z, gcrs, int(t), npy) for t in M.TILTS])); Path(npy).unlink()
    return [np.concatenate([x[k] for x in r], axis=1) for k in range(4)]


def tabla(E, R, nombres):
    d = {"Tilt": np.repeat(M.TILTS, 241), "Azimut_rel_Sur": np.tile(M.AZIMUTS_REL_SUR, 91)}
    if E is not None:
        d["Energia_kWh_kWp"] = E
    return pd.DataFrame(d | {n: R[:, k] for k, n in enumerate(nombres)})


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    C, Y = M.CACHE_DIR, mc.YEARS
    ing = [f"Ingreso_{y}" for y in Y]
    idx = M.get_malagon_tmy().index
    clip = lambda d: np.column_stack([np.clip(np.asarray(d[y], float), 0, None) for y in Y])
    esc = ("S1", "S2", "S0", "C24")
    P = [clip(mc.price_vectors_by_year(idx))] + [clip(dp.vectores(dp.precios_escenario(e), idx)) for e in esc]
    mask = np.isin(idx.tz_convert("UTC").month, ct.MESES).astype(float)
    obs = pd.read_csv(C / "omie_hourly_2026.csv", parse_dates=["Fecha"])
    obs = obs[(obs.Fecha >= ct.INI) & (obs.Fecha <= ct.FIN)]
    q2 = M.download_omie_range(M.PRICE_START, M.PRICE_END, C / "omie_hourly.csv")
    q2 = q2[(q2.Fecha >= M.PRICE_START) & (q2.Fecha <= M.PRICE_END)]
    P.append(np.column_stack([mask * 1000, P[0][:, Y.index(2026)] * mask,
                              np.clip(ct.observado_alineado(idx, obs).values, 0, None) * mask,
                              np.clip(M.align_price_to_tmy(idx, q2).values, 0, None)]))
    P = np.column_stack(P)
    G = [None, 0.35, M.GCR_REF, 0.55]
    with ProcessPoolExecutor(10) as ex:
        E, R, W, EW = barre(ex, "ES", G, P)
        for g, gcr in enumerate(G):
            t = "" if gcr is None else f"_gcr{gcr:.3f}"
            tabla(E[g], R[g][:, :17], ing).to_csv(C / f"barrido_multiyear{t}.csv", index=False)
            np.save(C / f"por_anio_ES{t or '_sin'}.npy", W[g]); np.save(C / f"por_anio_energia_ES{t or '_sin'}.npy", EW[g])
        t = f"_gcr{M.GCR_REF:.3f}"
        for k, e in enumerate(esc, 1):
            d = tabla(E[2], R[2][:, 17 * k:17 * k + 17], ing)
            d.to_csv(C / f"barrido_multiyear_{e}{t}.csv", index=False)
            mc.tabla_optimos(d).to_csv(mc.BASE_DIR / f"configs_optimas_{e}{t}.csv", index=False, encoding="utf-8-sig")
        tabla(None, R[2][:, 85:88], ["Energia", "Ing_proy", "Ing_obs"]).to_csv(C / f"barrido_contraste_2026{t}.csv", index=False)
        x = tabla(E[2], R[2][:, 88:], ["Ingreso_EUR_kWp"])
        x["Precio_Medio_Captado"] = 1000 * x.Ingreso_EUR_kWp / x.Energia_kWh_kWp
        x.to_csv(C / f"barrido_tilt_azimut{t}.csv", index=False)
        for z in ("GR", "IT"):
            m = motor(z); la = SITIO[z][0]
            pc._E[z] = (pd.DataFrame(index=m.idx),)       # paises_contraste.precios solo usa el indice
            t0 = max(range(20, 50), key=lambda t: m.ac(t, 0, [None])[0].sum())
            b = np.radians(t0); g = round(1 / (np.cos(b) + np.sin(b) / np.tan(np.radians(61 - la))), 3)
            p = pc.precios(z)
            print(z, "altitud", round(m.alt), "tilt de maxima produccion a Sur", t0, "GCR", g, "| precio medio", {y: round(p[y].attrs["media"], 2) for y in Y}, flush=True)
            Ez, Rz, Wz, _ = barre(ex, z, [g, None], clip(p))
            for k, n in enumerate(("con", "sin")):
                tabla(Ez[k], Rz[k], ing).to_csv(C / f"barrido_{z}_{n}_sombras.csv", index=False)
                np.save(C / f"por_anio_{z}_{n}.npy", Wz[k])


if __name__ == "__main__":
    main()
