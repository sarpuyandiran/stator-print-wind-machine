import sys
prev=None;bad={}
for n,l in enumerate(open(sys.argv[1])):
    a=l.split();k=1 if a[0]=='-' else 2;t=' '.join(a[:k]);x,y,z=map(float,a[k:k+3])
    if prev and prev[0]==t and t!='-':
        px,py,pz=prev[1:];lat=abs(x-px)>.01 or abs(y-py)>.01
        for q in range(11):
            X=prev[1]+(x-prev[1])*q/10;Y=prev[2]+(y-prev[2])*q/10;Z=prev[3]+(z-prev[3])*q/10
            if t!='tool T2' and Z>109 and 80<X<140 and 101<Y<172: bad.setdefault((t,'wire guide zone high'),[]).append((n,round(X),round(Y),round(Z)))
            if t=='tool T2' and Z>90 and 71<X<159 and 127<Y<216: bad.setdefault((t,'guide'),[]).append((n,round(X),round(Y),round(Z)))
            if Y<-1 and Z>4.01 and not 32<=X<=60: bad.setdefault((t,'front strip'),[]).append((n,round(X),round(Y),round(Z)))
            if t=='tool T3' and not 38<=X<=262: bad.setdefault((t,'X'),[]).append((n,X))
    prev=(t,x,y,z)
print(bad and {k:(len(v),v[:3]) for k,v in bad.items()} or 'all travel rules kept')
