/* Wire in the winding job: quasi-static elastic-plastic rod with contact and Coulomb friction.
   Material points 0.25 mm apart (DS). Each needle step (0.25 mm) is solved by Newton iterations until the forces balance:
   axial force EA*strain (the last piece, at the needle, always carries the given pull), bending EI with a yield moment,
   penalty contact with stator, tower and laid wire, stick-slip friction. No twist, no speed effects.
   gcc -O3 -march=x86-64-v3 -ffast-math -static wire.c -lm -o wire_linux
   ./wire folder pull_N friction stator_dx stator_dy stator_turn_deg stator_dz */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef double D;typedef struct{D x,y,z;}V;
static V sub(V a,V b){return (V){a.x-b.x,a.y-b.y,a.z-b.z};}static V add(V a,V b){return (V){a.x+b.x,a.y+b.y,a.z+b.z};}static V mul(V a,D s){return (V){a.x*s,a.y*s,a.z*s};}
static D dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}static D len(V a){return sqrt(dot(a,a));}
/* exact distance transform, 1D step (Felzenszwalb) */
static void dt1(float*f,int n,int st){static float g[4096];static int v[4096];static float z[4097];int k=0;v[0]=0;z[0]=-1e20;z[1]=1e20;for(int i=0;i<n;i++)g[i]=f[(size_t)i*st];
 for(int q=1;q<n;q++){float s;for(;;){int p=v[k];s=((g[q]+(float)q*q)-(g[p]+(float)p*p))/(2*q-2*p);if(s<=z[k]&&k>0)k--;else break;}if(s<=z[k]){v[k]=q;z[k+1]=1e20;}else{k++;v[k]=q;z[k]=s;z[k+1]=1e20;}}
 k=0;for(int q=0;q<n;q++){while(z[k+1]<q)k++;f[(size_t)q*st]=(q-v[k])*(float)(q-v[k])+g[v[k]];}}
static float*sdf(unsigned char*m,int nx,int ny,int nz,D h){size_t N=(size_t)nx*ny*nz;float*a=malloc(N*4),*b=malloc(N*4);for(size_t i=0;i<N;i++){a[i]=m[i]?0:1e10;b[i]=m[i]?1e10:0;}
 for(int w=0;w<2;w++){float*f=w?b:a;for(int k=0;k<nz;k++)for(int j=0;j<ny;j++)dt1(f+((size_t)k*ny+j)*nx,nx,1);for(int k=0;k<nz;k++)for(int i=0;i<nx;i++)dt1(f+(size_t)k*ny*nx+i,ny,nx);if(nz>1)for(int j=0;j<ny;j++)for(int i=0;i<nx;i++)dt1(f+(size_t)j*nx+i,nz,nx*ny);}
 for(size_t i=0;i<N;i++){float s=sqrtf(a[i]),t=sqrtf(b[i]);a[i]=(m[i]?-(t-.5f):(s-.5f))*h;}free(b);return a;}
static D hs,so,ht,to,z0,H,h,dw,d,nd,a0,rn,nz_,low,neck,rootR,tipIn,R,build,pitch;static int ns,nt,nzt,Q,nq;static float*S,*T;static D sdx,sdy,sc=1,ss=0,sdz;
static D stat(V p){D x=p.x-sdx,y=p.y-sdy,X=x*sc+y*ss,Y=-x*ss+y*sc,u=(X-so)/hs,v=(Y-so)/hs,e;int i=floor(u),j=floor(v);if(i<0||j<0||i>=ns-1||j>=ns-1)e=hypot(X,Y)-R;else{D a=u-i,b=v-j;float*q=S+(size_t)j*ns+i;e=(q[0]*(1-a)+q[1]*a)*(1-b)+(q[ns]*(1-a)+q[ns+1]*a)*b;}
 D r=.5,zc=fabs(p.z-(H+sdz+h/2))-h/2,A=e+r,B=zc+r,o=hypot(A>0?A:0,B>0?B:0),n=fmin(fmax(A,B),0)+o-r;return fmax(n,fmax(e,zc)<0?n:n);}
static D tow(V p){D u=(p.x-to)/ht,v=(p.y-to)/ht,w=(p.z-z0)/ht-.5;int i=floor(u),j=floor(v),k=floor(w);if(i<0||j<0||i>=nt-1||j>=nt-1)return 9;if(k<0){k=0;w=0;}if(k>=nzt-1)return fmax(9*(p.z>H+1),.5);D a=u-i,b=v-j,c=w-k;size_t n=(size_t)nt*nt;float*q=T+k*n+(size_t)j*nt+i;
 #define L(q) (((q)[0]*(1-a)+(q)[1]*a)*(1-b)+((q)[nt]*(1-a)+(q)[nt+1]*a)*b)
 return L(q)*(1-c)+L(q+n)*c;}
static D solid(V p){D a=stat(p);if(p.z<H+.3){D b=tow(p);if(b<a)return b;}return a;}
static V grad(V p){D e=.06;V g={solid((V){p.x+e,p.y,p.z})-solid((V){p.x-e,p.y,p.z}),solid((V){p.x,p.y+e,p.z})-solid((V){p.x,p.y-e,p.z}),solid((V){p.x,p.y,p.z+e})-solid((V){p.x,p.y,p.z-e})};D l=len(g);return l>1e-9?mul(g,1/l):(V){0,0,1};}

#ifndef DS
#define DS .25
#endif
#ifndef EM
#define EM 120000.   /* copper, N/mm2 */
#endif
#ifndef SY
#define SY 120.      /* yield, N/mm2 */
#endif
#ifndef HP
#define HP .0067        /* plastic modulus of the moment-curvature line, part of EI */
#endif
#ifndef EAX
#define EAX 2000.    /* axial stiffness, N; real 23600 for 0.5 mm. 5 N stretch 0.25 % */
#endif
#ifndef KN
#define KN 1500.
#endif
#ifndef STEP
#define STEP .25
#endif
#ifndef KEEP
#define KEEP 70.     /* mm of wire that can still move */
#endif
#ifndef TOL
#define TOL .05
#endif
#ifndef NIT
#define NIT 200
#endif
#ifndef SF
#define SF 0.
#endif
#ifndef MAXS
#define MAXS 1000000000
#endif
#ifndef AXC
#define AXC 1.      /* pull counts in the yield of the section */
#endif
#ifndef RHO
#define RHO .002
#endif
#ifndef PT
#define PT .1  /* small extra slope for the iterations only */
#endif
#define MAXN 400000
#define CMAX 300 /* neighbours kept for each point; 40 was too few for fine spacing */
#define W2 600
#ifdef RECT
#define NF 16
#else
#define NF 24
#endif
#ifndef HM
#define HM 800.     /* hardening of copper, N/mm2 per unit strain */
#endif
static V x[MAXN],dr1[MAXN],fs[MAXN];static float l0[MAXN],Nlast[MAXN],ep[MAXN][NF];static D fa[NF],fb[NF],fA[NF];static int tag[MAXN],n=0,fz=0;
static int ncmax;static D sg[200],sgn_[200],sgr[200],sga[200],sgz[200],sgt[200];static int sgj[200];static int ss_[200],sc_[200];static D gmin[200];static int gset[200];static int hitn[200],hitw[200];static D hitm[200];static V hitp[200];
#define G 110
#define GZ 80
static int *cell,*nxt;static int hid(V p){int i=floor(p.x)+55,j=floor(p.y)+55,k=floor(p.z);if(i<1||j<1||k<1||i>=G-1||j>=G-1||k>=GZ-1)return -1;return (k*G+j)*G+i;}
static void put(int i){int c=hid(x[i]);if(c<0){nxt[i]=-1;return;}nxt[i]=cell[c];cell[c]=i;}
static D segt(V p,V a,V b){V u=sub(b,a);D t=dot(sub(p,a),u)/(dot(u,u)+1e-12);return t<0?0:t>1?1:t;}
/* banded symmetric matrix, half width 8 (3x3 blocks, two neighbours) */
static D K[3*W2][9],RH[3*W2];
static void add3(int a,int b,D s,V t,D c){ /* K[a,b] += s*(I - c t t') , a>=b block rows */
 D u[3]={t.x,t.y,t.z};for(int i=0;i<3;i++)for(int j=0;j<3;j++){int r=3*a+i,q=3*b+j;if(q>r)continue;K[r][r-q]+=s*((i==j)-c*u[i]*u[j]);}}
static void addM(int a,int b,D s,D Q[3][3]){for(int i=0;i<3;i++)for(int j=0;j<3;j++){int r=3*a+i,q=3*b+j;if(q<=r)K[r][r-q]+=s*Q[i][j];}}
static int solve(int m){ /* Cholesky in place */
 for(int i=0;i<m;i++){int j0=i>8?i-8:0;for(int j=j0;j<=i;j++){D s=K[i][i-j];int k0=j0>j-8?j0:j-8;if(k0<0)k0=0;for(int k=k0;k<j;k++)s-=K[i][i-k]*K[j][j-k];if(i==j){if(s<1e-9)return 0;K[i][0]=sqrt(s);}else K[i][i-j]=s/K[j][0];}
  D s=RH[i];for(int k=j0;k<i;k++)s-=K[i][i-k]*RH[k];RH[i]=s/K[i][0];}
 for(int i=m-1;i>=0;i--){D s=RH[i];for(int k=i+1;k<m&&k<=i+8;k++)s-=K[k][k-i]*RH[k];RH[i]=s/K[i][0];}return 1;}
#ifndef DL
#define DL .01
#endif
static D cf(D p,D*k){if(p<DL){*k=KN*p/DL;return KN*p*p/(2*DL);}*k=KN;return KN*(p-DL/2);}
static V rot(V v,V a,V b){ /* turn v by the smallest rotation a->b */V c={a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};D w=1+dot(a,b);if(w<1e-6)return v;V cv={c.y*v.z-c.z*v.y,c.z*v.x-c.x*v.z,c.x*v.y-c.y*v.x};V cc={c.y*cv.z-c.z*cv.y,c.z*cv.x-c.x*cv.z,c.x*cv.y-c.y*cv.x};return add(add(v,cv),mul(cc,1/w));}
int main(int c,char**v){D pull=atof(v[2]),mu=atof(v[3]);sdx=c>4?atof(v[4]):0;sdy=c>5?atof(v[5]):0;D tr=c>6?atof(v[6])*M_PI/180:0;sc=cos(tr);ss=sin(tr);sdz=c>7?atof(v[7]):0;char f[300];D amp=c>8?atof(v[8]):0;
 snprintf(f,300,"%s/setup.txt",v[1]);FILE*F=fopen(f,"r");if(fscanf(F,"%lf%d%lf%lf%d%lf%lf%d%lf%lf%lf%lf%lf%lf%lf%lf%lf%d%lf%lf%lf%lf%lf%lf%d",&hs,&ns,&so,&ht,&nt,&to,&z0,&nzt,&H,&h,&dw,&d,&nd,&a0,&rn,&nz_,&low,&Q,&neck,&rootR,&tipIn,&R,&build,&pitch,&nq)!=25)return 1;int ti[200],tp[200],tg[200];for(int i=0;i<nq;i++)if(fscanf(F,"%d%d%d",ti+i,tp+i,tg+i)!=3)return 1;fclose(F);
 unsigned char*m=malloc((size_t)ns*ns);snprintf(f,300,"%s/stator.bin",v[1]);F=fopen(f,"rb");fread(m,1,(size_t)ns*ns,F);fclose(F);S=sdf(m,ns,ns,1,hs);size_t N=(size_t)nt*nt*nzt;m=realloc(m,N);snprintf(f,300,"%s/tower.bin",v[1]);F=fopen(f,"rb");fread(m,1,N,F);fclose(F);T=sdf(m,nt,nt,nzt,ht);free(m);
 cell=malloc(sizeof(int)*G*G*GZ);nxt=malloc(sizeof(int)*MAXN);for(int i=0;i<G*G*GZ;i++)cell[i]=-1;
 snprintf(f,300,"%s/path.txt",v[1]);F=fopen(f,"r");int np;fscanf(F,"%d",&np);D*P=malloc(sizeof(D)*5*np);for(int i=0;i<5*np;i++)fscanf(F,"%lf",P+i);fclose(F);
 const D ds=DS,r=d/2,rc=dw/2 /* contact: over the enamel; section: copper only */,rho=RHO,kt=300.;const int win=KEEP/ds;
 int first=0;for(int s=1;s<np;s++)if(P[5*s+2]<=low+.01){first=s;break;}
 V pin={(rn+.9)*cos(a0),(rn+.9)*sin(a0),low+.2},tip={P[5*first],P[5*first+1],P[5*first+2]};
 {D L=len(sub(tip,pin));n=1+(int)floor(L/ds+.5);if(n<2)n=2;for(int i=0;i<n;i++){x[i]=add(pin,mul(sub(tip,pin),(D)i/(n-1)));l0[i]=L/(n-1)/(1+pull/EAX);dr1[i]=(V){1,0,0};}}
#ifdef RECT
 {D b=12*(M_PI*pow(dw,4)/64)/pow(dw,3);for(int q=0;q<NF;q++){int j=q/2;fa[q]=(q%2?.5:-.5)*b*.577;fb[q]=dw*((j+.5)/(NF/2)-.5);fA[q]=b*dw/NF;}}
#else
 for(int q=0;q<NF;q++){int g=q/8;static const D RG[3]={0.3599038,.7071068,0.9329894};D rr_=rc*RG[g] /* rings match d^3/6 and pi d^4/64 */,th=(q%8+g/3.+.17)*M_PI/4;fa[q]=rr_*cos(th);fb[q]=rr_*sin(th);fA[q]=M_PI*rc*rc/NF;}
#endif
 static V xp[W2],nr[W2],fr[W2];static D fN[W2];static int cand[W2][CMAX],nc[W2];static D rf[1][1][1];(void)rf;
 D back=0,backmax=0,nwmin=9,nimin=9,ntmin=9;V nwat={0},niat={0},ntat={0};int nwt=0;V tipo=tip,tipo_=tip;int lastc=0,it=0;D res=0;long nsubs=0;long steps=0,iters=0,nbad=0;D resmax=0;double ressum=0;
 /* test mode: fixed length of wire, force of given direction at the end (file force.txt), for the comparison with finite elements */
 int ntest=0;D*TF=0;snprintf(f,300,"%s/force.txt",v[1]);{FILE*Q=fopen(f,"r");if(Q){D zt;if(fscanf(Q,"%d%lf",&ntest,&zt)!=2)return 1;TF=malloc(sizeof(D)*3*ntest);for(int i=0;i<3*ntest;i++)if(fscanf(Q,"%lf",TF+i)!=1)return 1;fclose(Q);n=2+(int)floor((zt-pin.z)/ds+.5);for(int i=0;i<n;i++){x[i]=(V){pin.x,pin.y,pin.z+i*ds};l0[i]=ds;dr1[i]=(V){1,0,0};memset(ep[i],0,sizeof(ep[0]));}np=first+2;}}
 for(int s=first+1;s<np&&steps<MAXS;s++){V q0={P[5*s-5],P[5*s-4],P[5*s-3]},q1={P[5*s],P[5*s+1],P[5*s+2]};D aa=P[5*s-2],ab=P[5*s+3];int tg_=P[5*s+4],KK=ceil(len(sub(q1,q0))/STEP);if(KK<1)KK=1;if(ntest)KK=ntest;
  D r0=hypot(q0.x,q0.y),r1=hypot(q1.x,q1.y);
  for(int k=1;k<=KK;k++){steps++;D u=(D)k/KK,an=aa+(ab-aa)*u,rr=r0+(r1-r0)*u;tip=(V){rr*cos(an),rr*sin(an),q0.z+(q1.z-q0.z)*u};D T=pull*(1+amp*sin(steps*.13));if(ntest){V q=(V){TF[3*k-3],TF[3*k-2],TF[3*k-1]};D l=len(q);T=pull*l;tip=add(x[n-2],mul(q,1000/l));}
   /* wire out of the needle or back into it */
   if(!ntest)for(;;){V e=sub(tip,x[n-2]);D L=len(e);if(L>1.5*ds){x[n-1]=add(x[n-2],mul(e,ds/L));l0[n-2]=ds/(1+T/EAX);fs[n-1]=(V){0,0,0};dr1[n-1]=dr1[n-2];memset(ep[n-1],0,sizeof(ep[0]));tag[n-1]=tg_;n++;if(back>0)back-=ds;}else if(L<.5*ds&&n>fz+8){n--;back+=ds;if(back>backmax)backmax=back;}else break;if(n>=MAXN-2)return 2;}
   x[n-1]=tip;tag[n-1]=tg_;dr1[n-1]=dr1[n-2];memset(ep[n-1],0,sizeof(ep[0]));fs[n-1]=(V){0,0,0};
   while(!ntest&&n-fz>win){put(fz);fz++;}
   int o=fz>2?fz-2:0,w=n-o,fix=fz>2?2:1;if(ntest&&getenv("CLAMP"))fix=2;if(ntest&&getenv("PINPULL")&&k>ntest-atoi(getenv("PINPULL")))x[0].z-=.01;V*X=x+o;int m=w-1-fix; /* unknown: fix .. w-2 */
   for(int i=0;i<w;i++){xp[i]=X[i];nc[i]=0;}{int q=lastc-o;if(q<1)q=1;if(q<w-3&&k*1.+s>first+2){V dt_=sub(tip,tipo);if(len(dt_)<.6&&!ntest)for(int i=q+1;i<w-1;i++){D g=(D)(i-q)/(w-1-q);X[i]=add(X[i],mul(dt_,g));}}}tipo_=tipo;tipo=tip;
   for(int i=fix;i<w-1;i++){int hc=hid(X[i]);const D R2=pow(d+ds*.6+.3,2);int sk=ceil(1.2/ds)+1;if(hc>=0)for(int dz=-1;dz<=1;dz++)for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++)for(int j=cell[hc+(dz*G+dy)*G+dx];j>=0&&nc[i]<CMAX;j=nxt[j]){if(j>=o+i-sk)continue;V e=sub(X[i],x[j]);if(dot(e,e)<R2)cand[i][nc[i]++]=j;}
    for(int j=0;j<i-sk&&nc[i]<CMAX;j++){if(o+j<fz)continue;V e=sub(X[i],X[j]);if(dot(e,e)<R2)cand[i][nc[i]++]=o+j;}}
   for(int i=fix;i<w-1;i++)if(nc[i]>ncmax)ncmax=nc[i];static V xs0[W2];for(int i=0;i<w;i++)xs0[i]=xp[i];V tipA=tipo_,tipB=tip;int nsub=1;
   retry:for(int sb=1;sb<=nsub;sb++){if(nsub>1){V tq=add(tipA,mul(sub(tipB,tipA),(D)sb/nsub));if(sb==1){for(int i=fix;i<w-1;i++)X[i]=xs0[i];}for(int i=0;i<w;i++)xp[i]=X[i];X[w-1]=tq;}
   res=1e9;D best=1e9,damp=0;for(it=0;it<NIT;it++){iters++;
     /* the last free point has run into the needle: that piece goes back into the needle, also in the middle of a step */
     if(!ntest&&w-fix>9&&len(sub(X[w-1],X[w-2]))<.3*ds){X[w-2]=X[w-1];xp[w-2]=X[w-1];w--;m--;n--;tag[n-1]=tg_;memset(ep[n-1],0,sizeof(ep[0]));fs[n-1]=(V){0,0,0};back+=ds;if(back>backmax)backmax=back;it=0;best=1e9;damp=0;}
    int M3=3*m;memset(K,0,sizeof(K[0])*M3);memset(RH,0,sizeof(D)*M3);static V Fv[W2];for(int i=0;i<w;i++){Fv[i]=(V){0,0,0};fN[i]=0;}
    #define UN(i) ((i)>=fix&&(i)<w-1)
    #define BK(a,b,s,t,cc) {int A_=a,B_=b;if(UN(A_)&&UN(B_)){if(A_>=B_)add3(A_-fix,B_-fix,s,t,cc);else add3(B_-fix,A_-fix,s,t,cc);}}
    static V te[W2];static D le[W2];
    for(int i=0;i<w-1;i++){V e=sub(X[i+1],X[i]);D L=len(e);if(L<1e-6)L=1e-6;te[i]=mul(e,1/L);le[i]=L;D N,ka;if(i==w-2){N=T;ka=0;}else{N=EAX*(L/l0[o+i]-1);ka=EAX/l0[o+i];if(N<0){N*=.2;ka*=.2;}}Nlast[o+i]=N;
     Fv[i]=add(Fv[i],mul(te[i],N));Fv[i+1]=sub(Fv[i+1],mul(te[i],N));D g=fmax(N,0)/L; /* g*(I-tt)+ka*tt */
     D cc=1-ka/fmax(g,1e-9);if(g<1e-9){g=1e-9;cc=1-ka/g;}BK(i,i,g,te[i],cc);BK(i+1,i+1,g,te[i],cc);BK(i+1,i,-g,te[i],cc);}
    for(int i=1;i<w-2;i++){D l=ds;V kv=mul(sub(te[i],te[i-1]),1/l),tm=add(te[i],te[i-1]);tm=mul(tm,1/fmax(len(tm),1e-6));
     V d1=dr1[o+i];d1=sub(d1,mul(tm,dot(d1,tm)));d1=mul(d1,1/fmax(len(d1),1e-9));V d2={tm.y*d1.z-tm.z*d1.y,tm.z*d1.x-tm.x*d1.z,tm.x*d1.y-tm.y*d1.x};
     D k1=dot(kv,d1),k2=dot(kv,d2),M1=0,M2=0,D11=0,D12=0,D22=0;D NA=i<w-1?(i==w-2?T:Nlast[o+i-1])/(M_PI*rc*rc)/EM:0;NA=AXC*fmin(fmax(NA,0),.8*SY/EM);
     for(int q=0;q<NF;q++){D st=EM*(fa[q]*k1+fb[q]*k2+NA-ep[o+i][q]),xi=st-HM*ep[o+i][q],E_=EM;D fy=fabs(xi)-SY;if(fy>0){st-=EM*fy/(EM+HM)*(xi>0?1:-1);E_=EM*(HM/(EM+HM)+PT);}
      M1+=fA[q]*fa[q]*st;M2+=fA[q]*fb[q]*st;D11+=fA[q]*fa[q]*fa[q]*E_;D12+=fA[q]*fa[q]*fb[q]*E_;D22+=fA[q]*fb[q]*fb[q]*E_;}
     V Mv=add(mul(d1,M1),mul(d2,M2));
     V a=sub(Mv,mul(te[i-1],dot(Mv,te[i-1]))),b=sub(Mv,mul(te[i],dot(Mv,te[i])));a=mul(a,1/le[i-1]);b=mul(b,1/le[i]);
     Fv[i-1]=sub(Fv[i-1],a);Fv[i]=add(Fv[i],add(a,b));Fv[i+1]=sub(Fv[i+1],b);
     D u1[3]={d1.x,d1.y,d1.z},u2[3]={d2.x,d2.y,d2.z},Q[3][3];for(int p=0;p<3;p++)for(int q=0;q<3;q++)Q[p][q]=(D11*u1[p]*u1[q]+D12*(u1[p]*u2[q]+u2[p]*u1[q])+D22*u2[p]*u2[q])/l;
     D ia=1/le[i-1],ib=1/le[i],cj[3]={ia,-(ia+ib),ib};for(int p=0;p<3;p++)for(int q2=0;q2<=p;q2++){int A_=i-1+p,B_=i-1+q2;if(UN(A_)&&UN(B_))addM(A_-fix,B_-fix,cj[p]*cj[q2],Q);}}
    for(int i=fix;i<w-1;i++){V nn={0,0,0};D fn=0;D sd=solid(X[i])-r;if(sd<0){V g=grad(X[i]);D kg,fo=cf(-sd,&kg);Fv[i]=add(Fv[i],mul(g,fo));fn+=fo;nn=add(nn,mul(g,fo));V z={0,0,0};/* K += kn n n' */ BK(i,i,kg*1e-3,z,0.);{D uu[3]={g.x,g.y,g.z};for(int a=0;a<3;a++)for(int b=0;b<=a;b++)K[3*(i-fix)+a][a-b]+=kg*uu[a]*uu[b];}}
     for(int q=0;q<nc[i];q++){int j=cand[i][q];D t=segt(X[i],x[j],x[j+1]);if(t>=1&&j+1<n-1){}V a=add(x[j],mul(sub(x[j+1],x[j]),t)),e=sub(X[i],a);D L=len(e);if(L<d&&L>1e-6){V g=mul(e,1/L);D wt=(t<=0||t>=1)?.5:1,kc,fo=cf(d-L,&kc)*wt;Fv[i]=add(Fv[i],mul(g,fo));fn+=fo;nn=add(nn,mul(g,fo));{D uu[3]={g.x,g.y,g.z};for(int a2=0;a2<3;a2++)for(int b=0;b<=a2;b++)K[3*(i-fix)+a2][a2-b]+=kc*wt*uu[a2]*uu[b];}
       for(int h2=0;h2<2;h2++){int jj=j+h2-o;D ww=h2?t:1-t;if(jj>=fix&&jj<w-1&&ww>0){Fv[jj]=sub(Fv[jj],mul(g,fo*ww));V z={0,0,0};BK(jj,jj,kc*wt*ww*ww,z,0.);}}}}
     fN[i]=fn;fr[i]=(V){0,0,0};if(fn>0){D nl=len(nn);V g=nl>1e-9?mul(nn,1/nl):(V){0,0,1};nr[i]=g;V st=add(fs[o+i],mul(sub(X[i],xp[i]),-kt));st=sub(st,mul(g,dot(st,g)));D sl=len(st),cap=mu*fn,ks=kt;V sh=sl>1e-9?mul(st,1/sl):(V){0,0,0};int slip=0;if(sl>cap){slip=1;ks=kt*cap/sl;st=mul(st,cap/sl);}fr[i]=st;Fv[i]=add(Fv[i],st);BK(i,i,ks,g,1.);if(slip){BK(i,i,-ks*SF,sh,0.);BK(i,i,ks*SF,sh,1.);}}
     Fv[i]=sub(Fv[i],mul(sub(X[i],xp[i]),rho));V z={0,0,0};BK(i,i,rho+damp,z,0.);}
    res=0;for(int i=fix;i<w-1;i++){RH[3*(i-fix)]=Fv[i].x;RH[3*(i-fix)+1]=Fv[i].y;RH[3*(i-fix)+2]=Fv[i].z;D q=fmax(fabs(Fv[i].x),fmax(fabs(Fv[i].y),fabs(Fv[i].z)));if(q>res)res=q;}
    if(res<TOL&&it)break;if(it>18&&it%6==0){if(res>.6*best)damp=damp?fmin(damp*2,64):.5;else damp*=.5;best=res;}
    if(!solve(M3)){for(int i=fix;i<w-1;i++)X[i]=add(X[i],mul(Fv[i],1e-3));continue;}
    D mx=0;for(int i=0;i<M3;i++)if(fabs(RH[i])>mx)mx=fabs(RH[i]);D al=mx>.12?.12/mx:1;if(it>30&&res>1)al*=.6;for(int i=fix;i<w-1;i++)X[i]=add(X[i],(V){al*RH[3*(i-fix)],al*RH[3*(i-fix)+1],al*RH[3*(i-fix)+2]});}
   if(it==NIT&&res>.3&&nsub==1&&!ntest){nsub=5;nsubs++;goto retry;}
   if(it==NIT){nbad++;}if(res>resmax)resmax=res;ressum+=res/nsub;
   /* keep plastic bend and friction; both turn with the wire */
   for(int i=1;i<w-1;i++){V tb=sub(X[i+1],X[i-1]);tb=mul(tb,1/len(tb));V d1=dr1[o+i];d1=sub(d1,mul(tb,dot(d1,tb)));d1=mul(d1,1/fmax(len(d1),1e-9));
    if(i>=fix){V t1=sub(X[i],X[i-1]),t2=sub(X[i+1],X[i]);t1=mul(t1,1/len(t1));t2=mul(t2,1/len(t2));V kv=mul(sub(t2,t1),1/ds),d2={tb.y*d1.z-tb.z*d1.y,tb.z*d1.x-tb.x*d1.z,tb.x*d1.y-tb.y*d1.x};D k1=dot(kv,d1),k2=dot(kv,d2),NA=AXC*fmin(fmax((i==w-2?T:Nlast[o+i-1])/(M_PI*rc*rc)/EM,0),.8*SY/EM);
     for(int q=0;q<NF;q++){D st=EM*(fa[q]*k1+fb[q]*k2+NA-ep[o+i][q]),xi=st-HM*ep[o+i][q],fy=fabs(xi)-SY;if(fy>0)ep[o+i][q]+=fy/(EM+HM)*(xi>0?1:-1);}
     if(fN[i]>.02)lastc=o+i;V ta=sub(xp[i+1],xp[i-1]);ta=mul(ta,1/len(ta));fs[o+i]=rot(fr[i],ta,tb);dr1[o+i]=d1;}}
   }
   /* full check: needle with round tip (spheres every 0.25 mm) against all wire before the last contact, touching something or not */
   if(!ntest){int e_=(lastc<n-1?lastc:n-1)-(int)(1/ds),g_=tg_<0?0:tg_;D ux=cos(an),uy=sin(an);for(D l=nd/2;l<R-rootR+4;l+=.25){V p={(rr+l)*ux,(rr+l)*uy,tip.z};
     #define SPH(j) {D t_=segt(p,x[j],x[(j)+1]);V a_=add(x[j],mul(sub(x[(j)+1],x[j]),t_));D q=len(sub(p,a_))-nd/2-r;if(!ss_[g_]||q<sg[g_]){sg[g_]=q;ss_[g_]=1;sgr[g_]=hypot(p.x,p.y);sga[g_]=an*57.29578;sgz[g_]=p.z-H;sgt[g_]=rr;sgj[g_]=tag[j];}if(q<.1)sc_[g_]++;if(j>=fz&&(!(sgn_[g_])||q<sgn_[g_]))sgn_[g_]=q;}
     int hc=hid(p);if(hc>=0)for(int dz=-2;dz<=2;dz++)for(int dy=-2;dy<=2;dy++)for(int dx=-2;dx<=2;dx++){int id=hc+(dz*G+dy)*G+dx;if(id<0||id>=G*G*GZ)continue;for(int j=cell[id];j>=0;j=nxt[j])if(j<e_)SPH(j)}
     for(int j=fz;j<e_;j++)if(fabs(x[j].z-p.z)<2)SPH(j)}}
   /* needle body against solid parts and laid wire */
   if(!ntest){D ux=cos(an),uy=sin(an);for(D l=nd/2;l<R-rootR+4;l+=.25){V p={(rr+l)*ux,(rr+l)*uy,tip.z};D e=stat(p)-nd/2;if(e<nimin){nimin=e;niat=p;}if(p.z<H-.1){e=tow(p)-nd/2;if(e<ntmin){ntmin=e;ntat=p;}}if(l<1)continue;
     #define SEE(j) {V e2=sub(x[j],p),e3=j+1<n?sub(x[j+1],x[j]):(V){0,0,0};D a2=e2.x*ux+e2.y*uy,a3=e3.x*ux+e3.y*uy;V p2=sub(e2,(V){a2*ux,a2*uy,0}),p3=sub(e3,(V){a3*ux,a3*uy,0});D tt=-dot(p2,p3)/(dot(p3,p3)+1e-12);tt=tt<0?0:tt>1?1:tt;/* nearest place between two wire points, not only the points */D al_=a2+tt*a3;V pr=add(p2,mul(p3,tt));D q=len(pr)-nd/2-r;if(al_>-.3&&al_<.8){int gq=tg_<0?0:tg_;if(!gset[gq]||q<gmin[gq]){gset[gq]=1;gmin[gq]=q;}}if(al_>-.3&&al_<.8){int tq=tg_<0?0:tg_;if(q<.05){hitn[tq]++;if(q<hitm[tq]){hitm[tq]=q;hitp[tq]=(V){hypot(p.x,p.y),atan2(p.y,p.x)*180/M_PI,p.z-H};hitw[tq]=tag[j];}}if(q<nwmin){nwmin=q;nwat=p;nwt=tg_;}}}
     int hc=hid(p);if(hc>=0)for(int dz=-2;dz<=2;dz++)for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){int id=hc+(dz*G+dy)*G+dx;if(id<0||id>=G*G*GZ)continue;for(int j=cell[id];j>=0;j=nxt[j])SEE(j)}
     for(int j=fz;j<n-(int)(12/ds);j++)if(fN[j-o]>0&&fabs(x[j].z-p.z)<2)SEE(j)}}
  }}
 /* results */
 snprintf(f,300,"%s/wire.txt",v[1]);F=fopen(f,"w");for(int i=0;i<n;i++)fprintf(F,"%.3f %.3f %.3f %d %.3f\n",x[i].x,x[i].y,x[i].z,tag[i],Nlast[i]);fclose(F);
 D turnsMin=1e9,turnsMax=0,buildMax=0,endMax=0,rMax=0,tail=0;int bad=0;D pen=0;for(int i=2;i<n-4;i++){D e=solid(x[i])-r;if(e<pen)pen=e;}
 for(int q=0;q<nq;q++){D A=ti[q]*pitch+tr,w=0,la=0;int ok=0;for(int i=0;i<n-4;i++){if(tag[i]!=q)continue;D X=x[i].x-sdx,Y=x[i].y-sdy,rr=X*cos(A)+Y*sin(A),yy=-X*sin(A)+Y*cos(A),zz=x[i].z-H-sdz;if(rr<rootR-1.2||rr>R+.3||fabs(yy)>neck/2+3||zz<-5||zz>h+5){ok=0;continue;}D t=atan2(zz-h/2,yy*4);if(ok){D dt=t-la;while(dt>M_PI)dt-=2*M_PI;while(dt<-M_PI)dt+=2*M_PI;w+=dt;}ok=1;la=t;if(zz>1&&zz<h-1){D b=fabs(yy)-neck/2+r;if(b>buildMax)buildMax=b;if(rr>rMax)rMax=rr;}D e=fmax(-zz,zz-h)+r;if(e>endMax&&fabs(yy)<neck/2+1&&zz>h/2)endMax=e;}
  w=fabs(w)/2/M_PI;if(w<turnsMin)turnsMin=w;if(w>turnsMax)turnsMax=w;printf("%.1f ",w);}
 printf("\n");for(int q=0;q<nq;q++)if(hitn[q])printf("needle meets resting wire: coil %d (tooth %d phase %d dir %d) %d times, %.2f mm, at r %.1f angle %.1f z %.1f, wire of coil %d\n",q,ti[q]+1,tp[q],tg[q],hitn[q],hitm[q],hitp[q].x,hitp[q].y,hitp[q].z,hitw[q]);D dmax=0;for(int i=0;i<n;i++){D rr=hypot(x[i].x,x[i].y);if(rr>dmax&&tag[i]>0&&tag[i]<nq-1&&x[i].z>H)dmax=rr;}
 printf("\nmost neighbours of a point: %d",ncmax);printf("\ngap to laid wire, coil by coil:");for(int q=0;q<nq;q++)if(gset[q])printf(" %.2f",gmin[q]);else printf(" -");
 printf("\nfull check, gap coil by coil:");D sm=9;int sq=0;for(int q=0;q<nq;q++)if(ss_[q]){printf(" %.2f",sg[q]);if(sg[q]<sm){sm=sg[q];sq=q;}}else printf(" -");int nc_=0;for(int q=0;q<nq;q++)nc_+=sc_[q]>0;printf("\nfull check: smallest %.2f mm at coil %d, coils below 0.1 mm: %d",sm,sq,nc_);printf("\nfull check, wire that can still move:");for(int q=0;q<nq;q++)printf(" %.2f",sgn_[q]);
 for(int q=0;q<nq;q++)if(ss_[q]&&sg[q]<.3)printf("\n  near wire: coil %d, %.2f mm, needle tip r %.1f angle %.1f, place r %.1f z %.1f, wire of coil %d, %d steps below 0.1",q,sg[q],sgt[q],sga[q],sgr[q],sgz[q],sgj[q],sc_[q]);
 printf("\nclosest: iron at %.1f %.1f %.1f, tower at %.1f %.1f %.1f",niat.x,niat.y,niat.z,ntat.x,ntat.y,ntat.z);printf("\nturns per tooth %.1f to %.1f\nwire in slot: thickest side %.2f mm (planned %.2f), end turns %.2f mm, farthest out %.2f mm (tooth lip at %.2f)\nwire above tower line reaches r %.2f\nneedle gaps: iron %.2f, tower %.2f, wire at rest %.2f (coil %d, r %.1f z %.1f)\nmost wire taken back %.1f mm; deepest overlap %.3f mm; wire length %.1f m; steps %ld\n",turnsMin,turnsMax,buildMax,build,endMax,rMax,tipIn,dmax,nimin,ntmin,nwmin,nwt,hypot(nwat.x,nwat.y),nwat.z,backmax,-pen,n*ds/1000,steps);printf("solver: %ld Newton iterations, %.1f per step, %ld steps not converged, %ld steps cut in five, residual mean %.4f max %.3f N\n",iters,(double)iters/steps,nbad,nsubs,ressum/steps,resmax);return 0;}
