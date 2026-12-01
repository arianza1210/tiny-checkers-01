import json,os,urllib.request as U
E=os.environ["MAKEFUN_ENV_URL"]
Q=[i for i in range(64)if(i+i//8)%2<1]
S={s:i for i,s in enumerate(Q)}
N=["abcdefgh"[s%8]+str(s//8+1)for s in Q]
B=2**64-1
f7=int("7F"*8,16);f0=int("FE"*8,16);g7=int("3F"*8,16);g0=int("FC"*8,16)
D=((9,f7),(7,f0),(-9,f0),(-7,f7))
A=((9,g7),(7,g0),(-9,g0),(-7,g7))
M=[0]*64;K=[0]*64
for s in range(64):
 r,f=s//8,s%8
 if(r+f)%2<1:
  M[s]=100+4*r+(8 if r<1 and f in(0,6)else 0)
  K[s]=170+4*min(r,7-r,f,7-f)
MW=[M[63-s]for s in range(64)];KW=[K[63-s]for s in range(64)]
def P(p):
 g=p.split();b=k=w=v=0
 for i,c in enumerate(g[0]):
  if c!=".":
   x=1<<Q[i]
   if c=="b":b|=x
   elif c=="B":k|=x
   elif c=="w":w|=x
   else:v|=x
 return b,k,w,v,g[1]=="b"
def H(x,o):return((x<<o)if o>0 else(x>>-o))&B
def V(o,j):
 t=A if j else D
 return t[:2]if o<1 else(t[2:]if o<2 else t)
def G(b,k,w,v,bl):
 if bl:m,kk,t,o=b,k,w|v,0
 else:m,kk,t,o=w,v,b|k,1
 O=b|k|w|v;ca=[];x=m|kk
 while x:
  l=x&-x;x^=l;s=l.bit_length()-1
  z=2 if l&kk else o;st=[(s,0,(s,),z)]
  while st:
   u,got,p,z=st.pop();mv=0
   for d,a in V(z,1):
    if not 1<<u&a:continue
    j2=u+d;e=u+d*2
    if not 0<=e<64:continue
    q=1<<j2
    if not q&t or q&got:continue
    if(1<<e)&(O|got):continue
    mv=1;np=p+(e,)
    if z<2 and((e//8>6)if o<1 else(e//8<1)):ca.append((s,e,got|q,np))
    else:st.append((e,got|q,np,z))
   if not mv and got:ca.append((s,p[-1],got,p))
 if ca:return ca
 out=[]
 for d,a in V(o,0):
  x=m&a
  if x:
   y=H(x,d)&~O
   while y:
    l=y&-y;y^=l;e=l.bit_length()-1
    out.append((e-d,e,0,None))
 for d,a in D:
  x=kk&a
  if x:
   y=H(x,d)&~O
   while y:
    l=y&-y;y^=l;e=l.bit_length()-1
    out.append((e-d,e,0,None))
 return out
def Y(b,k,w,v,bl,y):
 s,e,t,_=y;x=1<<s;z=1<<e
 if bl:
  b=(b&~x)&~t;k=(k&~x)&~t
  if e//8>6:k|=z
  else:b|=z
  w&=~t;v&=~t
 else:
  w=(w&~x)&~t;v=(v&~x)&~t
  if e//8<1:v|=z
  else:w|=z
  b&=~t;k&=~t
 return b,k,w,v,not bl
def S1(b,k,w,v):
 s=0
 for x,t,m in((b,M,1),(k,K,1),(w,MW,-1),(v,KW,-1)):
  while x:
   l=x&-x;x^=l;s+=m*t[l.bit_length()-1]
 O=b|k|w|v;q=0
 for d,a in D[:2]:q+=(H(b&a,d)&~O).bit_count()
 for d,a in D[2:]:q-=(H(w&a,d)&~O).bit_count()
 for d,a in D:q+=(H(k&a,d)&~O).bit_count()-(H(v&a,d)&~O).bit_count()
 return s+2*q
Z=30000;nd=0;LM=0;T={}
def F(b,k,w,v,bl,d,al,be,p):
 global nd
 nd+=1;ky=(b,k,w,v,bl);h=T.get(ky);tm=None
 if h:
  y,d0,f,tm=h
  if d0>=d:
   if f<1:return y
   if f<2:
    if y>=be:return y
    if y>al:al=y
   else:
    if y<=al:return y
    if y<be:be=y
   if al>=be:return y
 if nd>LM:
  s=S1(b,k,w,v)
  return s if bl else-s
 mv=G(b,k,w,v,bl)
 if not mv:return-Z+p
 if d<1:
  if mv[0][2]and p<53:d=1
  else:
   s=S1(b,k,w,v)
   return s if bl else-s
 if tm:
  fr=[y for y in mv if y[:2]==tm]
  if fr:mv=fr+[y for y in mv if y[:2]!=tm]
 bs=-Z;bm=None;o0=al;f1=1
 for y in mv:
  n=Y(b,k,w,v,bl,y)
  if f1:
   q=-F(n[0],n[1],n[2],n[3],n[4],d-1,-be,-al,p+1);f1=0
  else:
   q=-F(n[0],n[1],n[2],n[3],n[4],d-1,-al-1,-al,p+1)
   if al<q<be:q=-F(n[0],n[1],n[2],n[3],n[4],d-1,-be,-q,p+1)
  if q>bs:bs=q;bm=y[:2]
  if bs>al:al=bs
  if al>=be:break
 if nd<=LM:T[ky]=(bs,d,1 if bs>=be else(2 if bs<=o0 else 0),bm)
 return bs
def W(p,bu):
 global nd,LM,T
 b,k,w,v,bl=P(p);LM=bu;T={}
 mv=G(b,k,w,v,bl)
 if not mv:return None
 od=mv
 for d in range(1,28):
  nd=0;al=-Z;sc=[]
  for y in od:
   n=Y(b,k,w,v,bl,y)
   q=-F(n[0],n[1],n[2],n[3],n[4],d-1,-Z,-al,1)
   sc.append((q,y))
   if q>al:al=q
  if nd>bu:break
  sc.sort(key=lambda x:-x[0]);od=[y for _,y in sc]
 return od[0]
def R(p,o):
 return json.load(U.urlopen(U.Request(E+p,data=json.dumps(o).encode(),headers={"content-type":"application/json"})))
bu=7000;g=R("/game",{})
while 1:
 st=g.get("status")
 if st=="done":break
 if st!="your_move":g=R("/game",{});continue
 lg=g.get("legal_moves")or[]
 y=W(g["position"],max(1400,bu-50*int(g.get("plies")or 0)))
 o="".join(N[S[s]]for s in(y[3]or y[:2]))if y else lg[0]
 if o not in lg:o=lg[0]
 g=R("/move",{"game":g["game"],"move":o})
