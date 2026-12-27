
import sys,numpy as np,subprocess,json
sys.path.insert(0,'.');import tf
u='ansys/results/'
def poly(P,Q):
    out=[]
    for p in P:
        a=Q[:-1];d=Q[1:]-a;t=np.clip(((p-a)*d).sum(1)/(d*d).sum(1),0,1);out.append(np.hypot(*(a+t[:,None]*d-p).T).min())
    return np.array(out)
cs=json.load(open('ansys/cases.json'))
for ds in('.5','.25'):
  for nm in sys.argv[1:]:
    c=cs[nm];e='./cmp_'+ds;subprocess.run(['gcc','-w','-O3','-march=native','-ffast-math','-DDS='+ds,'../planner/wire_test/wire.c','-lm','-o',e],check=True)
    y,z,x,o=tf.go(e,nm,c['neck'],c['ye'],c['orb'],c['T'],c['mu'],Lt=c['Lt']);W=np.c_[y,z];A=np.loadtxt(u+nm+'_end.txt',skiprows=1)[:,1:]
    np.savez('cmp_%s_%s.npz'%(nm,ds),W=W,A=A)
    m=(A[:,1]>-10)|(A[:,0]>0);d=poly(A[m],W);k=d.argmax();s=np.r_[0,np.cumsum(np.hypot(*np.diff(A[m],axis=0).T))]
    print(nm,'ds',ds,'mean %.3f max %.3f at y %.2f z %.2f (s %.1f of %.1f)'%(d.mean(),d.max(),*A[m][k],s[k],s[-1]),'near tooth (z>-5) mean %.3f max %.3f'%(d[A[m][:,1]>-5].mean(),d[A[m][:,1]>-5].max()));print('  wire',*tf.row(y,z),'end',W[-1].round(2));print('  ANSYS',*tf.row(A[:,0],A[:,1]),'end',A[-1].round(2));print('  ',o.strip().split(chr(10))[-1])
