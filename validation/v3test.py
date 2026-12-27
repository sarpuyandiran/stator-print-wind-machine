# V1 capstan, V2 elastica, V3 bending beyond yield and release. Uses the solver itself, only with other loads
import numpy as np,subprocess,os,sim,json
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
def exe(n,*f):subprocess.run(['gcc','-w','-DRHO=1e-6','-DTOL=1e-5','-DNIT=400','-O3','-march=native','-ffast-math',*f,'../planner/wire_test/wire.c','-lm','-o','./x_'+n],check=True);return './x_'+n
def case(d,F,Lt,tooth=True):
    sim.neck=2.;sim.make(d)
    if not tooth:
        ns=1601;c=-40+.05*np.arange(ns);((c[None,:]>-39)&(c[None,:]<-38)&(abs(c[:,None])<1)).astype(np.uint8).tofile(d+'/stator.bin')
    open(d+'/force.txt','w').write(f'{len(F)} {50+Lt+.5}\n'+'\n'.join('%.9g %.9g %.9g'%tuple(f) for f in F))
def run(e,d,pull,mu,**env):
    r=subprocess.run([e,d,str(pull),str(mu)],capture_output=True,text=True,env=dict(os.environ,**env));w=np.loadtxt(d+'/wire.txt')[:-1];return w,r.stdout.strip().split('\n')[-1]
out={}
# V3: clamped, side force beyond yield, then released
print('V3 yield and release');r0=.25;ny=4000;yy=(np.arange(ny)+.5)/ny*2*r0-r0;b=2*np.sqrt(r0**2-yy**2)*(2*r0/ny);E=120000.;SY,HM=120.,800.
def M(k):
    s=E*k*yy;f=np.abs(s)-SY;return (np.where(f>0,s-np.sign(s)*f*E/(E+HM),s)*yy*b).sum()
ks=np.r_[0,np.geomspace(1e-5,2,4000)];Ms=np.array([M(k) for k in ks]);kap=lambda m:np.sign(m)*np.interp(abs(m),Ms,ks);EI=E*np.pi*r0**4/4
R=[]
for f,ds in((.13,'.5'),(.13,'.25'),(.13,'.125'),(.16,'.5'),(.16,'.25'),(.16,'.125')):
    L=20.+float(ds)/2
    def shoot(yL,full=0): # force f in +y, moment f*(zL... ) lever = z distance to the end
        g=lambda s,u:[np.sin(u[2]),np.cos(u[2]),kap(f*(yL-u[1]))]
        q=solve_ivp(g,(0,L),[0,0,0],max_step=.05,rtol=1e-8);return q if full else q.y[1,-1]-yL
    zL=brentq(shoot,1,L);q=shoot(zL,1);s=q.t;k=np.array([kap(f*(zL-zz)) for zz in q.y[1]]);kr=k-f*(zL-q.y[1])/EI
    # released shape
    ph=np.r_[0,np.cumsum((kr[1:]+kr[:-1])/2*np.diff(s))];y=np.r_[0,np.cumsum((np.sin(ph[1:])+np.sin(ph[:-1]))/2*np.diff(s))];z=np.r_[0,np.cumsum((np.cos(ph[1:])+np.cos(ph[:-1]))/2*np.diff(s))]
    for _ in(0,):
        e=exe('pl'+ds,'-DDS='+ds,'-DAXC=0','-DTOL=1e-6');F=[(0,i/100,1e-9) for i in range(1,101)]+[(0,1-i/100,1e-9) for i in range(1,101)]
        n0=(20.2-.0) ;case('v3',F,0-0,False)
        # length so that 20 mm are free behind the clamp: pin at 20.2, clamp one point later
        t=open('v3/force.txt').read().split('\n');t[0]=f'{len(F)} {40.2+float(ds)}';open('v3/force.txt','w').write('\n'.join(t))
        w,o=run(e,'v3',f,.2,CLAMP='1');Y=w[1:,1]-w[1,1];Z=w[1:,2]-w[1,2];tt=np.arctan2(Y[-1]-Y[-2],Z[-1]-Z[-2]);R.append((f,float(ds),np.degrees(tt),np.degrees(ph[-1]),Y[-1],y[-1]))
        print('  force %.2f ds %s: angle left after release %.2f deg, reference %.2f (loaded %.1f); end offset %.3f / %.3f mm, length %.2f'%(f,ds,np.degrees(tt),np.degrees(ph[-1]),np.degrees(q.y[2,-1]),Y[-1],y[-1],np.hypot(np.diff(Y),np.diff(Z)).sum()),o[-75:])
out['V3']=R;json.dump(out,open('v3.json','w'),default=float,indent=1)
