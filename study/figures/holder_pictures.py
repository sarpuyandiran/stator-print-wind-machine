import vtk,numpy as np,sys
F='job/'  # folder with stator.stl and tower.stl, written by make_job.js
def load(n,centre,rot=0,up=0):
    r=vtk.vtkSTLReader();r.SetFileName(F+n);r.Update();b=r.GetOutput().GetBounds()
    t=vtk.vtkTransform();t.PostMultiply()
    t.Translate(-(b[0]+b[1])/2,-(b[2]+b[3])/2,-b[4])
    t.RotateZ(rot);t.Translate(0,0,up)
    f=vtk.vtkTransformPolyDataFilter();f.SetTransform(t);f.SetInputConnection(r.GetOutputPort())
    c=vtk.vtkCleanPolyData();c.SetInputConnection(f.GetOutputPort());c.Update();return c.GetOutput()
def scene(items,pos,foc,scale,out,size,cut=False,up=(0,0,1)):
    R=vtk.vtkRenderer();R.SetBackground(1,1,1);W=vtk.vtkRenderWindow();W.SetOffScreenRendering(1);W.SetSize(*size);W.SetMultiSamples(8);W.AddRenderer(R)
    for m,c,cc in items:
        ac=[]
        if cut:
            pl=vtk.vtkPlane();pl.SetOrigin(0,0,0);pl.SetNormal(0,1,0);pc=vtk.vtkPlaneCollection();pc.AddItem(pl);k=vtk.vtkClipClosedSurface();k.SetInputData(m);k.SetClippingPlanes(pc);k.SetScalarModeToColors();k.SetBaseColor(*c);k.SetClipColor(*cc);k.Update();m=k.GetOutput()
        n=vtk.vtkPolyDataNormals();n.SetInputData(m);n.SetFeatureAngle(28);n.SplittingOn();n.Update()
        p=vtk.vtkPolyDataMapper();p.SetInputData(n.GetOutput());p.SetScalarVisibility(cut)
        a=vtk.vtkActor();a.SetMapper(p);a.GetProperty().SetColor(*c);a.GetProperty().SetAmbient(.25);a.GetProperty().SetDiffuse(.75);R.AddActor(a)
        e=vtk.vtkFeatureEdges();e.SetInputData(m);e.SetFeatureAngle(50);e.BoundaryEdgesOff();e.ManifoldEdgesOff();e.NonManifoldEdgesOff();e.ColoringOff();ep=vtk.vtkPolyDataMapper();ep.SetInputConnection(e.GetOutputPort());ep.ScalarVisibilityOff();ea=vtk.vtkActor();ea.SetMapper(ep);ea.GetProperty().SetColor(.2,.18,.15);ea.GetProperty().SetLineWidth(1.0);R.AddActor(ea)
    C=R.GetActiveCamera();C.ParallelProjectionOn();C.SetFocalPoint(*foc);C.SetPosition(*(np.array(foc)+300*np.array(pos)));C.SetViewUp(*up);C.SetParallelScale(scale);R.ResetCameraClippingRange()
    L=vtk.vtkLight();L.SetLightTypeToCameraLight();L.SetPosition(-.6,.8,1);L.SetIntensity(.55);R.AddLight(L);L2=vtk.vtkLight();L2.SetLightTypeToHeadlight();L2.SetIntensity(.75);R.AddLight(L2)
    W.Render();g=vtk.vtkWindowToImageFilter();g.SetInput(W);g.ReadFrontBufferOff();g.Update();w=vtk.vtkPNGWriter();w.SetFileName(out);w.SetInputConnection(g.GetOutputPort());w.Write()
T=(.85,.80,.68);S=(.42,.46,.50);H=float(sys.argv[2]) if len(sys.argv)>2 else 30
if __name__=='__main__':
    t=load('tower.stl',False,47);s=load('stator.stl',True,47,H+28)
    scene([(t,T,T),(s,S,S)],(-.2,-1,.6),(0,0,43),57,'apart.png',(1050,1250))
    t=load('tower.stl',False,125);s=load('stator.stl',True,125,H)
    scene([(t,T,(.78,.74,.66)),(s,S,(.55,.58,.62))],(0,-1,.12),(0,0,29),32.5,'cut.png',(1600,1150),True)
