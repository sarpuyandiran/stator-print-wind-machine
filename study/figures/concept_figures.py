# Figures 1 and 2: pictures of the 3D design model with names. HB: pictures of the model, FR: frames of the film of the model
from PIL import Image
import numpy as np, matplotlib.pyplot as plt
HB='pictures/';FR='frames/'
def lab(ax,t,xy,tx,ha='center',va='center'):
    ax.annotate(t,xy,tx,ha=ha,va=va,fontsize=7,arrowprops=dict(arrowstyle='-',lw=.7,color='k',shrinkA=1,shrinkB=0),zorder=9)
def show(ax,im): ax.imshow(im);ax.axis('off')
def fig1():
    fig=plt.figure(figsize=(7.2,5.9));gs=fig.add_gridspec(2,1,height_ratios=[3.25,1.25],hspace=.1,left=.005,right=.995,top=.965,bottom=.05)
    top=gs[0].subgridspec(1,2,width_ratios=[1,1.12],wspace=.03)
    a=fig.add_subplot(top[0]);im=np.asarray(Image.open(HB+'overview_open.png').convert('RGB'))[130:1700,150:1640];show(a,im)
    o=lambda x,y:(2*x-150,2*y-130)
    a.set_ylim(im.shape[0],-120);a.set_xlim(-60,1620)
    lab(a,'wire spool',o(620,170),(1330,-40));lab(a,'wire guide and tensioner',o(400,190),(560,-60));lab(a,'filament spools',o(165,340),(130,270))
    lab(a,'gripper',o(680,445),(1530,800));lab(a,'print bed',o(600,620),(1330,1540));lab(a,'stator on holder',o(440,585),(330,1545))
    b=fig.add_subplot(top[1]);im=np.asarray(Image.open(HB+'docks.png').convert('RGB'))[180:1060,300:1800];show(b,im);b.set_ylim(1230,-60)
    s=2000/900
    for t,x in(('T3\ngripper',300),('T2\nneedle',440),('T1\nunfilled PLA',563),('T0\niron-filled PLA',697)): b.text(s*x-300,905,t,ha='center',va='top',fontsize=7)
    st=gs[1].subgridspec(1,5,wspace=.04);T=['1  Print stator','2  Print holder','3  Cool bed, grip stator','4  Place on holder','5  Wind']
    for i,(t,l) in enumerate(zip(['3.2','8.5','14','18.5','29'],T)):
        c=fig.add_subplot(st[i]);show(c,np.asarray(Image.open(f'{FR}f_{t}.png').convert('RGB').crop((285,370,695,740))));c.text(.5,-.04,l,transform=c.transAxes,ha='center',va='top',fontsize=7)
        if i==0: panel_letter(c,'c',dx=0,dy=1.03)
    panel_letter(a,'a',dx=.0,dy=.97);panel_letter(b,'b',dx=.0,dy=.97);return fig
def fig2(D=''): # pictures from holder_pictures.py
    fig,(a,b)=plt.subplots(1,2,figsize=(7.1,3.4),gridspec_kw=dict(width_ratios=[1,1.32],wspace=.02,left=.0,right=1,top=.97,bottom=.0))
    im=np.asarray(Image.open(D+'apart.png').convert('RGB'));show(a,im);a.set_xlim(-330,1290);a.set_ylim(1250,-30)
    lab(a,'stator',(120,330),(-190,330));lab(a,'split snap-fit\nnose',(300,700),(-160,620));lab(a,'grooves',(270,880),(-190,790));lab(a,'pegs',(110,890),(-190,980));lab(a,'pegs',(180,1000),(-190,980));lab(a,'foot',(105,1080),(-190,1170));lab(a,'clamp\nblock',(600,1140),(1130,1150))
    im=np.asarray(Image.open(D+'cut.png').convert('RGB'));show(b,im);b.set_ylim(1150,-40);b.set_xlim(-90,1700)
    b.text(210,390,'stator',ha='center',va='center',fontsize=7,color='w');b.text(760,850,'holder',ha='center',va='center',fontsize=7)
    lab(b,'nose',(470,90),(130,60));lab(b,'grooves for\nthree phases',(1252,660),(1600,600));lab(b,'groove for the\nfirst wire end',(1252,712),(1600,800));lab(b,'pegs',(262,745),(20,850));lab(b,'foot',(1420,1052),(1640,980))
    panel_letter(a,'a',dx=0,dy=.95);panel_letter(b,'b',dx=0,dy=.95);return fig
