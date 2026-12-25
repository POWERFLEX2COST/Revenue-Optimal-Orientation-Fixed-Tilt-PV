"""
Motor FV multianual: produccion horaria media de 19 anios meteorologicos reales (2005-2023, SARAH-3 + ERA5).

Mismas ecuaciones que ac_power_for_orientation (Perez, Martin-Ruiz, Faiman, PVWatts, sombra entre filas y Passias),
escritas en forma cerrada y evaluadas a la vez sobre todas las horas con sol. La directa sombreada de un campo de
filas infinitas es DNI * min(cos AOI, cos Z / GCR). `python motor19.py` comprueba la igualdad con pvlib anio a anio.
"""
import numpy as np
import pandas as pd
import pvlib

import recurso_openmeteo as om

ANIOS = list(range(2005, 2024))


class Motor:
    def __init__(self, zona, lat, lon, alt=None):
        d = om.serie(zona).ffill()
        d.index = d.index.tz_localize("UTC")
        d = d[~((d.index.month == 2) & (d.index.day == 29))]
        assert len(d) == 8760 * len(ANIOS)
        self.lat, self.lon = lat, lon
        self.alt = alt if alt is not None else float(pvlib.atmosphere.pres2alt(d.pressure.mean()))
        sp = pvlib.solarposition.get_solarposition(d.index, lat, lon, altitude=self.alt, temperature=d.temp_air)
        d.loc[sp.apparent_elevation <= 0, ["dni", "ghi", "dhi"]] = 0.0
        am = pvlib.atmosphere.get_absolute_airmass(pvlib.atmosphere.get_relative_airmass(sp.apparent_zenith), d.pressure)
        de = pvlib.irradiance.get_extra_radiation(d.index)
        self.d, self.sp, self.de, self.am = d, sp, de, am
        self.idx = d.index[:8760]                      # etiquetas (mes, dia, hora UTC); el anio no se usa
        s = np.flatnonzero((sp.apparent_elevation > 0).values & (d.ghi > 0).values)
        c = pvlib.irradiance.perez(1, 180, d.dhi, d.dni, de, sp.apparent_zenith, sp.azimuth, am, return_components=True)
        b1 = np.radians(1)
        dhi = d.dhi.values[s]
        with np.errstate(all="ignore"):
            iso = c["poa_isotropic"].values[s]; hor = c["poa_horizon"].values[s]
            self.F1d = np.nan_to_num(dhi - 2 * iso / (1 + np.cos(b1)))     # DHI*F1
            self.F2d = np.nan_to_num(hor / np.sin(b1))                      # DHI*F2
        self.s, self.dhi, self.dni, self.ghi = s, dhi, d.dni.values[s], d.ghi.values[s]
        z, a = np.radians(sp.apparent_zenith.values[s]), np.radians(sp.azimuth.values[s])
        self.cz, self.sx, self.sy = np.cos(z), np.sin(z) * np.sin(a), np.sin(z) * np.cos(a)
        self.B = np.maximum(self.cz, np.cos(np.radians(85)))
        self.ta, self.U = d.temp_air.values[s], 25.0 + 6.84 * d.wind_speed.values[s]

    def ac(self, tilt, az, gcrs, a_r=0.16, gamma=-0.0037, perdidas=0.86):
        """Lista (una por GCR; None = sin sombras) de potencia AC (kW/kWp) con forma (19, 8760)."""
        b, A = np.radians(tilt), np.radians(180 + az)
        ca = self.cz * np.cos(b) + np.sin(b) * (self.sx * np.sin(A) + self.sy * np.cos(A))
        cp = np.maximum(ca, 0)
        sky = np.maximum(0.5 * (self.dhi - self.F1d) * (1 + np.cos(b)) + self.F1d * cp / self.B + self.F2d * np.sin(b), 0)
        gnd = self.ghi * 0.25 * (1 - np.cos(b)) / 2
        iam = (1 - np.exp(-cp / a_r)) / (1 - np.exp(-1 / a_r))
        i_d, i_g = pvlib.iam.martin_ruiz_diffuse(tilt, a_r=a_r)
        out = []
        for g in gcrs:
            if g is None or tilt == 0:
                dr, sk = self.dni * cp, sky
            else:
                dr = self.dni * np.minimum(cp, self.cz / g)
                sk = sky * (1 - pvlib.shading.sky_diffuse_passias(pvlib.shading.masking_angle_passias(tilt, g)))
            t = self.ta + (dr + sk + gnd) / self.U
            p = (dr * iam + sk * i_d + gnd * i_g) * 1e-3 * (1 + gamma * (t - 25)) * perdidas
            x = np.zeros(8760 * len(ANIOS)); x[self.s] = p
            out.append(x.reshape(len(ANIOS), 8760))
        return out


_ES = []


def espania():
    if not _ES:
        _ES.append(Motor("ES", 39.1717, -3.8547, 646))
    return _ES[0]


if __name__ == "__main__":
    import time
    import malagon_tilt_azimut as M
    m = espania(); rng = np.random.default_rng(0); peor = 0
    for k in range(30):
        t, a, g = int(rng.integers(0, 91)), int(rng.integers(-120, 121)), [None, 0.35, 0.439, 0.55][k % 4]
        y = int(rng.integers(0, 19)); q = slice(8760 * y, 8760 * (y + 1))
        r = M._ac_pvlib(t, a, m.d.iloc[q], m.sp.iloc[q], m.de.iloc[q], m.am.iloc[q], gcr=g).values
        dif = np.abs(r - m.ac(t, a, [g])[0][y]).max(); peor = max(peor, dif)
        if dif > 1e-9: print("DIF", t, a, g, ANIOS[y], dif)
    t0 = time.time()
    for a in range(20): m.ac(60, a, [None, 0.35, 0.439, 0.55])
    print(f"max |dif| horaria con pvlib en 30 casos: {peor:.1e} kW/kWp; {(time.time() - t0) / 20 * 1000:.0f} ms por orientacion (4 GCR)")
