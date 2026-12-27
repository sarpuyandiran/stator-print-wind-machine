"""Writes the ANSYS input for the comparison with the wire simulation.
Case: straight 0.5 mm copper wire beside a tooth, pulled with a constant force whose direction swings from up, over the
end of the tooth, to down (a half turn of winding). Solid wire, half model (symmetry x = 0), rigid tooth, friction.
Units mm, N, MPa. python3 make_input.py -> case_*.dat, cases.json"""
import numpy as np,json
E,NU,SY,H=120000.,.34,120.,800.                      # copper: Young, Poisson, yield, hardening (assumed)
r=.25;R=.5                                            # wire radius, edge radius of the tooth
def section():
    pts=[];quads=[];key={}
    def P(x,y):
        k=(round(x,6),round(y,6))
        if k not in key:key[k]=len(pts);pts.append((x,y))
        return key[k]
    c=.41*r*1.0;m,n,K=2,4,2;X=np.linspace(0,c,m+1);Y=np.linspace(-c,c,n+1)
    for i in range(m):
        for j in range(n):quads.append([P(X[i],Y[j]),P(X[i+1],Y[j]),P(X[i+1],Y[j+1]),P(X[i],Y[j+1])])
    edge=[(X[i],-c) for i in range(m+1)]+[(c,Y[j]) for j in range(1,n+1)]+[(X[i],c) for i in range(m-1,-1,-1)]
    ang=np.linspace(-np.pi/2,np.pi/2,len(edge))
    ring=[[P(*((1-k/K)*np.array(e)+k/K*r*np.array([np.cos(a),np.sin(a)]))) for e,a in zip(edge,ang)] for k in range(K+1)]
    for k in range(K):
        for i in range(len(edge)-1):quads.append([ring[k][i],ring[k+1][i],ring[k+1][i+1],ring[k][i+1]])
    return np.array(pts),quads,key[(0.,0.)],ring[-1]
def directions(neck,ye,orb):
    hw=neck/2;th=np.linspace(0,np.pi/2,31)[1:]
    path=[(-1.25+(orb+1.25)*np.sin(a),orb*np.cos(a)) for a in th]+[(ye+(orb-ye)*np.cos(a),-orb*np.sin(a)) for a in th]
    t,D=[0.,1.],[(0.,0.),(0.,1.)]
    for i,(y,z) in enumerate(path):
        g=(i+1)/len(path);cy=-(hw+r)+2*(hw+r)*np.clip((g-.25)/.5,0,1);cz=0 if g<.7 else -.2;v=np.array([y-cy,z-cz]);v/=np.linalg.norm(v);t.append(1+2*g);D.append(tuple(v))
    return t,D
def write(name,T=5.,mu=.2,neck=2.,ye=4.25,orb=15.,Lt=18.,fine=.12,gap=.002):
    p,Q,cen,outer=section();npl=len(p);s=[-29.8]
    while s[-1]<Lt-1e-6:
        z=s[-1];d=fine if -3<z<7 else min(.6,fine+.1*max(-3-z,z-7,0));s.append(min(Lt,z+d))
    s=np.array(s);nz=len(s);y0=-(neck/2+r+gap);hw=neck/2;o=[]
    a=o.append
    a('/BATCH\n/TITLE,half turn round a tooth: '+name+'\n/PREP7\nET,1,SOLID185\nKEYOPT,1,2,2\nET,2,CONTA174\nET,3,TARGE170\nKEYOPT,2,10,2')
    a(f'MP,EX,1,{E}\nMP,PRXY,1,{NU}\nTB,BISO,1,1,2\nTBDATA,1,{SY},{E*H/(E+H):.8g}\nMP,EX,2,{E}\nMP,PRXY,2,{NU}\nMP,MU,3,{mu}\nR,3\nRMODIF,3,3,1.0')
    for k,z in enumerate(s):
        for i,(x,y) in enumerate(p):a(f'N,{k*npl+i+1},{x:.7g},{y+y0:.7g},{z:.7g}')
    a('TYPE,1\nREAL,1')
    last=0
    for k in range(nz-1):
        m=2 if s[k]<-28 or s[k]>Lt-1.5 else 1
        if m!=last:a(f'MAT,{m}');last=m
        for q in Q:a('E,'+','.join(str(k*npl+i+1) for i in q)+','+','.join(str((k+1)*npl+i+1) for i in q))
    a('NUMSTR,NODE,'+str(nz*npl+1001))
    # contact on the outside of the wire near the tooth
    a('NSEL,NONE')
    for k in range(nz):
        if -6<s[k]<10:
            for i in outer:a(f'NSEL,A,NODE,,{k*npl+i+1}')
    a('TYPE,2\nREAL,3\nMAT,3\nESURF\nALLSEL')
    # rigid tooth: profile in the y-z plane, outside to the wire
    pr=[(-hw,z) for z in np.linspace(-31,-R,31)]+[(-hw+R-R*np.cos(b),-R+R*np.sin(b)) for b in np.linspace(0,np.pi/2,41)[1:]]
    if hw>R+1e-9:pr+=[(y,0.) for y in np.linspace(-hw+R,hw-R,6)[1:]]
    pr+=[(hw-R+R*np.sin(b),-R+R*np.cos(b)) for b in np.linspace(0,np.pi/2,41)[1:]]+[(hw,z) for z in np.linspace(-R,-20,21)[1:]]
    N0=nz*npl+1000;M=len(pr)
    for i,(y,z) in enumerate(pr):a(f'N,{N0+i+1},-0.2,{y:.8g},{z:.8g}');a(f'N,{N0+M+i+1},0.6,{y:.8g},{z:.8g}')
    a('TYPE,3\nREAL,3\nMAT,3\nTSHAP,QUAD')
    for i in range(M-1):
        n=[N0+i+1,N0+M+i+1,N0+M+i+2,N0+i+2];A=lambda j:np.array([(-.2 if j<=N0+M else .6),*pr[(j-N0-1)%M]])
        nor=np.cross(A(n[1])-A(n[0]),A(n[3])-A(n[0]));mid=np.array(pr[i])/2+np.array(pr[i+1])/2;c=np.array([np.clip(mid[0],-hw+R,hw-R),min(mid[1],-R)])
        if np.dot(nor[1:],mid-c)<0:n=n[::-1]
        a('E,'+','.join(map(str,n)))
    a('ALLSEL\nNSEL,S,NODE,,1,'+str(nz*npl)+'\nNSEL,R,LOC,X,-1E-6,1E-6\nD,ALL,UX,0\nALLSEL')
    a(f'D,{cen+1},UY,0\nD,{cen+1},UZ,0')
    t,D=directions(neck,ye,orb)
    for q,j in(('FYT',0),('FZT',1)):
        a(f'*DIM,{q},TABLE,{len(t)},1,1,TIME')
        for i,(tt,d) in enumerate(zip(t,D)):a(f'{q}({i+1},0)={tt:.8g}\n{q}({i+1},1)={T/2/npl*d[j]:.9g}')
    end=(nz-1)*npl
    for i in range(npl):a(f'F,{end+i+1},FY,%FYT%\nF,{end+i+1},FZ,%FZT%')
    a('FINISH\n/SOLU\nANTYPE,STATIC\nNLGEOM,ON\nNROPT,UNSYM\nAUTOTS,ON\nKBC,0\nOUTRES,ERASE\nOUTRES,ALL,NONE\nOUTRES,NSOL,ALL\nNEQIT,40\nCNVTOL,F,,0.005,2,0.002')
    for te,(n1,n2,n3) in((1.,(10,1000,5)),(2.,(100,20000,40)),(3.,(100,20000,40))):a(f'TIME,{te}\nNSUBST,{n1},{n2},{n3}\nSOLVE\n*GET,CNV,ACTIVE,0,SOLU,CNVG')
    a('FINISH\n/POST1')
    for tag,te in(('half',2.),('end',3.)):
        a(f'SET,,,,,{te}\n*GET,TT,ACTIVE,0,SET,TIME\n*DIM,L_{tag},ARRAY,{nz},3\n*DO,K,1,{nz}\nJ=(K-1)*{npl}+{cen+1}\nL_{tag}(K,1)=UX(J)+NX(J)\nL_{tag}(K,2)=UY(J)+NY(J)\nL_{tag}(K,3)=UZ(J)+NZ(J)\n*ENDDO\n*CFOPEN,{name}_{tag},txt\n*VWRITE,TT,CNV\n(2F14.6)\n*VWRITE,L_{tag}(1,1),L_{tag}(1,2),L_{tag}(1,3)\n(3F14.6)\n*CFCLOS')
    a('FINISH\n/EXIT,NOSAVE\n');open(f'case_{name}.dat','w').write('\n'.join(o));return dict(T=T,mu=mu,neck=neck,ye=ye,orb=orb,Lt=Lt,elements=(nz-1)*len(Q))
C=dict(pull5={},pull3=dict(T=3.),pull8=dict(T=8.),nofriction=dict(mu=1e-4),wide=dict(neck=3.5,ye=5.),near=dict(ye=2.75),finer=dict(fine=.08))
json.dump({k:write(k,**v) for k,v in C.items()},open('cases.json','w'),indent=1)
