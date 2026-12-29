"""ADR 0223. Does the sentence help decide each word's role?

Compares the session's rule, the most common role of a word, with a small
trigram model counted from the same pinned EWT training file. Blocks of 200
sentences are held out. A probe only. Run from the repository root.
"""
import collections,math,random
def load(p):
    out=[];s=[]
    for l in open(p,encoding='utf-8'):
        if l=='\n':
            if s: out.append(s)
            s=[]
        elif l[0]!='#':
            f=l.split('\t')
            if f[0].isdigit(): s.append((f[1].lower(),f[3]))
    return out
D=load('data_sources/archives/ewt/en_ewt-ud-train.conllu'); 
# contiguous blocks so a document is not split across both sides
T=[s for i,s in enumerate(D) if i//200%10!=9]; V=[s for i,s in enumerate(D) if i//200%10==9]
w=collections.defaultdict(collections.Counter); tr=collections.defaultdict(collections.Counter); tags=collections.Counter()
suf=collections.defaultdict(collections.Counter)
for s in T:
    a=b='<s>'
    for x,t in s: w[x][t]+=1; tr[a,b][t]+=1; tr[b][t]+=1; tags[t]+=1; suf[x[-3:]][t]+=1; a,b=b,t
    tr[a,b]['</s>']+=1; tr[b]['</s>']+=1
top=lambda x:w[x].most_common(1)[0][0] if x in w else 'NOUN'
K=list(tags); N=sum(tags.values())
def pt(a,b,t):
    x,y=tr[a,b],tr[b]; nx,ny=sum(x.values()),sum(y.values())
    return math.log(.6*(x[t]/nx if nx else 0)+.35*(y[t]/ny if ny else 0)+.05*(tags[t]/N if t in tags else 1/20)+1e-9)
def em(x):
    c=w[x] if x in w else suf[x[-3:]] if sum(suf[x[-3:]].values())>2 else tags
    n=sum(c.values()); k=.02 if x in w else .5   # rare words may have unseen roles
    return {t:math.log((c[t]+k*(n**.5)*tags[t]/N)/(n)/tags[t]) for t in K}
def vit(s):
    B={('<s>','<s>'):(0,[])}
    for x,_ in s:
        e=em(x); M={}
        for (a,b),(p,h) in B.items():
            for t in K:
                q=p+pt(a,b,t)+e[t]
                if (b,t) not in M or q>M[b,t][0]: M[b,t]=(q,h+[t])
        B=dict(sorted(M.items(),key=lambda z:-z[1][0])[:12])
    return max(B.values(),key=lambda z:z[0])[1]
n=u=c=0; conf=collections.Counter(); amb=au=ac=0; full=fu=0
for s in V:
    h=vit(s); ok=okc=True
    for (x,t),g in zip(s,h):
        if t in('PUNCT','SYM','X','NUM'): continue
        n+=1; a=top(x)==t; b=g==t; u+=a; c+=b; ok&=a; okc&=b
        if not a: conf[t+' read as '+top(x)]+=1
    full+=ok; fu+=okc
print(f'words {n}: most common role right {u/n:.3f}, with context {c/n:.3f}; whole sentences {full/len(V):.2f} -> {fu/len(V):.2f} of {len(V)}'); print(conf.most_common(8))
for x in ['i own 3 bikes','my daughter drew seven pictures of horses today','i baked 36 cookies for the school bake sale','just did a pantry check','did 6 laps before breakfast','there are 9 marbles in that jar','since then we have eaten 4 of them','did i tell you']:
    q=[(z,'') for z in x.split()]; h=vit(q); print(' '.join(f'{z}/{top(z)}'+('' if top(z)==g else f'→{g}') for (z,_),g in zip(q,h)))
