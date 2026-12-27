/* STEP file -> measured stator -> tower -> layers -> winding -> one G-code file.
   No drawing code here. Runs in the browser and in Node (test.js). Units: mm, seconds. Z=0 is the bed. */
(function(root){
const node=typeof module!=='undefined'&&module.exports,CL=node?require('./clipper.js'):root.ClipperLib,TAU=Math.PI*2,SC=1e4;

const MACHINE=node?require('./machine.js'):root.WINDER_MACHINE; // all machine sizes are in machine.js

/* ---------- polygons ---------- */
const toC=ps=>ps.map(p=>p.map(([x,y])=>({X:Math.round(x*SC),Y:Math.round(y*SC)}))),fromC=ps=>ps.map(p=>p.map(q=>[q.X/SC,q.Y/SC]));
function bool(type,a,b=[]){const c=new CL.Clipper(),o=[];c.AddPaths(toC(a),0,true);if(b.length)c.AddPaths(toC(b),1,true);c.Execute(type,o,type===1&&!b.length?0:1,1);return fromC(o)}
const union=(a,b)=>{const c=new CL.Clipper(),o=[];c.AddPaths(toC(a),0,true);if(b)c.AddPaths(toC(b),0,true);c.Execute(1,o,b?1:0,1);return fromC(o)},cross=(a,b)=>bool(0,a,b),minus=(a,b)=>b.length?bool(2,a,b):a;
function offset(ps,d,round=true){if(!ps.length)return[];const c=new CL.ClipperOffset(3,.01*SC),o=[];c.AddPaths(toC(ps),round?1:2,4);c.Execute(o,d*SC);return tidy(fromC(o))}
/* drop points that lie within 0.015 mm of a straight line */
function tidy(ps,e=.015){return ps.map(p=>{if(p.length<8)return p;const keep=[];let i=0;while(i<p.length){keep.push(p[i]);let j=i+2;for(;j<=p.length&&j-i<40;j++){const a=p[i],b=p[j%p.length],dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1e-9;let ok=L>1e-6;for(let k=i+1;k<j&&ok;k++)if(Math.abs((p[k][0]-a[0])*dy-(p[k][1]-a[1])*dx)/L>e)ok=false;if(!ok)break}i=j-1}return keep.length>2?keep:p})}
const area1=p=>{let s=0;for(let i=0;i<p.length;i++){const a=p[i],b=p[(i+1)%p.length];s+=a[0]*b[1]-b[0]*a[1]}return s/2},area=ps=>ps.reduce((s,p)=>s+area1(p),0);
const circle=(r,n=120,x=0,y=0)=>Array.from({length:n},(_,i)=>[x+r*Math.cos(TAU*i/n),y+r*Math.sin(TAU*i/n)]);
const inside=(ps,x,y)=>{let k=false;for(const p of ps)for(let i=0,j=p.length-1;i<p.length;j=i++){const a=p[i],b=p[j];if(a[1]>y!==b[1]>y&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])k=!k}return k};
const dist=(ps,x,y)=>{let m=1e9;for(const p of ps)for(let i=0,j=p.length-1;i<p.length;j=i++){const a=p[j],b=p[i],dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy||1)));m=Math.min(m,Math.hypot(a[0]+t*dx-x,a[1]+t*dy-y))}return m};
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));

/* ---------- cut a mesh at height z ---------- */
function section(m,z){z+=1.37e-4;const {pos,idx}=m,segs=[],V=i=>[pos[3*i],pos[3*i+1],pos[3*i+2]];
  for(let t=0;t<idx.length;t+=3){const v=[V(idx[t]),V(idx[t+1]),V(idx[t+2])],q=[];for(let k=0;k<3;k++){let a=v[k],b=v[(k+1)%3];if((a[2]>z)===(b[2]>z))continue;if(a[2]>b[2])[a,b]=[b,a];const u=(z-a[2])/(b[2]-a[2]);q.push([a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1])])}if(q.length===2&&Math.hypot(q[0][0]-q[1][0],q[0][1]-q[1][1])>1e-7)segs.push(q)}
  const key=p=>Math.round(p[0]*500)+','+Math.round(p[1]*500),map=new Map(),add=(k,i)=>{if(!map.has(k))map.set(k,[]);map.get(k).push(i)};segs.forEach((s,i)=>{add(key(s[0]),i);add(key(s[1]),i)});
  const near=p=>{const kx=Math.round(p[0]*500),ky=Math.round(p[1]*500);for(let d=0;d<3;d++)for(let i=-d;i<=d;i++)for(let j=-d;j<=d;j++){const l=map.get((kx+i)+','+(ky+j));if(l)for(const k of l)if(!used[k])return k}return-1};
  const used=new Uint8Array(segs.length),out=[];for(let i=0;i<segs.length;i++){if(used[i])continue;used[i]=1;const L=[segs[i][0],segs[i][1]];for(let g=0;g<segs.length;g++){const e=L[L.length-1],k=near(e);if(k<0)break;used[k]=1;const s=segs[k],a=Math.hypot(s[0][0]-e[0],s[0][1]-e[1])<Math.hypot(s[1][0]-e[0],s[1][1]-e[1]);L.push(a?s[1]:s[0])}
    if(L.length>3&&Math.hypot(L[0][0]-L[L.length-1][0],L[0][1]-L[L.length-1][1])<.05)out.push(L)}
  return union(out)}

/* material on a circle of radius r: list of [start angle, end angle] */
function arcs(ps,r){const c=[];for(const p of ps)for(let i=0;i<p.length;i++){const a=p[i],b=p[(i+1)%p.length],dx=b[0]-a[0],dy=b[1]-a[1],A=dx*dx+dy*dy,B=a[0]*dx+a[1]*dy,C=a[0]*a[0]+a[1]*a[1]-r*r,q=B*B-A*C;if(q<=0||!A)continue;for(const s of[-1,1]){const t=(-B+s*Math.sqrt(q))/A;if(t>=0&&t<1)c.push(Math.atan2(a[1]+t*dy,a[0]+t*dx))}}
  c.sort((x,y)=>x-y);const o=[];for(let i=0;i<c.length;i++){const a=c[i],b=i+1<c.length?c[i+1]:c[0]+TAU,m=(a+b)/2;if(b-a>1e-6&&inside(ps,r*Math.cos(m),r*Math.sin(m)))o.push([a,b])}return o}

/* ---------- find and measure the stator ---------- */
const turnMesh=(m,f)=>{const pos=new Float64Array(m.pos.length);for(let i=0;i<pos.length;i+=3){const q=f(m.pos[i],m.pos[i+1],m.pos[i+2]);pos[i]=q[0];pos[i+1]=q[1];pos[i+2]=q[2]}return{pos,idx:m.idx}};
const boxOf=m=>{const b=[1e9,-1e9,1e9,-1e9,1e9,-1e9];for(let i=0;i<m.pos.length;i++){const k=i%3;b[2*k]=Math.min(b[2*k],m.pos[i]);b[2*k+1]=Math.max(b[2*k+1],m.pos[i])}return b};
const AXES=[(x,y,z)=>[x,y,z],(x,y,z)=>[y,z,x],(x,y,z)=>[z,x,y]];
function measure(m0){let m=m0,b=boxOf(m);const w=b[1]-b[0],dp=b[3]-b[2],h=b[5]-b[4];if(w<15||w>200||Math.abs(w-dp)>.06*w||h<4)return null;
  m=turnMesh(m,(x,y,z)=>[x-(b[0]+b[1])/2,y-(b[2]+b[3])/2,z-b[4]]);const s=section(m,h/2);if(s.length<2||inside(s,0,0))return null;
  let R=0;for(const p of s)for(const q of p)R=Math.max(R,Math.hypot(...q));
  const rs=Array.from({length:12},(_,i)=>R*(.85+i*.0115)),cn=rs.map(r=>arcs(s,r).length),Q=cn.slice().sort((a,b)=>cn.filter(v=>v===b).length-cn.filter(v=>v===a).length)[0];
  if(Q<3||Q>60)return{inner:s.some(p=>p.length>40)&&Q<3};
  const a0=arcs(s,R*.93).reduce((v,[a,e])=>{const c=(a+e)/2*Q;return[v[0]+Math.cos(c),v[1]+Math.sin(c)]},[0,0]),turn=-Math.atan2(a0[1],a0[0])/Q,C=Math.cos(turn),S=Math.sin(turn);
  m=turnMesh(m,(x,y,z)=>[x*C-y*S,x*S+y*C,z]);
  const lv=[.03,.15,.5,.85,.97].map(k=>section(m,k*h)),mid=lv[2];
  const gapAt=(p,r)=>{const A=arcs(p,r);if(A.length!==Q)return 0;let g=1e9;for(let i=0;i<Q;i++){const n=i+1<Q?A[i+1][0]:A[0][0]+TAU;g=Math.min(g,(n-A[i][1])*r)}return g},widthAt=(p,r)=>{const A=arcs(p,r);return A.length===Q?Math.max(...A.map(([a,e])=>(e-a)*r)):1e9};
  let rootR=R;for(let r=R*.93;r>R*.2;r-=.05){if(!lv.every(p=>gapAt(p,r)>.8))break;rootR=r}
  if(rootR>R-3)return null;
  const gap=Math.min(...[.93,.95,.97,.985].flatMap(k=>lv.map(p=>gapAt(p,R*k)||1e9)));let tipIn=R;for(let r=R*.985;r>rootR;r-=.05){tipIn=r;if(gapAt(mid,r)>gap*1.35)break}if(tipIn-rootR<.4*(R-rootR))tipIn=R;
  const nk=[];for(let r=rootR+.12*(tipIn-rootR);r<tipIn-.1*(tipIn-rootR);r+=.2)nk.push([r,Math.max(...lv.map(p=>widthAt(p,r)))]);const neck=Math.max(...nk.map(v=>v[1]));
  const bores=lv.map(p=>p.filter(l=>inside([l],0,0)).sort((a,b)=>Math.abs(area1(a))-Math.abs(area1(b)))[0]);if(bores.some(l=>!l))return null;let bore=[bores[0]];for(const l of bores.slice(1))bore=cross(union(bore),union([l]));
  const br=bore.flat().map(q=>Math.hypot(...q)),v=section(m,.03*h);let over=0,p=v;for(let z=1;z<h;z+=1){const n=section(m,z);over=Math.max(over,area(minus(n,offset(p,1.05))));p=n}
  let vol=0;for(let i=0;i<20;i++)vol+=area(section(m,h*(i+.5)/20))*h/20;
  const skew=Math.max(...lv.map(q=>{const t=arcs(q,(rootR+tipIn)/2).reduce((v,[a,e])=>{const c=(a+e)/2*Q;return[v[0]+Math.cos(c),v[1]+Math.sin(c)]},[0,0]);return Math.abs(Math.atan2(t[1],t[0]))/Q}))*R;
  return{mesh:m,R,h,Q,rootR,gap,tipIn,tips:tipIn<R,neck,bore,boreMin:Math.min(...br),boreMax:Math.max(...br),keyed:Math.max(...br)-Math.min(...br)>.4,overhang:over,volume:vol,skew,profile:mid}}
function findStator(meshes){let best=null,inner=false;for(const m of meshes)for(const f of AXES){const r=measure(turnMesh(m,f));if(r?.inner)inner=true;if(r?.Q&&(!best||r.volume*r.Q>best.volume*best.Q))best=r}
  if(!best)throw Error(inner?'The teeth point inwards. Only stators with teeth pointing outwards can be wound here.':'No stator found. The file needs one ring-shaped body with teeth pointing outwards.');best.bodies=meshes.length;return best}

/* ---------- three-phase winding order ---------- */
/* layers 2: a coil on every tooth. layers 1: a coil on every second tooth, so each slot holds one coil side only. */
function layout(Q0,poles,layers=2){const skip=layers===1?2:1,Q=Q0/skip;if(Q%3)return null;let best=null;const p=poles/2,kp=Math.abs(Math.sin(Math.PI*p/Q0));if(kp<1e-8)return null;
  for(let n=0;n<120;n++){const off=n*Math.PI/360,c=[],s=[[0,0,0],[0,0,0],[0,0,0]];for(let i=0;i<Q;i++){const a=TAU*p*i/Q,k=((Math.round((a-off)/(Math.PI/3))%6)+6)%6,ph=[0,2,1,0,2,1][k],g=k%2?-1:1;c.push([ph,g]);s[ph][0]+=g*Math.cos(a);s[ph][1]+=g*Math.sin(a);s[ph][2]++}
    const m=s.map(v=>Math.hypot(v[0],v[1])),an=s.map(v=>Math.atan2(v[1],v[0])),w=a=>Math.abs(wrap(a));if(s.every(v=>v[2]===Q/3)&&Math.min(...m)>1e-8&&Math.max(...m)-Math.min(...m)<1e-7&&w(an[1]-an[0]-TAU/3)<1e-7&&w(an[2]-an[0]+TAU/3)<1e-7&&(!best||m[0]>best.m+1e-9))best={m:m[0],kw:kp*m[0]/(Q/3),c}}
  if(best&&skip===2)best.c=best.c.flatMap(v=>[v,null]);return best}
const poleChoices=(Q,layers=2)=>{const o=[];for(let p=2;p<=2*Q;p+=2){const l=layout(Q,p,layers);if(l&&l.kw>.8)o.push([p,l.kw])}return o};

/* ---------- plan: turns, tower, wire path ---------- */
function plan(S,o){const M=MACHINE,{R,h,Q}=S,bad=[],tight=[],add=(k,t)=>k===2?bad.push(t):k&&tight.push(t),pitch=TAU/Q,d=o.wire*1.06+.03,st=d*1.05,nd=o.needle,sides=o.layers===1?1:2,r0=S.rootR+.15,r1=S.tipIn-.15,n=Math.max(0,Math.floor((r1-r0)/st)),slot=r=>TAU*r/Q-S.neck,spots=[];
  for(let k=0;k<40;k++){const row=[];for(let j=0;j<n;j++){const x=r0+(j+.5)*st;if(slot(x)-sides*(k+1)*d>=nd+.4)row.push({x,k})}if(!row.length)break;if(k%2)row.reverse();spots.push(...row)}
  // the last layer, when it runs inwards, lies next to the root: the wire then leaves the coil close to the root and out of the way of the next needle
  let used=spots.slice(0,o.turns);{const k=used.length?used[used.length-1].k:0,row=spots.filter(t=>t.k===k),m=used.filter(t=>t.k===k).length;if(k%2)used=[...used.slice(0,-m),...row.slice(-m)];
    // the last layer would run outwards: every second place on the way out, the others on the way back, so the wire leaves next to the root here too
    else if(m>2){const r=row.slice(0,m);used=[...used.slice(0,-m),...r.filter((_,j)=>j%2),...r.filter((_,j)=>j%2===0).reverse()]}}
  const build=(used.length?Math.max(...used.map(t=>t.k))+1:0)*d,lay=layout(Q,o.poles,o.layers||2),coils=lay?lay.c:Array.from({length:Q},(_,i)=>[i*3/Q|0,1]);let seq=[];
  /* Order of the teeth in a phase. A coil wound one way must be left towards one side only: then its wire is bent around the tooth and stays there.
     Left towards the other side, the last half turn opens and the wire hangs across the slot. So the program first winds all coils of one direction
     while it goes around one way, turns at an extra peg, and winds the others on the way back. The needle head also never circles far. */
  const sequence=order=>{const seq=[];let lo0=0,hi0=0;order.forEach((ph,o)=>{const all=coils.map((c,i)=>i).filter(i=>coils[i]&&coils[i][0]===ph),grp=g=>all.filter(i=>coils[i][1]===g);let best=null;
    const walk=(l,k,dir)=>{const t=l.map(i=>i*pitch),o=[];let a=t[k];for(let m=0;m<l.length;m++){const n=((k+dir*m)%l.length+l.length)%l.length;if(m){let e=wrap(t[n]-a);if(e*dir<=1e-9)e+=dir*TAU;a+=e}o.push([l[n],a])}return o};
    for(const g of[1,-1]){const A=grp(g),B=grp(-g);if(!A.length)continue;for(let k=0;k<A.length;k++){const wa=walk(A,k,-g);for(let m=0;m<Math.max(1,B.length);m++){const wb=B.length?walk(B,m,g):[],e=wa[wa.length-1][1],sh=wb.length?Math.round((e-wb[0][1])/TAU):0;
          for(const v of wb.length?[sh-1,sh,sh+1]:[0])for(const u of[-1,0,1]){const w=[...wa,...wb.map(([i,a])=>[i,a+v*TAU])].map(([i,a])=>[i,a+u*TAU]),x=w.map(q=>q[1]),l=Math.min(lo0,...x),h=Math.max(hi0,...x);let c=(h-l)*4+Math.max(...x)-Math.min(...x);for(let z=1;z<x.length;z++)c+=.2*Math.abs(x[z]-x[z-1]);if(!best||c<best.c-1e-9)best={c,w,l,h,back:wb.length?wa.length:-1}}}}}
    lo0=best.l;hi0=best.h;best.w.forEach(([i,a],j)=>seq.push({i,ph,o,j,n:all.length,a,g:coils[i][1],back:j===best.back}))});return seq};
  // tower: foot, cone, three steps for the wires between teeth, core that fits the bore, snap nose
  const over=build+nd/2+1,fit=o.fit??.2,rTop=S.rootR-1.2,step=Math.min(.5,(rTop-S.boreMax-1)/2),dz=1.7,groove=.7,first=build+1.75+d/2,zt=19,base=1.4,H=Math.ceil((zt+2+first+3*dz)*5)/5,link=k=>H-first-k*dz,stepR=k=>rTop-Math.max(0,2-k)*step,coneTop=link(3)-1.2 /* groove 3, the lowest, is for the first wire end alone */,coneR=rTop+7,re=Math.max(R-1,coneR-2),rw=re-4,zw=zt-3,foot=Math.max(coneR+6,40);
  // nose wall: thin for flat stators, thick for tall ones, so that snapping on takes about 22 N. Its slits start a little above the ring below, which makes the tower stronger. The lead-in is gentle (10 degrees), the back of the lip is steep (45), so pulling off takes about 3.6 times more
  const SNAP=2500*TAU*S.boreMin/4*.2*(.18+.3),rise=Math.min(2.4,h*.12),spring=h-rise,wall=Math.max(1.25,Math.min(5,S.boreMin-5,spring*Math.cbrt(22/SNAP)));
  const low0=zw-4.6-2.4,T={H,low:low0,base,zt,re,rw,zw,foot,coneTop,coneR,rTop,step,link,stepR,linkR:k=>stepR(k)-groove+d/2,fit,wall,lip:.2,nose:8,top:H+h+.55+.8+8,pegR:2,loop:4.6};
  // six pegs: start and end of each phase, spread so that the needle can circle each one
  const pp=pitch/Math.max(1,Math.round(pitch/.2618)),np=Math.round(TAU/pp); // peg places, about 15 degrees apart
  const space=Math.ceil(2*Math.asin(Math.min(1,(T.loop+T.pegR+nd/2+.6)/2/rw))/pp+.001),nfar=2*Math.asin(Math.min(1,(T.loop+4+nd/2+1.4)/2/rw));
  const setPegs=()=>{const taken=[],peg=(want,dir,after=null)=>{let s0=Math.round(want/pp-.5);if(after!=null){const a0=after/pp-.5+dir*space,b=a0+Math.round((s0-a0)/np)*np;if((b-s0)*dir>0&&(b-s0)*dir<np/3)s0=Math.round(b)}for(const near of[1,0])for(let k=0;k<(near?np/3:np);k++)for(const g of near?[dir*k]:k?[k,-k]:[0]){const s=s0+g;if(taken.every(t=>{const v=Math.abs(((s-t)%np+np)%np);return Math.min(v,np-v)>=space})){taken.push(s);return(s+.5)*pp}}return null};
  for(const q of seq)q.slot=q.a-q.g*pitch/2;const wide=PEG*Math.PI/180,last={};let keep=[];for(const q of seq)for(const [k,want,dir] of[...(q.j?[]:[['pegIn',q.slot+q.g*(pitch+wide),q.g]]),...(q.j===q.n-1?[['pegOut',q.slot-q.g*wide,-q.g]]:[])]){q[k]=peg(want,dir,last[dir]);if(q[k]!=null)last[dir]=q[k];if(!last.n&&q[k]!=null){last.n=1;const c=q[k]-q.g*Math.ceil(nfar/pp)*pp;for(let e=0;e<np;e++)if(Math.abs(wrap((e+.5)*pp-c))<nfar&&e!==((taken[0]%np)+np)%np)keep.push(e)}}const ends=taken.length;
  // extra pegs where a phase turns back, if there is room
  if(np>=18)taken.push(...keep);else keep=[]; // keep the place next to the first peg free for the notch
  seq.forEach((q,k)=>{if(q.back){const e=seq[k-1],far=q.g>0?Math.max(e.slot,q.slot+pitch):Math.min(e.slot,q.slot-pitch),t=peg(far+q.g*wide,q.g);if(t!=null&&(wrap(t-far)*q.g>=TURN))q.pegTurn=t;else if(t!=null)taken.pop()}});T.ends=ends;T.turns=seq.filter(q=>q.pegTurn!=null).length;
  seq.forEach((q,k)=>{if(q.j||!k)return;const e=seq[k-1];q.from=e.pegOut==null?null:e.slot+wrap(e.pegOut-e.slot);q.direct=q.from!=null&&(q.from-q.slot)*q.g>=wide});
  T.pegs=seq.flatMap((q,k)=>[k&&!q.direct?q.pegIn:null,q.pegOut,q.pegTurn]).filter(v=>v!=null);
    // The wire between two phases is not cut. It lies across the tower, so no peg that is still to be used may lie under it
    let under=0;seq.forEach((q,k)=>{if(q.j||!k)return;const e=seq[k-1];if(e.pegOut==null||q.pegIn==null){under+=9;return}const a=e.slot+wrap(e.pegOut-e.slot),b=q.slot+wrap(q.pegIn-q.slot),lo=Math.min(a,b)+.02,hi=Math.max(a,b)-.02;
      for(const n of seq)if(n.o>=q.o)for(const p of[n.o>q.o?n.pegIn:null,n.pegOut,n.pegTurn])if(p!=null)for(let t=-4;t<=4;t++){const x=p+t*TAU;if(x>lo&&x<hi)under++}});
    seq.forEach((q,k)=>{if(!q.j&&k&&!((d=>d>=wide)((seq[k-1].slot+wrap((seq[k-1].pegOut??9e9)-seq[k-1].slot)-q.slot)*q.g)))under+=.5});
    return under};
  // six orders of the phases are possible: take the first one in which no wire lies across a peg that is still needed
  {const L=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]].map((order,n)=>{seq=sequence(order);return{order,n,under:setPegs()}}).sort((x,y)=>x.under-y.under||x.n-y.n),best=L[o.order||0];seq=sequence(best.order);T.order=best.order.map(k=>'ABC'[k]).join(' ');T.under=setPegs()}
  // notch that grips the wire end: a small wall on the foot with a slit that gets narrower downwards
  T.rn=foot-2;T.nz=low0+5;T.notch=null;if(T.pegs.length&&seq[0].pegIn!=null)for(let k=0;k<np&&T.notch===null;k++){const a=(Math.round((seq[0].slot/pp-.5)*seq[0].g+START/pp)+k)*pp*seq[0].g+.5*pp;const rn=foot-2,rl0=rTop+nd/2+.75,sweep=Math.max(0,Math.acos(Math.min(1,rl0/rn))-Math.acos(Math.min(1,rl0/rw)))+(T.loop+nd/2+d+.8)/rw;if(T.pegs.every(p=>{const u=wrap(a-p)*seq[0].g;return u<0?-u>=nfar:u>=Math.max(nfar,sweep)})){T.notch=a;break}}
  const core=offset(S.bore,-fit),ribs=S.keyed?[]:[0,1,2].map(i=>circle(1.2,24,(S.boreMin-1.12)*Math.cos(TAU*i/3+.5),(S.boreMin-1.12)*Math.sin(TAU*i/3+.5))),slits=[0,1].map(i=>{const a=i*Math.PI/2+Math.PI/4,c=Math.cos(a),s=Math.sin(a),L=S.boreMax+3,q=1;return[[L*c-q*s,L*s+q*c],[-L*c-q*s,-L*s+q*c],[-L*c+q*s,-L*s-q*c],[L*c+q*s,L*s-q*c]]});
  const lowR=z=>z<base?foot:z<coneTop?coneR+(rTop-coneR)*(z-base)/(coneTop-base):(z<link(2)+dz/2?stepR(2):z<link(1)+dz/2?stepR(1):stepR(0))-Math.max(0,groove-Math.min(...[0,1,2,3].map(k=>Math.abs(z-link(k))))*1.1);T.lowR=lowR; // V grooves: a wire cannot slide up or down
  const hole=z=>z<H?null:offset(core,-T.wall);
  T.notchAt=z=>{const c=Math.cos(T.notch),s=Math.sin(T.notch),v=z<T.low?0:d*.35+(z-T.low)*.16,W=(a,b)=>[[T.rn-.95,a],[T.rn+.95,a],[T.rn+.95,b],[T.rn-.95,b]].map(([x,y])=>[x*c-y*s,x*s+y*c]);return v?[W(v,4),W(-4,-v)]:[W(-4,4)]};
  T.section=z=>{if(z<0||z>=T.top)return[];if(z<H){let p=[circle(lowR(z))];if(z>=base&&z<zt){const x=re-(zt-z),wy=Math.max(1,2-Math.max(0,z-zt+1.2,zw-1.6-z)); // the corners of a peg are cut at 45 degrees, so that the needle passes with more room
        if(x+2.9>lowR(z))p=union(p,T.pegs.map(a=>{const c=Math.cos(a),s=Math.sin(a);return circle(1,32).map(([u,v])=>{const X=x+u*2.83,Y=v*wy;return[X*c-Y*s,X*s+Y*c]})}))}
      if(z>=base&&z<T.nz&&T.notch!==null)p=union(p,T.notchAt(z));return p}
    const t=z-H-h-.2;let g=-fit;if(t>0)g=t<.35?-fit+t:t<1.15?T.lip:t<3.9?T.lip-(t-1.15)*.18:T.lip-.495-(t-3.9)*.5;let p=offset(S.bore,g);if(ribs.length&&t<0)p=union(p,ribs);p=minus(p,offset(S.bore,Math.min(g,-fit)-T.wall));return z>H+.6+rise?minus(p,union(slits)):p};
  const push=SNAP*(wall/spring)**3;T.push=push;T.hold=push*3.6;
  // checks
  const side=(S.gap-nd)/2,mpa=6*o.pull*(R-S.rootR)/(h*S.neck**2),reach=M.reach,spotX=M.tower[0]+foot+R+M.headRadius;
  add(!lay?2:0,Q%3?`${Q} teeth cannot make a three-phase winding`:`${Q} teeth and ${o.poles} poles give no balanced winding`);
  add(side<.15?2:side<.4?1:0,`Needle has only ${side.toFixed(2)} mm on each side of the slot opening`);
  add(o.turns>spots.length?2:o.turns>.7*spots.length?1:0,spots.length?`${o.turns} turns wanted, about ${spots.length} is the limit`:'No room for the needle between the teeth');
  add(step<.15?2:0,`The ring behind the teeth is too thin for the tower (${(S.rootR-S.boreMax).toFixed(1)} mm)`);add(S.boreMin<8?2:0,'The centre hole is too small for the tower');add(T.ends<6?2:0,'No room for six wire pegs');add(T.ends===6&&T.notch===null?2:0,'No room for the notch that holds the wire end');
  add(T.low+M.beam+M.needleBody.drop<T.top+3||h+5>M.beam?2:0,`The stator is too tall: the gantry beam would hit it (${h.toFixed(0)} mm)`);
  add(R+6+reach>M.maxTurnRadius||spotX+R>M.maxX?2:0,`The stator is too large for the ${M.bed[0]} mm bed`);add(R-S.rootR+M.needleBody.gap+M.needleBody.length+3.9>reach?2:0,'The teeth are too long for this needle arm. Fit a longer arm and change reach in machine.js');add(o.pull<4?2:0,'The wire pull is too low: below 4 N the wire hangs loose and the needle meets it');add(S.skew>.3?2:0,'The teeth are skewed; only straight teeth can be wound');add(S.overhang>3?1:0,'The stator has overhangs and may need support');
  const grip=T.grip=scoopFit(S,T,spotX-M.tower[0]);for(const t of grip.bad)bad.push(t);
  add(mpa>8?2:mpa>4?1:0,`Wire pull puts ${mpa.toFixed(1)} MPa on a tooth; 8 is the assumed limit`);add(!S.tips?1:0,'The teeth have no tips, so wire can slip off the open end');add(!S.keyed?1:0,'Round hole: three small ribs on the tower stop the stator from turning');add(push>60?2:push<8?1:0,push>60?`Snapping the stator on would take ${push.toFixed(0)} N`:'The tower holds this stator only lightly');
  const D={S,o,M,R,h,Q,pitch,d,nd,used,max:spots.length,build,over,lay,coils,seq,tower:T,reach,spot:[spotX,M.tower[1]],bad,tight,lo:H-over,hi:H+h+over};
  D.path=wirePath(D);D.wire=wireLength(D);D.join=o.join||'star';
  D.leads=seq.flatMap(q=>[[q===seq[0]?T.notch:q.direct?q.from:q.pegIn,1],[q.pegOut,2]].filter(v=>v[0]!=null).map(([a,e])=>({name:'ABC'[q.ph]+e,tooth:q.i+1,peg:((Math.round(a*180/Math.PI)%360)+360)%360})));
  D.strength=strength(D);const st1=D.strength;add(st1.tower<4?2:0,'The tower is too weak');add(st1.bed<4?2:0,'The tower could come off the bed');return D}

/* How strong is the tower? peak: largest wire pull in N, limited by the slipping tensioner. Results are safety factors, and the bend at the top in mm.
   PLA: 25 MPa across the layers, 2500 MPa stiffness (assumed). Bed: 0.05 MPa grip after cooling on a cold-grip sheet (assumed, test it). */
function strength(D,peak=MACHINE.wire?.peak||8){const T=D.tower,arm=T.H+D.h-T.base,r=T.stepR(2)-.7,t=MACHINE.prusa.tower.perimeters*MACHINE.line,ri=Math.max(0,r-t),W=Math.PI*(r**4-ri**4)/4/r,neck=peak*(D.h+T.H-T.link(2))/W,core=Math.PI*((D.S.boreMin-D.tower.fit)**4-Math.max(0,D.S.boreMin-T.fit-T.wall)**4)/4,top=peak*D.h/(core/(D.S.boreMin-T.fit)),
  I=Math.PI*(r**4-ri**4)/4,bend=peak*arm**3/(3*2500*I)+peak*D.h**3/(3*2500*core),bed=peak*arm/(Math.PI*T.foot**3/4);return{tower:25/Math.max(neck,top),mpa:Math.max(neck,top),bend,bed:.05/bed,bedMpa:bed,hold:T.hold/peak}}

const TURN=40*Math.PI/180; // a peg closer than this to its tooth: the wire would come up under the tooth, across the needle's way. Then no extra peg is used
const START=TAU/2; // the first wire lies at least half a turn around the tower before the first tooth
const PEG=65,FAN=0; // degrees from a peg to its first or last tooth; the wire then lies in its groove. FAN: small overlap allowed at the groove, rad
const LAG=.7; // the tip stays this far outside the turn it lays, so the wire has room to bend
/* Does the scoop fit this stator? The fingers press on three teeth, 120 degrees apart. A three-phase stator always has teeth there. */
function scoopFit(S,T,away){const c=MACHINE.scoop,bad=[],need=(ok,t)=>{if(!ok)bad.push('Scoop: '+t)},{R,h}=S,reach=[];
  for(let i=0;i<3;i++){const a=TAU*i/3;let lo=1e9,hi=0;for(const z of[h-1,h-c.pad/2,h-c.pad+.5]){const ps=section(S.mesh,Math.max(.05,z));let m=0;for(const p of ps)for(let k=0;k<p.length;k++){const q=p[k],n=p[(k+1)%p.length];for(let u=0;u<1;u+=.25){const x=q[0]+(n[0]-q[0])*u,y=q[1]+(n[1]-q[1])*u,X=x*Math.cos(a)+y*Math.sin(a),Y=-x*Math.sin(a)+y*Math.cos(a);if(Math.abs(Y)<c.width/2)m=Math.max(m,X)}}lo=Math.min(lo,m);hi=Math.max(hi,m)}reach.push(hi);need(hi-lo<.6,'the outer face is not straight near the top')}
  need(2*R>=c.min&&2*R+2*c.open<=c.max,`fits ${c.min} to ${c.max-2*c.open} mm, this stator is ${(2*R).toFixed(0)} mm`);need(h>=c.pad+2,`needs at least ${c.pad+2} mm of height`);need(Math.max(...reach)-Math.min(...reach)<.4,'the three gripped teeth are not equally long');
  const top=section(S.mesh,h-.4);need([0,1,2].every(i=>{const a=TAU*i/3,x=R-c.ledge/2;return inside(top,x*Math.cos(a),x*Math.sin(a))}),'no flat tooth top under a finger');
  need(R-c.ledge>S.boreMax+T.lip+1,'the finger ledge would touch the nose of the tower');need(T.top-T.H-h+3<c.clear&&T.top-h+3<c.clear,'the tower is too tall for its fingers');
  need([0,1,2].every(i=>{const a=TAU*i/3,x=R+c.open+c.thick;return Math.hypot(away+x*Math.cos(a),x*Math.sin(a))>T.foot+3}),'an open finger would touch the tower');
  return{bad,gap:2*Math.max(...reach),stress:T.push/3*6*(R-S.rootR)/(S.neck*h*h)}}

/* Needle tip path around the tower axis: {r, a, z, q: coil index, k: turn, kind}. Everything starts and ends below the stator. */
function wirePath(D){const P=[],T=D.tower,{pitch,lo,hi}=D,out=Math.max(D.R+4,T.rn+4),go=(r,a,z,x)=>P.push({r,a,z,...x}),low=T.low,zj=T.nz+D.nd/2+2; // zj: from one phase to the next the needle passes above the notch block, otherwise the wire stays hooked around it
  const circlePeg=(a,q)=>{for(let i=0;i<=48;i++){const t=TAU*i/16;go(T.rw+1, // the loops lie 1 mm further out than the wire that comes in, and high enough to pass over the loops that already lie on the peg
    a+T.loop*Math.sin(t)/T.rw,T.zw-(T.loop+.7)*Math.cos(t),{q,kind:'peg'})}};
  // along a groove. Where a wire of an earlier phase comes down to its peg, the needle goes around the outside of it
  // Along a groove. A wire of an earlier phase that runs down to its peg stands in the way: there the needle goes around the outside of it
  const leads=[],rl=T.rTop+D.nd/2+.75,rOut=T.rw+1,fan=Math.acos(Math.min(1,T.linkR(0)/T.rw))-FAN,xEnd=D.used.length?D.used[D.used.length-1].x+LAG:D.S.rootR+1,travel=(a0,a1,lk,X,ph,from,to)=>{const s=Math.sign(a1-a0)||1,w=(D.nd/2+D.d+1.2)/rl,iv=[];
    for(const l of leads)if(l.ph<=ph)for(let k=-3;k<=3;k++){const c=l.a+k*TAU,c0=c-l.s*(T.loop+.4)/T.rw,x=Math.min(c0,c+l.s*fan)-w,y=Math.max(c0,c+l.s*fan)+w,u=s>0?x:y,v=s>0?y:x;if((v-a0)*s>0&&(u-a1)*s<0)iv.push([(u-a0)*s<0?a0:u,(v-a1)*s>0?a1:v])}
    iv.sort((x,y)=>(x[0]-y[0])*s);let p=a0;const m=[];for(const i of iv){const l=m[m.length-1];if(l&&(i[0]-l[1])*s<=w){if((i[1]-l[1])*s>0)l[1]=i[1]}else m.push(i)}
    const eq=(x,y)=>Math.abs(x-y)<1e-9,in0=m.length&&eq(m[0][0],a0),in1=m.length&&eq(m[m.length-1][1],a1);
    if(from&&in0)go(rOut,a0,lo,X);else{if(from)go(xEnd,a0,lk,X);if(!in0)go(rl,a0,lk,X)}
    for(const [u,v] of m){if(!eq(u,a0))go(rl,u,lk,X);go(rOut,u,lk,X);go(rOut,v,lk,X);if(!eq(v,a1))go(rl,v,lk,X)}
    if(in1){if(to)go(rOut,a1,lo,X)}else go(rl,a1,lk,X)};
  const rt=u=>Math.min(u.x+LAG,Math.max(D.S.tipIn-.45,D.S.rootR+1)); // not onto the lip of the tooth
  D.seq.forEach((c,qi)=>{const X={q:qi},L={...X,kind:'link'},near=a=>c.slot+wrap(a-c.slot),lk=T.link(c.o),off=(T.loop+.4)/T.rw,prev=D.seq[qi-1];
    // The first wire end sits in the notch. From there the wire goes up into the groove and more than once around the tower: that friction holds it.
    // No loops around a peg here: the wire would come from outside and the needle would have to pass through it at every loop
    if(!qi){let a=T.notch;while((a-c.slot)*c.g<START)a+=c.g*TAU;while((a-c.slot)*c.g>=START+TAU)a-=c.g*TAU;const r=T.rn+4;go(r,a,T.nz+4,{...X,kind:'start'});go(r,a,low,{...X,kind:'start'});go(r+3,a,low,{...X,kind:'start'});const l3=T.link(3);go(r+3,a,l3,{...X,kind:'jump'});go(rl,a,l3,L);travel(a,c.slot,l3,L,c.o,0,1);T.start=(a-c.slot)*c.g}
    else if(c.direct){const b=c.from-c.g*off;go(T.rw+1,b,low,{...X,kind:'peg'});go(T.rw+1,b,lk,L);travel(b,c.slot,lk,L,c.o,0,1);leads.push({a:b,s:Math.sign(c.slot-b),ph:c.o})}
    // hook: the needle passes under the peg, goes up behind it and comes back above it. No full loop: the wire arrives from outside, and the needle would have to pass through it
    else if(!c.j){const a=c.slot+c.g*Math.abs(wrap(c.pegIn-c.slot)),b=a-c.g*off,e=a+c.g*off;go(out,c.from,low,{...X,kind:'jump'});go(out,c.from,zj,{...X,kind:'jump'});go(out,b,zj,{...X,kind:'jump'});go(out,b,low,{...X,kind:'jump'});go(T.rw,b,low,{...X,kind:'peg'});go(T.rw,e,low,{...X,kind:'peg'});go(T.rw,e,lk,L);travel(e,c.slot,lk,L,c.o,0,1);leads.push({a:e,s:-c.g,ph:c.o})}
    else if(c.pegTurn!=null){const a=near(c.pegTurn),b=a+(prev.slot>=a?1:-1)*off,e=a+(c.slot>=a?1:-1)*off;travel(prev.slot,b,lk,L,c.o,1,0);go(T.rw,b,lk,L);go(T.rw,b,low,{...X,kind:'peg'});go(T.rw,a,low,{...X,kind:'peg'});circlePeg(a,qi);go(T.rw+1,e,low,{...X,kind:'peg'});go(T.rw+1,e,lk,L);travel(e,c.slot,lk,L,c.o,0,1);leads.push({a:b,s:Math.sign(prev.slot-b),ph:c.o},{a:e,s:Math.sign(c.slot-e),ph:c.o})}
    else travel(prev.slot,c.slot,lk,L,c.o,1,1);
    D.used.forEach((u,k)=>{const Y={q:qi,k,kind:'coil'},a=c.slot,b=c.slot+c.g*pitch;go(rt(u),a,lo,Y);go(rt(u),a,hi,Y);for(let i=1;i<=6;i++)go(rt(u),a+(b-a)*i/6,hi,Y);go(rt(u),b,lo,Y);for(let i=1;i<=6;i++)go(rt(u),b+(a-b)*i/6,lo,Y)});
    if(c.pegOut!=null){const a=near(c.pegOut),b=a+(c.slot>=a?1:-1)*off;travel(c.slot,b,lk,L,c.o,1,0);go(T.rw,b,lk,L);go(T.rw,b,low,{...X,kind:'peg'});go(T.rw,a,low,{...X,kind:'peg'});circlePeg(a,qi);if(qi===D.seq.length-1)go(out,a,low,{...X,kind:'jump'});leads.push({a:b,s:Math.sign(c.slot-b),ph:c.o})}});
  // long turns become short steps, so that the needle follows a circle; time is added on the way
  const F=[];let t=0;for(const p of P){const o=F[F.length-1];if(o){const n=Math.max(1,Math.ceil(Math.abs(p.a-o.a)/.09));for(let i=1;i<=n;i++){const u=i/n,q={...p,r:o.r+(p.r-o.r)*u,a:o.a+(p.a-o.a)*u,z:o.z+(p.z-o.z)*u},l=F[F.length-1],dxy=Math.hypot((q.r+D.reach)*Math.cos(q.a)-(l.r+D.reach)*Math.cos(l.a),(q.r+D.reach)*Math.sin(q.a)-(l.r+D.reach)*Math.sin(l.a));t+=Math.max(dxy/D.M.xySpeed,Math.abs(q.z-l.z)/D.M.zSpeed)+.03;q.t=t;F.push(q)}}else F.push({...p,t:0})}return F}
const wireLength=D=>D.used.reduce((s,u)=>s+2*(D.h+D.S.neck+(4*u.k+2)*D.d),0)*D.seq.length/1000+D.seq.length*.05;

/* Independent look at the finished path: needle and holder against the stator, the tower, and coils already wound */
function clearance(D,every=1,err=null){const ec=err?Math.cos(err.turn||0):1,es=err?Math.sin(err.turn||0):0,moved=(x,y)=>err?[(x-err.x)*ec+(y-err.y)*es,-(x-err.x)*es+(y-err.y)*ec]:[x,y];const {S,tower:T,path:P,nd}=D,H=T.H,B=D.M.needleBody,sec=Array.from({length:41},(_,i)=>section(S.mesh,Math.min(D.h*.995,Math.max(.01,D.h*i/40)))),ts=new Map(),tow=z=>{const k=Math.round(z*5);if(!ts.has(k))ts.set(k,T.section(k/5+.01));return ts.get(k)};
  const res={iron:9,tower:9,coil:9,holder:99,turns:[],at:{}},low=(k,v,p)=>{if(v<res[k]){res[k]=v;res.at[k]=`${p.kind} coil ${p.q} r ${p.r.toFixed(1)} z ${p.z.toFixed(1)}`}},len=D.R-S.rootR+B.gap,cnt={};
  const hit=(ps,x,y)=>{const e=dist(ps,x,y);return inside(ps,x,y)?-e:e};
  for(let i=0;i<P.length;i+=every){const p=P[i],o=P[Math.max(0,i-1)],n=Math.max(1,Math.ceil(Math.abs(p.z-o.z)/2));for(let j=1;j<=n;j++){const z=o.z+(p.z-o.z)*j/n,a=o.a+(p.a-o.a)*j/n,r=o.r+(p.r-o.r)*j/n,c=Math.cos(a),s=Math.sin(a);
      for(let l=0;l<=len;l+=1.2)for(const [v,w] of[[-nd/2,0],[nd/2,0],[0,-nd/2],[0,nd/2],[.53,.53],[.53,-.53],[-.53,.53],[-.53,-.53]].map((e,i)=>i<4?e:[e[0]*nd/1.5,e[1]*nd/1.5])){const x=(r+l)*c-v*s,y=(r+l)*s+v*c,rr=r+l,zz=z+w;
        if(rr<D.R+1&&zz>H-1.5&&zz<H+D.h+1.5){const zc=Math.max(H,Math.min(H+D.h,zz)),dv=Math.abs(zz-zc),e=hit(sec[Math.round((zc-H)/D.h*40)],...moved(x,y));low('iron',dv>0?Math.hypot(Math.max(e,0),dv):e,p)}
        if(zz<H+.5&&(w||l<.1||rr<T.foot))low('tower',hit(tow(zz),x,y),p);
        if(rr>S.rootR&&rr<S.tipIn)for(let k=0;k<(p.q||0);k++){const ta=D.seq[k].i*D.pitch,u=wrap(a-ta);if(Math.abs(u)>D.pitch*1.1)continue;const tx=Math.abs(rr*Math.sin(u))-(S.neck/2+D.build),tz=zz<H?H-D.build-zz:zz>H+D.h?zz-H-D.h-D.build:-1,e=Math.hypot(Math.max(0,tx),Math.max(0,tz));low('coil',tx<0&&tz<0?-1:e,p)}}
      for(let l=len;l<len+B.length;l+=3)for(const w of[-B.half,B.half])for(const v of[-6,0,6]){const x=(r+l)*c-v*s,y=(r+l)*s+v*c,zz=z+w;let e=zz-0;if(zz<H+1&&zz>0)e=Math.min(e,hit(tow(zz),x,y));if(zz>H&&zz<H+D.h)e=Math.min(e,Math.hypot(x,y)-D.R);low('holder',e,p)}}
}
  for(let i=1;i<P.length;i++){const p=P[i],o=P[i-1];if(p.kind==='coil'&&o.kind==='coil'&&o.q===p.q){const m=D.S.rootR+3,A=D.seq[p.q].i*D.pitch,f=q=>Math.atan2(q.z-H-D.h/2,m*wrap(q.a-A));cnt[p.q]=(cnt[p.q]||0)+wrap(f(p)-f(o))}}
  res.turns=Object.entries(cnt).map(([q,v])=>v/TAU*-D.seq[q].g);return res}

/* ---------- slicer: closed loops first, then straight lines ---------- */
function lines(ps,gap,ang){const c=Math.cos(ang),s=Math.sin(ang),R=ps.map(p=>p.map(([x,y])=>[x*c+y*s,-x*s+y*c]));let lo=1e9,hi=-1e9;for(const p of R)for(const q of p){lo=Math.min(lo,q[1]);hi=Math.max(hi,q[1])}
  const o=[];let f=0;for(let y=(Math.floor(lo/gap)+.5)*gap;y<hi;y+=gap){const x=[];for(const p of R)for(let i=0,j=p.length-1;i<p.length;j=i++){const a=p[i],b=p[j];if(a[1]>y!==b[1]>y)x.push((b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])}x.sort((a,b)=>a-b);const row=[];for(let i=0;i+1<x.length;i+=2)if(x[i+1]-x[i]>.15)row.push([[x[i],y],[x[i+1],y]]);if(f++%2){row.reverse();row.forEach(r=>r.reverse())}o.push(...row)}
  return o.map(l=>l.map(([x,y])=>[x*c-y*s,x*s+y*c]))}
const len=l=>{let s=0;for(let i=1;i<l.length;i++)s+=Math.hypot(l[i][0]-l[i-1][0],l[i][1]-l[i-1][1]);return s};
/* print the closest line next, from its closest end */
function nearest(ls,out){const o=[],left=ls.slice();let p=out.length?out[out.length-1].pts.slice(-1)[0]:[0,0];while(left.length){let b=0,m=1e9,f=0;for(let i=0;i<left.length;i++){const l=left[i],d0=(l[0][0]-p[0])**2+(l[0][1]-p[1])**2,d1=(l[1][0]-p[0])**2+(l[1][1]-p[1])**2;if(d0<m){m=d0;b=i;f=0}if(d1<m){m=d1;b=i;f=1}}const l=left[b];left[b]=left[left.length-1];left.pop();if(f)l.reverse();o.push(l);p=l[1]}return o}
/* One layer. solid: polygons to fill completely; the rest gets a light fill (density 0..1). Returns [{pts, w}] in print order. */
function layer(ps,i,{loops=2,density=1,solid=null,ang=.785}={}){const w=MACHINE.line,out=[];let rest=ps;
  for(let k=0;k<loops;k++){const in1=offset(rest,-w);const ring=k?offset(in1,w/2):offset(rest,-w/2);if(!ring.length)break;for(const p of ring)if(p.length>2)out.push({pts:[...p,p[0]],w});rest=in1;if(k+1<loops){const deep=offset(rest,-w);if(!deep.length)break;const wide=offset(deep,w*1.02),thin=minus(rest,wide);(layer.t||(layer.t=[])).push(...thin.filter(p=>Math.abs(area1(p))>.05));rest=cross(rest,wide)}}
  const thin=layer.t||[];layer.t=null;const fillS=solid?cross(rest,solid):density>=1?rest:[],all=union([...fillS]),region=thin.length?union(all,thin):all,fl=lines(offset(region,-w*.12,false),w,i%2?ang:-ang),L=fl.reduce((s,l)=>s+len(l)+(density<1?w*.5:0),0),A=density>=1?area(ps)-out.reduce((s,l)=>s+len(l.pts)*w,0):area(region);if(fl.length){const q=Math.max(.6,Math.min(2,A/(L*w||1)));for(const l of nearest(fl,out))out.push({pts:l,w:w*q})}
  if(solid&&density>0){const sp=minus(rest,solid);for(const l of nearest(lines(offset(sp,-w*.2),w/density,i%2?ang:-ang),out))out.push({pts:l,w})}
  return out}
function*sliceSteps(get,H,{at,mat,loops,density=1,ang,soft=0,first=15}){const lh=MACHINE.layer,n=Math.round(H/lh),S=[],out=[];for(let i=0;i<n;i++)S.push(get((i+.5)*lh));let t=0,vol=0;const vmax=Math.min(mat.speed,mat.flow/(lh*MACHINE.line));
  for(let i=0;i<n;i++){let ps=S[i];if(!ps.length)continue;let solid=null;if(density<1){let c=ps;for(let k=-4;k<=4;k++)if(k)c=S[i+k]?.length?cross(c,S[i+k]):[];solid=c.length?offset(minus(ps,c),.6):ps}if(!i)ps=offset(ps,-.12);if(soft){const dz=Math.min(i+.5,n-i-.5)*lh;if(dz<soft)ps=offset(ps,-(soft-Math.sqrt(soft*soft-(soft-dz)**2)))}const L=layer(ps,i,{loops,density,solid,ang}),v=i?vmax:first;let q=null;
    for(const l of L){if(q){const d=Math.hypot(l.pts[0][0]-q[0],l.pts[0][1]-q[1]);t+=d/150+(d>3?.12:.02)}t+=len(l.pts)/v+l.pts.length*.002+.02;vol+=len(l.pts)*l.w*lh;q=l.pts[l.pts.length-1]}out.push({z:(i+1)*lh,L,v});yield i/n}
  return{layers:out,time:t,volume:vol,grams:vol*mat.density/1000,at,mat}}
const drain=g=>{let r;do r=g.next();while(!r.done);return r.value};
function*sliceJob(D){const S=D.S,ang=(Math.floor(.785/D.pitch)+.5)*D.pitch,run=function*(g,a,b){let r;while(!(r=g.next()).done)yield a+(b-a)*r.value;return r.value};
  const stator=yield*run(sliceSteps(z=>section(S.mesh,Math.min(z,S.h-.01)),S.h,{at:D.spot,mat:MACHINE.iron,loops:2,ang,soft:S.neck>1.5?.5:0}),0,.5),tower=yield*run(sliceSteps(D.tower.section,D.tower.top,{at:MACHINE.tower,mat:MACHINE.plain,loops:MACHINE.prusa.tower.perimeters,density:parseFloat(MACHINE.prusa.tower.fill)/100,first:MACHINE.prusa.tower.first}),.5,1);return{stator,tower}}
const slice=D=>drain(sliceJob(D));

/* ---------- G-code ---------- */
/* sl: result of slice(); or {stator:{text},tower:{text}} with G-code from PrusaSlicer */
function gcode(D,sl){const M=MACHINE,G=[],f=(v,n=3)=>v.toFixed(n),A=Math.PI*.875**2,g=(...x)=>G.push(...x),[tx,ty]=M.tower,T=D.tower;
  g('; Stator print-and-wind job. Checked by simulation only. Measure all tool positions before the first run.',`; ${D.Q} teeth, ${D.o.poles} poles, ${D.o.turns} turns of ${D.o.wire} mm wire, needle ${D.nd} mm`,'; JOB_START, SCOOP_HOME and the tool changer are in klipper/winder.cfg and tools.cfg',`JOB_START BED=${M.bedTemp}`,'G90','M83');
  const load=(m,k)=>{const x=tx-T.foot-18+k*6;g(`M190 S${M.bedTemp}`,`PURGE_NOZZLE S=${m.temp} ; into the waste tray in front, then over the brush`,`G1 Z${f(D.h+10)} F1800`,`G1 X${f(x)} Y150 F9000`,'G1 Z0.4 F1800','G1 E0.8 F1800','; one short line shows that plastic comes',`G1 Y250 E${f(50/A)} F${f(100/(50/m.flow)*60,0)}`,'G1 E-0.8 F1800',`G1 Z${f(D.h+10)} F900`)};
  const outside=(name,p,k)=>{g(`;PHASE ${name}`,`T${k} ; ${k?'plain PLA nozzle':'iron PLA nozzle'}`);load(p.mat,k);const L=p.text.split('\n').filter(l=>!/^(M10[49]|M1[49]0|G28|G9[01]|M8[24])/.test(l)&&!/^; \w+ = /.test(l)),f0=L.find(l=>/^G1 X/.test(l)),[,x,y]=/X([\d.]+) Y([\d.]+)/.exec(f0);g(`G1 X${x} Y${y} F9000`,'M83');for(const l of L)G.push(l);g('G1 E-0.8 F1800','M104 S0',`G1 Z${M.travelZ} F900`)};
  const print=(name,p,k,base=0)=>{if(p.text)return outside(name,p,k);g(`;PHASE ${name}`,`T${k} ; ${k?'plain PLA nozzle':'iron PLA nozzle'}`);load(p.mat,k);let out=true;const [ox,oy]=p.at,p0=p.layers[0].L[0].pts[0];g(`G1 X${f(ox+p0[0])} Y${f(oy+p0[1])} F9000`);for(const y of p.layers){g(`;LAYER Z${f(y.z,1)}`,`G1 Z${f(y.z+(out?.4:0),2)} F900`);let q=null;for(const l of y.L){const [a]=l.pts,d=q?Math.hypot(a[0]-q[0],a[1]-q[1]):99;if(d>3&&!out){g('G1 E-0.8 F1800');out=true}if(d>.05)g(`G1 X${f(ox+a[0])} Y${f(oy+a[1])} F9000`);if(out){g(`G1 Z${f(y.z,2)} F900`,'G1 E0.8 F1800');out=false}g(`G1 F${f(y.v*60,0)}`);let b=a;for(const c of l.pts.slice(1)){g(`G1 X${f(ox+c[0])} Y${f(oy+c[1])} E${f(Math.hypot(c[0]-b[0],c[1]-b[1])*l.w*M.layer/A,5)}`);b=c}q=b}}g('G1 E-0.8 F1800','M104 S0',`G1 Z${M.travelZ} F900`)};
  print('Print the stator',sl.stator,0);print('Print the tower',sl.tower,1);
  const [sx,sy]=D.spot,gr=D.h*.5;g(';PHASE Cool the bed','M104 S0','; the stator lets go of its sheet at this temperature. The bed is then held there, not cooled further: the tower must keep its grip',`M140 S${M.releaseTemp-2}`,'M106 S255',`TEMPERATURE_WAIT SENSOR=heater_bed MAXIMUM=${M.releaseTemp}`,'M106 S0','BED_MESH_CLEAR',';PHASE Move the stator onto the tower','T3 ; scoop','SCOOP_HOME',`SCOOP OPEN=${f(2*(D.R+M.scoop.open),1)}`,`G1 X${f(sx)} Y${f(sy)} Z${M.travelZ} F9000`,`G1 Z${f(D.h)} F600`,`SCOOP GRIP=${f(T.grip.gap,1)} FORCE=${M.scoop.force}`);
  g('; loosen: push only along the gripped teeth, never sideways');for(const [x,y] of[0,1,2].flatMap(i=>[[-1.5*Math.cos(TAU*i/3),-1.5*Math.sin(TAU*i/3)],[0,0]]))g(`G1 X${f(sx+x)} Y${f(sy+y)} F300`);const up=T.top+D.h+5;g(`G1 Z${f(up)} F1200`,'; grip once more in the air: without a stator between them the fingers would close further',`SCOOP GRIP=${f(T.grip.gap,1)} FORCE=${M.scoop.force}`,`G1 X${f(tx)} Y${f(ty)} F6000`,`G1 Z${f(T.top+D.h-T.nose)} F1200`,`G1 Z${f(T.H+D.h)} F180`,`SCOOP OPEN=${f(2*(D.R+M.scoop.open),1)}`,`G1 Z${M.travelZ} F1200`,'; now the stator must be on the tower. Warm the bed again: it holds the tower while the wire pulls',`M140 S${M.windTemp}`,'SCOOP_CHECK ; stops the job if the scoop came without the stator','SHUTTLE_HOME ; puts the scoop away and finds X and Y again, in case a motor slipped while it pushed the stator loose',`M190 S${M.windTemp} ; stays like this until the last turn`);
  g(';PHASE Wind','; Before the job, 12 mm of wire must stick out of the needle. The brake in the head holds it.','WIRE_BRAKE STATE=1','T2 ; needle; X and Y are the turning axis of the needle head, Z is the needle tip');let last=null;const C=p=>p.a*180/Math.PI,c0=Math.round(C(D.path[0])/360)*360;
  // from the dock go to the right of the tower, find the zero mark there, then around the wire guide on a circle over the back, never straight through.
  // In front (213 to 319 degrees) the docked heads are in the way at tool height: there go down first and make the rest of the way low
  {const R0=Math.min(99,Math.max(M.around,D.R+10+D.reach)),q=Math.PI/180;let e=((D.path[0].a/q+40)%360+360)%360-40;const h=e>205?(e>262?0:205):Math.max(e,0);if(e>262)e-=360;
    // the head always points at the tower on its way round, otherwise its motor would swing into a parked tool
    const pt=a=>`X${f(tx+R0*Math.cos(a))} Y${f(ty+R0*Math.sin(a))} C${f(C(D.path[0])-c0+a/q-e,2)}`,go=(a,b)=>{const n=Math.max(1,Math.ceil(Math.abs(b-a)/(Math.PI/12)));for(let k=1;k<=n;k++)g(`G1 ${pt(a+(b-a)*k/n)} F6000`)};
    g('; after a tool change name X, Y and Z together: Klipper still remembers the old place',`G1 X${f(tx+R0)} Y${f(ty)} Z${M.toolZ} F6000`,'NEEDLE_AXIS ENABLE=1 ; C is an extra axis');go(0,h*q);g(`G1 Z${f(D.path[0].z)} F1200`);if(e!==h)go(h*q,e*q)}
  D.path.forEach((p,i)=>{const x=tx+(p.r+D.reach)*Math.cos(p.a),y=ty+(p.r+D.reach)*Math.sin(p.a);if(!i)g(`G1 X${f(tx+(D.R+8+D.reach)*Math.cos(p.a))} Y${f(ty+(D.R+8+D.reach)*Math.sin(p.a))} F3000`);if(p.kind!=='start'&&D.path[i-1]?.kind==='start')g('WIRE_BRAKE STATE=0','WIRE_WATCH STATE=1');if(p.q!==last){last=p.q;const q=D.seq[p.q];g(`; COIL tooth=${q.i+1} phase=${'ABC'[q.ph]} direction=${q.g}`)}const l=D.path[Math.max(0,i-1)],L=Math.hypot(x-(tx+(l.r+D.reach)*Math.cos(l.a)),y-(ty+(l.r+D.reach)*Math.sin(l.a)),p.z-l.z);g(`G1 X${f(x)} Y${f(y)} Z${f(p.z)} C${f(C(p)-c0,2)} F${f(Math.max(600,L/Math.max(.02,p.t-l.t||.02)*60),0)}`)});
  const e=D.path[D.path.length-1];g('WIRE_WATCH STATE=0','WIRE_BRAKE STATE=0');
  // leave the tower, go to its left or front side while the head is low, then lift and pass in front of the wire guide
  const rq=Math.min(99,Math.max(M.around,D.R+20+D.reach)),deg=v=>((v*180/Math.PI)%360+360)%360,park=(a,F)=>g(`G1 X${f(tx+rq*Math.cos(a))} Y${f(ty+rq*Math.sin(a))} C${f(a*180/Math.PI-c0,2)} F${F}`);let ea=e.a;park(ea,3000);
  const clear=a=>deg(a)>=115&&deg(a)<=205;if(!clear(ea)){let n=1;while(!clear(ea+n*Math.PI/36)&&!clear(ea-n*Math.PI/36))n++;const g1=clear(ea+n*Math.PI/36)?1:-1;for(let k=0;k<n;k++){ea+=g1*Math.PI/36;park(ea,3000)}}
  g(`G1 Z${M.toolZ} F600`,`G1 X16 F3000`,`G1 Y${f(ty-36)} F3000`,'WIRE_BRAKE STATE=1','M140 S0',';PHASE Done','RESPOND MSG="Cut the wire and leave 12 mm at the needle for the next job. Cut the wire at the pegs, press the nose together and lift the stator off. '+D.leads.map(l=>`${l.name} at tooth ${l.tooth}`).join(', ')+'. '+(D.join==='delta'?'Delta: join A2 with B1, B2 with C1, C2 with A1.':'Star: join A2, B2 and C2.')+'"');return G.join('\n')+'\n'}

/* Reads the finished G-code on its own: does the nozzle, the scoop or the needle head travel through something that already stands on the bed? */
function checkGcode(D,G){const M=MACHINE,T=D.tower,[tx,ty]=M.tower,[sx,sy]=D.spot,out=[],P={X:0,Y:0,Z:M.toolZ};let ph='',brake='',seen=new Set(),E={};let small=0;const tools=[];const bad=t=>{if(!seen.has(t)){seen.add(t);out.push(t)}};
  for(const l of G.split('\n')){if(l.startsWith(';PHASE')){ph=l.slice(7);continue}if(l.startsWith('WIRE_BRAKE')){brake=l.endsWith('=1')?'ON':'OFF';continue}const tl=/^T(\d)/.exec(l);if(tl){tools.push(tl[1]);continue}if(!l.startsWith('G1'))continue;const o={...P};let e=0;for(const m of l.matchAll(/([XYZE])(-?[\d.]+)/g))if(m[1]==='E')e=+m[2];else P[m[1]]=+m[2];if(e)E[ph]=(E[ph]||0)+e;
    if(P.X<0||P.X>M.bed[0]||P.Y<0||P.Y>M.bed[1]||P.Z<0)bad(`${ph}: outside the bed`);const L=Math.hypot(P.X-o.X,P.Y-o.Y,P.Z-o.Z),n=Math.max(1,Math.ceil(L/4));if(ph!=='Print the tower'&&ph!=='Print the stator'&&ph!=='Move the stator onto the tower')continue;if(L<.8&&++small%40)continue;
    for(let i=1;i<=n;i++){const x=o.X+(P.X-o.X)*i/n,y=o.Y+(P.Y-o.Y)*i/n,z=o.Z+(P.Z-o.Z)*i/n;if(ph==='Print the tower'&&Math.hypot(x-sx,y-sy)<D.R+M.headRadius-9&&z<D.h+1)bad(`${ph}: the nozzle head would hit the stator`);
      if(ph.startsWith('Move')){const b=z-D.h,r=Math.hypot(x-tx,y-ty);if(r<D.R+T.foot&&r>1&&b<T.top+1)bad(`${ph}: the stator would hit the tower`)}}}
  return{problems:out,plastic:E,tools:tools.join(' ')}}

/* outline of a plain stator, for examples and tests */
function sample({R=30,root=20,bore=12,h=15,Q=12,neck=3,gap=3,tip=1.2,key=true}){const P=TAU/Q,out=[];for(let i=0;i<Q;i++){const a=i*P,at=(r,y)=>{const t=a+Math.atan2(y,Math.sqrt(r*r-y*y));return[r*Math.cos(t),r*Math.sin(t)]},n=neck/2,w=(P*R-gap)/2/R,ar=(r,t)=>[r*Math.cos(a+t),r*Math.sin(a+t)];
    out.push(at(root,-n));if(tip){out.push(at(R-tip,-n),ar(R-tip,-w));for(let k=0;k<=6;k++)out.push(ar(R,-w+2*w*k/6));out.push(ar(R-tip,w),at(R-tip,n))}else out.push(at(R,-n),at(R,0),at(R,n));out.push(at(root,n));for(let k=1;k<4;k++){const n0=Math.asin(n/root);out.push(ar(root,n0+(P-2*n0)*k/4))}}
  return{outer:out,hole:Array.from({length:96},(_,i)=>{const r=bore-(key&&i%16<3?1:0);return[r*Math.cos(TAU*i/96),r*Math.sin(TAU*i/96)]}),h}}

/* closed slabs, one per layer, as a binary STL for another slicer. The stator gets its rounded edges here */
function layersStl(get,H,at,cut,soft=0){const lh=MACHINE.layer,n=Math.round(H/lh),T=[];for(let i=0;i<n;i++){let ps=get((i+.5)*lh);const dz=Math.min(i+.5,n-i-.5)*lh;if(dz<soft)ps=offset(ps,-(soft-Math.sqrt(soft*soft-(soft-dz)**2)));const z0=i*lh,z1=z0+lh;
    for(const o of ps.filter(p=>area1(p)>0)){const hs=ps.filter(p=>area1(p)<0&&inside([o],...p[0])),v=[],h=[];for(const p of[o,...hs]){if(p!==o)h.push(v.length/2);for(const q of p)v.push(q[0]+at[0],q[1]+at[1])}const f=cut(v,h),P=k=>[v[2*k],v[2*k+1]];
      for(let k=0;k<f.length;k+=3){let[a,b,c]=[P(f[k]),P(f[k+1]),P(f[k+2])];if((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])<0)[b,c]=[c,b];T.push([[...a,z1],[...b,z1],[...c,z1]],[[...a,z0],[...c,z0],[...b,z0]])}
      for(const p of[o,...hs])for(let k=0;k<p.length;k++){const a=[p[k][0]+at[0],p[k][1]+at[1]],q=p[(k+1)%p.length],b=[q[0]+at[0],q[1]+at[1]];T.push([[...a,z0],[...b,z0],[...b,z1]],[[...a,z0],[...b,z1],[...a,z1]])}}}
  const B=new DataView(new ArrayBuffer(84+50*T.length));B.setUint32(80,T.length,true);T.forEach((t,i)=>t.forEach((v,k)=>v.forEach((c,j)=>B.setFloat32(96+50*i+12*k+4*j,c,true))));return new Uint8Array(B.buffer)}

const api={layersStl,sample,MACHINE,checkGcode,section,arcs,area,offset,union,minus,cross,inside,dist,circle,findStator,layout,poleChoices,plan,clearance,slice,sliceJob,layer,gcode,wrap,TAU};
if(node)module.exports=api;else root.WINDER=api})(typeof window!=='undefined'?window:globalThis);
