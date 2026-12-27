# Tables and figures 4 and 5: cells as they were run on 27 December 2026 (V: folder with the wire runs, the content of wire_logs.tar.gz; Figure 5 also needs the wire shapes)

import csv,json,numpy as np
V='.cache/v9/in/';rows=[]
O={'order':0}
for a in sorted(os.listdir(V)):
    p=V+a
    if not os.path.exists(p+'/exit') : continue
    t=open(p+'/log.txt').read();s=open(p+'/setup.txt').read().split()
    m=re.search(r'full check: smallest (\S+) mm at coil (\d+), coils below 0.1 mm: (\d+)',t);g=re.search(r'iron (\S+), tower (\S+), wire',t);u=re.search(r'turns per tooth (\S+) to (\S+)',t);c=re.search(r'solver: (\d+) Newton iterations, (\S+) per step, (\d+) steps',t)
    n=round(int(c[1])/float(c[2])); ar=open(p+'/args').read().split() if os.path.exists(p+'/args') else ['w5','5','.2']
    k=re.match(r'(v1_|n7|final_)?(G\d[ABC]|c7|cB)?',a)
    path='first' if a.startswith('v1_') else 'final'
    base=a.replace('v1_','').split('_')[0]; case={'n7':'c7','final':'c7' if '7' in a else 'cB'}.get(base,base)
    od=re.search(r'_?o(\d)',a);od=int(od[1])+1 if od else 1
    sp={'w5':.25,'w5_18':.18,'w5_35':.35,'w5_50':.5}[ar[0]]
    x=[float(v) for v in ar[1:]]+[0]*7
    rows.append(dict(run=a,case=case,path=path if path=='first' else ('final, from G-code' if a.startswith('final') else 'final'),phase_order=od if path!='first' else '',needle_mm=float(s[12]),spacing_mm=sp,tension_N=x[0],friction=x[1],offset_x_mm=x[2],turn_deg=x[4],tension_variation=x[6],turns_min=u[1],turns_max=u[2],gap_core_mm=g[1],gap_holder_mm=g[2],gap_wire_mm=m[1],coil_of_smallest_gap=m[2],coils_below_0_1mm=m[3],increments=n,increments_not_converged=c[3]))
with open('winding_results.csv','w',newline='') as f:
    w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
print(len(rows)); print([r['run'] for r in rows if r['needle_mm'] not in(1.5,1.2,1.27)])
SEL=dict(G1A='G1A',G1B='G1B',G2A='G2A',G2B='G2B',G4A='G4A',G4C='G4C',G6B='G6B',G6C='G6C',cB='cB',G6A='G6A_o1',G2C='G2C_o2',G4B='G4B_o2',G5A='G5A_o2',c7='c7_o2')
R={r['run']:r for r in rows}
for c in 'G1A G1B G1C G2A G2B G2C G4A G4B G4C G5A G5B G5C G6A G6B G6C G8A G8B G8C c7 cB'.split():
    al=[c]+[f'{c}_o{o}' for o in(1,2) if f'{c}_o{o}' in R and c not in('G2A',)]
    s=SEL.get(c); best=s or max(al,key=lambda a:float(R[a]['gap_wire_mm']));r=R[best]
    print(c,'orders',[(a,R[a]['gap_wire_mm'],R[a]['coils_below_0_1mm']) for a in al],'| used',best,r['turns_min'],r['turns_max'],r['gap_core_mm'],r['gap_holder_mm'],'v1',R['v1_'+c]['gap_wire_mm'],R['v1_'+c]['coils_below_0_1mm'])
F=[r for r in rows if r['path']=='final' and r['needle_mm']!=1.27 and r['spacing_mm']==.25 and r['tension_N']==5 and r['friction']==.2 and not r['offset_x_mm'] and not r['turn_deg'] and not r['tension_variation'] and '_o3' not in r['run'] and '_o4' not in r['run'] and '_o5' not in r['run'] and r['run']!='G2A_o1']
print(len(F),'conv',min(100*int(r['increments_not_converged'])/r['increments'] for r in F),max(100*int(r['increments_not_converged'])/r['increments'] for r in F),'core',min(float(r['gap_core_mm']) for r in F),'holder',min(float(r['gap_holder_mm']) for r in F))
P={'G1':(20,40,96),'G2':(23,46,107),'G4':(19,39,90),'G5':(15,30,72),'G6':(15,30,71),'G8':(8,16,40)}
print('turn dev',max(max(abs(float(r['turns_min'])-(28 if r['case'][0]=='c' else P[r['case'][:2]]['ABC'.index(r['case'][2])])),abs(float(r['turns_max'])-(28 if r['case'][0]=='c' else P[r['case'][:2]]['ABC'.index(r['case'][2])]))) for r in F))

# ---- next cell ----
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D
try: exec(open(os.environ["CS_PLUGINS"] + "/claude-science/skills/sci-core-figure-style/kernel.py", "rb").read())
except (KeyError, OSError):
    print('helpers not loaded'); apply_figure_style=panel_letter=check_figure=lambda *a,**k:{}
apply_figure_style(sizes=(9,8,7))
C3={'A':'#1f5fa8','B':'#c1440e','C':'#2a8c82'}
def load(b,Q,nph):
    W=np.loadtxt(V+b+'/wire.txt');s=open(V+b+'/setup.txt').read().split();hs,n,so=float(s[0]),int(s[1]),float(s[2]);m=np.fromfile(V+b+'/stator.bin',np.uint8 if os.path.getsize(V+b+'/stator.bin')==n*n else 'i1' if False else None or np.uint8)
    return dict(W=W,hs=hs,n=n,so=so,raw=os.path.getsize(V+b+'/stator.bin'),H=float(s[8]),s=s,nd=float(s[12]),Q=Q,ph=nph)
D7=load('c7_o2',24,'BCA');D8=load('G8A_o2',36,None);print(D7['raw'],D7['n']**2,D7['s'][:16]);print(D8['raw'],D8['n']**2,D8['s'][:16])
a=np.fromfile(V+'c7_o2/stator.bin','u1');print(a[:20],np.unique(a[:4000])[:10]); b=np.fromfile(V+'c7_o2/stator.bin','i1');print(b.min(),b.max())

# ---- next cell ----
def load(n):
    S=open(f'{V}{n}/setup.txt').read().split('\n');v=[float(x) for x in S[0].split()];seq=[tuple(int(k) for k in l.split()) for l in S[1:] if l.strip()]
    m=np.fromfile(f'{V}{n}/stator.bin',np.uint8).reshape(int(v[1]),int(v[1]));W=np.loadtxt(f'{V}{n}/wire.txt')
    return dict(hs=v[0],so=v[2],m=m,H=v[8],h=v[9],nd=v[12],seq=seq,W=W,pitch=v[23],Q=int(v[17]))
D7=load('c7_o2');D8=load('G8A_o2');C=['#1f5fa8','#c1440e','#2a8c82'];print(D7['seq'][:9],D8['seq'][:14])
def cuts(D):
    z=D['H']+D['h']/2;W=D['W'];a=W[:-1];b=W[1:];s=(a[:,2]-z)*(b[:,2]-z)<0;t=(z-a[s,2])/(b[s,2]-a[s,2]);return a[s,:2]+(b[s,:2]-a[s,:2])*t[:,None],a[s,3].astype(int)
def turn(p,g): c,s=np.cos(g),np.sin(g);return np.c_[p[:,0]*c+p[:,1]*s,-p[:,0]*s+p[:,1]*c]
def free(D):
    p,t=cuts(D);o=[]
    for k in range(D['Q']):
        q=turn(p,(k+.5)*D['pitch']);m=(q[:,0]>0)&(abs(q[:,1])<np.tan(D['pitch']/2)*q[:,0]);q=q[m];up=q[q[:,1]>0,1].min();dn=-q[q[:,1]<0,1].max();o.append(up+dn-.56)
    return np.array(o)
f7,f8=free(D7),free(D8);print('free width between coils, mid height: c7 min %.2f median %.2f | 36 min %.2f median %.2f'%(f7.min(),np.median(f7),f8.min(),np.median(f8)))
def standoff(D,neck):
    p,t=cuts(D);o=[]
    for q,(tooth,ph) in enumerate(D['seq']):
        g=turn(p[t==q],tooth*D['pitch']);g=g[g[:,0]>0];o+=list(abs(g[:,1])-neck/2-.28)
    return np.array(o)
for D,nk,n in((D7,2.0,'c7'),(D8,2.0,'36')):
    s=standoff(D,nk);print(n,'stand-off median %.2f max %.2f min %.2f n %d'%(np.median(s),s.max(),s.min(),len(s)))

# ---- next cell ----
for D,nk,n in((D7,2.0,'c7'),(D8,2.0,'36')):
    p,t=cuts(D);o=[]
    for q,x in enumerate(D['seq']):
        g=turn(p[t==q],x[0]*D['pitch']);g=g[(g[:,0]>0)&(abs(g[:,1])<6)];o+=list(abs(g[:,1])-nk/2-.28)
    s=np.array(o);print(n,'inner surface to flank: median %.2f max %.2f min %.2f n %d'%(np.median(s),s.max(),s.min(),len(s)))
def slot(ax,D,ang,r0,r1,tip,title,wd=5):
    ca,sa=np.cos(np.radians(ang)),np.sin(np.radians(ang));n=D['m'].shape[0];gx=np.linspace(r0,r1,500);gy=np.linspace(-wd,wd,400);X,Y=np.meshgrid(gx,gy);xi=((X*ca-Y*sa-D['so'])/D['hs']).round().astype(int).clip(0,n-1);yi=((X*sa+Y*ca-D['so'])/D['hs']).round().astype(int).clip(0,n-1);Z=D['m'][yi,xi]
    ax.contourf(gx,gy,Z,[.5,1.5],colors=['#cfd2d6']);ax.contour(gx,gy,Z,[.5],colors=['#7b8087'],linewidths=.7)
    p,t=cuts(D);q=turn(p,np.radians(ang));k=(q[:,0]>r0)&(q[:,0]<r1)&(abs(q[:,1])<wd)
    for (x,y),c in zip(q[k],t[k]): ax.add_patch(plt.Circle((x,y),.28,fc=C[D['seq'][c][1]],ec='k',lw=.3,zorder=4))
    ax.add_patch(Rectangle((tip,-D['nd']/2),r1-tip+1,D['nd'],fc='white',ec='k',lw=1,alpha=.7,zorder=5));ax.text(r1-.25,0,'needle',ha='right',va='center',fontsize=7,zorder=6)
    ax.set_aspect('equal');ax.set(xlim=(r0,r1),ylim=(-wd,wd),xticks=[],yticks=[]);ax.set_title(title,fontsize=8,loc='left',x=.09)
    for s in ax.spines.values(): s.set_visible(False)
    ax.plot([r0+.3,r0+2.3],[-wd+.35]*2,color='k',lw=1.5,zorder=6);ax.text(r0+1.3,-wd+.5,'2 mm',ha='center',va='bottom',fontsize=7,zorder=6)
fig=plt.figure(figsize=(7.6,4.3));gs=fig.add_gridspec(2,2,width_ratios=[1.35,1],wspace=.04,hspace=.28,left=.01,right=.99,top=.95,bottom=.02)
ax=fig.add_subplot(gs[:,0]);D=D7;n=D['m'].shape[0];e=D['so']+D['hs']*np.arange(n);ax.contourf(e,e,D['m'],[.5,1.5],colors=['#cfd2d6'],zorder=0);ax.contour(e,e,D['m'],[.5],colors=['#7b8087'],linewidths=.6,zorder=1)
W=D['W'];tags=W[:,3].astype(int);top=W[:,2]>D['H']-6
for c in range(24):
    i=np.where((tags==c)&top)[0]
    for k in np.split(i,np.where(np.diff(i)>1)[0]+1):
        if len(k)>2: ax.plot(W[k,0],W[k,1],color=C[D['seq'][c][1]],lw=.6,zorder=2+.01*c)
ax.set_aspect('equal');ax.set(xlim=(-38.5,38.5),ylim=(-38.5,38.5));ax.axis('off')
ax.plot([-38,-28],[-37.5,-37.5],color='k',lw=1.5);ax.text(-33,-36.7,'10 mm',ha='center',va='bottom',fontsize=7)
ax.legend(handles=[Line2D([],[],color=c,lw=2,label='Phase '+p) for c,p in zip(C,'ABC')],loc='center',fontsize=8,handlelength=1.2)
b1=fig.add_subplot(gs[0,1]);slot(b1,D7,7.5,25,39.5,27.9,'24 teeth (CAD), 28 turns: released')
b2=fig.add_subplot(gs[1,1]);slot(b2,D8,5,32.5,47,34.2,'36 teeth, 8 turns: rejected')
panel_letter(ax,'a',dx=0.0,dy=.96);panel_letter(b1,'b',dx=0,dy=1.02);panel_letter(b2,'c',dx=0,dy=1.02)
# Shows: Simulated winding: top view of the 24-tooth stator with three phases, and slot sections at half height for the released 24-tooth and a rejected 36-tooth stator with the needle to scale. In the 36-tooth slot the needle overlaps laid wire.
# Changed: final path and corrected wire model; needle drawn at the first turn at the tooth root
# Methods:
# 1. Final wire shape from the simulation, point spacing 0.25 mm, 5 N tension, friction 0.2, third phase order
# 2. Left: all wire in and above the stator and up to 6 mm below it, seen from above, coloured by phase
# 3. Right: wire positions where they cross the plane at half stator height, drawn with the diameter over the enamel; needle 1.5 mm wide in the middle of the slot, where it lays the first turn
fig.savefig('wound_stator.png',dpi=300);check_figure(fig,'wound_stator.png',7.2,7);plt.close(fig)

# ---- next cell ----
T={'G1':(9,50,(20,40,96)),'G2':(12,60,(23,46,107)),'G3':(12,80,()),'G4':(15,65,(19,39,90)),'G5':(18,70,(15,30,72)),'G6':(21,75,(15,30,71)),'G7':(24,84,()),'G8':(36,88,(8,16,40))}
BEST=dict(SEL,G1C='G1C',G5B='G5B_o1',G5C='G5C_o2',G8A='G8A_o2',G8B='G8B_o1',G8C='G8C_o2')
L=[(k+'ABC'[i],f'{T[k][0]} teeth, {t} turns') for k in T for i,t in enumerate(T[k][2])]+[('cB','12 teeth (CAD), 28 turns'),('c7','24 teeth (CAD), 28 turns')]
fig,(a,b)=plt.subplots(1,2,figsize=(7.0,4.4),gridspec_kw=dict(width_ratios=[1,1.25]),layout='constrained')
blue,red,grey='#1F3A5F','#C75B12','#6B6B6B'
def mk(ax,x,y,res):
    if res=='r': ax.plot(x,y,'o',color=blue,ms=5,zorder=3)
    elif res=='3': ax.plot(x,y,'D',mfc='white',mec=red,mew=1.3,ms=5,zorder=3)
    else: ax.plot(x,y,'x',color=grey,ms=5,mew=1.3,zorder=3)
for k,(Q,d,tt) in T.items():
    for i in range(3): mk(a,Q+(i-1)*.95,d,'1' if not tt else ('r' if k+'ABC'[i] in SEL else '3'))
mk(a,12,57.2,'r');mk(a,24,72.2,'r');a.text(13,57,'CAD',fontsize=7,va='center');a.text(25,72,'CAD',fontsize=7,va='center')
a.set(xlabel='number of teeth',ylabel='outer diameter (mm)',xlim=(6,39),ylim=(46,92));a.set_xticks([9,12,15,18,21,24,30,36])
a.legend(handles=[Line2D([],[],marker='o',color=blue,ls='',ms=5,label='released'),Line2D([],[],marker='D',mfc='white',mec=red,mew=1.3,ls='',ms=5,label='rejected, Gate 3'),Line2D([],[],marker='x',color=grey,ls='',ms=5,mew=1.3,label='rejected, Gate 1')],loc='lower right')
for j,(c,l) in enumerate(L):
    y=len(L)-1-j;g=float(R[BEST[c]]['gap_wire_mm']);f=float(R['v1_'+c]['gap_wire_mm']);b.plot([f,g],[y,y],color='#DDDDDD',lw=.8,zorder=1);b.plot(f,y,'|',color=grey,ms=7,mew=1.4,zorder=2);mk(b,g,y,'r' if c in SEL else '3')
b.axvline(.1,color='k',ls='--',lw=.9,zorder=0);b.set_yticks(range(len(L)),[l for _,l in L][::-1]);b.set(xlabel='smallest clearance between needle and laid wire (mm)',xlim=(-1.08,.75),ylim=(-.7,len(L)-.3));b.set_xticks([-1,-.75,-.5,-.25,0,.25,.5,.75])
b.legend(handles=[Line2D([],[],marker='|',color=grey,ls='',ms=7,mew=1.4,label='first path'),Line2D([],[],marker='o',color=blue,ls='',ms=5,label='final path, released'),Line2D([],[],marker='D',mfc='white',mec=red,mew=1.3,ls='',ms=5,label='final path, rejected'),Line2D([],[],color='k',ls='--',lw=.9,label='limit 0.1 mm')],loc='lower center',bbox_to_anchor=(.4,1.0),ncols=2)
panel_letter(a,'a',dx=-.18);panel_letter(b,'b',dx=-.62)
# Shows: Released and rejected configurations: a, outer diameter over number of teeth. b, dot plot of smallest needle to wire clearance for 20 windings with the first and the final path. 14 of 26 released; the first path is below the limit in all 20.
# Changed: corrected wire model, full clearance check, final path, first path added
# Methods:
# 1. Results table of the wire simulations at 5 N, friction 0.2, point spacing 0.25 mm
# 2. Final path: first of at most three phase orders that keeps 0.1 mm; for rejected windings the order with the largest clearance
# 3. In a, the three symbols of a generated stator are its three windings, shifted sideways; the CAD stators are drawn below stators of equal size
fig.savefig('stator_map.png',dpi=300);check_figure(fig,'stator_map.png',7.2,7);plt.close(fig)

# ---- next cell ----
fig,(a,b)=plt.subplots(1,2,figsize=(6.8,4.4),gridspec_kw=dict(width_ratios=[1,1.25]),layout='constrained')
for k,(Q,d,tt) in T.items():
    for i in range(3): mk(a,Q+(i-1)*.95,d,'1' if not tt else ('r' if k+'ABC'[i] in SEL else '3'))
mk(a,14.3,60,'r');mk(a,24,75,'r');a.text(15.3,60,'CAD',fontsize=7,va='center');a.text(25,75,'CAD',fontsize=7,va='center')
a.set(xlabel='number of teeth',ylabel='outer diameter (mm)',xlim=(6,39),ylim=(46,92));a.set_xticks([9,12,15,18,21,24,30,36])
a.legend(handles=[Line2D([],[],marker='o',color=blue,ls='',ms=5,label='released'),Line2D([],[],marker='D',mfc='white',mec=red,mew=1.3,ls='',ms=5,label='rejected, Gate 3'),Line2D([],[],marker='x',color=grey,ls='',ms=5,mew=1.3,label='rejected, Gate 1')],loc='lower right')
for j,(c,l) in enumerate(L):
    y=len(L)-1-j;g=float(R[BEST[c]]['gap_wire_mm']);f=float(R['v1_'+c]['gap_wire_mm']);b.plot([f,g],[y,y],color='#DDDDDD',lw=.8,zorder=1);b.plot(f,y,'|',color=grey,ms=7,mew=1.4,zorder=2);mk(b,g,y,'r' if c in SEL else '3')
b.axvline(.1,color='k',ls='--',lw=.9,zorder=0);b.set_yticks(range(len(L)),[l for _,l in L][::-1]);b.set(xlabel='smallest clearance between needle and laid wire (mm)',xlim=(-1.08,.75),ylim=(-.7,len(L)-.3));b.set_xticks([-1,-.5,0,.5])
b.legend(handles=[Line2D([],[],marker='|',color=grey,ls='',ms=7,mew=1.4,label='first path'),Line2D([],[],marker='o',color=blue,ls='',ms=5,label='final path, released'),Line2D([],[],marker='D',mfc='white',mec=red,mew=1.3,ls='',ms=5,label='final path, rejected'),Line2D([],[],color='k',ls='--',lw=.9,label='limit 0.1 mm')],loc='lower center',bbox_to_anchor=(.4,1.0),ncols=2)
panel_letter(a,'a',dx=-.18);panel_letter(b,'b',dx=-.62)
# Shows: Released and rejected configurations: a, outer diameter over number of teeth. b, dot plot of smallest needle to wire clearance for 20 windings with the first and the final path. 14 of 26 released; the first path is below the limit in all 20.
# Changed: CAD stators drawn at their true diameter
# Methods:
# 1. Results table of the wire simulations at 5 N, friction 0.2, point spacing 0.25 mm
# 2. Final path: first of at most three phase orders that keeps 0.1 mm; for rejected windings the order with the largest clearance
# 3. In a, the symbols of the three windings of one stator, and of the 12-tooth CAD stator, are shifted sideways
fig.savefig('stator_map.png',dpi=300);check_figure(fig,'stator_map.png',7.2,7);plt.close(fig)