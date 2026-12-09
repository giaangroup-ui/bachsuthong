# Xếp hạng "tin nóng" + thứ tự danh sách phát (PHẢI khớp hàm ord() trong index.html)
import re, time, math, unicodedata, os
STOP=set("cua va cac cho voi trong duoc nhung nay mot nguoi khong da co la tu theo khi ve tai den se hon nam ngay thang sau nhu de vao ra lai nhieu cung dang viec tren the nhat bi the of to in and a for on is with at as by from new that after this are was will has have its it how what why who".split())
HOTW=re.compile(r"khẩn|nóng|gây sốt|xôn xao|ồn ào|viral|bất ngờ|kỷ lục|sập|lao dốc|tăng vọt|bùng nổ|chấn động|breaking|urgent|record|plunge|soar|surge|crash|紧急|突发|暴跌|飙升|创纪录",re.I)
def norm(s):
    s=unicodedata.normalize("NFD",(s or "").lower()); s="".join(c for c in s if unicodedata.category(c)!="Mn").replace("đ","d")
    return s
def toks(t):
    n=norm(t); w={x for x in re.findall(r"[a-z0-9]{3,}",n) if x not in STOP}
    cj=re.findall(r"[\u4e00-\u9fff]",n); w|={cj[i]+cj[i+1] for i in range(len(cj)-1)}
    ws=[x for x in re.findall(r"[a-z0-9]+",n) if x not in STOP]; w|={ws[i]+" "+ws[i+1] for i in range(len(ws)-1)}
    return w
def bigr(t):
    n=norm(t); ws=[x for x in re.findall(r"[a-z0-9]+",n) if x not in STOP and not x.isdigit()]
    cj=re.findall(r"[\u4e00-\u9fff]",n)
    return {ws[i]+" "+ws[i+1] for i in range(len(ws)-1)}|{cj[i]+cj[i+1] for i in range(len(cj)-1)}
def score_hot(items,now=None,text=None,minper=2):
    """tin nóng: nhiều nguồn cùng đưa (so trên 'text' — bản dịch tiếng Việt để bắt cả nguồn ngoại) hoặc từ khóa nóng + rất mới.
    Mỗi kênh có tin mới đều được bảo đảm tối thiểu 'minper' tin nổi bật (ưu tiên tin được nhiều báo đưa, nguồn uy tín, mới nhất)."""
    now=now or time.time(); text=text or (lambda x:x["title"]); R=[x for x in items if now-int(x["time"])<12*3600]
    for x in items: x.pop("hot",None)
    T={x["id"]:bigr(text(x)) for x in R}; df={}
    for v in T.values():
        for k in v: df[k]=df.get(k,0)+1
    lim=max(4,len(R)*.02); T={i:{k for k in v if df[k]<=lim} for i,v in T.items()}
    for x in R:
        srcs={y["source"] for y in R if y["source"]!=x["source"] and len(T[x["id"]]&T[y["id"]])>=2}|set(x.get("also") or [])
        age=(now-int(x["time"]))/3600; hw=bool(HOTW.search(x["title"]) or HOTW.search(text(x)))
        if len(srcs)>=2 or (srcs and (hw or age<3)) or (hw and age<3):
            x["hot"]=min(9,len(srcs)*2+(2 if hw else 0)+(1 if age<2 else 0)+1)
    if minper:
        for ch in {x["channel"] for x in items}:
            L=[x for x in items if x["channel"]==ch]; have=sum(1 for x in L if x.get("hot"))
            if have>=minper: continue
            C=[x for x in L if not x.get("hot") and now-int(x["time"])<24*3600 and not x.get("tr")=="x"]
            C.sort(key=lambda x:-(3*(int(x.get("dup") or 0)+len(x.get("also") or []))+REP.get(x["source"],60)/25+(2 if x.get("full") else 0)-(now-int(x["time"]))/3600/4))
            for x in C[:minper-have]: x["hot"]=1+min(3,int(x.get("dup") or 0)+len(x.get("also") or []))
def mix(L):
    g={}
    for x in L: g.setdefault(x["source"],[]).append(x)
    q=list(g.values()); o=[]; i=0
    while len(o)<len(L):
        for a in q:
            if i<len(a): o.append(a[i])
        i+=1
    return o
HOTN=4
def vday(t): return (int(t)+7*3600)//86400  # ngày theo giờ Việt Nam
def order(L):
    """tin nóng (tối đa HOTN) -> tin trong ngày hôm nay -> hôm qua -> cũ hơn; mỗi nhóm xen kẽ nguồn, mới trước"""
    H=sorted([x for x in L if x.get("hot")],key=lambda x:(-x["hot"],-int(x["time"])))[:HOTN]; hs={x["id"] for x in H}
    R=sorted([x for x in L if x["id"] not in hs],key=lambda x:-int(x["time"])); o=[]
    for d in sorted({vday(x["time"]) for x in R},reverse=True): o+=mix([x for x in R if vday(x["time"])==d])
    return H+o
def playlists(items):
    L=[items]+[[x for x in items if x["channel"]==c] for c in sorted({x["channel"] for x in items})]
    L+=[[x for x in items if x["channel"]==c and x.get("sub")==s] for c,s in sorted({(x["channel"],x.get("sub")) for x in items if x.get("sub")})]
    L+=[[x for x in items if x["channel"]=="bat-dong-san" and x.get("city")==cy] for cy in sorted({x.get("city") for x in items if x["channel"]=="bat-dong-san" and x.get("city")})]
    return L
def wanted(items,n,n_sub=8):
    """Chia đều tin MC theo kênh chính (mỗi kênh tối đa n, tính cả tin nóng),
    rồi bổ sung thêm tối đa n_sub bài/mục con và thành phố — tránh kênh không có mục con (thời sự, kinh tế VN, thế giới) bị lép."""
    want=[];seen=set()
    for x in sorted([x for x in items if x.get("hot")],key=lambda x:-x["hot"]):
        seen.add(x["id"]);want.append(x)
    for c in sorted({x["channel"] for x in items}):
        k=sum(1 for x in want if x["channel"]==c)
        for x in order([x for x in items if x["channel"]==c]):
            if k>=n: break
            if x["id"] in seen: continue
            seen.add(x["id"]);want.append(x);k+=1
    for c,s in sorted({(x["channel"],x.get("sub")) for x in items if x.get("sub")}):
        k=sum(1 for x in want if x["channel"]==c and x.get("sub")==s)
        for x in order([x for x in items if x["channel"]==c and x.get("sub")==s]):
            if k>=n_sub: break
            if x["id"] in seen: continue
            seen.add(x["id"]);want.append(x);k+=1
    for cy in sorted({x.get("city") for x in items if x["channel"]=="bat-dong-san" and x.get("city")}):
        k=sum(1 for x in want if x["channel"]=="bat-dong-san" and x.get("city")==cy)
        for x in order([x for x in items if x["channel"]=="bat-dong-san" and x.get("city")==cy]):
            if k>=n_sub: break
            if x["id"] in seen: continue
            seen.add(x["id"]);want.append(x);k+=1
    return want

# ---------- Chống trùng tin + uy tín nguồn + độ mới ----------
MAXAGE=68*3600  # mốc cắt khi build: 68 giờ (< 72 giờ) để dữ liệu đang chạy luôn < 72 giờ giữa 2 lượt cập nhật; app còn lọc lại 72 giờ khi hiển thị
REP={  # điểm uy tín (cao hơn = ưu tiên giữ khi trùng)
 "VnExpress":100,"Tuổi Trẻ":96,"Thanh Niên":94,"VTV":93,"Vietnamplus":92,"Reuters":99,"Bloomberg":98,"AP":97,"BBC Business":96,"BBC":96,"Xinhua":90,
 "VnEconomy":90,"CafeF":88,"VietNamNet":87,"Dân trí":86,"Tiền Phong":85,"Đầu tư Chứng khoán":85,"Vietstock":84,"Znews":82,"Báo Văn hóa":84,"Báo Xây dựng":80,
 "CNBC":92,"MarketWatch":88,"Investing.com":75,"The Guardian":93,"Variety":92,"The Hollywood Reporter":91,"Deadline":89,"Billboard":90,"Rolling Stone":88,"Pitchfork":84,"NME":82,
 "MIT Technology Review":92,"Wired":88,"The Verge":87,"TechCrunch":86,"Ars Technica":86,"OpenAI":90,"Hugging Face":85,"Google DeepMind":90,"BBC Technology":96,"Kenh14":70}
def rep(src): return REP.get(src,60)
_TRK=re.compile(r"[?&](utm_[^=&]+|fbclid|gclid|ref|rss|cmpid|source)=[^&#]*",re.I)
def canon(u):
    u=(u or "").strip().split("#")[0]; u=_TRK.sub("",u); u=re.sub(r"^https?://(www\.|m\.|amp\.)?","",u.lower())
    return re.sub(r"(\?|&)+$","",u).rstrip("/").replace("/amp/","/")
def _words(t):
    n=norm(t); return [w for w in re.findall(r"[a-z0-9]+",n) if w not in STOP and len(w)>1]
def sig(t,s=""):
    """chữ ký so khớp: unigram, shingle 2 từ, số, thực thể (từ viết hoa), CJK bigram"""
    w=_words(t); cj=re.findall(r"[\u4e00-\u9fff]",t or "")
    uni={x for x in w if len(x)>=3 and not x.isdigit()}|{cj[i]+cj[i+1] for i in range(len(cj)-1)}
    sh={w[i]+" "+w[i+1] for i in range(len(w)-1)}
    nums={x for x in re.findall(r"\d+(?:[.,]\d+)?",(t or "")+" "+(s or "")) if len(x)>=2 and x not in("2024","2025","2026")}
    ent={norm(m) for m in re.findall(r"(?<![\w])([A-ZĐ][\wÀ-ỹ]+(?:\s+[A-ZĐ][\wÀ-ỹ]+)+|[A-Z]{2,6}\d*)",(t or "")) if len(m)>2}
    return uni,sh,nums,ent
def _jac(a,b): return len(a&b)/max(1,len(a|b))
def similar(A,B):
    ua,sa,na,ea=A; ub,sb,nb,eb=B
    if not ua or not ub: return False
    ju=_jac(ua,ub); js=_jac(sa,sb); cont=len(ua&ub)/max(1,min(len(ua),len(ub)))
    shared=len(na&nb)+len(ea&eb)
    return ju>=0.5 or js>=0.4 or (ju>=0.33 and shared>=2) or (cont>=0.7 and min(len(ua),len(ub))>=4) or (ju>=0.25 and len(na&nb)>=2 and len(ea&eb)>=1)
def _shing(t):
    w=_words(t); return {w[i]+" "+w[i+1] for i in range(len(w)-1) if not (w[i].isdigit() and w[i+1].isdigit())}
def rare_same(A,B,df,N):
    """cùng một sự kiện nếu chia sẻ nhiều cụm 2 từ HIẾM (theo tần suất toàn kho) trong tiêu đề+tóm tắt,
    kèm đủ trùng từ ở tiêu đề -> bắt được tin trùng diễn đạt khác nhau mà không gộp nhầm tin cùng chủ đề"""
    lim=max(3,N*0.005); r=[k for k in A[5]&B[5] if df.get(k,0)<=lim]
    T=A[4]&B[4]; tt=len(A[6]&B[6])
    if len(T)>=4 and tt>=5 and sum(1 for k in T if df.get(k,0)<=lim)>=2: return True  # tiêu đề gần như cùng một sự kiện
    U=A[6]&B[6]
    if len(T)>=2 and len(U)>=4 and len(U)/max(1,min(len(A[6]),len(B[6])))>=0.6 and any(df.get("u:"+k,0)<=lim and not k.isdigit() for k in U): return True  # tiêu đề ngắn cùng chủ thể hiếm (vd: "SCB có chủ tịch mới")
    if len(r)<4: return False
    w=lambda S:sum(math.log(N/df[k]) for k in S if df.get(k,0)<=lim) or 1.0
    c=sum(math.log(N/df[k]) for k in r)/min(w(A[5]),w(B[5])); ts=len(T)
    return (c>=0.30 and len(r)>=5) or (c>=0.20 and len(r)>=5 and tt>=4 and ts>=1) or (c>=0.45 and len(r)>=4 and tt>=3)
def dedup(items,text=lambda x:(x["title"],x.get("summary","")),extra=None):
    """gom cụm tin gần trùng (không nối chuỗi: mỗi tin so với tin đại diện của cụm);
    mỗi cụm giữ 1 bài nguồn uy tín nhất, gắn 'dup' (số bài trùng) và 'also' (nguồn khác)."""
    key=lambda x:(rep(x["source"]),bool(x.get("full")),bool(x.get("image")),len(x.get("summary") or ""),int(x["time"]))
    order_=sorted(items,key=key,reverse=True); heads=[]; inv={}; byurl={}
    def full_sig(x):
        t,sm=text(x)[:2]; return sig(t,sm)+(_shing(t),_shing((t or "")+" . "+(sm or "")),{w for w in _words(t) if len(w)>=2})
    SG={id(x):full_sig(x) for x in order_}; df={}; N=max(1,len(order_))
    for v in SG.values():
        for k in v[5]: df[k]=df.get(k,0)+1
        for k in v[6]: df["u:"+k]=df.get("u:"+k,0)+1
    for x in order_:
        c=canon(x.get("link")); s=SG[id(x)]; h=byurl.get(c)
        if h is None:
            cand={}
            for k in s[0]:
                for j in inv.get(k,()): cand[j]=cand.get(j,0)+1
            for j,cn in sorted(cand.items(),key=lambda a:-a[1]):
                if cn<2: break
                H=heads[j]
                dt=abs(int(H[0]["time"])-int(x["time"]))
                if ((dt<2*86400 and similar(H[1][:4],s[:4])) or (dt<36*3600 and rare_same(H[1],s,df,N))) and (extra is None or extra(H[0],x)): h=j; break
        if h is None:
            h=len(heads); heads.append([x,s,[]])
            for k in s[0]: inv.setdefault(k,[]).append(h)
        else: heads[h][2].append(x)
        byurl.setdefault(c,h)
    keep=[]
    for x,_,g in heads:
        others=sorted(({y["source"] for y in g}|{z for y in [x]+g for z in (y.get("also") or [])})-{x["source"]})
        d=int(x.get("dup") or 0)+sum(1+int(y.get("dup") or 0) for y in g)
        x.pop("dup",None); x.pop("also",None)
        if d: x["dup"]=d
        if others: x["also"]=others
        keep.append(x)
    keep.sort(key=lambda x:-int(x["time"]))
    return keep
def fresh(items,now=None):
    now=now or time.time(); return [x for x in items if now-int(x["time"])<=MAXAGE]


# ---------- Chống trùng cấp SỰ KIỆN (nhiều báo/nhiều kênh cùng một câu chuyện, diễn đạt khác nhau) ----------
_SYN=[(r"encrypt\w*|cryptograph\w*|cryptic|mat ma|ma hoa","cryptox"),(r"hacker\w*|tin tac","hackerx"),(r"lawsuit|sues?|sued|kien|khoi kien","suex")]
def _tt(t):
    n=norm(t)
    for a,b in _SYN: n=re.sub(r"\b(?:"+a+r")\b",b,n)
    return {w for w in re.findall(r"[a-z0-9]+",n) if w not in STOP and len(w)>=4 and not w.isdigit()}
def topic_dedup(items,text=lambda x:(x["title"],x.get("summary","")),win=48*3600,minw=22.0):
    """Gom các bài cùng một sự kiện: chia sẻ >=4 từ HIẾM (tần suất thấp trong kho, tính cả tin lớn có nhiều báo)
    trong đó >=2 từ nằm ở cả hai tiêu đề; hoặc >=3 từ + cùng một con số quan trọng. Giữ bài nguồn uy tín nhất, ghi 'also'/'dup'.
    Chạy xuyên kênh (một sự kiện chỉ xuất hiện ở một kênh)."""
    N=len(items)
    if N<2: return items
    TT=[];TS=[];NUM=[]
    for x in items:
        t,s=text(x)[:2]; TT.append(_tt(t)); TS.append(_tt((t or "")+" "+(t or "")+" "+(s or "")))
        NUM.append({m for m in re.findall(r"\d+(?:[.,]\d+)?",(t or "")) if len(m)>=2 and m not in("2024","2025","2026","2027")})
    df={}
    for S in TS:
        for w in S: df[w]=df.get(w,0)+1
    lim=max(8,N*0.02); R=[{w for w in S if df[w]<=lim} for S in TS]
    par=list(range(N))
    def f(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    inv={}
    for i in range(N):
        for w in R[i]: inv.setdefault(w,[]).append(i)
    for i in range(N):
        cand={}
        for w in R[i]:
            for j in inv[w]:
                if j>i: cand[j]=cand.get(j,0)+1
        for j,c in cand.items():
            if c<3 or abs(int(items[i]["time"])-int(items[j]["time"]))>win or f(i)==f(j): continue
            S=R[i]&R[j]; Ti=len(S&TT[i]); Tj=len(S&TT[j]); w=sum(math.log(N/df[k]) for k in S)
            if (len(S)>=4 and Ti>=2 and Tj>=2 and w>=minw) or (len(S)>=3 and Ti>=2 and Tj>=2 and (NUM[i]&NUM[j])):
                par[f(i)]=f(j)
    G={}
    for i in range(N): G.setdefault(f(i),[]).append(items[i])
    key=lambda x:(rep(x["source"]),bool(x.get("full")),bool(x.get("image")),len(x.get("summary") or ""),int(x["time"]))
    keep=[]
    for g in G.values():
        g.sort(key=key,reverse=True); h=g[0]; rest=g[1:]
        if rest:
            others=sorted(({y["source"] for y in rest}|{z for y in g for z in (y.get("also") or [])})-{h["source"]})
            d=int(h.get("dup") or 0)+sum(1+int(y.get("dup") or 0) for y in rest); h.pop("dup",None); h.pop("also",None)
            if d: h["dup"]=d
            if others: h["also"]=others
        keep.append(h)
    keep.sort(key=lambda x:-int(x["time"]))
    return keep

# ---------- Chặn nội dung lỗi mã hóa (mojibake) trước khi dịch / tạo giọng đọc ----------
_MOJI=re.compile(r"Ã[\u0080-\u00bf]|Ä[\u0080-\u00bf]|Æ[\u00a0-\u00bf]|áº|á»|â€|Â[\u00a0-\u00bf]|\ufffd|[\x00-\x08\x0b\x0c\x0e-\x1f]")
def garbled(t):
    """True nếu văn bản bị lỗi mã hóa/ký tự rác: có chuỗi mojibake phổ biến, ký tự thay thế, hoặc tỷ lệ chữ cái quá thấp."""
    t=t or ""
    if len(t)<20: return False
    if len(_MOJI.findall(t))>=2: return True
    L=sum(1 for c in t if c.isalpha() or c.isspace() or c.isdigit() or c in ".,;:!?-–()%\"'’“”/&$€£+")
    if L/len(t)<0.88: return True
    A=sum(1 for c in t if c.isalpha())
    return A/len(t)<0.45  # dữ liệu nhị phân/nén bị đọc nhầm thành chữ: rất ít chữ cái
def decode_html(b,ctype=""):
    """giải mã trang web: ưu tiên charset khai báo, rồi UTF-8 chặt; nếu bị mã hóa lại 2 lần (mojibake) thì sửa."""
    import gzip
    if b[:2]==b"\x1f\x8b":
        try: b=gzip.decompress(b)
        except Exception: pass
    m=re.search(r"charset=([\w-]+)",ctype or "",re.I) or re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)",b[:4096],re.I)
    enc=(m.group(1).decode() if m and isinstance(m.group(1),bytes) else (m.group(1) if m else "utf-8")).lower()
    try: t=b.decode(enc)
    except Exception:
        try: t=b.decode("utf-8")
        except Exception: t=b.decode("utf-8","replace")
    if _MOJI.search(t) and ("Ã" in t or "áº" in t or "á»" in t):
        try:
            t2=t.encode("cp1252","ignore").decode("utf-8")
            if len(_MOJI.findall(t2))<len(_MOJI.findall(t)): t=t2
        except Exception:
            try:
                t2=t.encode("latin-1").decode("utf-8")
                if len(_MOJI.findall(t2))<len(_MOJI.findall(t)): t=t2
            except Exception: pass
    return t
