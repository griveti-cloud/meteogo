import csv,math
inv={}
for l in open('/tmp/ghcn/ghcnd-inventory.txt'):
  p=l.split()
  if p[3]=='PRCP': inv[p[0]]=(int(p[4]),int(p[5]))
ST=[]
for l in open('/tmp/ghcn/ghcnd-stations.txt'):
  i=l[0:11]
  if i in inv and inv[i][0]<=2016 and inv[i][1]>=2025 and not i.startswith('US1'):  # pas les réseaux bénévoles CoCoRaHS
    ST.append((i,float(l[12:20]),float(l[21:30]),l[41:71].strip()))
def km(a,b,c,e):
  p=math.radians
  return 2*6371*math.asin(math.sqrt(math.sin(p(c-a)/2)**2+math.cos(p(a))*math.cos(p(c))*math.sin(p(e-b)/2)**2))
def proches(la,lo,n=3,dmax=30):
  return sorted((round(km(la,lo,x[1],x[2]),1),x[0],x[3]) for x in ST if abs(x[1]-la)<0.5 and abs(x[2]-lo)<0.8 and km(la,lo,x[1],x[2])<=dmax)[:n]
