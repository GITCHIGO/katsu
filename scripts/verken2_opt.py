"""Zoekt per setup de filtercombinatie met het hoogste gem. R op het speelveld (min 100 trades, gulzig: telkens
de waarde weglaten die het meest helpt) en meet dezelfde combinatie op de controle. Alleen verkenning.
Gebruik: python scripts/verken2_opt.py <all.json> <uit.json>"""
import json, numpy as np, pandas as pd, sys
D=json.load(open(sys.argv[1]))
FEAT={"RG":["markt","richting","trend_m15","trend_h1","trend_h4","trend_d1","sessie","uur","weekdag","volatiliteit","nfp_dag","sweep_dag","sl_atr","kosten","niveau","wick","aanrakingen","rr_plan"],
      "TS":["markt","richting","trend_m15","trend_h1","trend_h4","trend_d1","sessie","uur","weekdag","volatiliteit","nfp_dag","sweep_dag","sl_atr","kosten","leeftijd","diepte","samenval","rond_getal"]}
MINN=100
def prep(df):
    df=df.sort_values("fill",kind="stable").reset_index(drop=True)
    return df, df.markt.map({"EURUSD":0,"GBPUSD":1,"XAUUSD":2}).to_numpy(), df.fill.to_numpy(), df.exit.to_numpy(), df.r.to_numpy()
def ev(P, mask):
    df,mk,f,x,r=P; last=[-1,-1,-1]; s=0.0; n=0; rs=[]
    for i in np.nonzero(mask)[0]:
        m=mk[i]
        if f[i]<last[m]: continue
        last[m]=x[i]; rs.append(r[i])
    return np.array(rs)
def tstat(df, mask):
    # geclusterd per week op de behouden trades
    P=prep(df); dd,mk,f,x,r=P; last=[-1,-1,-1]; keep=[]
    for i in np.nonzero(mask[ dd.index ] if False else mask)[0]:
        m=mk[i]
        if f[i]<last[m]: continue
        last[m]=x[i]; keep.append(i)
    rr=r[keep]; wk=((14610+f[keep]//1440+3)//7); m=rr.mean()
    d=pd.Series(rr-m).groupby(wk).sum().to_numpy(); return len(rr), m, m/(np.sqrt((d**2).sum())/len(rr)), dd.rp.to_numpy()[keep]
out={}
for k in ("RG","TS"):
    df=pd.DataFrame(D[k]); S=df[df.per==1]; C=df[df.per==0]
    PS=prep(S); PC=prep(C)
    vals={f:sorted(df[f].astype(str).unique()) for f in FEAT[k]}
    on={f:set(v) for f,v in vals.items()}
    colS={f:PS[0][f].astype(str).to_numpy() for f in FEAT[k]}
    def maskS(on): 
        m=np.ones(len(PS[0]),bool)
        for f in FEAT[k]: m&=np.isin(colS[f],list(on[f]))
        return m
    tried=1; cur=ev(PS,maskS(on)).mean(); steps=[]
    while True:
        best=None
        for f in FEAT[k]:
            if len(on[f])<=1: continue
            for v in on[f]:
                o2={g:(s-{v} if g==f else s) for g,s in on.items()}
                rs=ev(PS,maskS(o2)); tried+=1
                if len(rs)>=MINN and (best is None or rs.mean()>best[0]): best=(rs.mean(),f,v,len(rs))
        if best is None or best[0]<=cur+1e-9: break
        cur=best[0]; on[best[1]].discard(best[2]); steps.append(best)
    sel={f:sorted(on[f]) for f in FEAT[k] if len(on[f])<len(vals[f])}
    def full_mask(df):
        m=np.ones(len(df),bool)
        for f in FEAT[k]: m&=df[f].astype(str).isin(on[f]).to_numpy()
        return m
    Ss=PS[0]; Cc=PC[0]
    nS,mS,tS,rpS=tstat(Ss,full_mask(Ss)); nC,mC,tC,rpC=tstat(Cc,full_mask(Cc))
    thr=max(2,np.sqrt(2*np.log(tried)))
    print(f"\n=== {k}: {len(steps)} stappen, {tried} combinaties geprobeerd, t-drempel {thr:.2f}")
    for f,v in sel.items(): print(f"  {f}: {', '.join(v)}")
    print(f"  speelveld: {nS} trades, {mS:+.3f}R, t {tS:+.2f}, placebo {np.nanmean(rpS):+.3f}")
    print(f"  controle : {nC} trades, {mC:+.3f}R, t {tC:+.2f}, placebo {np.nanmean(rpC):+.3f}")
    out[k]={"sel":sel,"tried":tried,"S":[nS,mS,tS],"C":[nC,mC,tC]}
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False)
