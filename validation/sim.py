# benchmark for the unmodified wire program: one U-turn over the end face of one straight tooth
import numpy as np,subprocess,os,sys
H,h,low=30.,20.,20.;neck=2.;x0=32.
def make(d,orb=15.):
    os.makedirs(d,exist_ok=True)
    ns=1601;hs=.05;c=-40+hs*np.arange(ns);m=((c[None,:]>15)&(c[None,:]<39.9)&(abs(c[:,None])<=neck/2)).astype(np.uint8);m.tofile(d+'/stator.bin')
    nt,ht,nz=641,.15,20;np.zeros((nz,nt,nt),np.uint8).tofile(d+'/tower.bin')
    top=H+h;pts=[(-1.25,low),(-1.25,top)]
    pts+=[(-1.25,z) for z in np.linspace(top,top+orb,31)]
    th=np.linspace(0,np.pi/2,121);y0=-1.25;y1=orb
    pts+=[(y0+(y1-y0)*np.sin(t),top+orb*np.cos(t)) for t in th]
    ye=1.25+3.;pts+=[(ye+(y1-ye)*np.cos(t),top-orb*np.sin(t)) for t in th]
    P=[(x0,y,z,np.arctan2(y,x0),0) for y,z in pts]
    P=[(x0,-1.25,low+3,np.arctan2(-1.25,x0),0)]+P
    open(d+'/path.txt','w').write(f"{len(P)}\n"+'\n'.join('%.9g %.9g %.9g %.9g %d'%p for p in P))
    rn=np.hypot(x0,1.25)-.9
    open(d+'/setup.txt','w').write(' '.join(map(str,[hs,ns,-40,ht,nt,-48,4,nz,H,h,.56 if 0 else .5,.5,1.5,np.arctan2(-1.25,x0),rn,15,low,24,neck,26.7,36.6,39.9,1.12,np.pi/12,1]))+'\n0 0 1\n')
    return np.array(pts)
def run(exe,d,pull=5,mu=.2):
    r=subprocess.run([exe,d,str(pull),str(mu)],capture_output=True,text=True);w=np.loadtxt(d+'/wire.txt');return w[:,1],w[:,2]-(H+h),w[:,0],r.stdout
if __name__=='__main__':
    make('t')
    for e in ['base','ei368','ei368i']:
        y,z,x,o=run('../w_'+e,'t');i=z>-10;print(e,len(y),'x drift',np.ptp(x).round(3),'top',z.max().round(3))
        s=[]
        for q in(-8,-6,-4,-3,-2,-1,0):
            L=np.interp(q,z[:z.argmax()],y[:z.argmax()]);R=np.interp(-q,-z[z.argmax():],y[z.argmax():]);s.append((round(L,3),round(R,3)))
        print(s)
