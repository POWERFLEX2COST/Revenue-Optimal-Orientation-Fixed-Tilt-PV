"""Por que Este u Oeste: posicion del valle de precios respecto al mediodia solar (abril-septiembre y anio)."""
import sys
import numpy as np, pandas as pd, pvlib
import malagon_configs_2025_2035 as mc, paises_contraste as pc, motor19, barrido19 as b
sys.stdout.reconfigure(encoding="utf-8")
for z in ("ES","GR","IT"):
    m=b.motor(z); pc._E[z]=(pd.DataFrame(index=m.idx),)
    p=mc.price_vectors_by_year(m.idx.tz_convert("Europe/Madrid")) if z=="ES" else pc.precios(z)
    ha=pvlib.solarposition.hour_angle(m.idx,m.lon,pvlib.solarposition.equation_of_time_spencer71(m.idx.dayofyear))/15   # horas desde mediodia solar
    ha=np.asarray(ha); ha=(ha+12)%24-12
    ac0=m.ac(36,0,[0.44])[0].mean(0); s6=m.idx.month.isin(range(4,10))
    cen=(ac0*ha).sum()/ac0.sum()
    sol=ac0*0+ (m.sp.apparent_elevation.values.reshape(19,8760)[0]>0)
    for y in (2025,2026,2030,2032,2035):
        q=np.clip(np.asarray(p[y],float),0,None); mm=pd.Series(q).groupby([m.idx.month]).transform("mean").values; x=100*q/mm
        low=(x<20)&(np.abs(ha)<8)
        ps={h:x[(ha>=h-.5)&(ha<h+.5)].mean() for h in range(-8,9)}
        mañ=x[(ha>-9)&(ha<0)&sol.astype(bool)].mean(); tar=x[(ha<9)&(ha>=0)&sol.astype(bool)].mean()
        print(z,y,"centro valle (<20%%) %+.2f h solar"%ha[low].mean() if low.any() else "-", "| con sol, mañana %.0f tarde %.0f"%(mañ,tar),"| perfil",{k:int(round(v)) for k,v in ps.items()})
    print("   centro de produccion 36/0: %+.2f h"%cen)
