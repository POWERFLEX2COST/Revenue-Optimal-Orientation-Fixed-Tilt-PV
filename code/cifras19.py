"""Cifras sueltas del manuscrito que no salen de los demas scripts."""
import sys
import numpy as np, pandas as pd, pvlib
import malagon_tilt_azimut as M, malagon_configs_2025_2035 as mc, malagon_financiero_ciclo_vida as cv, motor19, barrido19 as b, paises_contraste as pc
sys.stdout.reconfigure(encoding="utf-8")
C=M.CACHE_DIR; un=pd.read_csv(C/"barrido_multiyear.csv"); sh=pd.read_csv(C/"barrido_multiyear_gcr0.439.csv")
nm=lambda r:f"{int(r.Tilt)}/{int(r.Azimut_rel_Sur):+d}"
u=un.loc[un.Energia_kWh_kWp.idxmax()]; s=un[un.Azimut_rel_Sur==0]; s0=s.loc[s.Energia_kWh_kWp.idxmax()]
print("sin sombras: max E",nm(u),round(u.Energia_kWh_kWp,1),"| a Sur",nm(s0),round(s0.Energia_kWh_kWp,1))
F=cv.flujos(sh); van=F.sum(0); i=van.argmax(); r=sh.index[(sh.Tilt==36)&(sh.Azimut_rel_Sur==0)][0]
print("fija",nm(sh.loc[i]),"parte 2036-50 del VA",round(100*F[10:,i].sum()/van[i],1))
cc=[cv.C_CHANGE/(1+cv.RATE)**(y-2026) for y in range(2027,2036)]; print("seguir optimo anual: ingreso",round(F.max(1).sum(),2),"cambios",round(sum(cc),2),"gan",round(F.max(1).sum()-sum(cc)-van[i],2))
G=(F-F[:,[r]]); t=4; g=G[t:].sum(0); O=(sh.Azimut_rel_Sur>0).values
for n,m in(("E",~O),("O",O)): k=np.where(m,g,-9e9).argmax(); print("reconstruir 2030",n,nm(sh.loc[k]),"antes de parada",round(g[k],2),"nominal",round(g[k]*(1+cv.RATE)**4,2))
print("seg. 1%% del O: ",[ (sh.Tilt[q].min(),sh.Tilt[q].max(),sh.Azimut_rel_Sur[q].min(),sh.Azimut_rel_Sur[q].max()) for q in [ (van>=.99*van[i])]])
for lab,a in (("36",36),):
    print("captado ref %", {y:round(100*1000*sh.loc[r,f'Ingreso_{y}']/sh.loc[r,'Energia_kWh_kWp']/v) for y,v in ((2019,47.68),(2023,87.11),(2025,65.29))})
print("bandas 99% contiguas (tilt del maximo) y espejo")
for y in range(2019,2036):
    c=f"Ingreso_{y}"; o=sh.loc[sh[c].idxmax()]; q=sh[sh.Tilt==o.Tilt].set_index("Azimut_rel_Sur")[c]>=.99*o[c]; a=list(q.index[q]); seg=[]
    for k in a:
        if seg and k==seg[-1][1]+1: seg[-1][1]=k
        else: seg.append([k,k])
    print(" ",y,nm(o),seg)
m=motor19.espania(); P=mc.price_vectors_by_year(m.idx.tz_convert("Europe/Madrid")); el=m.sp.apparent_elevation.values.reshape(19,8760)
for o in ((74,84),(72,-87)):
    A=m.ac(*o,[None,.439]); p=np.clip(P[2035].values,0,None); q=el<15
    print("sin sombras sol<15",o,"E %.1f R %.1f"%(100*(A[0]*q).sum()/A[0].sum(),100*(A[0]*p*q).sum()/(A[0]*p).sum()),"| perdida sombra E %.1f R %.1f"%(100*(1-A[1].sum()/A[0].sum()),100*(1-(A[1]*p).sum()/(A[0]*p).sum())))
c=pd.read_csv(C/"barrido_contraste_2026_gcr0.439.csv")
for n in("Ing_proy","Ing_obs"):
    g=100*(c[n]/c.loc[r,n]-1)
    for w,mk in(("E",c.Azimut_rel_Sur<0),("O",c.Azimut_rel_Sur>0)): k=g.where(mk).idxmax(); print("2026 ene-sep",n,w,nm(c.loc[k]),round(g[k],2))
q=pd.read_csv(C/"barrido_tilt_azimut_gcr0.439.csv")
for w,mk in(("E",q.Azimut_rel_Sur<0),("O",q.Azimut_rel_Sur>0)): k=q.Ingreso_EUR_kWp.where(mk).idxmax(); print("ago25-jul26",w,nm(q.loc[k]),round(100*(q.Ingreso_EUR_kWp[k]/q.Ingreso_EUR_kWp[r]-1),2))
for z,t0 in(("GR",35),("IT",38)):
    d=pd.read_csv(C/f"barrido_{z}_con_sombras.csv"); d0=d[(d.Tilt==t0)&(d.Azimut_rel_Sur==0)].iloc[0]
    print(z,"max ganancia 2019-25",{y:round(100*(d[f'Ingreso_{y}'].max()/d0[f'Ingreso_{y}']-1),2) for y in range(2019,2026)})
# precio con sol antes/despues del mediodia solar, todos los anios
for z in("ES","GR","IT"):
    mz=b.motor(z); pc._E[z]=(pd.DataFrame(index=mz.idx),); p=P if z=="ES" else pc.precios(z)
    h=np.asarray(pvlib.solarposition.hour_angle(mz.idx,mz.lon,pvlib.solarposition.equation_of_time_spencer71(mz.idx.dayofyear))/15); h=(h+12)%24-12; sol=mz.sp.apparent_elevation.values.reshape(19,8760)[0]>0
    out={}
    for y in range(2019,2036):
        v=np.clip(np.asarray(p[y],float),0,None); x=100*v/pd.Series(v).groupby(mz.idx.month).transform("mean").values; out[y]=(round(x[sol&(h<0)].mean(),1),round(x[sol&(h>=0)].mean(),1))
    print(z,"precio con sol antes|despues",out)
# PVGIS guardado, medias 2005-2023
import json
J=json.load(open(C/"pvgis_validation_v53.json")); ix=pd.MultiIndex.from_arrays([m.idx.month,m.idx.day,m.idx.hour])
f=lambda t,a: pd.read_csv(C/f"pvgis_hourly_profiles_v53/{t}_{a}.csv").set_index(["month","day","hour"])["P_mean_W"].reindex(ix).fillna(0).values/1000
A0=m.ac(36,0,[None])[0].mean(0); B0=f(36,0)
print("orient | E nuestro PVcalc dif% | por precio: ing nuestro PVGIS, gan nuestra PVGIS")
for t,a in((36,0),(41,0),(47,-20),(48,34),(57,53),(63,68),(67,73),(71,80),(75,82)):
    A=m.ac(t,a,[None])[0].mean(0); B=f(t,a); s=f"{t}/{a:+d} {A.sum():.1f} {J[f'{t}_{a}']:.1f} {100*(A.sum()/J[f'{t}_{a}']-1):.1f}"
    for y in(2025,2030,2035):
        p=np.clip(P[y].values,0,None)/1000; s+=f" | {y}: {A@p:.2f} {B@p:.2f} {100*(A@p/(A0@p)-1):.1f} {100*(B@p/(B0@p)-1):.1f}"
    print(s)
