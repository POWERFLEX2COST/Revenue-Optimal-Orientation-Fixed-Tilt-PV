"""
Section 4.5 / Appendix C: the same sweep with the single PVGIS typical meteorological year (cache/malagon_tmy.csv)
instead of the 19 real weather years. Shows that one typical year can change the side (East/West) of the optimum.
Inter-row shading at the reference GCR; 1-degree grid. Usage: python comprobacion_tmy_pvgis.py  (about 1-3 min)
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[v] = "1"
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pvlib

import malagon_configs_2025_2035 as mc
import malagon_financiero_ciclo_vida as cv
import malagon_tilt_azimut as M

_E = {}


def entorno():
    if not _E:
        t = M._tmy_pvgis(M.CACHE_DIR / "malagon_tmy.csv")
        sp = pvlib.solarposition.get_solarposition(t.index, M.LAT, M.LON, altitude=M.ALT, temperature=t["temp_air"])
        am = pvlib.atmosphere.get_absolute_airmass(pvlib.atmosphere.get_relative_airmass(sp["apparent_zenith"]), t["pressure"])
        _E["e"] = (t, sp, pvlib.irradiance.get_extra_radiation(t.index), am)
        p = mc.price_vectors_by_year(t.index)
        _E["p"] = np.column_stack([np.clip(np.asarray(p[y], float), 0, None) for y in mc.YEARS])
    return _E["e"], _E["p"]


def tarea(tilt):
    e, P = entorno()
    return np.array([M._ac_pvlib(tilt, int(a), *e, gcr=M.GCR_REF).values for a in M.AZIMUTS_REL_SUR]) @ P / 1000


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor(min(10, os.cpu_count() or 1)) as ex:
        R = np.concatenate(list(ex.map(tarea, [int(t) for t in M.TILTS])))
    T, A = np.repeat(M.TILTS, len(M.AZIMUTS_REL_SUR)), np.tile(M.AZIMUTS_REL_SUR, len(M.TILTS))
    r = int(np.flatnonzero((T == 36) & (A == 0))[0])
    w = np.zeros(len(mc.YEARS))
    for y in cv.YEARS:
        w[mc.YEARS.index(min(y, 2035))] += (1 - cv.IVPEE) * (1 - cv.DEG) ** (y - 2026) / (1 + cv.RATE) ** (y - 2025)
    for n, v in [(str(y), R[:, k]) for k, y in enumerate(mc.YEARS)] + [("2026-2050", R @ w)]:
        g = 100 * (v / v[r] - 1)
        e, o = np.where(A < 0, g, -99).argmax(), np.where(A > 0, g, -99).argmax()
        print(f"{n}: best East {T[e]}/{A[e]:+d} {g[e]:+.1f} % | best West {T[o]}/{A[o]:+d} {g[o]:+.1f} %")
