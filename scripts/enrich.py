# Dịch tiêu đề/tóm tắt/bài viết sang vi/en/zh và tạo giọng đọc MC (edge-tts). Có cache trong cache/.
import json, os, re, sys, time, asyncio, urllib.request, urllib.parse, shutil
LANGS=["vi","en","zh"]; GT={"vi":"vi","en":"en","zh":"zh-CN"}
# Giọng MC theo loại tin (nữ f / nam m) + nhịp đọc/cao độ theo phong cách kênh. PHẢI khớp MCV trong index.html
VOICES={"vi":{c:{"f":"vi-VN-HoaiMyNeural","m":"vi-VN-NamMinhNeural"} for c in ["the-gioi","thoi-su","kinh-te-vn","tai-chinh","bat-dong-san","ai","van-hoa"]},
 "en":{"the-gioi":{"f":"en-GB-SoniaNeural","m":"en-GB-RyanNeural"},"thoi-su":{"f":"en-US-AriaNeural","m":"en-US-GuyNeural"},"kinh-te-vn":{"f":"en-US-JennyNeural","m":"en-US-ChristopherNeural"},
  "tai-chinh":{"f":"en-US-EmmaNeural","m":"en-US-BrianNeural"},"bat-dong-san":{"f":"en-US-MichelleNeural","m":"en-US-EricNeural"},"ai":{"f":"en-US-AvaNeural","m":"en-US-AndrewNeural"},"van-hoa":{"f":"en-GB-LibbyNeural","m":"en-GB-ThomasNeural"}},
 "zh":{"the-gioi":{"f":"zh-CN-XiaoxiaoNeural","m":"zh-CN-YunyangNeural"},"thoi-su":{"f":"zh-CN-XiaoxiaoNeural","m":"zh-CN-YunyangNeural"},"kinh-te-vn":{"f":"zh-CN-XiaoyiNeural","m":"zh-CN-YunjianNeural"},
  "tai-chinh":{"f":"zh-CN-XiaoxiaoNeural","m":"zh-CN-YunjianNeural"},"bat-dong-san":{"f":"zh-CN-XiaoyiNeural","m":"zh-CN-YunyangNeural"},"ai":{"f":"zh-CN-XiaoyiNeural","m":"zh-CN-YunxiNeural"},"van-hoa":{"f":"zh-CN-XiaoyiNeural","m":"zh-CN-YunxiNeural"}}}
STYLE={"tai-chinh":("+7%","+0Hz"),"bat-dong-san":("+3%","+0Hz"),"thoi-su":("+3%","+0Hz"),"the-gioi":("+2%","-1Hz"),"kinh-te-vn":("+3%","+0Hz"),"ai":("+5%","+2Hz"),"van-hoa":("-4%","-2Hz")}
def voice(tl,ch,g): return VOICES[tl].get(ch,VOICES[tl]["thoi-su"])[g]
TTS_REV="2"  # đổi khi đổi cách chuẩn hoá văn bản -> tạo lại audio
AUDIO_PER_CH=int(os.environ.get("AUDIO_PER_CH","30")); AUDIO_MAX=int(os.environ.get("AUDIO_MAX","280")); T0=time.time()
# Ngân sách thời gian (giây tính từ lúc bắt đầu): hết hạn thì NGỪNG tạo bản dịch/giọng mới, dùng bản đã có trong cache và đăng ngay.
BUDGET=float(os.environ.get("BUDGET","540"))          # dịch tiêu đề/tóm tắt/bài
TTS_BUDGET=float(os.environ.get("TTS_BUDGET","1380"))  # tạo giọng MC mới (23 phút)
AUDIO_BYTES_MAX=int(float(os.environ.get("AUDIO_MB_MAX","520"))*1e6)  # trần dung lượng mp3 (GitHub Pages ≤ 1 GB)
MP3_KBPS=os.environ.get("MP3_KBPS","32")  # mono 32 kbps cho giọng đọc

# ---- ngôn ngữ, kiểm dịch, từ điển "estate" (di sản nghệ sĩ ≠ bất động sản) ----
VI_RE=re.compile(r"[ăâđêôơưàáạảãèéẹẻẽìíịỉĩòóọỏõùúụủũỳýỵỷỹĂÂĐÊÔƠƯÀÁẠẢÃÈÉẸẺẼÌÍỊỈĨÒÓỌỎÕÙÚỤỦŨỲÝỴỶỸ]")
CJK_RE=re.compile(r"[\u4e00-\u9fff]")
def lang_of(t):
    t=t or ""
    if VI_RE.search(t): return "vi"
    if CJK_RE.search(t): return "zh"
    return "en"
def ok_tr(text, tl, src=""):
    """bản dịch phải đúng ngôn ngữ đích; nếu GT trả về nguyên văn thì coi như lỗi."""
    if not (text or "").strip(): return False
    if src and text.strip()==src.strip() and tl!="en": return False
    if tl=="zh": return bool(CJK_RE.search(text))
    if tl=="vi": return bool(VI_RE.search(text))
    if tl=="en": return (not CJK_RE.search(text)) and (not VI_RE.search(text)) and bool(re.search(r"[A-Za-z]{3,}", text))
    return True
# tên riêng không được dịch (vd. "FKA twigs" bị dịch thành "cành cây")
PROTECT=["FKA twigs","Wu-Tang Clan","The Weeknd","Green Day","Pearl Jam","Black Sabbath","Pink Floyd","Sex Pistols","Nine Inch Nails","Foo Fighters","Blue Origin","Gram Parsons","Linkin Park","Bad Bunny","Tame Impala","Arctic Monkeys","Sleep Token","Deftones","Stray Kids","Red Velvet","BlackPink","NewJeans"]
_PTOK={n:"".join(c for c in n if c.isalnum())+"ZQ" for n in PROTECT}
_PBAD={"FKA twigs":r"FKA\s*(?:cành(?: cây)?|nhánh(?: cây)?|que|gậy|树枝|小树枝|细枝|枝条|twigs)"}
def protect_in(text):
    for n,tk in _PTOK.items(): text=re.sub(r"(?<![\w])"+re.escape(n)+r"(?![\w])",tk,text,flags=re.I) if n.lower() in text.lower() else text
    return text
def protect_out(text):
    if not text: return text
    for n,tk in _PTOK.items():
        if tk.lower() in text.lower(): text=re.sub(re.escape(tk),n,text,flags=re.I)
        if n in _PBAD and re.search(_PBAD[n],text): text=re.sub(_PBAD[n],n,text)
    for n,tk in _PTOK.items():  # token bị chèn khoảng trắng (vd. "FKA twigsZQ")
        sp=r"\s*".join(re.escape(c) for c in tk)
        if "ZQ" in text: text=re.sub(sp,n,text,flags=re.I)
    return re.sub(r"(?<![A-Za-z0-9])[A-Za-z0-9]{3,}ZQ\b","",text).replace("  "," ")  # token bảo vệ tên riêng bị dịch làm hỏng -> bỏ, không để lọt ra ngoài
def gloss_src(text):
    """trước khi dịch: 'estate' của nghệ sĩ = di sản/thừa kế, không phải bất động sản."""
    text=protect_in(text) if text else text
    if not text or "estate" not in text.lower(): return text
    t=text
    t=re.sub(r"\b((?:the)\s+)?estate of ([A-Z][\w.'\-]+(?:\s+[A-Z][\w.'\-]+){0,4})", r"the artistic legacy (inheritance) of \2", t)
    t=re.sub(r"\b([A-Z][\w.'\-]+(?:\s+[A-Z][\w.'\-]+){0,3})'s estate\b", r"\1's artistic legacy (inheritance)", t)
    t=re.sub(r"\b(artists?|musicians?|singers?|composers?|actors?|actresses?|stars?|songwriter'?s?|performers?)['’]?s?\s+estates?\b", "artistic legacy (inheritance)", t, flags=re.I)
    return t
def gloss_out(text, tl, src=""):
    """sau khi dịch: sửa 'bất động sản'/'房地产' khi nguồn nói về di sản nghệ sĩ (estate)."""
    if not text: return text
    text=protect_out(text); src=src or ""
    _s=re.sub(r"\b(real|housing|commercial|residential|industrial)[- ]estate\b","",src,flags=re.I)  # "real estate" = bất động sản, không phải di sản
    if tl=="vi" and re.search(r"\b(real|housing|commercial|residential|industrial)[- ]estate\b",src,re.I) and not re.search(r"\bestate\b",_s,re.I):
        return re.sub(r"(lĩnh vực|ngành|thị trường|khu|dự án|bất động)\s+di sản", r"\1 bất động sản", text, flags=re.I)  # sửa bản dịch cũ bị đổi nhầm
    if tl=="zh" and re.search(r"\b(real|housing|commercial|residential|industrial)[- ]estate\b",src,re.I) and not re.search(r"\bestate\b",_s,re.I):
        return re.sub(r"遗产(?=(行业|市场|领域|板块|公司|开发|项目))", "房地产", text)
    if not re.search(r"\bestate\b|legacy \(inheritance\)|Gram Parsons", _s, re.I): return text
    if tl=="vi" and re.search(r"bất động sản",src): return text  # nguồn tiếng Việt đã ghi bất động sản
    if tl=="vi":
        text=re.sub(r"(di sản|tài sản)\s+bất động sản", "di sản", text, flags=re.I)
        text=re.sub(r"bất động sản(?=\s+(của\s+)?([A-ZÀ-Ỹ]|Gram Parsons|nghệ sĩ|nhạc sĩ|ca sĩ|diễn viên))", "di sản", text, flags=re.I)
    elif tl=="zh":
        text=re.sub(r"房地产|不动产|地产", "遗产", text)
    return text
os.makedirs("cache/audio",exist_ok=True)
if (open("cache/audio/.rev").read() if os.path.exists("cache/audio/.rev") else "")!=TTS_REV:
    shutil.rmtree("cache/audio"); os.makedirs("cache/audio"); open("cache/audio/.rev","w").write(TTS_REV)
os.makedirs("data/articles",exist_ok=True); os.makedirs("data/audio",exist_ok=True)
D=json.load(open("data/news.json"))
if D.get("lang"): D=json.load(open("cache/news-raw.json"))  # news.json đã là bản tiếng Việt (chạy lại enrich) -> lấy bản gốc
else: json.dump(D,open("cache/news-raw.json","w"),ensure_ascii=False)
from rank import garbled
items=[x for x in D["items"] if not garbled((x.get("title") or "")+" "+(x.get("summary") or ""))]  # bỏ tin lỗi mã hóa
TRF="cache/tr.json"; TR=json.load(open(TRF)) if os.path.exists(TRF) else {}
fails=0
EP=[0]  # điểm dịch đang dùng (gtx bị giới hạn 429 thì chuyển sang dict-chrome-ex)
def _gt_call(text,tl,ep):
    H={"User-Agent":"Mozilla/5.0","Content-Type":"application/x-www-form-urlencoded;charset=UTF-8"}
    if ep==0:
        data=urllib.parse.urlencode({"client":"gtx","sl":"auto","tl":tl,"dt":"t","q":text}).encode()
        j=json.loads(urllib.request.urlopen(urllib.request.Request("https://translate.googleapis.com/translate_a/single",data=data,headers=H),timeout=20).read().decode())
        return "".join(seg[0] for seg in j[0] if seg[0])
    url="https://clients5.google.com/translate_a/t?"+urllib.parse.urlencode({"client":"dict-chrome-ex","sl":"auto","tl":tl})
    j=json.loads(urllib.request.urlopen(urllib.request.Request(url,data=urllib.parse.urlencode({"q":text}).encode(),headers=H),timeout=20).read().decode())
    r=j[0] if isinstance(j,list) else j
    return r[0] if isinstance(r,list) else r
def gt(text,tl):
    global fails
    if fails>12 or time.time()-T0>BUDGET: return None
    for a in range(4):
        ep=(EP[0]+a)%2
        try:
            out=_gt_call(text,tl,ep); time.sleep(0.15); EP[0]=ep; fails=0  # đếm lỗi liên tiếp
            return out
        except Exception as e:
            time.sleep(1.5*(a+1))
    fails+=1; return None
def tr_batch(texts,tl):
    """dịch danh sách chuỗi, gộp theo khối ~3500 ký tự, tách bằng dòng mới"""
    out=[None]*len(texts); i=0
    while i<len(texts):
        j=i; n=0
        while j<len(texts) and n+len(texts[j])<3500: n+=len(texts[j])+1; j+=1
        j=max(j,i+1); chunk=[gloss_src(t.replace("\n"," ")) for t in texts[i:j]]
        res=gt("\n".join(chunk),tl)
        parts=res.split("\n") if res else []
        if res and len(parts)==len(chunk): out[i:j]=[p.strip() for p in parts]
        elif res:
            for k,t in enumerate(chunk): out[i+k]=gt(t,tl)
        i=j
    return out
# 1) tiêu đề + tóm tắt
for x in items: x["lang"]=lang_of(x["title"]+" "+x["summary"])

# bỏ bản dịch cache sai ngôn ngữ (vd. tiêu đề zh vẫn là tiếng Việt) để thử dịch lại
for iid, langs in list(TR.items()):
    it=next((x for x in items if x["id"]==iid), None)
    src_t=(it["title"] if it else "")
    for tl,v in list(langs.items()):
        if v: v["t"]=gloss_out(v.get("t") or "",tl,src_t); v["s"]=gloss_out(v.get("s") or "",tl,(it or {}).get("summary") or "")
        if not ok_tr((v or {}).get("t") or "", tl, src_t):
            langs.pop(tl)
    if not langs: TR.pop(iid, None)
for tl in LANGS:
    todo=sorted([x for x in items if x["lang"]!=tl and tl not in TR.get(x["id"],{})],key=lambda x:-int(x["time"]))
    if not todo: continue
    flat=[]; 
    for x in todo: flat+= [x["title"], x["summary"] or "."]
    res=tr_batch(flat,GT[tl])
    for k,x in enumerate(todo):
        t,s=res[2*k],res[2*k+1]
        t=gloss_out(t,tl,x["title"]) if t else t
        s=gloss_out(s,tl,x.get("summary") or "") if s else s
        if t and ok_tr(t,tl,x["title"]):
            TR.setdefault(x["id"],{})[tl]={"t":t,"s":((s or "") if x["summary"] else "")}
ids={x["id"] for x in items}; TR={k:v for k,v in TR.items() if k in ids}
json.dump(TR,open(TRF,"w"),ensure_ascii=False)
def loc(x,tl):
    if x["lang"]==tl: return x["title"],x["summary"],0
    v=TR.get(x["id"],{}).get(tl)
    return (v["t"],v["s"],1) if v else (x["title"],x["summary"],-1)
# Chống trùng xuyên ngôn ngữ (so trên bản tiếng Việt) + loại tin quá 3 ngày
sys.path.insert(0,os.path.dirname(__file__)); from rank import dedup, fresh
_n=len(items); items=dedup(fresh(items),text=lambda x:loc(x,"vi")[:2])
# lượt 2 trên bản tiếng Anh (dịch máy làm cách diễn đạt đồng nhất hơn), kèm điều kiện bản tiếng Việt cũng khá giống
from rank import sig as _sig, _jac
_vs=lambda x:_sig(*loc(x,"vi")[:2])[0]
items=dedup(items,text=lambda x:loc(x,"en")[:2],extra=lambda a,b:_jac(_vs(a),_vs(b))>=0.35); D["items"]=items
from rank import topic_dedup, MAXAGE
items=topic_dedup(items,text=lambda x:loc(x,"vi")[:2]); items=topic_dedup(items,text=lambda x:loc(x,"en")[:2])  # gom cấp sự kiện (xuyên kênh, xuyên ngôn ngữ)
_now=time.time(); items=[x for x in items if int(x["time"])<=_now+3600 and _now-int(x["time"])<=MAXAGE]; D["items"]=items  # chặt mốc 68 giờ (< 72 giờ)
print("cross-lang dedup/fresh:",_n,"->",len(items))
from rank import score_hot as _sh
_sh(items,text=lambda x:loc(x,"vi")[0])  # chấm tin nóng trên bản tiếng Việt -> gom được cả nguồn quốc tế; mỗi kênh có tin nổi bật
print("hot per channel:",{c:sum(1 for x in items if x["channel"]==c and x.get("hot")) for c in sorted({x["channel"] for x in items})})
# 2) bài chi tiết
for x in sorted(items,key=lambda x:-int(x["time"])):
    if not x.get("full"): continue
    src=f"cache/articles/{x['id']}.json"
    if not os.path.exists(src): x.pop("full",None); continue
    a=json.load(open(src))
    if garbled(" ".join(a["paras"])): x.pop("full",None); continue  # bài lỗi mã hóa: không dịch, không cho MC đọc
    cf=f"cache/articles/{x['id']}.tr.json"
    trc=json.load(open(cf)) if os.path.exists(cf) else {}
    out={}
    for tl in LANGS:
        if x["lang"]==tl: out[tl]=a["paras"]; continue
        if tl not in trc:
            if time.time()-T0>BUDGET: continue  # hết ngân sách dịch: để lượt sau
            r=tr_batch(a["paras"],GT[tl])
            if all(r): trc[tl]=[gloss_out(p,tl,q) for p,q in zip(r,a["paras"])]
        out[tl]=[gloss_out(p,tl,q) for p,q in zip(trc[tl],a["paras"])] if trc.get(tl) and len(trc[tl])==len(a["paras"]) else trc.get(tl)
    json.dump(trc,open(cf,"w"),ensure_ascii=False)
    out={k:v for k,v in out.items() if v}; out["orig"]=x["lang"]
    json.dump(out,open(f"data/articles/{x['id']}.json","w"),ensure_ascii=False)
NUMW=r"(\d+(?:[.,]\d+)*)"
def clean(text,tl):
    t=re.sub(r"https?://\S+|www\.\S+|\S+@\S+\.\w+","",text)
    t=re.sub(r"[#*_~|<>\[\]{}\\^`]+"," ",t); t=re.sub(r"[\"“”«»]","",t)
    t=re.sub(r"\s*[–—]\s*",", ",t); t=re.sub(r"\.{2,}|…",". ",t)
    if tl=="vi":
        R=[(r"\bTP\.?\s?HCM\b|\bTPHCM\b","Thành phố Hồ Chí Minh"),(r"\bHN\b","Hà Nội"),(r"\bTP\.\s?","thành phố "),(r"\bUBND\b","Ủy ban nhân dân"),(r"\bBĐS\b","bất động sản"),
           (r"\bQ([1-4])/(\d{4})","quý \\1 năm \\2"),(r"(?<!ngày )\b(\d{1,2})/(\d{1,2})/(\d{4})\b","ngày \\1 tháng \\2 năm \\3"),(r"\b(\d{1,2})/(\d{4})\b","tháng \\1 năm \\2"),
           (r"(?<!ngày )\b(\d{1,2})/(\d{1,2})\b(?!/)","ngày \\1 tháng \\2"),(r"\$\s?"+NUMW,"\\1 đô la"),(NUMW+r"\s?(USD|\$)","\\1 đô la Mỹ"),(r"\bUSD\b","đô la Mỹ"),
           (NUMW+r"\s?(VNĐ|VND|đồng|đ)\b","\\1 đồng"),(r"\bVNĐ\b|\bVND\b","đồng"),(NUMW+r"\s?%","\\1 phần trăm"),(r"%"," phần trăm"),(NUMW+r"\s?(m2|m²)","\\1 mét vuông"),
           (NUMW+r"\s?(km2|km²)","\\1 ki lô mét vuông"),(NUMW+r"\s?km\b","\\1 ki lô mét"),(NUMW+r"\s?ha\b","\\1 héc ta"),(NUMW+r"\s?kg\b","\\1 ki lô gam"),
           (r"\bAI\b","Ây Ai"),(r"\bCEO\b","giám đốc điều hành"),(r"\bGDP\b","Gi Đi Pi"),(r"\bVN-?Index\b","VN Index"),(r"&"," và "),(r"\+"," cộng "),(r"\s/\s",", ")]
        for a,b in R: t=re.sub(a,b,t)
        t=re.sub(r"(?<=\d)\.(?=\d{3}\b)","",t)  # 1.000 -> 1000 để đọc đúng "một nghìn"
    else:
        t=re.sub(r"&"," and " if tl=="en" else "和",t)
    t=re.sub(r"\s*/\s*",", ",t) if tl!="vi" else t.replace("/"," ")
    t=re.sub(r"\s+([,.!?;:])",r"\1",t); t=re.sub(r"\s{2,}"," ",t).strip()
    return t
# Dọn bài chi tiết mồ côi trong data/articles (bài không còn hiển thị) và bài có nội dung lỗi mã hóa
_live={x["id"] for x in items}; _rm=0
for f in os.listdir("data/articles"):
    p="data/articles/"+f; iid=f.split(".")[0]
    bad=iid not in _live
    if not bad and f.endswith(".json"):
        try:
            a=json.load(open(p)); bad=garbled(" ".join(q for k in ("vi","en","zh","orig") if isinstance(a.get(k),list) for q in a[k]))
        except Exception: bad=True
    if bad:
        os.remove(p); _rm+=1
        for x in items:
            if x["id"]==iid: x.pop("full",None)
print("articles removed (mồ côi/lỗi mã hóa):",_rm)
# 3) Kịch bản MC: dẫn dắt tự nhiên, không đọc nhãn mục cố định, không lặp "tin nóng"
import sys, hashlib, random; sys.path.insert(0,os.path.dirname(__file__)); from rank import score_hot, wanted, toks
want=sorted(wanted(items,AUDIO_PER_CH),key=lambda x:(-int(bool(x.get("hot"))),-int(x["time"])))[:AUDIO_MAX]
IMPW=re.compile(r"ảnh hưởng|tác động|dự kiến|dự báo|kỳ vọng|nhận định|cho rằng|rủi ro|cơ hội|nhằm|giúp|impact|expect|forecast|analyst|risk|could|would|aim|影响|预计|预期|认为|风险|机会",re.I)
DEEPC={"tai-chinh","bat-dong-san","ai","van-hoa"}
CH_NAME={"vi":{"the-gioi":"kinh tế thế giới","thoi-su":"thời sự","kinh-te-vn":"kinh tế trong nước","tai-chinh":"tài chính, chứng khoán","bat-dong-san":"bất động sản","ai":"công nghệ và trí tuệ nhân tạo","van-hoa":"văn hóa giải trí"},
 "en":{"the-gioi":"the global economy","thoi-su":"news at home","kinh-te-vn":"Vietnam's economy","tai-chinh":"markets","bat-dong-san":"property","ai":"artificial intelligence","van-hoa":"culture and entertainment"},
 "zh":{"the-gioi":"世界经济","thoi-su":"国内时事","kinh-te-vn":"越南经济","tai-chinh":"财经股市","bat-dong-san":"房地产","ai":"人工智能","van-hoa":"文化娱乐"}}
# câu dẫn mở đầu (chỉ thỉnh thoảng dùng, chọn theo nội dung)
LEAD={"vi":{"multi":["Câu chuyện này đang được nhiều tờ báo cùng quan tâm.","Không ít cơ quan báo chí cùng đưa tin về sự việc này.","Đây là chủ đề đang thu hút sự chú ý của dư luận."],
  "hot":["Một diễn biến đáng chú ý vừa được cập nhật.","Có một thông tin mới mà bạn không nên bỏ lỡ.","Chúng ta cùng điểm qua một sự kiện đang được nhiều người quan tâm."],
  "ch":["Chuyển sang lĩnh vực {c}.","Ở mảng {c}, có một thông tin đáng để ý.","Với những ai quan tâm tới {c}, đây là câu chuyện mới.","Trong dòng chảy {c} hôm nay,"]},
 "en":{"multi":["Several outlets are covering this one.","This story is making the rounds across the news.","Here's a story many newsrooms are following."],
  "hot":["Here's a development worth your attention.","Something new just came in that you won't want to miss.","Let's look at a story a lot of people are talking about."],
  "ch":["Turning to {c}.","Over in {c}, here's one to watch.","If you follow {c}, this one's for you.","In {c} today,"]},
 "zh":{"multi":["多家媒体都在关注这件事。","这条消息引发了多家媒体的报道。","这是近期颇受关注的话题。"],
  "hot":["有一条值得关注的最新消息。","来看一条你不该错过的新闻。","我们来关注一件备受瞩目的事。"],
  "ch":["接下来看{c}。","在{c}领域，有一条值得关注的消息。","关心{c}的朋友，这条新闻请留意。","今天的{c}方面，"]}}
ATTR={"vi":["Theo {s}, ","Báo {s} cho biết, ","Như {s} đưa tin, ",""],"en":["According to {s}, ","As {s} reports, ","{s} reports that ",""],"zh":["据{s}报道，","{s}消息，",""]}
CONN={"vi":{"main":["","Cụ thể, ","Theo nội dung bài viết, ","Đi vào chi tiết, ","Bên cạnh đó, ","Không chỉ vậy, ","Trong khi đó, "],
  "num":["Đáng chú ý, ","Nhìn vào con số, ","Về số liệu, ","Một con số đáng bàn: ",""],
  "imp":["Theo giới quan sát, ","Điều này cho thấy, ","Nhìn rộng hơn, ","Đáng lưu ý, ","Về lâu dài, ",""]},
 "en":{"main":["","Specifically, ","Digging into the details, ","On top of that, ","What's more, ","Meanwhile, "],
  "num":["Notably, ","By the numbers, ","One figure stands out: ","Looking at the data, ",""],
  "imp":["Observers say ","Zooming out, ","Worth noting, ","In the longer run, ","What this suggests is that ",""]},
 "zh":{"main":["","具体来看，","从细节来看，","此外，","不仅如此，","与此同时，"],
  "num":["值得注意的是，","从数据来看，","一个关键数字是：",""],
  "imp":["有观察人士认为，","从更大的视角看，","需要留意的是，","从长远看，",""]}}
CLOSE={"vi":{"tai-chinh":["Nhà đầu tư nên theo dõi thêm diễn biến dòng tiền trong các phiên tới.","Thông tin chỉ mang tính tham khảo, bạn nhớ cân nhắc khẩu vị rủi ro của mình nhé.","Thị trường còn nhiều biến số, chúng ta sẽ tiếp tục cập nhật."],
  "bat-dong-san":["Nếu bạn đang tính chuyện mua nhà, pháp lý và lãi vay là hai điều cần xem kỹ.","Diễn biến tiếp theo sẽ còn được cập nhật.","Thị trường nhà đất vẫn còn nhiều điều đáng chờ đợi."],
  "ai":["Công nghệ đang thay đổi từng ngày, và câu chuyện này chắc chắn chưa dừng lại.","Có lẽ đây là lúc thử ứng dụng những công cụ mới vào công việc của bạn.","Chúng ta sẽ còn nghe nhiều hơn về xu hướng này."],
  "van-hoa":["Bạn có thể đọc bài gốc để thưởng thức trọn vẹn câu chuyện.","Một câu chuyện thú vị để bắt đầu cuộc trò chuyện hôm nay.","Câu chuyện này chắc chắn sẽ còn được bàn tán thêm."],
  "_":["Chúng ta sẽ tiếp tục theo dõi câu chuyện này.","Diễn biến mới sẽ được cập nhật ngay khi có thông tin.","Đó là những gì đáng chú ý quanh sự việc này."]},
 "en":{"tai-chinh":["Investors will want to watch the money flows in the coming sessions.","As always, this is for reference only, so weigh your own risk appetite.","There are plenty of moving parts, and we'll keep you posted."],
  "bat-dong-san":["If you're house hunting, check the legal paperwork and mortgage rates carefully.","We'll keep following how this unfolds.","The property market still has plenty in store."],
  "ai":["The technology moves fast, and this story is far from over.","It might be a good moment to try these tools in your own work.","Expect to hear a lot more about this trend."],
  "van-hoa":["The original article has the full story if you want more.","A fun one to bring up in conversation today.","This one will surely keep people talking."],
  "_":["We'll keep following this story.","We'll bring you updates as they come in.","That's the key takeaway on this one."]},
 "zh":{"tai-chinh":["投资者可继续关注未来几个交易日的资金动向。","以上信息仅供参考，请结合自身风险偏好。","市场仍有不少变数，我们会持续跟进。"],
  "bat-dong-san":["如果你正打算买房，法律手续和贷款利率需要仔细了解。","后续进展我们会继续关注。","楼市还有不少值得期待的变化。"],
  "ai":["技术日新月异，这个故事还远未结束。","也许现在正是尝试新工具的好时机。","关于这一趋势，我们还会听到更多。"],
  "van-hoa":["想了解完整内容，可以阅读原文。","一个适合今天聊聊的有趣话题。","这件事想必还会引发更多讨论。"],
  "_":["我们会继续关注这件事。","有新进展会第一时间更新。","这就是这件事的要点。"]}}
LOWER={"vi":set("Theo Trong Ông Bà Các Những Đây Điều Với Sau Hiện Nhiều Tuy Năm Ngày Khi Đến Từ Tại Mức Giá Số Một Hai Ba Người Việc Cùng Để Nếu Dù Còn Đó".split()),
 "en":set("The This It He She They In A An According Its These That On At For After With Those There We Our His Her".split())}
def lead_lc(q,tl):
    w=q.split(" ",1)[0]
    return q[0].lower()+q[1:] if tl in LOWER and w in LOWER[tl] else q
def sents(paras,tl):
    o=[]
    for p in paras or []:
        for q in re.split(r"(?<=[.!?。！？])\s*" if tl=="zh" else r"(?<=[.!?])\s+",p):
            q=q.strip()
            if re.match(r"^[-–•*>]|^\W*\d{1,2}[/.-]\d{1,2}",q): continue  # dòng liên kết/tin liên quan
            if (len(q)>=12 if tl=="zh" else len(q)>=40) and len(q)<(160 if tl=="zh" else 420): o.append(q)
    return o
STARTC=re.compile(r"^(Đồng thời|Tuy nhiên|Trong khi đó|Ngoài ra|Bên cạnh đó|Cụ thể|Theo đó|Mặt khác|Do đó|Vì vậy|Meanwhile|However|Also|Additionally|Moreover|In addition|Specifically|Separately|此外|同时|与此同时|不过|但是|另外|具体)",re.I)
def tidy_sum(s,tl):
    s=re.sub(r"^[A-ZĐ]{2,6}\s*[-–—]\s*","",(s or "").strip())  # bỏ tiền tố tên báo (VHO - ...)
    k=re.search(r"…|\.\.+",s)
    if k:  # tóm tắt bị cắt -> chỉ giữ các câu trọn vẹn
        m=list(re.finditer(r"[.!?。！？](?=\s|$)|[。！？]",s[:k.start()]))
        s=s[:m[-1].end()] if m else ""
    return s.strip()
def mc_script(x,tl,t,s,paras):
    rnd=random.Random(x["id"]+tl)  # cố định theo bài -> văn bản ổn định, không tạo lại audio mỗi lần
    s=tidy_sum(s,tl); tt=toks(t+" "+(s or "")); S=sents(paras,tl); used=set(); deep=x["channel"] in DEEPC or x.get("hot")
    sim=lambda q:len(toks(q)&tt); sn=lambda q:re.sub(r"\W","",q.lower())[:50]
    full=lambda q:re.sub(r"\W","",q.lower()); ft=full(t); fs=full(s or ""); tk_t=toks(t)
    def dup_of_head(q):
        k=full(q)[:40]; tq=toks(q)
        return (k and (k in fs or k in ft)) or (tq and len(tq&tk_t)>.7*len(tq)) or (s and tq and len(tq&toks(s))>.75*len(tq))
    if s: used.add(sn(s))
    def pick(cands,k):
        r=[]
        for i,q in cands:
            if len(r)>=k: break
            if sn(q) in used or dup_of_head(q) or any(len(toks(q)&toks(z))>len(toks(q))*.6 for _,z in r): continue
            used.add(sn(q)); r.append((i,q))
        return [q for i,q in sorted(r)]
    def conn(kind,q,avoid):
        c="" if STARTC.match(q) else rnd.choice([z for z in CONN[tl][kind] if z not in avoid] or [""]); avoid.add(c)
        return c+(lead_lc(q,tl) if c and not c.endswith(": ") else q)
    sec=[]; end="。" if tl=="zh" else "."
    head=t.rstrip(".。!?！？")+end; r=rnd.random(); lead=""
    if (x.get("dup") or 0)>=2 and r<.6: lead=rnd.choice(LEAD[tl]["multi"])
    elif x.get("hot") and r<.4: lead=rnd.choice(LEAD[tl]["hot"])
    elif r<.3: lead=rnd.choice(LEAD[tl]["ch"]).format(c=CH_NAME[tl].get(x["channel"],""))
    if lead.endswith(",") or lead.endswith("，"): head=lead+(" " if tl!="zh" else "")+lead_lc(head,tl); lead=""
    sec.append(["",(lead+(" " if tl!="zh" and lead else "")+head)])
    ctx=s or next((q for q in S if not dup_of_head(q)),"")
    if ctx:
        a=rnd.choice(ATTR[tl]).format(s=x["source"]); used.add(sn(ctx))
        sec.append(["",a+(lead_lc(ctx,tl) if a else ctx)])
    if S:
        idx=list(enumerate(S)); av=set()
        main=pick(sorted(idx,key=lambda a:-(sim(a[1])*2+max(0,6-a[0]))),3 if deep else 2)
        if main: sec.append(["",(" " if tl!="zh" else "").join(conn("main",q,av) if k else q for k,q in enumerate(main))])
        num=pick([a for a in idx if re.search(r"\d",a[1])],2 if deep else 1)
        if num: sec.append(["",conn("num",num[0],set())+((" " if tl!="zh" else "")+" ".join(num[1:]) if len(num)>1 else "")])
        imp=pick([a for a in idx if IMPW.search(a[1])][::-1],2 if deep else 1)
        if imp: sec.append(["",conn("imp",imp[0],set())+((" " if tl!="zh" else "")+" ".join(imp[1:]) if len(imp)>1 else "")])
    if rnd.random()<.55: sec.append(["",rnd.choice(CLOSE[tl].get(x["channel"],CLOSE[tl]["_"]))])
    return sec
ART={}
for x in want:
    if x.get("full") and os.path.exists(f"data/articles/{x['id']}.json"): ART[x["id"]]=json.load(open(f"data/articles/{x['id']}.json"))
AN={tl:{} for tl in LANGS}
for x in want:
    for tl in LANGS:
        t,s,f=loc(x,tl)
        if f==-1: continue
        AN[tl][x["id"]]=mc_script(x,tl,t,s,(ART.get(x["id"]) or {}).get(tl))
# 4) news-<lang>.json
for tl in LANGS:
    L=[]
    for x in items:
        t,s,f=loc(x,tl); y=dict(x,title=t,summary=s)
        if f==1: y["tr"]=x["lang"]
        if f==-1: continue  # chưa dịch được -> không đưa tin tiếng nước ngoài vào bản ngôn ngữ này
        if x["id"] in AN[tl]: y["an"]=AN[tl][x["id"]]
        L.append(y)
    json.dump(dict(D,items=L,lang=tl),open(f"data/news-{tl}.json","w"),ensure_ascii=False)
    if tl=="vi": json.dump(dict(D,items=L,lang="vi"),open("data/news.json","w"),ensure_ascii=False)  # news.json = bản tiếng Việt đã dịch
jobs=[]
for x in want:
    for tl in LANGS:
        if x["id"] not in AN[tl]: continue
        sp=" " if tl!="zh" else ""
        text=sp.join(clean((lab+(": " if tl!="zh" else "：") if lab else "")+txt,tl) for lab,txt in AN[tl][x["id"]])
        rate,pitch=STYLE.get(x["channel"],("+3%","+0Hz"))
        if tl=="vi": rate="%+d%%"%(int(rate[:-1])-3)
        for g in ("f","m"):
            v=voice(tl,x["channel"],g); h=hashlib.sha1((text+v+rate+pitch).encode()).hexdigest()[:8]
            jobs.append((x["id"],tl,g,v,text,h,rate,pitch))
if os.environ.get("NOTTS"): jobs=jobs[:int(os.environ.get("NOTTS"))]  # thử nghiệm cục bộ
import subprocess
FFMPEG=shutil.which("ffmpeg"); STAT={"gen":0,"hit":0,"skip":0,"comp":0}
def compress(base):
    """nén mp3 giọng đọc: mono, MP3_KBPS kbps (giảm ~1/3 dung lượng); đánh dấu bằng file base.c để không nén lại"""
    if not FFMPEG or os.path.exists(base+".c") or not os.path.exists(base+".mp3"): return
    tmp=base+".c.tmp.mp3"  # đuôi .mp3 để ffmpeg nhận đúng định dạng đầu ra
    try:
        r=subprocess.run([FFMPEG,"-y","-loglevel","error","-i",base+".mp3","-vn","-ac","1","-ar","24000","-b:a",MP3_KBPS+"k","-f","mp3",tmp],timeout=60,capture_output=True)
        if r.returncode==0 and 2000<os.path.getsize(tmp)<os.path.getsize(base+".mp3"): os.replace(tmp,base+".mp3"); STAT["comp"]+=1
        open(base+".c","w").write("1")
    except Exception: pass
    finally:
        if os.path.exists(tmp): os.remove(tmp)
async def tts(job,sem):
    i,tl,g,v,text,h,rate,pitch=job; base=f"cache/audio/{i}.{tl}.{g}.{h}"
    if os.path.exists(base+".mp3") and os.path.exists(base+".json"): STAT["hit"]+=1; return base
    if time.time()-T0>TTS_BUDGET: STAT["skip"]+=1; return old(i,tl,g)
    import edge_tts
    async with sem:
        if time.time()-T0>TTS_BUDGET: STAT["skip"]+=1; return old(i,tl,g)
        for a in range(2):
            try:
                cues=[]; buf=bytearray()
                async def go():
                    async for ch in edge_tts.Communicate(text,v,rate=rate,pitch=pitch).stream():
                        if ch["type"]=="audio": buf.extend(ch["data"])
                        elif ch["type"] in("SentenceBoundary","WordBoundary"): cues.append([round(ch["offset"]/1e7,2),ch["text"]])
                await asyncio.wait_for(go(),75)  # không để một kết nối treo làm kẹt cả lượt
                if len(buf)<2000: raise Exception("short")
                open(base+".mp3","wb").write(buf); json.dump(cues,open(base+".json","w"),ensure_ascii=False)
                await asyncio.to_thread(compress,base); STAT["gen"]+=1; return base
            except Exception as e: await asyncio.sleep(2)
    return old(i,tl,g)
def old(i,tl,g):
    """chưa kịp tạo bản mới -> dùng bản cũ (nếu có) để không mất giọng MC"""
    c=sorted([f[:-4] for f in os.listdir("cache/audio") if f.startswith(f"{i}.{tl}.{g}.") and f.endswith(".mp3") and not f.endswith(".tmp.mp3") and os.path.exists("cache/audio/"+f[:-4]+".json")],key=lambda f:-os.path.getmtime("cache/audio/"+f+".mp3"))
    return "cache/audio/"+c[0] if c else False
async def run():
    sem=asyncio.Semaphore(12); ts=[asyncio.ensure_future(tts(j,sem)) for j in jobs]
    done,pend=await asyncio.wait(ts,timeout=max(30,TTS_BUDGET+150-(time.time()-T0)))
    for t in pend: t.cancel()
    out=[]
    for j,t in zip(jobs,ts):
        out.append(t.result() if (t in done and not t.cancelled() and t.exception() is None) else old(j[0],j[1],j[2]))
    return out
res=asyncio.run(run()) if jobs else []
# nén nốt các file cũ trong cache chưa nén (trong giới hạn thời gian), rồi chọn file đăng theo ưu tiên và trần dung lượng
from concurrent.futures import ThreadPoolExecutor as _TP
_todo=[r for r in res if r and not os.path.exists(r+".c")]
def _c(r):
    if time.time()-T0<TTS_BUDGET+240: compress(r)
with _TP(3) as _ex: list(_ex.map(_c,_todo))
_tot=0
for k,r in enumerate(res):
    if not r: continue
    _sz=os.path.getsize(r+".mp3")
    if _tot+_sz>AUDIO_BYTES_MAX: res[k]=False; STAT["skip"]+=1; continue
    _tot+=_sz
keep=set(); IDX={tl:{} for tl in LANGS}
for f in os.listdir("data/audio"):
    if f.endswith(".mp3") or f.endswith(".json"): os.remove("data/audio/"+f)  # xóa toàn bộ mp3 cũ/mồ côi mỗi lượt build; chỉ chép lại file thuộc tin đang hiển thị
for j,ok in zip(jobs,res):
    if not ok: continue
    i,tl,g=j[:3]; keep.add(os.path.basename(ok))
    shutil.copy(ok+".mp3",f"data/audio/{i}.{tl}.{g}.mp3")
    IDX[tl].setdefault(i,{})[g]=json.load(open(ok+".json"))
for f in os.listdir("cache/audio"):
    if f!=".rev" and f.rsplit(".",1)[0] not in keep: os.remove("cache/audio/"+f)
for tl in LANGS: json.dump(IDX[tl],open(f"data/audio/{tl}.json","w"),ensure_ascii=False)

size=sum(os.path.getsize("data/audio/"+f) for f in os.listdir("data/audio"))
print('hot',sum(1 for x in items if x.get('hot')),'mc scripts',len(AN['vi']));print(f"tr ok: {sum(len(v) for v in TR.values())} entries, fails={fails}; audio {sum(1 for r in res if r)}/{len(jobs)} files (mới {STAT['gen']}, sẵn cache {STAT['hit']}, bỏ/chờ {STAT['skip']}, nén {STAT['comp']}), {size/1e6:.1f} MB; {time.time()-T0:.0f}s")
