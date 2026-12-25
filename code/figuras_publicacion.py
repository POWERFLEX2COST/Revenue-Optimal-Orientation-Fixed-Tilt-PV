"""
Figures of the paper at publication size (PDF and PNG), drawn from the cached sweeps.
Run barrido19.py first (it writes the per-weather-year files used by fig_countries). Fig. A.1 needs the GEM and
Natural Earth files (see README) and is skipped without them. Usage: python figuras_publicacion.py
Output: ../results/figures/
"""
import sys, os
from datetime import date
from pathlib import Path

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np, pandas as pd, requests
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

SRC = Path(__file__).resolve().parent
PDF = PNG = SRC.parent / "results" / "figures"
PDF.mkdir(parents=True, exist_ok=True)
def blocked(*a, **k): raise RuntimeError("network blocked: use the cached data")
requests.get = requests.post = blocked
os.chdir(SRC)

import malagon_tilt_azimut as base
import malagon_centro_gravedad as cg
import malagon_sombreado_figura as sh
import malagon_sensibilidad_ejes as se

INK, INK2, GRID, AXIS = "#1a1a19", "#3f3e3a", "#e1e0d9", "#8a8983"
BLUE, ORANGE, RAMP = base.BLUE, base.ORANGE, base.BLUE_RAMP
TW = 6.4167                                   # ancho de texto del Word (pulgadas)
plt.rcdefaults()
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial"], "font.size": 8.5, "axes.titlesize": 9,
    "axes.labelsize": 8.5, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.7, "xtick.major.width": 0.7, "ytick.major.width": 0.7,
    "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "pdf.fonttype": 42,
    "legend.handlelength": 2.0, "figure.facecolor": "white", "axes.facecolor": "white"})


def save(fig, name):
    fig.savefig(PDF / f"{name}.pdf", dpi=600)
    fig.savefig(PNG / f"{name}.png", dpi=600)
    plt.close(fig); print("->", name)


def open_axes(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)


def fig_price():
    x = SRC / "Precios_Horarios_Absolutos_2019_2035.xlsx"
    m, a = pd.read_excel(x, sheet_name="Resumen_Mensual"), pd.read_excel(x, sheet_name="Resumen_Anual")
    m["F"] = pd.to_datetime(dict(year=m.Anio, month=m.Mes, day=15)); a["F"] = pd.to_datetime(dict(year=a.Anio, month=7, day=1))
    m, a = m.sort_values("F"), a.sort_values("F")
    hm, ha, pa = m[m.Tipo == "Historico"], a[a.Tipo == "Historico"], a[a.Tipo == "Proyectado"]
    pm = pd.concat([hm.iloc[[-1]], m[m.Tipo == "Proyectado"]]); M, A = "Precio_Medio_Mensual_EUR_MWh", "Precio_Medio_Anual_EUR_MWh"
    link = pd.concat([ha.iloc[[-1]], pa.iloc[[0]]])
    fig, ax = plt.subplots(figsize=(TW, 3.3), layout="constrained")
    thin, thick = dict(color=BLUE, lw=0.8, alpha=0.55), dict(color=BLUE, lw=1.8)
    hollow = dict(ls="--", marker="o", ms=4.5, mfc="white", mew=1.2)
    ax.plot(hm.F, hm[M], label="Monthly mean", **thin); ax.plot(pm.F, pm[M], ls=(0, (4, 2)), **thin)
    ax.plot(ha.F, ha[A], marker="o", ms=4.5, label="Annual mean, historical (2019–2025)", **thick)
    ax.plot(link.F, link[A], ls="--", **thick)
    ax.plot(pa.F, pa[A], label="Annual mean, projected (2026–2035)", **hollow, **thick)
    ax.axvline(date(2026, 1, 1), color=AXIS, lw=0.8, ls=":")
    ax.annotate("Projection →", (date(2026, 1, 1), 215), xytext=(4, 0), textcoords="offset points", fontsize=8, color=INK2)
    for y, t in {2022: "2022 crisis peak", 2025: "2025 anchor", 2030: "2030 anchor", 2035: "2035 anchor"}.items():
        r = a[a.Anio == y].iloc[0]
        txt, kw = f"{r[A]:.2f} €/MWh\n({t})", dict(fontsize=8, fontweight="bold")
        if y == 2022:
            ax.annotate(txt, (r.F, r[A]), xytext=(7, 0), textcoords="offset points", ha="left", va="bottom", **kw)
        else:  # above the monthly peaks, so that no data are covered
            ax.annotate(txt, (r.F, r[A]), xytext=(r.F, 136), ha="center", va="bottom",
                        bbox=dict(fc="white", ec="none", pad=0.8), arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkB=3), **kw)
    ax.set(ylabel="Price (€/MWh)", xlabel="Year", ylim=(0, 300), xlim=(date(2018, 11, 1), date(2036, 9, 1)))
    ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(axis="y"); open_axes(ax); ax.legend(loc="upper right", frameon=False)
    save(fig, "fig_absolute_price_evolution")


def fig_heatmap():
    df = pd.read_csv(SRC / "cache" / "barrido_multiyear_gcr0.439.csv")
    cmap = LinearSegmentedColormap.from_list("seq_blue", ["#fcfcfb", BLUE, "#0d366b"])
    fig, axes = plt.subplots(1, 2, figsize=(TW, 2.95), layout="constrained", sharey=True)
    for ax, (y, t) in zip(axes, {2025: "2025 (historical)", 2035: "2035 (projected)"}.items()):
        c = f"Ingreso_{y}"; p = df.pivot(index="Tilt", columns="Azimut_rel_Sur", values=c)
        im = ax.pcolormesh(p.columns, p.index, p.values, cmap=cmap, shading="nearest", rasterized=True)
        cb = fig.colorbar(im, ax=ax, pad=0.02, aspect=25); cb.set_label("Annual revenue (€/kWp)"); cb.outline.set_linewidth(0.5)
        o = df.loc[df[c].idxmax()]; print("   max", y, o.Tilt, o.Azimut_rel_Sur, round(o[c], 2))
        ax.axvline(0, color="white", lw=0.8, ls=":", alpha=0.8)
        ax.scatter([o.Azimut_rel_Sur], [o.Tilt], color=ORANGE, edgecolor="white", s=42, lw=1, zorder=5)
        az = f"{o.Azimut_rel_Sur:+.0f}°" if o.Azimut_rel_Sur else "0°"
        ax.annotate(f"Maximum:\n{o.Tilt:.0f}° / {az}", (o.Azimut_rel_Sur, o.Tilt), xytext=(7, 0) if y == 2025 else (-7, 0),
                    textcoords="offset points", ha="left" if y == 2025 else "right", va="center", fontsize=8, color="white")
        if y == 2035:
            e = df.loc[df[c].where(df.Azimut_rel_Sur < 0).idxmax()]
            ax.scatter([e.Azimut_rel_Sur], [e.Tilt], facecolor="none", edgecolor="white", s=42, lw=1.2, zorder=5)
            ax.annotate(f"Best East:\n{e.Tilt:.0f}° / {e.Azimut_rel_Sur:+.0f}°", (e.Azimut_rel_Sur, e.Tilt), xytext=(7, 0),
                        textcoords="offset points", ha="left", va="center", fontsize=8, color="white")
        ax.set_title(t, loc="left"); ax.set_xlabel("Azimuth relative to South (°)\nnegative = East, positive = West")
        ax.set_xticks([-120, -60, 0, 60, 120])
    axes[0].set_ylabel("Tilt (°)")
    save(fig, "fig_tilt_azimut_heatmap")


def fig_shading():
    data = {l: sh.optima(c) for l, c, _, _ in sh.CASES}
    grey = "#7a7974"; col = [grey, RAMP[1], RAMP[3], "#0a1f3f"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(TW, 3.1), width_ratios=[1.12, 1], layout="constrained")
    for (l, _, _, ls), c in zip(sh.CASES, col):
        d = data[l]; e = d.iloc[-1]
        a1.plot(d.year, d.gain, color=c, ls=ls, lw=1.5, marker="o", ms=3, label=l)
        a1.annotate(f"{e.gain:.0f} %", (e.year, e.gain), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8)
    a1.axvspan(2025.5, 2035.5, color=GRID, alpha=0.5, zorder=0, lw=0)
    a1.text(2025.8, 64, "projected", fontsize=8, color=INK2, va="top")
    a1.set(xlim=(2018.5, 2037.8), ylim=(-4, 104), xticks=range(2019, 2036, 4), xlabel="Year",
           ylabel="Revenue gain of the yearly maximum over\nthe reference orientation (36° / 0°), %")
    a1.legend(loc="upper left", frameon=False, borderaxespad=0.1); a1.set_title("(a) Revenue gain from reorientation", loc="left")
    for k, c, mk in ((0, grey, "o"), (2, RAMP[3], "D")):
        l = sh.CASES[k][0]; d = data[l].sort_values("year")
        for lado, g in d.groupby((np.sign(d.az) > 0) & (d.az.abs() > 20)):   # sin unir los dos picos
            a2.plot(g.az, g.tilt, color=c, lw=1.2, ls="--" if k == 0 else "-", marker=mk, ms=4.5, mec="white", mew=0.6,
                    label=None if lado else l, zorder=2)
        for y in (2030, 2035):                                  # sin sombras: fuera/arriba; con sombras: dentro/abajo
            r = d[d.year == y].iloc[0]; e = -1 if r.az < 0 else 1
            a2.annotate(str(y), (r.az, r.tilt), xytext=((7, 1) if e < 0 else (0, 6)) if k == 0 else (-e * 7, -3 if e < 0 else -10), textcoords="offset points",
                        ha=("left" if e < 0 else "center") if k == 0 else "left" if e < 0 else "right", fontsize=8, color=c if k else INK2)
    for (k, c, mk), arch in zip(((0, grey, "o"), (2, RAMP[3], "D")), ("barrido_multiyear.csv", "barrido_multiyear_gcr0.439.csv")):
        b = pd.read_csv(SRC / "cache" / arch); b = b[b.Azimut_rel_Sur < 0]          # best East once West leads
        d = data[sh.CASES[k][0]]; q = [b.loc[b[f"Ingreso_{int(y)}"].idxmax()] for y in sorted(d.year[(d.az > 20)])]
        a2.scatter([e.Azimut_rel_Sur for e in q], [e.Tilt for e in q], marker=mk, s=24, facecolor="white", edgecolor=c, lw=1, zorder=3,
                   label="Best East, once West leads" if k else None)
        a2.annotate("2035", (q[-1].Azimut_rel_Sur, q[-1].Tilt), xytext=(-2, 7) if k == 0 else (-3, -13), textcoords="offset points", ha="center",
                    fontsize=8, color=c if k else INK2)
    a2.scatter([0], [36], marker="X", s=48, color="white", edgecolor=INK, lw=1, zorder=5, label="Reference (36° / 0°)")
    a2.axvline(0, color=AXIS, lw=0.8, ls=":", zorder=1)
    a2.set(xlim=(-108, 105), ylim=(-2, 88), ylabel="Tilt (°)", xlabel="Azimuth relative to South (°)\nnegative = East, positive = West")
    a2.legend(loc="lower center", frameon=False, borderaxespad=0.1); a2.set_title("(b) Trajectory of the maximum, 2019–2035", loc="left")
    for ax in (a1, a2): ax.grid(True); open_axes(ax)
    save(fig, "fig_shading_gcr")


def fig_centroid():
    import json
    if not (cg.GEM.exists() and cg.NE_PAISES.exists() and cg.NE_REGIONES.exists()):
        print("Fig. A.1 skipped: GEM / Natural Earth files not found (see README)"); return
    df = cg.cargar_gem(); b = df[(df.status == "operating") & df.tech.isin(cg.PV) & ~df.region.isin(cg.FUERA_PENINSULA)]
    la, lo = cg.centro_gravedad(b); print("  ", len(b), round(b.mw.sum()), round(la, 2), round(lo, 2))
    fig, ax = plt.subplots(figsize=(0.9 * TW, 4.55), layout="constrained"); ax.set_facecolor("#eef3f8"); k = (5.775 / 8.4) ** 2 * 0.9
    for f in json.loads(cg.NE_PAISES.read_text(encoding="utf-8"))["features"]:
        a3 = f["properties"]["ADM0_A3"]
        if a3 in ("ESP", "PRT", "FRA", "AND", "MAR", "DZA", "GIB"):
            for r in cg.anillos(f["geometry"]):
                ax.fill(r[:, 0], r[:, 1], color="white" if a3 == "ESP" else "#eeede8", zorder=1)
                ax.plot(r[:, 0], r[:, 1], color="#b5b4ac" if a3 == "ESP" else "#d5d4cc", lw=0.6, zorder=2)
    for f in json.loads(cg.NE_REGIONES.read_text(encoding="utf-8"))["features"]:
        if f["properties"]["adm0_a3"] == "ESP":
            for r in cg.anillos(f["geometry"]): ax.plot(r[:, 0], r[:, 1], color="#d5d4cc", lw=0.4, zorder=2)
    ax.scatter(b.lon, b.lat, s=b.mw * k, color=RAMP[2], alpha=0.35, linewidths=0, zorder=3)
    ax.plot(cg.LON, cg.LAT, marker="o", ms=5, color=INK, mec="white", mew=1, zorder=5, ls="none")
    ax.plot(lo, la, marker="*", ms=13, color=ORANGE, mec="white", mew=1, zorder=6, ls="none")
    box = dict(boxstyle="round,pad=0.3", fc="white", ec="#b5b4ac", lw=0.6); arrow = dict(arrowstyle="-", color=INK2, lw=0.7)
    ax.annotate("Center of gravity of Spanish PV", (lo, la), xytext=(20, 38), textcoords="offset points", fontsize=8, bbox=box, arrowprops=arrow, zorder=7)
    ax.annotate("Malagón", (cg.LON, cg.LAT), xytext=(20, -26), textcoords="offset points", fontsize=8, bbox=box, arrowprops=arrow, zorder=7)
    h = [Line2D([], [], ls="none", marker="o", color=RAMP[2], alpha=0.5, mew=0, ms=np.sqrt(q * k), label=f"{q} MW") for q in (10, 100, 400)]
    h += [Line2D([], [], ls="none", marker="*", color=ORANGE, ms=9, label="Center of gravity"), Line2D([], [], ls="none", marker="o", color=INK, ms=4, label="Malagón")]
    ax.legend(handles=h, loc="lower right", facecolor="white", edgecolor="#b5b4ac", labelspacing=0.8, title="Operating PV phases", title_fontsize=8)
    ax.set(xlim=(-9.6, 3.6), ylim=(35.8, 44.0), xlabel="Longitude (°)", ylabel="Latitude (°)"); ax.set_aspect(1 / np.cos(np.radians(40)))
    save(fig, "fig_pv_centroid")


def fig_axes():
    df = pd.read_csv(SRC / "cache" / "barrido_multiyear_gcr0.439.csv"); opt = se.yearly_optima(df)
    cols = dict(zip(se.CHART_YEARS, ["#00204c", "#7c7b78", "#b8860b"])); AZ = "Azimuth relative to South (°)"
    for s, x, fx, xl, w, n in ((se.build_azimuth_sweep(df, opt), "Azimuth", "Tilt_fixed", AZ, "tilt", "azimut"),
                               (se.build_tilt_sweep(df, opt), "Tilt", "Azimuth_fixed", "Tilt (°)", "azimuth", "tilt"),
                               (se.build_azimuth_sweep_prodopt(df), "Azimuth", "Tilt_fixed", AZ, "tilt", "azimut_prodopt"),
                               (se.build_tilt_sweep_prodopt(df), "Tilt", "Azimuth_fixed", "Tilt (°)", "azimuth", "tilt_prodopt")):
        fig, ax = plt.subplots(figsize=(0.49 * TW, 2.75), layout="constrained")
        for y, c in cols.items():
            d = s[s.Year == y]; v = d[fx].iloc[0]; vt = f"{v:+d}°" if (w == "azimuth" and v) else f"{v}°"
            ax.plot(d[x], d.Revenue_EUR_kWp, color=c, lw=1.5, label=f"{y} ({w} {vt})")
            p = d.loc[d.Revenue_EUR_kWp.idxmax()]; q = int(p[x]); qt = f"{q:+d}°" if (x == "Azimuth" and q) else f"{q}°"
            ax.scatter([p[x]], [p.Revenue_EUR_kWp], color=c, s=18, zorder=5, edgecolor="white", lw=0.6)
            ax.annotate(f"{p.Revenue_EUR_kWp:.1f} €/kWp at {qt}", (p[x], p.Revenue_EUR_kWp), xytext=(0, 5), textcoords="offset points",
                        ha="center" if abs(q) < 60 or x == "Tilt" and q < 60 else "right", fontsize=8, color=INK)
        ax.set(ylim=(0, 96), xlabel=xl, ylabel="Revenue (€/kWp/yr)"); ax.grid(axis="y"); open_axes(ax)
        ax.set_xticks([-120, -60, 0, 60, 120] if x == "Azimuth" else [0, 30, 60, 90])
        fig.legend(*ax.get_legend_handles_labels(), loc="outside upper center", ncols=2, frameon=False, columnspacing=1, handlelength=1.5)
        for t in fig.findobj(matplotlib.text.Text): t.set_text(t.get_text().replace(" -", " \u2212"))
        save(fig, f"fig_sensibilidad_{n}")


def fig_countries():
    T, A = np.repeat(np.arange(91), 241), np.tile(np.arange(-120, 121), 91); Y = np.arange(2019, 2036)
    fig, axes = plt.subplots(1, 3, figsize=(TW, 2.75), layout="constrained", sharey=True)
    for ax, (tag, t0, n) in zip(axes, (("ES_gcr0.439", 36, "(a) Spain"), ("GR_con", 35, "(b) Greece"), ("IT_con", 38, "(c) Italy"))):
        W = np.load(SRC / "cache" / f"por_anio_{tag}.npy").astype(float); r = np.flatnonzero((T == t0) & (A == 0))[0]
        m = 100 * (W.mean(1) / W.mean(1)[r] - 1)
        for lado, c, ls, mk in (("East", ORANGE, "--", "o"), ("West", BLUE, "-", "s")):
            i = np.where((A < 0 if lado == "East" else A > 0)[:, None], m, -99).argmax(0)
            g = np.array([100 * (W[i[k], :, k] / W[r, :, k] - 1) for k in range(17)])
            ax.fill_between(Y, g.min(1), g.max(1), color=c, alpha=0.18, lw=0)
            ax.plot(Y, m[i, range(17)], color=c, ls=ls, marker=mk, ms=2.8, lw=1.4, label=f"Best {lado}")
        ax.set_title(n, loc="left"); ax.set(xticks=[2020, 2025, 2030, 2035], xlabel="Year", xlim=(2018.5, 2035.5)); ax.axvline(2025.5, color=AXIS, lw=0.8, ls=":")
        ax.axhline(0, color=AXIS, lw=0.7); ax.grid(axis="y"); open_axes(ax)
    axes[0].set_ylabel("Revenue gain over the\nreference orientation (%)"); axes[0].legend(loc="upper left", frameon=False)
    save(fig, "fig_countries_east_west")


for f in (fig_price, fig_heatmap, fig_shading, fig_countries, fig_centroid, fig_axes): f()
