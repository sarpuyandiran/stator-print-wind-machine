"""Makes Workshop_drawings.pdf from the STEP files beside it. Needs: pip install cadquery pillow, and Google Chrome.\n   python3 make_drawings.py Workshop_drawings.pdf"""
import json,os,sys
from drawing_tool import *
HERE=os.path.dirname(os.path.abspath(__file__))+'/'; ST=HERE; PJ={q['name']:q for q in json.load(open(ST+'parts.json'))}
AL='EN AW-6082 or 6061, T6'
mid='Section through the middle'
T='Thread depths are usable depths. Drill 1.5 mm deeper where the wall allows it, or use a bottoming tap.'
# order = drawing number. d = zero point of the dimensions (None = lower corner)
SP=[
('shuttle',dict(d=(0,None,0),fit={'5.02':' F8 (ream 5 F8)','6.1':' +0.1','4.1':' H11'},v=[['front','left'],['top']],n=['Zero: middle of the plate, 6 mm above the lower edge','The two bores C and holes D of the tool plates are made with one jig: spacing 22 ±0.01','Front face flat within 0.05. Magnets 6 x 3 mm are glued flush in B'])),
('backplate',dict(d=(0,None,0),fit={'5':' H7','6.1':' +0.1','4.1':' H11'},v=[['front','left','back'],['top']],n=['Zero: middle of the plate, same height as on the shuttle','Holes D: spacing 22 ±0.01, same jig as the shuttle','Bought dowel pins 5 h8 x 16 are pressed or glued into D, 1 mm above the lug','Back face flat within 0.05'])),
('backplate_head',dict(d=(0,None,0),fit={'5':' H7','6.1':' +0.1'},v=[['front','left','back'],['top']],n=['Zero: middle of the plate, same height as on the shuttle','Holes C: spacing 22 ±0.01, same jig as the shuttle','Bought dowel pins 5 h8 x 16 go into C, 1 mm above the lug','Back face flat within 0.05'])),
('dock',dict(v=[['left','front','right']],n=['Eight equal pieces. Countersunk from both sides, so each piece fits left and right','The step under the ear must be flat and smooth'])),
('dock_cross',dict(d=(0,None,None),v=[['front','left'],['top']],n=['Zero in the middle of the length','Length 56 ±0.05',T])),
('needle_housing',dict(d=(0,0,None),fit={'16':' H7'},v=[['front',('left',0,mid),'back'],['top','right']],n=['Zero: bearing axis, lower face','Two bearings 688 (8 x 16 x 5) are pushed into Ø16 H7. Both seats coaxial within 0.02: bore in one setup if possible','The long slot 22.4 wide takes the motor pilot Ø22',T])),
('hollow_shaft',dict(mat='Stainless steel 1.4301',v=[['front',('left',0,mid)],['top']],norad=(),dia={'8':' h6, ground'},n=['Straight within 0.05','Bore polished, no scratch: the copper wire slides through it','Upper mouth rounded R0.9 and polished; lower mouth R0.3'],fin='ground, bore polished')),
('needle_arm',dict(d=(0,0,None),fit={'8':' H7','4':' H7','3':' H7'},holes={'1.6/4':'Ø4 H7, 11.5 deep, then Ø1.6 through to the slot, polished','3/8':'Ø8 H7, 20 deep, then Ø3 through to the slot','2.5':{'x':'M3 thread, through into the Ø8 bore (drill Ø2.5)','z':'M3 thread, through into the Ø4 bore (drill Ø2.5)'},'3':'Ø3 H7 through (dowel 3 m6 pressed in)'},v=[['front',('left',0,mid),'right'],['top','bottom']],n=['Zero: axis of the shaft bore, lower face','Slot from below with a 4 mm cutter, 4.6 +0.1 wide. Edges and the Ø1.6 hole polished: the wire runs here'])),
('wire_brake',dict(d=(0,0,None),v=[['front','left'],['top']],n=['Zero: wire hole','Window 12.4 x 23.4 +0.2: measure the bought servo first','Wire hole: both ends rounded and polished. Top of the small block polished',T])),
('brake_side',dict(v=[['front','left','right']],n=['Two equal pieces','Top edges rounded R1.5 and polished'])),
('brake_roof',dict(fin='copper anodized, 10 µm',d=(0,0,None),fit={'9':' +0.1'},v=[['front','left'],['top']],n=['Zero: eyelet hole','Measure the bought eyelet first','Top edges rounded R1.5 and polished',T])),
('servo_tab',dict(v=[['front','left','right'],['top','back']],n=['Window 12.4 x 23.4 +0.2: measure the bought servo first',T])),
('lock_pin',dict(d=(None,None,None),mat='Silver steel 1.2210 (115CrV3)',v=[['front','left'],['top']],dia={'4':' h6'},n=['Tip: chamfer 0.8 x 45°','The pin must fall through a 4.1 mm hole by its own weight','Tap M2 before hardening. Harden to about 58 HRC, then grind','Bought ground silver steel rod Ø4 h6 may be used without hardening'],fin='hardened, ground')),
('scoop_body',dict(d=(0,-8,None),v=[['front',('left',0,mid)],['top','bottom']],n=['Zero: axis of the round boss. Boss Ø48.4 h9 (R24.2), smooth, Ra 0.8: the scroll disc turns on it','Motor bore E: 16.5 ±0.03 from the boss axis. This is the distance of the gears',T])),
('scoop_neck',dict(v=[['front','left'],['top','bottom']],n=['Lower end square to the back face within 0.05',T])),
('finger_plate',dict(d=(0,0,None),v=[['top','right'],['front']],noslant=('top',),n=['Zero: middle of the hub. The three arms are equal, 120° apart','Slots 4.6 +0.1 wide, end centres at 30.5 and 64.5 mm from the middle','Holes A sit 11 mm beside the slot line, at 13.5, 28.5, 43.5 and 58.5 mm. Measure the bought MGN7 rails first','Lower face flat within 0.05. Outline: finger_plate.dxf'])),
('finger',dict(fit={'4':' H7'},v=[['front','left'],['top','right']],n=['Dowel 4 m6 x 20 is pressed into the boss and stands out 14 mm','Grip face straight within 0.05. The soft pad is glued under the ledge'])),
('guide_bracket',dict(v=[['front','left','back'],['top','bottom']],n=[T])),
('guide_foot',dict(fin='copper anodized, 10 µm',fit={'9':' +0.1'},v=[['front','left'],['top']],n=['Hole B at 14 mm takes the bought ceramic eyelet (body about Ø8.8): measure it first'])),
('wire_board',dict(d=(0,None,None),v=[['front','left']],n=['Zero of the width: middle of the machine','Flat within 0.3','Match the two holes for the tensioner to the tensioner that you bought'])),
('spring_arm',dict(d=(0,0,None),fit={'5.1':' +0.05'},v=[['top'],['front']],noslant=('top',),n=['Zero: pivot hole. Sides are tangent to the end radii','The arm turns on a shoulder screw Ø5',T])),
('wire_stand',dict(d=(0,0,None),v=[['top','left'],['front']],n=['Zero in the middle'])),
('spool_cheek',dict(d=(0,None,None),v=[['front','left'],['bottom']],n=['Zero in the middle of the width','Slot 10.4 +0.2: fit it to the real spool axle, 0.3 mm play',T])),
('filament_arm',dict(v=[['front','left'],['top','bottom']],n=[])),
('filament_drop',dict(fit={'20':' H8'},v=[['front','left','right'],['top']],n=['The rod end sits in the Ø20 recess without play',T])),
('filament_rod',dict(v=[['front','left','right']],dia={'20':' h8'},n=[T])),
('scroll_disc',dict(d=(0,0,None),v=[[('bottom',None,'From below (groove side)')],['front']],norad=('bottom','front'),noslant=('bottom','front'),n=[
 'Three equal spiral grooves, 120° apart, 4.3 +0.1 wide, 3 deep, for steel pins Ø4',
 'Centre line of a groove: radius = 30.5 + 0.1 x angle, angle from 0° to 337° (mm and degrees)',
 'Radius at angle: 30.5 at 0°, 39.5 at 90°, 48.5 at 180°, 57.5 at 270°, 64.2 at 337°',
 'Inner teeth: 50 teeth, module 1, 20°, no profile shift, tips bored to Ø48.5 H8, root Ø52.5',
 'Check of the teeth: distance between two pins Ø1.75 is 47.39 mm, +0.05 to +0.15',
 'Teeth by wire cutting or shaping. Outline of teeth and grooves: scroll_disc.dxf',
 'Mates with a bought steel pinion, module 1, 17 teeth, at 16.5 mm centre distance',
 'Outside Ø136. Hard anodize 20 to 30 µm after machining, then check bore and grooves'],fin='hard anodized, black')),
('wheel_post',dict(d=(0,0,None),v=[['front','left'],['top']],n=['Four pieces, only the length changes: 21 mm (1 piece), 24 mm (2 pieces), 26 mm (1 piece). Length ±0.05','Both ends square to the axis within 0.05','M4, 9 deep, in both ends',T])),
('tension_pad',dict(d=(0,0,None),v=[['front','left'],['top']],n=['Thickness: 3 mm in the model. Turn it to the thickness that brings the groove of the bought tensioner in line with the wheels','Both faces parallel within 0.05'])),
('inlet_block',dict(fin='copper anodized, 10 µm',fit={'9':' +0.1'},v=[['left','front','back'],['top']],n=['Measure the bought eyelet first (body about Ø8.8)',T])),
]
DATE='25 Dec 2026'
# flat plates whose outline can be cut by laser or water jet: direction of the thickness, thickness in mm
FLAT={'dock':('x',6),'brake_side':('x',4),'brake_roof':('z',5),'servo_tab':('x',4),'finger_plate':('z',5),'guide_bracket':('y',5),'guide_foot':('z',8),'wire_board':('y',5),'spring_arm':('z',4),'wire_stand':('z',5),'spool_cheek':('y',8),'filament_arm':('z',6),'filament_drop':('x',8),'tension_pad':('z',3)}
def build(only=None):
    out=[]; N=len(SP); no=0
    miss=set(PJ)-{n for n,_ in SP}; assert not miss,miss
    for n,sp in SP:
        no+=1
        if only and n not in only: continue
        p=Part(ST+n+'.step'); q=PJ[n]; d=sp.get('d') or (None,)*3; d=tuple(p.lo[i] if d[i] is None else d[i] for i in range(3))
        spec=dict(title=q['title'],file=n+'.step',material=sp.get('mat',AL),qty=q['quantity'],mass=f"{q['mass_g']:.0f} g" if q['mass_g']>=10 else f"{q['mass_g']:.1f} g",date=DATE,notes=sp['n'],views=sp['v'],datum=d,finish=sp.get('fin','black anodized, 10 µm'),**{k:sp[k] for k in ('fit','holes','dia','norad','noslant','noplanes','scale','plainholes') if k in sp})
        out.append(auto(p,spec,no,N))
    return out

def cover():
    import base64
    def img(p,w):
        from PIL import Image,ImageChops; import io
        im=Image.open(p).convert('RGB'); bb=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox(); im=im.crop(bb); im.thumbnail((1800,1800)); b=io.BytesIO(); im.save(b,'JPEG',quality=88); return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode(),im.size
    o=['<rect x="10" y="10" width="400" height="277" class="fr"/>','<text x="18" y="27" style="font-size:10px;font-weight:700">Workshop drawings: stator print and wind machine</text>',f'<text x="18" y="35" style="font-size:4px">{len(SP)} drawings, {sum(PJ[n]["quantity"] for n,_ in SP)} pieces, {sum(PJ[n]["quantity"]*PJ[n]["mass_g"] for n,_ in SP)/1000:.1f} kg finished metal. {DATE}. Design values: nobody has built this machine yet.</text>']
    u,(w,h)=img(HERE+'workshop_parts.png',0); k=min(176/w,150/h); o.append(f'<image href="{u}" x="228" y="42" width="{w*k:.1f}" height="{h*k:.1f}"/><text x="228" y="{46+h*k:.1f}" style="font-size:3.4px">Green: parts for the workshop. Faint: bought or printed parts.</text>')
    y=44; X=[18,30,92,110,150,170]
    for x,t in zip(X,['No.','Part','Pieces','Material','Mass','Main work']): o.append(f'<text x="{x}" y="{y}" class="th">{t}</text>')
    W={'hollow_shaft':'lathe, polish','lock_pin':'lathe, grind','filament_rod':'lathe','scroll_disc':'mill, wire cut, anodize','needle_housing':'mill, bore'}
    for i,(n,sp) in enumerate(SP):
        q=PJ[n]; y+=6.4; m=sp.get('mat','Aluminium').split(' (')[0]; o.append(f'<line x1="18" y1="{y-4.3}" x2="220" y2="{y-4.3}" class="t"/>')
        for x,t in zip(X,[f'{i+1:02d}',q['title'],q['quantity'],m,f"{q['mass_g']:.0f} g",W.get(n,f'laser {FLAT[n][1]} mm, drill' if n in FLAT else 'mill')]): o.append(f'<text x="{x}" y="{y}" class="tv">{html.escape(str(t))}</text>')
    N=['Read first','1. Drawing and STEP file have the same name. STEP: shape. Drawing: fits, threads, surfaces.','2. If they do not agree, stop and ask. Do not guess.','3. Buy motors, bearings, rails, servos, eyelets and pins first. Measure them, then cut the metal.','4. Order of work: 01 to 03 together (one jig for the pin holes), then 06 to 13, then 14 to 17 and 27, last the rest.','5. Hardest part: 27, scroll disc. The teeth need wire cutting or shaping. If the workshop cannot do it,','    only this part goes to a gear or wire-cutting shop, with scroll_disc.dxf.','6. Numbers beside a view are distances from the zero point, not from the last number.','7. Print each part once in plastic and try it on the machine before the metal is cut.','8. Marked “laser”: the outline comes from a laser or water jet, flat_parts/NAME.dxf.','    Drill, countersink and tap after that.','9. Fits (H7, F8) are sizes after anodizing. Cover threads and fits, or ream them again.','10. Black everywhere; copper colour only on the three parts that hold an eyelet of the wire.']
    y=205
    for i,t in enumerate(N): o.append(f'<text x="228" y="{y+i*6.1:.1f}" style="font-size:{4.4 if i==0 else 3.4}px;{"font-weight:700" if i==0 else ""}">{t}</text>')
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297" width="420mm" height="297mm">'+''.join(o)+'</svg>'
def dxf(out):
    """Outlines for laser or water jet: the cut through each flat plate where it is fullest, so without edge holes and countersinks"""
    import ezdxf; from ezdxf.units import MM; from OCP.gp import gp_Pln
    os.makedirs(out+'flat_parts',exist_ok=True); rows=[]
    for n in ('scroll_disc','finger_plate',*[k for k in FLAT if k!='finger_plate']):
        s=cq.importers.importStep(ST+n+'.step').val(); b=s.BoundingBox(); lo=(b.xmin,b.ymin,b.zmin); L=(b.xlen,b.ylen,b.zlen)
        ax,t=(FLAT[n] if n in FLAT else ('z',None)); k='xyz'.index(ax); pl={'x':'YZ','y':'XZ','z':'XY'}[ax]; best=None
        for f in ([.2] if n=='scroll_disc' else [.08,.2,.35,.5,.65,.8,.92]):
            o=[0,0,0]; o[k]=(-6.5 if n=='scroll_disc' else lo[k]+f*L[k]); w=cq.Workplane(pl,origin=tuple(o)); sec=w.add(s).section(); a=sum(x.Area() for x in sec.faces().vals())
            if best is None or a>best[0]+1e-6: best=(a,sec,w)
        p=out+('' if n in('scroll_disc','finger_plate') else 'flat_parts/')+n+'.dxf'; flat=best[1]
        # turn the plate flat, so that the outline lies in X and Y
        v=flat.val() if ax=='z' else (flat.val().rotate(cq.Vector(0,0,0),cq.Vector(1,0,0),-90) if ax=='y' else flat.val().rotate(cq.Vector(0,0,0),cq.Vector(0,1,0),-90))
        v=v.translate(cq.Vector(0,0,-v.BoundingBox().zmin)); cq.exporters.exportDXF(cq.Workplane('XY').add(v),p); rows.append((n,t,round(best[0])))
    return rows
if __name__=='__main__':
    S=build(sys.argv[2:]); S=S if len(sys.argv)>2 else [cover()]+S; pdf(S,sys.argv[1])
