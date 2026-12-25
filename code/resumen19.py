"""Resumen por anio meteorologico (Este/Oeste), vida util y paises. Lee las salidas de barrido19.py."""
import sys
import numpy as np, pandas as pd
import malagon_financiero_ciclo_vida as cv, malagon_tilt_azimut as M, malagon_configs_2025_2035 as mc, motor19
sys.stdout.reconfigure(encoding="utf-8")
C=M.CACHE_DIR; Y=list(range(2019,2036)); T=np.repeat(M.TILTS,241); A=np.tile(M.AZIMUTS_REL_SUR,91); E,O=A<0,A>0
fac=lambda y:(1-cv.IVPEE)*(1-cv.DEG)**(y-2026)/(1+cv.RATE)**(y-2025)
w17=np.zeros(17)
for y in cv.YEARS: w17[Y.index(min(y,2035))]+=fac(y)
nm=lambda i:f"{T[i]}/{A[i]:+d}"
def bloque(tag,z,t0):
    W=np.load(C/f"por_anio_{tag}.npy").astype(float)          # orient x 19 x 17
    r=int(np.flatnonzero((T==t0)&(A==0))[0]); m=W.mean(1)
    print(f"\n== {tag} ref {t0}/0")
    for k,y in enumerate(Y):
        g=100*(m[:,k]/m[r,k]-1); i=int(g.argmax()); ie=np.where(E,g,-99).argmax(); io=np.where(O,g,-99).argmax()
        gw=100*(W[:,:,k]/W[r,:,k]-1); d=gw[O].max(0)-gw[E].max(0); b=gw.max(0)
        print(f" {y}: ref {m[r,k]:7.2f} opt {nm(i):>7} {g[i]:6.2f}% | E {nm(ie):>7} {g[ie]:6.2f} O {nm(io):>7} {g[io]:6.2f} | O gana {int((d>0).sum()):2d}/19 | gan. max por anio {b.min():.1f}..{b.max():.1f} | dise. medio por anio {gw[i].min():.1f}..{gw[i].max():.1f}; mejor E {gw[ie].min():.1f}..{gw[ie].max():.1f}; mejor O {gw[io].min():.1f}..{gw[io].max():.1f}")
    v=m@w17; vw=W@w17; g=100*(v/v[r]-1); i=int(g.argmax()); ie=np.where(E,g,-99).argmax(); io=np.where(O,g,-99).argmax()
    gw=100*(vw/vw[r]-1); d=gw[O].max(0)-gw[E].max(0); cot=(m*w17).max(0).sum()
    print(f" VIDA 2026-50: ref {v[r]:.2f} | opt {nm(i)} {g[i]:.2f}% ({v[i]-v[r]:+.2f}) | E {nm(ie)} {g[ie]:.2f} | O {nm(io)} {g[io]:.2f} ({v[io]-v[r]:+.2f}) | O gana {int((d>0).sum())}/19 | por anio opt {gw[i].min():.1f}..{gw[i].max():.1f}, positivo {(gw[i]>0).sum()}/19; mejor O {gw[io].min():.1f}..{gw[io].max():.1f}, positivo {(gw[io]>0).sum()}/19 | cota {100*(cot/v[r]-1):.1f}%")
    s=v>=.99*v[i]; print("   1 % banda: tilt",T[s].min(),T[s].max(),"az",A[s].min(),A[s].max(), "| en el mejor O banda local")
for a in (("ES_gcr0.439","ES",36),("ES_sin","ES",36),("ES_gcr0.350","ES",36),("ES_gcr0.550","ES",36),("GR_con","GR",35),("GR_sin","GR",35),("IT_con","IT",38),("IT_sin","IT",38)): bloque(*a)
# primer anio > 5 %
# sol bajo
m=motor19.espania(); P=mc.price_vectors_by_year(m.idx.tz_convert("Europe/Madrid")); el=m.sp.apparent_elevation.values.reshape(19,8760)
for o in ((74,84),(72,-86),(36,0)):
    ac=m.ac(*o,[0.439])[0]
    for y in (2035,): 
        p=np.clip(P[y].values,0,None); q=el<15
        print("sol<15",o,y,"energia %.1f ingreso %.1f"%(100*(ac*q).sum()/ac.sum(),100*(ac*p*q).sum()/(ac*p).sum()), "| ingreso en mañana %.0f %%"%(100*(ac*p)[:,m.idx.hour<12].sum()/(ac*p).sum()))
e=np.load(C/"por_anio_energia_ES_gcr0.439.npy"); r=(T==36)&(A==0); print("E 36/0 por anio",e[r].min(),e[r].max(), "horas precio<=0 2035",(P[2035]<=0).sum())
for z in ("GR","IT"):
    d=pd.read_csv(C/f"barrido_{z}_con_sombras.csv"); print(z,"E ref",d[(d.Tilt==(35 if z=='GR' else 38))&(d.Azimut_rel_Sur==0)].Energia_kWh_kWp.values)
