import sim,numpy as np,sys,subprocess,os,shutil
def go(exe,name,neck=2.,ye=4.25,orb=15.,T=5.,mu=.2,sub=6,Lt=18.):
    d='f_'+name+'_'+os.path.basename(exe);sim.neck=neck;sim.make(d)
    hw=neck/2;r=.25;y0=-(hw+r)
    l=open(d+'/setup.txt').read().split('\n');q=l[0].split();q[13]=str(np.arctan2(y0-.002,32.));q[14]=str(np.hypot(32,hw+r+.002)-.9);l[0]=' '.join(q);open(d+'/setup.txt','w').write('\n'.join(l))
    th=np.linspace(0,np.pi/2,31)[1:];path=[(-1.25+(orb+1.25)*np.sin(a),orb*np.cos(a)) for a in th]+[(ye+(orb-ye)*np.cos(a),-orb*np.sin(a)) for a in th]
    F=[(0,0,.05*(i+1)) for i in range(20)];D=[(0,1.)]
    for i,(y,z) in enumerate(path):
        g=(i+1)/len(path);cy=-(hw+r)+2*(hw+r)*np.clip((g-.25)/.5,0,1);cz=0 if g<.7 else -.2;v=np.array([y-cy,z-cz]);D.append(tuple(v/np.linalg.norm(v)))
    for a,b in zip(D,D[1:]):
        for k in range(1,sub+1):F.append((0,a[0]+(b[0]-a[0])*k/sub,a[1]+(b[1]-a[1])*k/sub))
    open(d+'/force.txt','w').write(f'{len(F)} {50+Lt+.5}\n'+'\n'.join('%.8g %.8g %.8g'%f for f in F))
    y,z,x,o=sim.run(exe,d,T,mu);return y[:-1],z[:-1],x[:-1],o
def row(y,z):
    k=z.argmax();return round(float(z.max()),3),[float(np.interp(q,z[:k],y[:k]).round(3)) for q in(-8,-5,-3,-1)],[float(np.interp(-q,-z[k:],y[k:]).round(3)) for q in(-1,-3,-5,-8)]
if __name__=='__main__':
    for e in sys.argv[1:]:
        y,z,x,o=go('../w_'+e,'T5');print(e,o.strip().split('\n')[-1]);print(*row(y,z),'end',y[-1].round(2),z[-1].round(2))
    a=np.loadtxt('q_T5/line.txt');print('FE',*row(a[:,0],a[:,1]),a[-1].round(2))
