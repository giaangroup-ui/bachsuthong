import os, gzip, hashlib, json, re, html, time, urllib.request, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone, timedelta
FEEDS = {
 "the-gioi": [("VnExpress","https://vnexpress.net/rss/the-gioi.rss"),("Tuổi Trẻ","https://tuoitre.vn/rss/the-gioi.rss"),("VnEconomy","https://vneconomy.vn/kinh-te-the-gioi.rss"),("BBC Business","https://feeds.bbci.co.uk/news/business/rss.xml"),("CNBC","https://www.cnbc.com/id/100003114/device/rss/rss.html"),("MarketWatch","https://feeds.content.dowjones.io/public/rss/mw_topstories")],
 "thoi-su": [("VnExpress","https://vnexpress.net/rss/thoi-su.rss"),("Tuổi Trẻ","https://tuoitre.vn/rss/thoi-su.rss"),("Thanh Niên","https://thanhnien.vn/rss/thoi-su.rss"),("VietNamNet","https://vietnamnet.vn/thoi-su.rss")],
 "kinh-te-vn": [("VnExpress","https://vnexpress.net/rss/kinh-doanh.rss"),("Tuổi Trẻ","https://tuoitre.vn/rss/kinh-doanh.rss"),("Thanh Niên","https://thanhnien.vn/rss/kinh-te.rss"),("VietNamNet","https://vietnamnet.vn/kinh-doanh.rss"),("CafeF","https://cafef.vn/vi-mo-dau-tu.rss"),("VnEconomy","https://vneconomy.vn/dau-tu.rss")],
 "tai-chinh": [("CafeF","https://cafef.vn/thi-truong-chung-khoan.rss"),("CafeF","https://cafef.vn/doanh-nghiep.rss"),("CafeF","https://cafef.vn/tai-chinh-ngan-hang.rss"),("CafeF","https://cafef.vn/tai-chinh-quoc-te.rss"),("VnEconomy","https://vneconomy.vn/chung-khoan.rss"),("Vietstock","https://vietstock.vn/830/chung-khoan/co-phieu.rss"),("Vietstock","https://vietstock.vn/1636/nhan-dinh-phan-tich/nhan-dinh-thi-truong.rss"),("Vietstock","https://vietstock.vn/737/doanh-nghiep/hoat-dong-kinh-doanh.rss"),("Vietstock","https://vietstock.vn/772/the-gioi/chung-khoan-the-gioi.rss"),("Vietstock","https://vietstock.vn/761/kinh-te/vi-mo.rss"),("Đầu tư Chứng khoán","https://www.tinnhanhchungkhoan.vn/rss/chung-khoan-1.rss"),("Thanh Niên","https://thanhnien.vn/rss/kinh-te/chung-khoan.rss"),("Tuổi Trẻ","https://tuoitre.vn/rss/tai-chinh.rss"),("CNBC","https://www.cnbc.com/id/15839069/device/rss/rss.html"),("MarketWatch","https://feeds.content.dowjones.io/public/rss/RSSMarketsMain"),("Investing.com","https://www.investing.com/rss/news_25.rss")],
 "ai": [("VnExpress","https://vnexpress.net/rss/so-hoa.rss","ai"),("VnExpress","https://vnexpress.net/rss/khoa-hoc-cong-nghe.rss","ai"),("Tuổi Trẻ","https://tuoitre.vn/rss/cong-nghe.rss","ai"),("Thanh Niên","https://thanhnien.vn/rss/cong-nghe.rss","ai"),("Dân trí","https://dantri.com.vn/rss/cong-nghe.rss","ai"),
   ("TechCrunch","https://techcrunch.com/category/artificial-intelligence/feed/","ai"),("The Verge","https://www.theverge.com/rss/ai-artificial-intelligence/index.xml","ai"),("MIT Technology Review","https://www.technologyreview.com/topic/artificial-intelligence/feed","ai"),("MIT Technology Review","https://www.technologyreview.com/feed/","ai"),("Google AI","https://blog.google/technology/ai/rss/","ai"),("Ars Technica","https://arstechnica.com/ai/feed/","ai"),("Wired","https://www.wired.com/feed/tag/ai/latest/rss","ai"),("Google DeepMind","https://deepmind.google/blog/rss.xml","ai"),("BBC Technology","https://feeds.bbci.co.uk/news/technology/rss.xml","ai"),("Hugging Face","https://huggingface.co/blog/feed.xml"),("OpenAI","https://openai.com/news/rss.xml")],
 "van-hoa": [("VnExpress","https://vnexpress.net/rss/giai-tri.rss"),("Tuổi Trẻ","https://tuoitre.vn/rss/giai-tri.rss"),("Tuổi Trẻ","https://tuoitre.vn/rss/van-hoa.rss"),("Thanh Niên","https://thanhnien.vn/rss/giai-tri.rss"),("Thanh Niên","https://thanhnien.vn/rss/van-hoa.rss"),("VietNamNet","https://vietnamnet.vn/giai-tri.rss"),
   ("VTV","https://vtv.vn/rss/van-hoa-giai-tri.rss"),("Vietnamplus","https://www.vietnamplus.vn/rss/vanhoa-215.rss"),("Vietnamplus","https://www.vietnamplus.vn/rss/vanhoa/dienanh-293.rss"),("Vietnamplus","https://www.vietnamplus.vn/rss/vanhoa/amnhac-321.rss"),("Dân trí","https://dantri.com.vn/rss/giai-tri.rss"),("Znews","https://znews.vn/rss/giai-tri.rss"),("Tiền Phong","https://tienphong.vn/rss/giai-tri-36.rss"),("Báo Văn hóa","https://baovanhoa.vn/rss/van-hoa.rss"),("Kenh14","https://kenh14.vn/star.rss"),("Kenh14","https://kenh14.vn/cine.rss"),("Kenh14","https://kenh14.vn/musik.rss"),
   ("Variety","https://variety.com/feed/"),("The Hollywood Reporter","https://www.hollywoodreporter.com/feed/"),("Deadline","https://deadline.com/feed/"),("Pitchfork","https://pitchfork.com/feed/feed-news/rss"),("NME","https://www.nme.com/feed"),("Rolling Stone","https://www.rollingstone.com/music/feed/"),("Billboard","https://www.billboard.com/feed/"),("The Guardian","https://www.theguardian.com/culture/rss"),("The Guardian","https://www.theguardian.com/film/rss"),("The Guardian","https://www.theguardian.com/books/rss")],
 "bat-dong-san": [("CafeF","https://cafef.vn/bat-dong-san.rss"),("VnExpress","https://vnexpress.net/rss/bat-dong-san.rss"),("VnEconomy","https://vneconomy.vn/dia-oc.rss"),("Vietstock","https://vietstock.vn/4186/bat-dong-san/thi-truong-nha-dat.rss"),("Đầu tư Chứng khoán","https://www.tinnhanhchungkhoan.vn/rss/bat-dong-san-2.rss"),("Tuổi Trẻ","https://tuoitre.vn/rss/nha-dat.rss"),("Thanh Niên","https://thanhnien.vn/rss/kinh-te/dia-oc.rss"),("Báo Xây dựng","https://baoxaydung.vn/rss/bat-dong-san.rss"),("Dân trí","https://dantri.com.vn/rss/bat-dong-san.rss"),("VietNamNet","https://vietnamnet.vn/bat-dong-san.rss")],
}
MAXPER=40; MAXAGE=68*3600  # khớp rank.MAXAGE (68 giờ)
DEEP={"ai","van-hoa","tai-chinh","bat-dong-san"}
def clean(s):
    s=html.unescape(html.unescape(re.sub(r"<[^>]+>"," ",s or ""))); return re.sub(r"\s+"," ",s).strip()
def img_of(it, raw):
    for el in it:
        t=el.tag.split('}')[-1]
        if t in("thumbnail","content") and el.get("url"): return el.get("url")
        if t=="enclosure" and "image" in (el.get("type") or "image"): return el.get("url")
    m=re.search(r'<img[^>]+src=["\']([^"\']+)',raw or "")
    return m.group(1) if m else ""
AICS=re.compile(r"(?<![\w])(AI|A\.I\.|GenAI|AGI|LLMs?|GPT[-\w]*|ChatGPT|OpenAI|Gemini|Claude|Anthropic|Copilot|DeepSeek|Llama|Mistral|Grok|Nvidia)(?![\w])")
AIWD=re.compile(r"chatbot|machine learning|deep learning|neural net|robot|trí tuệ nhân tạo|học máy|mô hình ngôn ngữ|artificial intelligence",re.I)
class _A:
    def search(self,t): return AICS.search(t) or AIWD.search(t)
AIRE=_A()
SUBS={"ai":[("ai-vn",r"Việt Nam|\bVN\b|tại Việt|người Việt|doanh nghiệp Việt|Bộ KH|Hà Nội|TP\.?HCM|Viettel|FPT|VNPT|MISA"),("ai-model",r"\bmodel|mô hình|GPT|Gemini|Claude|Llama|Grok|DeepSeek|Mistral|chatbot|ra mắt|launch|release|phiên bản|app\b|sản phẩm|Copilot|agent"),("ai-research",r"research|nghiên cứu|paper|study|benchmark|scientist|nhà khoa học|alignment|safety|Import AI|arXiv|lab\b"),("ai-biz",r"doanh nghiệp|startup|đầu tư|funding|raise|billion|tỷ|enterprise|business|công ty|thị trường|Nvidia|chip|data ?cent|ứng dụng|y tế|giáo dục|ngân hàng")],
 "tai-chinh":[("ck-world",r"Phố Wall|Wall Street|S&P|Dow|Nasdaq|Nikkei|chứng khoán (thế giới|Mỹ|châu Á|châu Âu|Trung Quốc|Nhật)|Fed\b|stocks?|futures|global markets|Asian markets|Europe"),("ck-foreign",r"khối ngoại|nhà đầu tư nước ngoài|tự doanh|bán ròng|mua ròng|ETF|foreign investors"),("ck-analysis",r"khuyến nghị|nhận định|phân tích|định giá|giá mục tiêu|triển vọng|chiến lược|góc nhìn|kịch bản|dự báo|nên mua|outlook|analyst"),("ck-corp",r"lợi nhuận|doanh thu|KQKD|kết quả kinh doanh|quý \d|quý [IV]+|cổ tức|ĐHĐCĐ|phát hành|niêm yết|lãi ròng|báo lãi|báo lỗ|thua lỗ|cổ đông|earnings|revenue"),("ck-macro",r"lãi suất|tỷ giá|NHNN|Ngân hàng Nhà nước|lạm phát|CPI|GDP|tín dụng|vĩ mô|chính sách tiền tệ|trái phiếu|USD|nâng hạng|FTSE|MSCI"),("ck-today",r"VN-?Index|phiên|thanh khoản|cổ phiếu|chứng khoán|HoSE|HNX|UPCoM|VN30|tăng điểm|giảm điểm|thị trường")],
 "bat-dong-san":[("bds-credit",r"lãi suất|vay mua nhà|tín dụng|cho vay|ngân hàng|gói \d+|trái phiếu|dòng tiền"),("bds-policy",r"luật|pháp lý|nghị định|thông tư|quy hoạch|sổ hồng|sổ đỏ|giấy chứng nhận|bảng giá đất|thuế|Quốc hội|Chính phủ|thu hồi đất|đấu giá đất|chính sách"),("bds-infra",r"hạ tầng|cao tốc|metro|đường sắt|sân bay|cầu\b|vành đai|đường cao|cảng|khu công nghiệp|giao thông"),("bds-corp",r"VIC|VHM|Vingroup|Vinhomes|NVL|Novaland|KDH|Khang Điền|DXG|Đất Xanh|NLG|Nam Long|PDR|Phát Đạt|DIG|CEO|KBC|HDG|TCH|lợi nhuận|doanh thu|cổ phiếu|doanh nghiệp bất động sản|chủ đầu tư"),("bds-project",r"dự án|căn hộ|chung cư|khu đô thị|nhà ở xã hội|mở bán|bàn giao|khởi công|condotel|biệt thự"),("bds-market",r"giá|thị trường|nhà đất|đất nền|thanh khoản|giao dịch|nguồn cung|cho thuê|môi giới")],
 "van-hoa":[("vh-music",r"nhạc|ca sĩ|rapper|rap\b|Spotify|chart|bảng xếp hạng|hit\b|Taylor Swift|BTS|BLACKPINK|Sơn Tùng|MV\b|album|concert|hòa nhạc|music|song|singer|rapper|Billboard|Grammy|tour\b|K-?pop|ban nhạc|band\b|bài hát"),("vh-film",r"phim|phòng vé|Marvel|Disney|Hollywood|Pixar|K-?drama|Emmy|Cannes|Golden Globe|điện ảnh|đạo diễn|diễn viên|film|movie|cinema|box office|doanh thu phòng vé|Oscar|Netflix|series|trailer|liên hoan phim|festival"),("vh-book",r"sách|tiểu thuyết|nhà văn|tác giả|văn học|book|novel|author|poet|thơ|literary"),("vh-star",r"sao\b|nghệ sĩ|ngôi sao|siêu sao|NSND|NSƯT|diva|idol|fan\b|người hâm mộ|đám cưới|tình trẻ|bạn gái|bạn trai|qua đời|actor|actress|star\b|stars\b|Kardashian|Beyoncé|showbiz|hoa hậu|người mẫu|scandal|celebrity|kết hôn|ly hôn|hẹn hò|MC\b|Hoa hậu|người đẹp"),("vh-art",r"văn hóa|nghệ thuật|triển lãm|di sản|bảo tàng|sân khấu|kịch|múa|lễ hội|art\b|museum|exhibition|theatre|theater|heritage|painting")]}
def sub_of(ch,txt,src):
    if ch not in SUBS: return ""
    if ch=="ai" and src in("Google DeepMind","MIT Technology Review","Hugging Face") and re.search(SUBS["ai"][2][1],txt,re.I): return "ai-research"
    for k,rx in SUBS[ch]:
        if re.search(r"(?<![\w])(?:"+rx+r")(?![\w])",txt,re.I): return k
    return {"ai":"ai-news","van-hoa":"vh-art","tai-chinh":"ck-today","bat-dong-san":"bds-market"}[ch]
# ---- Lọc tin không phải tin tức (hỏi đáp, quảng bá, bản tin email, mẹo cá nhân, trò chơi...) ----
JUNK_T=re.compile(r"^(Submit your questions|Ask (an?|the|me)\b|Dear\b|Quiz\b|Watch live|Live updates?|Listen\b)|\bQ&A\b|\bAMA\b|newsletter|podcast\b|\bquiz\b|crossword|Wordle|Connections.{0,3} answers|answers? and hints|hints? (and|for) today|horoscope|promo code|coupon|gift guide|Black Friday deals?|Cyber Monday deals?|best .{0,40}(to buy|deals?)\b|Jim Cramer|Cramer['’]s|Moneyist|sponsored|webinar|"
  r"^(I['’]m|I['’]ve|I have|I was|I want|I need|My |We['’]re|We['’]ve|Should I|Am I|Can I|How do I|Do I|Help!|Is it (wrong|okay|ok))\b|^(A|An) \d+-year-old|\bHere are (the )?\d+\b|^\d+ (things|ways|tips|reasons|best)\b|"
  r"Framed.{0,20}answer|answer today|today[’']s (puzzle|answer)|Strands|Spelling Bee|Mini crossword|DIRECTV|DirecTV|\bpromo\b|\bdeals? (on|for|at)\b|"
  r"401\(k\)|\bIRA\b|retirement (savings|plan|account)|financial planners?|Social Security|\bMedicare\b|your (savings|taxes|retirement|paycheck)|how much (to|should) (spend|save)|\bbudget(ing)?\b.{0,20}(tips?|hobby)|credit[- ]card (offer|debt)|mortgage rates today|student loans?|Christmas bonus|who gets it|revamp your|your (bond|portfolio|money|investments?|finances?|budget|credit|wallet|paycheck)\b|we earn \$|how (our|my|we|I) (marriage|family|couple)|money (tips|moves|mistakes)|financial advice|personal finance|how to (save|invest|retire|budget|boost your)|cải tổ việc nắm giữ|cuộc hôn nhân|tư vấn tài chính cá nhân|^Why you (should|shouldn)|tips? (for|to) (save|saving)|"
  r"^(Gửi câu hỏi|Hỏi đáp|Bạn đọc hỏi|Tư vấn:|Mời bạn đọc)|là ngày gì\??$|Đáp án|giải đố|tử vi|cung hoàng đạo|xem ngày tốt|con số may mắn|mã giảm giá|^Trực tiếp:|^Tôi (có|nên|muốn|đang|đã|là)\b",re.I)
JUNK_L=re.compile(r"/(opinion|opinions|op-ed|commentary|columnists?|personal-finance|advice|moneyist|picks|deals|shopping|coupons|sponsored|podcasts?|video|videos|live|livestream[^/]*|investingclub|newsletters?|quiz|puzzles?|games?)(/|$)|/story/livestream|wordle|crossword",re.I)
def junk(t,link): return bool(JUNK_T.search(t or "")) or bool(JUNK_L.search(link or ""))
# ---- Độ thuần chuyên mục: chặn tin thiên tai, tai nạn, hình sự, chính trị, thể thao... lọt sang Văn hóa – Giải trí ----
VH_NEG=re.compile(r"sạt lở|lũ quét|lũ lụt|ngập lụt|\blũ\b|bão số|áp thấp|thiên tai|động đất|sóng thần|khẩn cấp|cứu hộ|cứu nạn|di dời dân|tai nạn|va chạm|lật xe|đâm xe|hỏa hoạn|cháy nhà|\bcháy\b|thương vong|tử vong|thiệt mạng|đuối nước|khởi tố|bắt giữ|bắt tạm giam|truy nã|lừa đảo|ma túy|án mạng|giết|cướp|Bộ Chính trị|Ban Bí thư|Quốc hội|Chủ tịch nước|Thủ tướng|bầu cử|đại hội Đảng|nghị quyết|UBND (tỉnh|xã|phường|huyện)|kinh tế|lãi suất|chứng khoán|bất động sản|giá vàng|bóng đá|cầu thủ|\bHLV\b|V-?League|Ngoại hạng|Champions League|World Cup|SEA Games|\btrận (đấu|hòa|thắng|thua)|tỷ số|"
  r"landslide|flood|earthquake|hurricane|wildfire|emergency|evacuat|crash|killed|shooting|stabbing|arrested|indicted|murder|election|parliament|senate|congress|tariff|stocks?\b|football|soccer|NFL|NBA|Premier League",re.I)
VH_POS=re.compile(r"phim|điện ảnh|ca sĩ|nhạc|MV\b|album|concert|liveshow|nghệ sĩ|diễn viên|đạo diễn|sao |showbiz|hoa hậu|hoa khôi|á hậu|người mẫu|NSND|NSƯT|văn hóa|nghệ thuật|di sản|lễ hội|bảo tàng|triển lãm|sân khấu|sách|văn học|nhà văn|giải thưởng|liên hoan|idol|K-?pop|rapper|"
  r"film|movie|actor|actress|singer|music|album|song|concert|tour\b|director|Hollywood|Netflix|series|TV\b|show\b|festival|Oscar|Grammy|Emmy|book|novel|museum|art\b|celebrity|star\b|band\b|trailer|box office",re.I)
BDS_POS=re.compile(r"bất động sản|\bBĐS\b|nhà đất|địa ốc|căn hộ|chung cư|nhà ở|đất nền|đất đai|quy hoạch|dự án|khu đô thị|đô thị|biệt thự|liền kề|shophouse|mặt bằng|văn phòng cho thuê|sổ đỏ|sổ hồng|giá nhà|thị trường nhà|cho thuê|môi giới|chủ đầu tư|khu công nghiệp|condotel|nghỉ dưỡng|tái định cư|nhà xã hội|Luật Đất đai|bảng giá đất|tiền sử dụng đất|vay mua nhà|tòa nhà|tháp |real estate|property|housing|apartment|homebuyers?|\bhomes?\b",re.I)
BDS_STRONG=re.compile(r"bất động sản|\bBĐS\b|nhà đất|địa ốc|căn hộ|chung cư|đất nền|khu đô thị|dự án|sổ đỏ|sổ hồng|nhà ở|biệt thự|liền kề|real estate|housing",re.I)
BDS_LIFESTYLE=re.compile(r"mẹo|trang trí|nội thất|phong thủy|loại cây|cây (trồng|cảnh|phát tài|lộc)|tài lộc|dọn dẹp|vệ sinh|phòng tắm|nhà bếp|giặt|decor|interior",re.I)
BDS_NEG=re.compile(r"mẹo|trang trí|phong thủy|loại cây|cây (trồng|cảnh|phát tài|lộc)|tài lộc|dọn dẹp|vệ sinh|phòng tắm|nhà bếp|giặt|bệnh viện|sáp nhập|tinh gọn|đơn vị sự nghiệp|phát hành riêng lẻ|chào bán (cổ phiếu|riêng)|trái phiếu|thu phí|trạm (BOT|thu phí)|phí (cao tốc|đường bộ)|cháy|hỏa hoạn|đu đủ|nhà máy giày|ly hôn|hôn nhân|nuôi trồng|nông sản|tăng vốn|cổ đông|đại hội đồng",re.I)
AI_NEG=re.compile(r"drone|máy bay không người lái|Iran|missile|tên lửa|quân sự|chiến tranh|tai nghe|earbuds?|\bheadphones?\b|laptop|smartphone|điện thoại|đánh giá:|\breview\b|review of|Ars Live|livestream|webinar|\bAsk Advisor\b|Kaggle|chương trình đánh giá|evaluation intensive|móng tay|fingernail|enron|NAND|stent|lòng mạch",re.I)
def off_topic(ch,t,s):
    if ch=="ai": return bool(AI_NEG.search(t))
    if ch=="van-hoa": return bool(VH_NEG.search(t)) and not VH_POS.search(t)
    if ch=="bat-dong-san":
        if BDS_LIFESTYLE.search(t): return True
        if BDS_NEG.search(t) and not BDS_STRONG.search(t): return True
        return not BDS_POS.search(t+" "+(s or ""))
    return False
CITY=[("hn",r"Hà Nội|Thủ đô|Hanoi"),("hcm",r"TP\.? ?HCM|TP\.? ?Hồ Chí Minh|Sài Gòn|Thủ Đức|Ho Chi Minh"),("dn",r"Đà Nẵng|Da Nang")]
try: KT=set(json.load(open("data/market.json"))["tk"])
except Exception: KT=set()
KT|=set("VIC VHM VRE NVL KDH DXG NLG PDR DIG CEO KBC HDG TCH FPT HPG SSI VCB TCB MBB ACB VNM MWG".split())
KT-=set("HCM VND USD CEO GDP CPI ETF IPO".split())
def tickers(t): return sorted({w for w in re.findall(r"(?<![A-Za-z0-9])([A-Z]{3})(?![A-Za-z0-9])",t) if w in KT})[:6]
A="{http://www.w3.org/2005/Atom}"
def pdate(s):
    s=(s or "").strip()
    if not s: return None
    s2=re.sub(r"([+-]\d{2})$",r"\g<1>00",s); s2=re.sub(r"([+-]\d{2}):(\d{2})$",r"\1\2",s2)
    try: return int(parsedate_to_datetime(s2).timestamp())
    except Exception: pass
    for f in("%m/%d/%Y %I:%M:%S %p","%d/%m/%Y %H:%M:%S","%Y-%m-%d %H:%M:%S","%Y-%m-%dT%H:%M:%S"):
        try: return int(datetime.strptime(s,f).replace(tzinfo=timezone(timedelta(hours=7))).timestamp())
        except Exception: pass
    try: return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp())
    except Exception: return None
def iso(s):
    try: return int(datetime.fromisoformat(s.replace("Z","+00:00")).timestamp())
    except Exception: return int(time.time())
items, ok, bad = [], [], []; drop=[0]
now0=time.time()
for ch, feeds in FEEDS.items():
    for f in feeds:
        src,url=f[0],f[1]; flt=f[2] if len(f)>2 else ""
        try:
            data=None
            for att,ua in enumerate(("Mozilla/5.0 BachSuThong","Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36","Feedly/1.0 (+http://www.feedly.com/fetcher.html)")):
                try:
                    data=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":ua,"Accept":"application/rss+xml,application/xml;q=0.9,*/*;q=0.8"}),timeout=25).read(); break
                except Exception:
                    if att==2: raise
                    time.sleep(1.5)
            if data[:2]==b"\x1f\x8b": data=gzip.decompress(data)
            root=ET.fromstring(data.lstrip(b"\xef\xbb\xbf \r\n\t")); n=0
            for it in list(root.iter("item"))+list(root.iter(A+"entry")):
                if it.tag==A+"entry":
                    g=lambda k:(it.findtext(A+k) or "")
                    desc=g("summary") or g("content"); le=[l for l in it.findall(A+"link") if l.get("rel","alternate")=="alternate"]
                    link=(le[0].get("href") if le else "").strip(); ts=iso(g("published") or g("updated"))
                else:
                    g=lambda k:(it.findtext(k) or "")
                    desc=g("description"); link=g("link").strip()
                    ts=pdate(g("pubDate"))
                if not link or ts is None: continue
                if now0-ts>MAXAGE: continue  # quá 3 ngày -> bỏ
                s=clean(desc); t=clean(g("title"))
                if flt=="ai" and not AIRE.search(t+" "+s): continue
                if junk(t,link) or off_topic(ch,t,s): drop[0]+=1; continue
                s=s[:220]+("…" if len(s)>220 else "")
                items.append(dict(title=t,summary=s,image=img_of(it,desc),source=src,link=link,time=ts,channel=ch))
                sb=sub_of(ch,t+" "+s,src)
                if sb: items[-1]["sub"]=sb
                if ch in("tai-chinh","bat-dong-san"):
                    tk=tickers(t+" "+s)
                    if tk: items[-1]["tk"]=tk
                if ch=="bat-dong-san":
                    cy=next((k for k,rx in CITY if re.search(rx,t+" "+s)),"other"); items[-1]["city"]=cy
                n+=1
                if n>=MAXPER: break
            ok.append([src,url,n])
        except Exception as e:
            bad.append([src,url,str(e)[:80]])
import sys; sys.path.insert(0,os.path.dirname(__file__)); from rank import dedup, topic_dedup, garbled, decode_html, MAXAGE as _MA
now=time.time()
out=topic_dedup(dedup([x for x in items if x["title"] and x["time"]<=now+3600 and now-x["time"]<=_MA and not garbled(x["title"]+" "+x["summary"])]))  # chống trùng: mỗi cụm giữ 1 bài nguồn uy tín
print("filtered junk/off-topic:",drop[0],"| dedup:",len(items),"->",len(out))

PERCH=100
_c={}
_o=[]
for x in out:
    k2=(x["channel"],x["source"])
    if x["channel"] in DEEP:
        _c[k2]=_c.get(k2,0)+1
        if _c[k2]>15: continue
    _c[x["channel"]]=_c.get(x["channel"],0)+1
    if _c[x["channel"]]<=PERCH: _o.append(x)
out=_o
TOPN=12; DEEPN=20
ART="cache/articles";os.makedirs(ART,exist_ok=True);os.makedirs("data",exist_ok=True)
for x in out: x["id"]=hashlib.sha1(x["link"].encode()).hexdigest()[:12]
from rank import score_hot, wanted
score_hot(out,now)
want=[]
for ch in FEEDS:
    want+= [x for x in out if x["channel"]==ch][:DEEPN if ch in DEEP else TOPN]
_w={x["id"] for x in want}
want+=[x for x in wanted(out,int(os.environ.get("AUDIO_PER_CH","30"))) if x["id"] not in _w]  # bài sẽ được MC phân tích cần nội dung đầy đủ
def extract(x):
    p=f"{ART}/{x['id']}.json"
    if os.path.exists(p): return True
    try:
        import trafilatura
        req=urllib.request.Request(x["link"],headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"})
        rs=urllib.request.urlopen(req,timeout=20); raw=decode_html(rs.read(),rs.headers.get("Content-Type",""))
        txt=trafilatura.extract(raw,include_comments=False,include_tables=False,favor_precision=True) or ""
        if garbled(txt): return False  # văn bản lỗi mã hóa -> không dùng làm bài đầy đủ (MC không đọc rác)
        dp=x["channel"] in DEEP
        paras=[q.strip() for q in txt.split("\n") if len(q.strip())>40][:15 if dp else 8]
        if not paras: return False
        body=[];n=0
        for q in paras:
            if n>(6000 if dp else 2500): break
            body.append(q);n+=len(q)
        json.dump(dict(id=x["id"],paras=body,more=len(paras)>len(body) or len(txt)>n,words=len(txt.split())),open(p,"w"),ensure_ascii=False)
        return True
    except Exception as e:
        return False
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(8) as ex: res=list(ex.map(extract,want))
for x,r in zip(want,res):
    if r: x["full"]=1
keep={x["id"] for x in out if x.get("full")}
for f in os.listdir(ART):
    if f.split(".")[0] not in keep: os.remove(ART+"/"+f)  # giữ cả file dịch <id>.tr.json của bài còn hiển thị (trước đây bị xóa mỗi lượt -> dịch lại toàn bộ)
for x in out:
    if not x.get("full") and os.path.exists(f"{ART}/{x['id']}.json"): x["full"]=1
    if x.get("full"):
        try:
            w=json.load(open(f"{ART}/{x['id']}.json")).get("words",0)
            if w: x["rt"]=max(1,round(w/(230 if x["source"] not in("VnExpress","Tuổi Trẻ","Thanh Niên","VietNamNet","CafeF","VnEconomy","Vietstock","Đầu tư Chứng khoán","Dân trí","Báo Xây dựng","VTV","Vietnamplus","Znews","Tiền Phong","Báo Văn hóa","Kenh14") else 300)))
        except Exception: pass
print("articles:",sum(res),"/",len(want))
json.dump(dict(updated=int(now),sources_ok=ok,sources_failed=bad,items=out),open("data/news.json","w"),ensure_ascii=False)
print(len(out),"items; ok",len(ok),"failed",bad)

# Cổng kiểm tra: KHÔNG đăng nếu lượt lấy tin hỏng (quá ít nguồn/quá ít tin/không có tin mới) -> job lỗi, trang cũ giữ nguyên, workflow dự phòng sẽ chạy lại
_tot=sum(len(v) for v in FEEDS.values()); _newest=max([x["time"] for x in out] or [0])
if len(ok)<0.6*_tot or len(out)<150 or time.time()-_newest>8*3600:
    print("FETCH QUA XAU: nguon ok",len(ok),"/",_tot,"| tin",len(out),"| tin moi nhat cach",round((time.time()-_newest)/3600,1),"gio"); raise SystemExit(1)
