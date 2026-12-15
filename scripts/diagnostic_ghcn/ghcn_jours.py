"""Jours de pluie >= 1 mm par mois depuis GHCN-Daily (NOAA). Usage : ghcn_jours.py ID [an_debut an_fin]"""
import csv, sys, os, subprocess
from collections import defaultdict
DIM=[31,28.25,31,30,31,30,31,31,30,31,30,31]
def charger(i):
    p=f'/tmp/ghcn/csv/{i}.csv'
    if not os.path.exists(p):
        subprocess.run(['curl','-s','-f','--max-time','120','-o',p,f'https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/{i}.csv'],check=True)
    return p
def jours(i,a0,a1,mini=0.8):
    tot=defaultdict(lambda:[0,0])  # (an,mois) -> [jours valides, jours >= 1 mm]
    for r in csv.DictReader(open(charger(i))):
        v=r.get('PRCP','').strip()
        if not v: continue
        a,m=int(r['DATE'][:4]),int(r['DATE'][5:7])
        if not a0<=a<=a1: continue
        att=(r.get('PRCP_ATTRIBUTES') or ',,').split(',')
        if len(att)>1 and att[1].strip(): continue  # drapeau qualité NOAA : valeur rejetée
        t=tot[(a,m)]; t[0]+=1; t[1]+= float(v)/10>=1.0   # PRCP en dixièmes de mm
    out=[];nans=[]
    for m in range(1,13):
        fr=[t[1]/t[0] for (a,mm),t in tot.items() if mm==m and t[0]>=mini*DIM[m-1]]
        out.append(round(100*sum(fr)/len(fr)) if len(fr)>=5 else None); nans.append(len(fr))
    return out,nans
if __name__=='__main__':
    a0,a1=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (2016,2025)
    print(*jours(sys.argv[1],a0,a1))
