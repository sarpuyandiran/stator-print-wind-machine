"""Workshop drawings from STEP files: hidden-line views, ordinate dimensions from planar faces and hole axes, hole table."""
import math, html, json
import cadquery as cq
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir, gp_Trsf, gp_Vec
from OCP.BRepLib import BRepLib
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
V = cq.Vector
# name: (towards the viewer, picture right, picture up). First-angle layout is made by the caller
VIEWS = {'front': ((0,-1,0),(1,0,0),(0,0,1)), 'back': ((0,1,0),(-1,0,0),(0,0,1)), 'top': ((0,0,1),(1,0,0),(0,1,0)), 'bottom': ((0,0,-1),(1,0,0),(0,-1,0)),
         'left': ((-1,0,0),(0,-1,0),(0,0,1)), 'right': ((1,0,0),(0,1,0),(0,0,1)), 'iso': None}
def dot(a,b): return sum(p*q for p,q in zip(a,b))
def lines(shape, d, x, defl=.01):
    a = HLRBRep_Algo(); a.Add(shape.wrapped); a.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0,0,0), gp_Dir(*d), gp_Dir(*x)))); a.Update(); a.Hide(); s = HLRBRep_HLRToShape(a)
    def pts(c):
        o = []
        if c is None or c.IsNull(): return o
        BRepLib.BuildCurves3d_s(c); e = TopExp_Explorer(c, TopAbs_EDGE)
        while e.More():
            k = BRepAdaptor_Curve(TopoDS.Edge_s(e.Current())); q = GCPnts_QuasiUniformDeflection(k, defl)
            if q.IsDone(): o.append([(q.Value(i).X(), q.Value(i).Y()) for i in range(1, q.NbPoints()+1)])
            e.Next()
        return o
    vis = pts(s.VCompound()) + pts(s.OutLineVCompound()); smooth = pts(s.Rg1LineVCompound()); hid = pts(s.HCompound()) + pts(s.OutLineHCompound())
    return vis, smooth, hid
class Part:
    def __init__(s, path):
        s.shape = cq.importers.importStep(path).val(); b = s.shape.BoundingBox(); s.lo = (b.xmin,b.ymin,b.zmin); s.hi = (b.xmax,b.ymax,b.zmax); s.planes = []; s.cyl = []
        for f in s.shape.Faces():
            t = f.geomType()
            if t == 'PLANE': n = f.normalAt(); s.planes.append((n.toTuple(), f.Center().toTuple(), f))
            elif t == 'CYLINDER':
                g = BRepAdaptor_Surface(f.wrapped); c = g.Cylinder(); ax = c.Axis(); d = ax.Direction(); p = ax.Location(); r = c.Radius(); dd = (d.X(),d.Y(),d.Z()); pp = (p.X(),p.Y(),p.Z())
                u0,u1,v0,v1 = f._uvBounds()
                q = g.Value((u0+u1)/2,(v0+v1)/2); ctr = tuple(pp[i]+dd[i]*(v0+v1)/2 for i in range(3)); out = (q.X()-ctr[0], q.Y()-ctr[1], q.Z()-ctr[2])
                try: nn = f.normalAt(cq.Vector(q.X(),q.Y(),q.Z())).toTuple()
                except Exception: nn = out
                bb = [dot(v.toTuple(), dd) for v in f.Vertices()]
                s.cyl.append(dict(d=dd, p=pp, r=r, hole=dot(nn,out) < 0, sweep=abs(u1-u0), a=min(bb), b=max(bb), mid=(q.X(),q.Y(),q.Z()), vs=[v.toTuple() for v in f.Vertices()]))
    def sink(s,h):
        for f in s.shape.Faces():
            if f.geomType()!='CONE': continue
            g=BRepAdaptor_Surface(f.wrapped).Cone(); a=g.Axis(); d=a.Direction(); p=a.Location(); D=(d.X(),d.Y(),d.Z()); P=(p.X(),p.Y(),p.Z())
            if abs(dot(D,h['d']))<.999: continue
            k=dot(P,h['d']); ft=[P[i]-h['d'][i]*k for i in range(3)]
            if math.dist(ft,h['p'])>.02: continue
            R=max(math.dist([v.toTuple()[i]-h['d'][i]*dot(v.toTuple(),h['d']) for i in range(3)],h['p']) for v in f.Vertices())
            if R>h['steps'][0][0]+.3: return f', countersunk Ø{fmt(2*R)} x {fmt(2*math.degrees(abs(g.SemiAngle())))}°'
        return ''
    def holes(s, full=5.5):
        """coaxial complete holes, grouped: list of dict(axis dir, point, steps [(r, from, to)])"""
        out = []; acc = {}
        for c in s.cyl:
            if not c['hole']: continue
            d = c['d']; sg = 1 if max(d, key=abs) > 0 else -1; d = tuple(round(v*sg,4) for v in d); a,b = (c['a'],c['b']) if sg > 0 else (-c['b'],-c['a']); k = dot(c['p'],d); foot = tuple(round(c['p'][i]-d[i]*k,2)+0. for i in range(3))
            acc.setdefault((d,foot,round(c['r'],3)),[]).append((a,b,c['sweep']))
        ax = {}
        for (d,foot,r),L in acc.items():
            if sum(x[2] for x in L)/max(1,len({round(x[0],1) for x in L})) < full and max(x[2] for x in L) < full and sum(x[2] for x in L) < full: continue
            I = []
            for x in sorted((q[0],q[1]) for q in L):
                if I and x[0] <= I[-1][1]+.02: I[-1][1] = max(I[-1][1],x[1])
                else: I.append(list(x))
            ax.setdefault((d,foot),[]).append((r,I))
        for (d,foot),S in ax.items(): out.append(dict(d=d, p=foot, steps=[(r,I[0][0],I[-1][1],I) for r,I in sorted(S,key=lambda q:q[0])]))
        return out

def fmt(v):
    t = f'{v:.2f}'.rstrip('0').rstrip('.'); return '0' if t in ('-0','') else t
class Sheet:
    W,H = 420,297
    def __init__(s, part, spec):
        s.p = part; s.sp = spec; s.o = []; s.cov = {}; s.seen = set(); s.theo = False; s.D = spec.get('datum') or part.lo; s.letters = {}; s.table = []; s.make_table()
    def line(s,a,b,c='t'): s.o.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" class="{c}"/>')
    def poly(s,P,c): s.o.append('<polyline points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in P)+f'" class="{c}"/>')
    def text(s,x,y,t,c='',rot=None,raw=False): s.o.append(f'<text x="{x:.2f}" y="{y:.2f}" class="{c}"'+(f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else '')+f'>{t if raw else html.escape(str(t))}</text>')
    # ---- hole table: equal holes get the same letter
    def desc(s,h):
        d = h['d']; k = max(range(3), key=lambda i: abs(d[i])); st = h['steps']; ov = s.sp.get('holes',{}); lo,hi = s.p.lo[k],s.p.hi[k]; r = 2*st[0][0]
        def dep(a,b): 
            # is an end open to the outside?
            oa,ob = s.open(h,a,-1), s.open(h,b,1)
            return 'through' if oa and ob else f'{fmt(b-a)} deep'
        t = []
        for i,(rr,x,y,I) in enumerate(st):
            dia = round(2*rr,3)
            both = len(I)==2 and any(s.p.shape.isInside(V(*[h['p'][j]+d[j]*((I[0][1]+I[1][0])/2)+e[j] for j in range(3)]),1e-4) for e in [(0,0,0)])
            if i == 0 and both: t.append((dia,round(I[0][1]-I[0][0],2),f'{fmt(I[0][1]-I[0][0])} deep from both ends'))
            elif i == 0:
                A,B = min([q[1] for q in st]),max([q[2] for q in st]); thr = s.open(h,A,-1) and s.open(h,B,1); blind = (st[0][1]>A+.02 and s.open(h,A,-1)) or (st[0][2]<B-.02 and s.open(h,B,1))
                t.append((dia,round(y-x,2),'through' if thr else f'{fmt(max(B,y)-min(A,x) if blind else y-x)} deep'))
            else: t.append((dia,round(y-x,2),(fmt(I[0][1]-I[0][0])+' deep from both ends' if len(I)==2 and abs(I[0][1]-I[0][0]-I[1][1]+I[1][0])<.02 else ' and '.join(fmt(q[1]-q[0]) for q in I)+' deep')))
        return tuple(t)
    def open(s,h,z,sg):
        d = h['d']; q = tuple(h['p'][i]+d[i]*(z+sg*.05) for i in range(3)); return not s.p.shape.isInside(V(*q), 1e-4) if hasattr(s.p.shape,'isInside') else True
    def make_table(s):
        H = s.p.holes(); g = {}
        for h in H: g.setdefault((s.desc(h), tuple(abs(round(v,2)) for v in h['d'])), []).append(h)
        names = iter('ABCDEFGHJKLMNPRSTUVWXYZ'); ov = s.sp.get('holes',{}); used=set()
        for (ds,_),L in sorted(g.items(), key=lambda q:(-len(q[1]), q[0][0][0][0])):
            n = next(names); key = '/'.join(fmt(q[0]) for q in ds); note = ov.get(key)
            if isinstance(note, dict): 
                ax='xyz'[max(range(3), key=lambda i: abs(L[0]['d'][i]))]; note = note.get(ax)
            if note: used.add(key)
            one = lambda q: ({1.6:'M2',2.5:'M3',3.3:'M4',4.2:'M5'}[q[0]]+' thread, '+q[2]+f' (drill Ø{fmt(q[0])})') if q[0] in (1.6,2.5,3.3,4.2) and key not in s.sp.get('plainholes',()) else 'Ø'+fmt(q[0])+s.sp.get('fit',{}).get(fmt(q[0]),'')+(' ' if q[2].startswith('through') else ', ')+q[2]
            txt = note or ', then '.join(one(q) for q in ds) or ('Ø'+fmt(ds[0][0])+' '+ds[0][2]+''.join(f', then Ø{fmt(q[0])} {q[2]}' for q in ds[1:]))
            txt += s.p.sink(L[0]); s.table.append((n, len(L), txt, key)); 
            for h in L: s.letters[id(h)] = n
        s.hl = H; s.unused = set(ov)-used
    def view(s, name, scale, x0, y0, label=None, section=None, ord_=True, hidden=True):
        """x0,y0: sheet place of the lower left corner of the part in this view"""
        d,r,u = VIEWS[name]; P = s.p; shp = P; sh = P.shape
        if section is not None:
            k = max(range(3), key=lambda i: abs(d[i])); L = 2000.; c = [0,0,0]; c[k] = section - (L/2 if d[k] > 0 else -L/2); b = cq.Workplane('XY').box(L,L,L).translate(tuple(c)).val(); sh = P.shape.intersect(b); 
        corners = [(dot(q,r),dot(q,u)) for q in [(x,y,z) for x in (P.lo[0],P.hi[0]) for y in (P.lo[1],P.hi[1]) for z in (P.lo[2],P.hi[2])]]
        ua,ub = min(c[0] for c in corners),max(c[0] for c in corners); va,vb = min(c[1] for c in corners),max(c[1] for c in corners)
        m = lambda a,b: (x0+(a-ua)*scale, y0-(b-va)*scale)
        vis,smo,hid = lines(sh,d,r)
        if section is not None:
            path = ''
            for f in sh.Faces():
                if f.geomType()=='PLANE' and abs(abs(dot(f.normalAt().toTuple(),d))-1)<1e-3 and abs(f.Center().toTuple()[k]-section)<1e-3:
                    for w in f.Wires():
                        q = []; 
                        for e in w.Edges() if False else cq.Wire.assembleEdges(w.Edges()).Edges():
                            n = 2 if e.geomType()=='LINE' else 24; a = [t.toTuple() for t in e.positions([i/(n-1) for i in range(n)])]
                            if q and math.dist(q[-1],a[0])>math.dist(q[-1],a[-1]): a = a[::-1]
                            elif not q: q0=a
                            q += a
                        path += 'M'+'L'.join('%.2f %.2f'%m(dot(t,r),dot(t,u)) for t in q)+'Z'
            s.o.append(f'<path d="{path}" fill="url(#h)" fill-rule="evenodd" stroke="none"/>')
        if hidden and section is None:
            for q in hid: s.poly([m(*a) for a in q],'hid')
        for q in vis: s.poly([m(*a) for a in q],'vis')
        s.text((m(ua,0)[0]+m(ub,0)[0])/2, y0-(vb-va)*scale-s.sp.get('lab',5)-(0 if section is None else 0), label or {'front':'Front','top':'Top','left':'From the left','right':'From the right','back':'Back','bottom':'From below'}[name],'vl')
        if not ord_: return
        k = max(range(3), key=lambda i: abs(d[i])); U,Vv = {},{}; again = k in s.seen; s.seen.add(k)
        kr = max(range(3), key=lambda i: abs(r[i])); ku = max(range(3), key=lambda i: abs(u[i]))
        fu = lambda a: round(a*r[kr]-s.D[kr],2); fv = lambda a: round(a*u[ku]-s.D[ku],2)
        def add(M,a): 
            for q in M:
                if abs(q-a)<.015: return
            M[a]=1
        if kr not in s.cov: s.cov[kr]=name
        if ku not in s.cov: s.cov[ku]=name
        slot = lambda ax,v: any(c['hole'] and c['sweep']>3 and c['sweep']<6 and abs(c['d'][k])>.99 and abs(abs(c['p'][ax]-v)-c['r'])<.02 for c in P.cyl)
        for n,c,f in P.planes:
            if name in s.sp.get('noplanes',()): break
            if s.cov[kr]==name and abs(abs(n[kr])-1)<1e-6 and not slot(kr,c[kr]): add(U,c[kr]*r[kr])
            if s.cov[ku]==name and abs(abs(n[ku])-1)<1e-6 and not slot(ku,c[ku]): add(Vv,c[ku]*u[ku])
            if not again and abs(n[k])<1e-3 and abs(n[kr])>2e-3 and abs(n[ku])>2e-3 and name not in s.sp.get('noslant',()) :
                to2 = lambda q: (q[kr]*r[kr], q[ku]*u[ku]); near = lambda a,b: math.dist(a,b)<.02
                for t in {(round(to2(v.toTuple())[0],4),round(to2(v.toTuple())[1],4)) for v in f.Vertices()}:
                    for cc in P.cyl:
                        if abs(cc['d'][k])<.99 or cc['sweep']>3.2: continue
                        E = {(round(to2(v)[0],4),round(to2(v)[1],4)) for v in cc['vs']}
                        if not any(near(t,e) for e in E): continue
                        o = [e for e in E if not near(t,e)]
                        if not o: continue
                        for n2,c2,f2 in P.planes:
                            if abs(n2[k])<1e-3 and any(near(o[0],to2(v.toTuple())) for v in f2.Vertices()) and abs(abs(dot(n,n2))-1)>1e-3:
                                a1,b1 = to2(n); a2,b2 = to2(n2); d1 = a1*to2(c)[0]+b1*to2(c)[1]; d2 = a2*to2(c2)[0]+b2*to2(c2)[1]; D_ = a1*b2-a2*b1; t = ((d1*b2-d2*b1)/D_,(a1*d2-a2*d1)/D_); s.theo = True; break
                        break
                    add(U,round(t[0],2)); add(Vv,round(t[1],2))
        done=set()
        for h in s.hl:
            if abs(h['d'][k])<.99: continue
            a,b = dot(h['p'],r),dot(h['p'],u); (again or (add(U,a), add(Vv,b))); R = max(x[0] for x in h['steps'])*scale; q = m(a,b); s.line((q[0]-R-1.5,q[1]),(q[0]+R+1.5,q[1]),'cl'); s.line((q[0],q[1]-R-1.5),(q[0],q[1]+R+1.5),'cl')
            if section is None or 1:
                n = s.letters[id(h)]; e = max(R*.72,1.2); s.text(q[0]+e+.5,q[1]-e-.4,n,'let')
        rad = {}
        for c in P.cyl:
            if again or abs(c['d'][k])<.99 or c['r']<.55: continue
            a,b = dot(c['p'],r),dot(c['p'],u)
            if any(abs(a-dot(h['p'],r))<.02 and abs(b-dot(h['p'],u))<.02 for h in s.hl if abs(h['d'][k])>.99) and c['hole']: continue
            full = c['sweep']>6.2; key = (round(c['r'],2),c['hole'],full); 
            if (a_:=(round(a,2),round(b,2),round(c['r'],2))) in done: continue
            done.add(a_); rad.setdefault((round(c['r'],2),full),[]).append((a,b,c))
            if name in s.sp.get('norad',()): done.discard(a_); rad.pop((round(c['r'],2),full),None); continue
            if full or c['r']>s.sp.get('rc',6.01) or c['sweep']>2.2: add(U,a); add(Vv,b)
        s.radii(name,rad,m,scale,(ua,ub,va,vb),r,u)
        # ordinate labels
        def spread(L,gap):
            L = sorted(L); P_ = [q for q in L]
            for _ in range(200):
                mv = False
                for i in range(len(P_)-1):
                    g = P_[i+1]-P_[i]
                    if g < gap-1e-3: t=(gap-g)/2; P_[i]-=t; P_[i+1]+=t; mv=True
                if not mv: break
            return list(zip(L,P_))
        yb = y0+3; X = {m(a,0)[0]:a for a in U}
        for a,l in spread(X,4.1): s.poly([(a,y0+1),(a,yb+1),(l,yb+4),(l,yb+6)],'dim'); s.text(l+1.1,yb+7,fmt(fu(X[a])*1),'dt',rot=-90)
        Y = {m(0,b)[1]:b for b in Vv}
        for a,l in spread(Y,4.1): s.poly([(x0-1,a),(x0-4,a),(x0-7,l),(x0-9,l)],'dim'); s.text(x0-10,l+1.1,fmt(fv(Y[a])),'dr')
    def radii(s,name,rad,m,scale,box,r,u):
        ua,ub,va,vb = box; cx,cy=(ua+ub)/2,(va+vb)/2; T=[]
        for (R,full),L in rad.items():
            mm = lambda q:(dot(q[2]['mid'],r),dot(q[2]['mid'],u)); a,b,c = max(L,key=lambda q:(mm(q)[0]-cx)+(mm(q)[1]-cy)*1.3); a,b = mm((a,b,c)) if not full else (a+R*.707,b+R*.707); mult = f'{len(L)}× ' if len(L)>1 else ''; T.append((m(a,b),R,full,mult,c))
        T.sort(key=lambda t:t[0][1]); 
        x = m(ub,0)[0]+7; y = None
        for q,R,full,mult,c in T:
            y = q[1] if y is None else max(y+5,q[1]); s.line(q,(x-1,y-1.2),'ld'); t = f"{mult}{'Ø' if full else 'R'}{fmt(2*R if full else R)}"; t += s.sp.get('dia',{}).get(fmt(2*R if full else R),''); s.text(x,y,t,'rl')
    def iso(s,x,y,w,h,d=(1,-1,.8)):
        n = math.sqrt(dot(d,d)); d = tuple(v/n for v in d); r = (-d[1],d[0],0); q = math.hypot(*r[:2]); r = tuple(v/q for v in r); vis,smo,_ = lines(s.p.shape,d,r); A=[a for l in vis for a in l]; ua,ub=min(a[0] for a in A),max(a[0] for a in A); va,vb=min(a[1] for a in A),max(a[1] for a in A); k=min(w/(ub-ua),h/(vb-va)); ox=x+(w-(ub-ua)*k)/2; oy=y+h-(h-(vb-va)*k)/2
        for l in vis: s.poly([(ox+(a-ua)*k,oy-(b-va)*k) for a,b in l],'iso')
    def finish(s, scale, no, total):
        sp = s.sp; W,H = s.W,s.H; o = s.o; o.append(f'<rect x="10" y="10" width="{W-20}" height="{H-20}" class="fr"/>'); tw=176; tx=W-10-tw; rows = s.table; th = 5.4*(len(rows)+1); ty = H-10-44
        s.o.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="44" class="fr" fill="#fff"/>')
        for y in (14,24,34): s.line((tx,ty+y),(tx+tw,ty+y),'t')
        s.line((tx+110,ty),(tx+110,ty+44),'t'); s.line((tx+55,ty+14),(tx+55,ty+44),'t'); s.line((tx+143,ty+14),(tx+143,ty+44),'t')
        s.text(tx+3,ty+9.5,sp['title'],'tt'); s.text(tx+113,ty+5,'Drawing','sm'); s.text(tx+113,ty+11,f'{no:02d}  {sp["file"]}','tv')
        for (x,y,a,b) in [(0,14,'Material',sp['material']),(55,14,'Finish',sp.get('finish','deburr')),(110,14,'Pieces',str(sp['qty'])),(143,14,'Scale',scale),(0,24,'Mass of one piece',sp['mass']),(55,24,'General tolerance','ISO 2768-m'),(110,24,'Units','mm'),(143,24,'Sheet',f'{no} of {total}'),(0,34,'Surface','Ra 3.2, bores Ra 1.6'),(55,34,'Edges','break 0.3 to 0.5'),(110,34,'Projection','first angle'),(143,34,'Date',sp.get('date',''))]: s.text(tx+x+2,ty+y+3.6,a,'sm'); s.text(tx+x+2,ty+y+8.4,b,'tv')
        # hole table above the title block, notes above it
        y = ty-3-th
        if rows:
            s.line((tx,y),(tx+tw,y),'t'); s.text(tx+2,y+4,'Hole','th'); s.text(tx+14,y+4,'Pcs','th'); s.text(tx+25,y+4,'Size','th')
            for i,(n,q,t,_) in enumerate(rows): yy=y+5.4*(i+1); s.line((tx,yy),(tx+tw,yy),'t'); s.text(tx+3,yy+4,n,'let'); s.text(tx+15,yy+4,q,'tv'); s.text(tx+25,yy+4,t,'tv')
            s.line((tx,y+th),(tx+tw,y+th),'t')
        N = sp.get('notes',[]) ; y -= 2+4.9*len(N)
        for i,t in enumerate(N): s.text(tx,y+4.9*i+2,f'{i+1}. {t}','tv')
        s.top = y-4
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}mm" height="{H}mm">{"".join(o)}</svg>'
CSS = """svg{display:block;background:#fff}line,polyline{fill:none;stroke:#111;stroke-width:.18;stroke-linejoin:round;stroke-linecap:round}.vis{stroke-width:.5}.iso{stroke-width:.3}.hid{stroke-width:.2;stroke-dasharray:1.6 .9;stroke:#444}.cl{stroke-width:.13;stroke-dasharray:3 .7 .6 .7;stroke:#444}.dim,.ld{stroke-width:.15;stroke:#1c4fa0}.fr{fill:none;stroke:#111;stroke-width:.5}text{font:3.1px "Liberation Sans",Arial;fill:#111}.dt,.dr,.rl{fill:#1c4fa0}.dt{text-anchor:end}.dr{text-anchor:end}.let{font-weight:700;fill:#b3261e;font-size:3.3px}.vl{text-anchor:middle;font-weight:700;font-size:3.4px}.tt{font-size:6px;font-weight:700}.sm{font-size:2.2px;fill:#555}.tv{font-size:3.1px}.th{font-weight:700;font-size:2.8px}"""
DEFS = '<svg width="0" height="0" style="position:absolute"><defs><pattern id="h" width="2" height="2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="2" style="stroke:#333;stroke-width:.25"/></pattern></defs></svg>'
def pdf(svgs, out):
    import subprocess
    open('/tmp/dw.html','w').write('<!doctype html><meta charset="utf-8"><style>@page{size:A3 landscape;margin:0}body{margin:0}.p{width:420mm;height:296.9mm;overflow:hidden;break-after:page}.p:last-child{break-after:auto}'+CSS+'</style>'+DEFS+''.join(f'<div class="p">{v}</div>' for v in svgs))
    subprocess.run(['google-chrome','--headless','--no-sandbox','--disable-gpu','--no-pdf-header-footer',f'--print-to-pdf={out}','/tmp/dw.html'],check=True,stderr=subprocess.DEVNULL)

SC = [(5,'5:1'),(2,'2:1'),(1,'1:1'),(.5,'1:2'),(.2,'1:5')]
def size(p,name):
    d,r,u = VIEWS[name]; f=lambda a:sum(abs(a[i])*(p.hi[i]-p.lo[i]) for i in range(3)); return f(r),f(u)
def auto(part, spec, no, total):
    """spec['views']: [[front, side...],[top...]] rows; an entry is a name or (name, section coordinate, label). First-angle order is the caller's"""
    rows = [[(e if isinstance(e,tuple) else (e,None,None)) for e in R] for R in spec['views']]; LM,GX,GY,TM = 34,34,26,24; tb = 176+14
    s0 = Sheet(part,spec); tabh = 44+10+5.4*(len(s0.table)+1)+4.9*len(spec.get('notes',[]))+4
    for k,lab in SC:
        if spec.get('scale') and lab != spec['scale']: continue
        ok = True; y = TM; pos = []; 
        for i,R in enumerate(rows):
            h = max(size(part,e[0])[1] for e in R)*k; x = LM; line=[]
            for j,e in enumerate(R):
                w = size(part,e[0])[0]*k; 
                if j and i and len(rows[0])>j: x = max(x+14, pos[0][j][1])
                line.append((e,x,y+h)); x += w+GX
            right = x-GX+20
            if y+h+18 > 297-tabh and right > 420-tb: ok = False
            if right > 408 or y+h+18 > 285: ok = False
            pos.append(line); y += h+GY
        if ok or lab == spec.get('scale') or k == .2: break
    s = Sheet(part,spec)
    for line in pos:
        for (n,sec,lb),x,y in line: s.view(n,k,x,y,label=lb,section=sec,ord_=not (sec is not None and spec.get('plain',True)))
    if s.theo: spec['notes'].append('Sloping edges: sizes go to the sharp corner, before the rounding')
    svg = None; right0 = max(x+size(part,e[0])[0]*k for e,x,y in pos[0])+30
    top_free = 297-tabh-16
    if right0 < 420-75: s.iso(right0, 18, 402-right0, min(95,top_free-10))
    else: s.noiso = True
    print(f"{spec['title']:28s} {lab}  iso {'no' if hasattr(s,'noiso') else 'yes'}  table {[(t[0],t[1],t[2]) for t in s.table]} unused {s.unused or ''}")
    return s.finish(lab,no,total)
