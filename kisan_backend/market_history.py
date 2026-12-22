"""Shared, source-labelled wholesale observations and role-scoped transaction history."""
import os
import math
import re
import json
import threading
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from fastapi import APIRouter, Depends, HTTPException, Query
from .database import db_session
from .auth import get_optional_principal, require_staff_roles
from .config import DATA_MODE, DEMO_OPEN

router = APIRouter(prefix="/api/v1", tags=["Market and transaction history"])
SOURCE = "AGMARKNET / data.gov.in"
RESOURCE = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
IST = timezone(timedelta(hours=5, minutes=30))
STATES = ("Tamil Nadu",)
_lock = threading.Lock()
_stop = threading.Event()
_worker = None


def ensure_tables(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS market_observations (
        state TEXT NOT NULL, district TEXT NOT NULL, market TEXT NOT NULL,
        commodity TEXT NOT NULL, variety TEXT NOT NULL, grade TEXT NOT NULL,
        price_date TEXT NOT NULL, min_price REAL NOT NULL, max_price REAL NOT NULL,
        modal_price REAL NOT NULL, unit TEXT NOT NULL, source TEXT NOT NULL,
        fetched_at TEXT NOT NULL,
        PRIMARY KEY(state,district,market,commodity,variety,grade,price_date,source)
    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_market_state_date ON market_observations(state,price_date)")
    conn.execute("""CREATE TABLE IF NOT EXISTS market_sync_status (
        state TEXT PRIMARY KEY, checked_at TEXT NOT NULL, status TEXT NOT NULL,
        records INTEGER NOT NULL
    )""")
    for col in ("buyer_id","farmer_id","delivery_partner_id"):
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_order_history_{col} ON orders({col},created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_wallet_history ON wallet_transactions(user_id,timestamp)")


def normalize(record, expected_state, fetched_at):
    r = {str(k).lower().strip(): v for k,v in record.items()}
    def s(k):
        return str(r.get(k) or "").strip()
    if s("state").casefold() != expected_state.casefold():
        raise ValueError("Unexpected state")
    d = s("arrival_date")
    try:
        day = date.fromisoformat(d)
    except ValueError:
        day = datetime.strptime(d, "%d/%m/%Y").date()
    if day > datetime.now(IST).date():
        raise ValueError("Future market date")
    prices = [float(s(k).replace(",","")) for k in ("min_price","max_price","modal_price")]
    if not all(math.isfinite(p) and p >= 0 for p in prices) or not prices[0] <= prices[2] <= prices[1]:
        raise ValueError("Invalid price range")
    if not all(s(k) for k in ("district","market","commodity")):
        raise ValueError("Missing location or crop")
    return (expected_state,s("district"),s("market"),s("commodity"),s("variety"),s("grade"),
            day.isoformat(),*prices,"quintal",SOURCE,fetched_at)


def store_records(records, state):
    now = datetime.now(timezone.utc).isoformat()
    rows = []
    for r in records:
        try:
            rows.append(normalize(r,state,now))
        except (ValueError, TypeError, AttributeError, OverflowError):
            continue
    with db_session() as conn:
        ensure_tables(conn)
        for row in rows:
            conn.execute("""INSERT INTO market_observations VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(state,district,market,commodity,variety,grade,price_date,source)
                DO UPDATE SET min_price=excluded.min_price,max_price=excluded.max_price,
                modal_price=excluded.modal_price,fetched_at=excluded.fetched_at""",row)
    return len(rows)


def fetch_state(state):
    key = os.environ.get("AGMARKNET_API_KEY","").strip()
    if not key:
        return False
    records = 0
    good = False
    try:
        # Pagination is bounded; retry subsequent days without overwriting history.
        for offset in range(0,100000,500):
            query = urlencode({"api-key": key,"format":"json","filters[state.keyword]":state,
                               "offset":offset,"limit":500})
            # Use the documented exact filter and allow the government API time to respond.
            request = Request(RESOURCE+"?"+query, headers={"Accept":"application/json", "User-Agent":"KisanAI/1.0 (market price sync)"})
            for attempt in range(2):
                try:
                    with urlopen(request,timeout=60) as response:
                        body=json.load(response)
                    break
                except (TimeoutError, OSError):
                    if attempt or _stop.wait(3):
                        raise
            batch=body.get("records")
            if not isinstance(batch,list):
                raise ValueError("Source unavailable")
            records += store_records(batch,state)
            if not batch or len(batch)<500:
                good = True
                break
    except Exception as exc:
        # Log only safe diagnostics, never the request URL or API key.
        code = getattr(exc, "code", None)
        print(f"Market sync failed for {state}: {type(exc).__name__}" +
              (f" HTTP {code}" if isinstance(code, int) else ""), flush=True)
    finally:
        with db_session() as conn:
            ensure_tables(conn)
            conn.execute("""INSERT INTO market_sync_status VALUES(?,?,?,?)
                ON CONFLICT(state) DO UPDATE SET checked_at=excluded.checked_at,
                status=excluded.status,records=excluded.records""",
                (state,datetime.now(timezone.utc).isoformat(),"ok" if good and records else "partial_or_unavailable",records))
    return bool(good and records)


def start_market_sync():
    global _worker
    if not os.environ.get("AGMARKNET_API_KEY","").strip() or os.environ.get("VERCEL"):
        return
    def loop():
        while not _stop.is_set():
            successful = False
            if _lock.acquire(blocking=False):
                try:
                    successful = all([fetch_state(state) for state in STATES])
                except Exception:
                    pass
                finally:
                    _lock.release()
            _stop.wait(6*3600 if successful else 15*60)
    if _worker is None or not _worker.is_alive():
        _worker = threading.Thread(target=loop,daemon=True,name="market-sync")
        _worker.start()


# Shared, audited image identifiers and multilingual catalogue aliases.
CROP_ART = {'tomato': 'tomato', 'தக்காளி': 'tomato', 'टमाटर': 'tomato', 'onion': 'onion', 'வெங்காயம்': 'onion', 'प्याज': 'onion', 'potato': 'potato', 'உருளைக்கிழங்கு': 'potato', 'आलू': 'potato', 'brinjal': 'brinjal', 'கத்தரிக்காய்': 'brinjal', 'बैंगन': 'brinjal', 'ladies finger': 'okra', 'வெண்டைக்காய்': 'okra', 'भिंडी': 'okra', 'carrot': 'carrot', 'கேரட்': 'carrot', 'गाजर': 'carrot', 'green chilli': 'chilli', 'பச்சை மிளகாய்': 'chilli', 'हरी मिर्च': 'chilli', 'capsicum': 'capsicum', 'குடைமிளகாய்': 'capsicum', 'शिमला मिर्च': 'capsicum', 'cabbage': 'cabbage', 'முட்டைக்கோஸ்': 'cabbage', 'पत्तागोभी': 'cabbage', 'cauliflower': 'cauliflower', 'காலிஃபிளவர்': 'cauliflower', 'फूलगोभी': 'cauliflower', 'beans': 'beans', 'பீன்ஸ்': 'beans', 'बीन्स': 'beans', 'beetroot': 'beetroot', 'பீட்ரூட்': 'beetroot', 'चुकंदर': 'beetroot', 'cucumber': 'cucumber', 'வெள்ளரிக்காய்': 'cucumber', 'खीरा': 'cucumber', 'bottle gourd': 'bottle', 'சுரைக்காய்': 'bottle', 'लौकी': 'bottle', 'bitter gourd': 'bitter', 'பாகற்காய்': 'bitter', 'करेला': 'bitter', 'snake gourd': 'snake', 'புடலங்காய்': 'snake', 'चिचिंडा': 'snake', 'ridge gourd': 'ridge', 'பீர்க்கங்காய்': 'ridge', 'तोरई': 'ridge', 'ash gourd': 'ash', 'சாம்பல் பூசணி': 'ash', 'पेठा': 'ash', 'radish': 'radish', 'முள்ளங்கி': 'radish', 'मूली': 'radish', 'ginger': 'ginger', 'இஞ்சி': 'ginger', 'अदरक': 'ginger', 'garlic': 'garlic', 'பூண்டு': 'garlic', 'लहसुन': 'garlic', 'drumstick': 'drumstick', 'முருங்கைக்காய்': 'drumstick', 'सहजन': 'drumstick', 'spinach': 'spinach', 'கீரை (பாலக்)': 'spinach', 'पालक': 'spinach', 'coriander leaves': 'coriander', 'கொத்தமல்லி': 'coriander', 'धनिया': 'coriander', 'mint leaves': 'mint', 'புதினா': 'mint', 'पुदीना': 'mint', 'banana (nendran)': 'banana', 'banana': 'banana', 'நேந்திரன் வாழை': 'banana', 'नेन्द्रन केला': 'banana', 'banana (robusta)': 'banana', 'ரோபஸ்டா வாழை': 'banana', 'रोबस्टा केला': 'banana', 'banana (yelakki)': 'banana', 'ஏலக்கி வாழை': 'banana', 'एलाक्की केला': 'banana', 'mango (alphonso)': 'mango', 'mango': 'mango', 'அல்போன்சா மாம்பழம்': 'mango', 'हापुस आम': 'mango', 'mango (banganapalli)': 'mango', 'பங்கனப்பள்ளி மாங்காய்': 'mango', 'बैंगनपल्ली आम': 'mango', 'apple (shimla red)': 'apple', 'apple': 'apple', 'சிம்லா ஆப்பிள்': 'apple', 'सेब': 'apple', 'lemon': 'lemon', 'எலுமிச்சை': 'lemon', 'नींबू': 'lemon', 'orange (nagpur)': 'orange', 'orange': 'orange', 'ஆரஞ்சு': 'orange', 'संतरा': 'orange', 'pomegranate (bhagwa)': 'pomegranate', 'pomegranate': 'pomegranate', 'பக்வா மாதுளை': 'pomegranate', 'अनार': 'pomegranate', 'papaya (red lady)': 'papaya', 'papaya': 'papaya', 'பப்பாளி': 'papaya', 'पपीता': 'papaya', 'guava (taiwan pink)': 'guava', 'guava': 'guava', 'கொய்யா': 'guava', 'अमरूद': 'guava', 'grapes (thompson seedless)': 'grapes', 'grapes': 'grapes', 'பச்சை திராட்சை': 'grapes', 'अंगूर': 'grapes', 'grapes (black jumbo)': 'blackgrapes', 'கருப்பு திராட்சை': 'blackgrapes', 'काले अंगूर': 'blackgrapes', 'watermelon': 'watermelon', 'தர்பூசணி': 'watermelon', 'तरबूज': 'watermelon', 'muskmelon': 'muskmelon', 'முலாம் பழம்': 'muskmelon', 'खरबूजा': 'muskmelon', 'sweet corn': 'corn', 'மக்காச்சோளம்': 'corn', 'स्वीट कॉर्न': 'corn', 'coconut (pollachi)': 'coconut', 'coconut': 'coconut', 'பொள்ளாச்சி தேங்காய்': 'coconut', 'नारियल': 'coconut', 'tender coconut': 'tender', 'இளநீர்': 'tender', 'डाभ नारियल': 'tender', 'pineapple': 'pineapple', 'அன்னாசி': 'pineapple', 'अनानास': 'pineapple', 'sapota (chiku)': 'sapota', 'sapota': 'sapota', 'சப்போட்டா': 'sapota', 'चीकू': 'sapota', 'paddy (sona masoori)': 'paddy', 'paddy': 'paddy', 'சோனா மசூரி நெல்': 'paddy', 'सोना मसूरी धान': 'paddy', 'paddy (basmati 1121)': 'paddy', 'பாசுமதி நெல்': 'paddy', 'बासमती धान': 'paddy', 'wheat (sharbati)': 'wheat', 'wheat': 'wheat', 'சர்பதி கோதுமை': 'wheat', 'शरबती गेहूँ': 'wheat', 'maize (yellow corn)': 'corn', 'மக்காச்சோளம் தானியம்': 'corn', 'मक्का दाना': 'corn', 'ragi (finger millet)': 'ragi', 'ragi': 'ragi', 'கேழ்வரகு (ராகி)': 'ragi', 'रागी': 'ragi', 'kambu (pearl millet)': 'kambu', 'kambu': 'kambu', 'கம்பு': 'kambu', 'बाजरा': 'kambu', 'red gram (toor dal)': 'redgram', 'red gram': 'redgram', 'துவரம் பருப்பு': 'redgram', 'अरहर / तुअर': 'redgram', 'black gram (urad dal)': 'blackgram', 'black gram': 'blackgram', 'உளுந்து': 'blackgram', 'उड़द': 'blackgram', 'green gram (moong)': 'greengram', 'green gram': 'greengram', 'பாசிப்பயறு': 'greengram', 'मूंग': 'greengram', 'bengal gram (chana)': 'bengalgram', 'bengal gram': 'bengalgram', 'கொண்டைக்கடலை': 'bengalgram', 'चना': 'bengalgram', 'groundnut (peanut)': 'groundnut', 'groundnut': 'groundnut', 'நிலக்கடலை': 'groundnut', 'मूंगफली': 'groundnut', 'sesame (gingelly)': 'sesame', 'sesame': 'sesame', 'எள்ளு': 'sesame', 'तिल': 'sesame', 'turmeric (salem finger)': 'turmeric', 'turmeric': 'turmeric', 'சேலம் விரலி மஞ்சள்': 'turmeric', 'हल्दी': 'turmeric', 'cotton (medium staple)': 'cotton', 'cotton': 'cotton', 'பருத்தி': 'cotton', 'कपास': 'cotton', 'sugarcane': 'sugarcane', 'கரும்பு': 'sugarcane', 'गन्ना': 'sugarcane', 'cardamom (green small)': 'cardamom', 'cardamom': 'cardamom', 'ஏலக்காய்': 'cardamom', 'इलायची': 'cardamom', 'black pepper': 'pepper', 'கருமிளகு': 'pepper', 'काली मिर्च': 'pepper', 'clove': 'clove', 'கிராம்பு': 'clove', 'लौंग': 'clove', 'cinnamon': 'cinnamon', 'இலவங்கப்பட்டை': 'cinnamon', 'दालचीनी': 'cinnamon', 'corn': 'corn', 'toor dal': 'redgram', 'palak': 'spinach', 'chilli': 'chilli', 'chili': 'chilli', 'eggplant': 'brinjal', 'okra': 'okra', 'tomatoes': 'tomato', 'potatoes': 'potato', 'onions': 'onion', 'small onion': 'smallonion', 'onion small': 'smallonion', 'shallot': 'smallonion', 'shallots': 'smallonion', 'sambar onion': 'smallonion', 'சின்ன வெங்காயம்': 'smallonion', 'छोटा प्याज': 'smallonion', 'bellary': 'onion', 'large onion': 'onion', 'பெரிய வெங்காயம்': 'onion', 'बड़ा प्याज': 'onion', 'onion green': 'greenonion', 'green onion': 'greenonion', 'spring onion': 'greenonion', 'short onion': 'smallonion', 'bhindi': 'okra', 'ladiesfinger': 'okra', 'green chillies': 'chilli', 'banana - green': 'banana', 'coriander( leaves)': 'coriander', 'french beans (frasbean)': 'beans', 'ridgeguard(tori)': 'ridge', 'snakeguard': 'snake', 'ashgourd': 'ash'}
def crop_key(text):
    return re.sub(r"\s+", " ", str(text or "").strip().casefold())

def image_key(commodity, variety=""):
    c, v = crop_key(commodity), crop_key(variety)
    if "onion" in c:
        if any(x in c+" "+v for x in ("small", "shallot", "sambar")):
            return "smallonion"
        if "green" in c or "green" in v:
            return "greenonion"
        if v in ("bellary", "large onion") or c == "onion":
            return "onion"
        return None
    if c == "grapes" and "black" in v: return "blackgrapes"
    return CROP_ART.get(c) or CROP_ART.get(c.split(" (")[0])

def search_terms(q):
    q = crop_key(q)[:100]
    if not q: return [""]
    special={"small onion": ["small onion","onion small","shallot","sambar onion"], "green onion":["onion green","green onion","spring onion"]}
    key=CROP_ART.get(q)
    if key=="smallonion": return special["small onion"]
    if key=="greenonion": return special["green onion"]
    if key:
        # Only use English aliases; never broaden the specific Bellary/large-onion search.
        if q in ("bellary","large onion","பெரிய வெங்காயம்","बड़ा प्याज"): return ["bellary","large onion"]
        return list(dict.fromkeys([q]+[a for a,k in CROP_ART.items() if k==key and a.isascii() and a not in ("bellary","large onion")]))[:30]
    return [q]

@router.get("/market/official")
def official_prices(state: str="Tamil Nadu", day: str|None=None, q: str="",
                    limit: int=Query(100,ge=1,le=200), offset: int=Query(0,ge=0),
                    commodity: str="", variety: str=""):
    if state not in STATES:
        raise HTTPException(400,"Only Tamil Nadu is enabled in this release.")
    if day:
        try: day=date.fromisoformat(day).isoformat()
        except ValueError: raise HTTPException(400,"Use YYYY-MM-DD for market date.")
    with db_session() as conn:
        ensure_tables(conn)
        days=[r["price_date"] for r in conn.execute(
            "SELECT DISTINCT price_date FROM market_observations WHERE state=? ORDER BY price_date DESC LIMIT 365",(state,)).fetchall()]
        selected=day or (days[0] if days else None)
        terms=search_terms(q)
        predicates="state=? AND price_date=? AND ("+" OR ".join("(instr(lower(commodity),?)>0 OR instr(lower(district),?)>0 OR instr(lower(market),?)>0 OR instr(lower(variety),?)>0)" for _ in terms)+")"
        args=(state,selected)+tuple(t for t in terms for _ in range(4))
        groups=conn.execute("SELECT commodity,variety,COUNT(*) AS count FROM market_observations WHERE "+predicates+
                            " GROUP BY commodity,variety ORDER BY commodity,variety",args).fetchall()
        facets=[dict(g, image_key=image_key(g["commodity"],g["variety"])) for g in groups]
        if commodity:
            predicates+=" AND commodity=? AND variety=?"
            args+=(commodity,variety)
        count=conn.execute("SELECT COUNT(*) AS n FROM market_observations WHERE "+predicates,args).fetchone()["n"]
        rows=conn.execute("SELECT * FROM market_observations WHERE "+predicates+
                          " ORDER BY commodity,variety,market,district,grade LIMIT ? OFFSET ?",args+(limit,offset)).fetchall()
        sync=conn.execute("SELECT * FROM market_sync_status WHERE state=?",(state,)).fetchone()
    today=datetime.now(IST).date().isoformat()
    return {"source":SOURCE,"price_type":"wholesale","state":state,"today":today,
            "selected_date":selected,"available_dates":days,"latest_date":days[0] if days else None,
            "stale":bool(days and days[0]<today),"configured":bool(os.environ.get("AGMARKNET_API_KEY","").strip()),
            "sync":dict(sync) if sync else None,"total":count,"groups":facets,"rows":[dict(r, image_key=image_key(r["commodity"],r["variety"])) for r in rows]}


@router.get("/market/series")
def market_series(commodity: str, variety: str, market: str, district: str, grade: str="", state: str="Tamil Nadu"):
    if state not in STATES: raise HTTPException(400,"Unsupported state")
    with db_session() as conn:
        ensure_tables(conn)
        rows=conn.execute("""SELECT price_date,min_price,max_price,modal_price,unit FROM market_observations
            WHERE state=? AND commodity=? AND variety=? AND market=? AND district=? AND grade=?
            ORDER BY price_date DESC LIMIT 90""",(state,commodity,variety,market,district,grade)).fetchall()
    return {"source":SOURCE,"rows":[dict(r) for r in reversed(rows)]}


staff_history=require_staff_roles(["super_admin","ops_manager","finance_officer"])


def order_history(principal, limit, offset, q):
    role=principal.get("role")
    col={"farmer":"farmer_id","buyer":"buyer_id","delivery_partner":"delivery_partner_id"}.get(role)
    args=[]
    clauses=["1=1"]
    if col:
        clauses.append(f"o.{col}=?")
        args.append(principal["user_id"])
    elif role!="staff":
        raise HTTPException(403,"Unsupported account role.")
    if q:
        clauses.append("(o.order_number LIKE ? OR c.name_en LIKE ? OR o.status LIKE ?)")
        args.extend(["%"+q[:100]+"%"]*3)
    where=" AND ".join(clauses)
    base=" FROM orders o JOIN crops c ON c.id=o.crop_id WHERE "+where
    with db_session() as conn:
        ensure_tables(conn)
        total=conn.execute("SELECT COUNT(*) AS n"+base,args).fetchone()["n"]
        rows=conn.execute("""SELECT o.id,o.order_number,o.created_at,o.updated_at,o.status,
            o.payment_status,o.quantity,o.unit,o.agreed_price,o.produce_total,o.delivery_fee,
            o.total_amount,o.is_seed,c.name_en AS crop_name,c.name_ta AS crop_name_ta,c.name_hi AS crop_name_hi,
            (SELECT COUNT(*) FROM order_events e WHERE e.order_id=o.id) AS event_count"""+
            base+" ORDER BY o.created_at DESC,o.id DESC LIMIT ? OFFSET ?",args+[limit,offset]).fetchall()
        history=[]
        for r in rows:
            item=dict(r)
            item["role_amount"]=item["produce_total"] if role=="farmer" else item["delivery_fee"] if role=="delivery_partner" else item["total_amount"]
            history.append(item)
        ledger=[]
        if col:
            ledger=[dict(r) for r in conn.execute("""SELECT transaction_type,amount,balance_after,
                order_id,reference_note,timestamp FROM wallet_transactions WHERE user_id=?
                ORDER BY timestamp DESC,id DESC LIMIT ? OFFSET ?""",
                (principal["user_id"],limit,offset)).fetchall()]
    return {"data_mode":DATA_MODE,"total":total,"rows":history,"wallet_entries":ledger}


@router.get("/history/me")
def my_history(limit: int=Query(30,ge=1,le=100),offset: int=Query(0,ge=0),q: str="",
               principal=Depends(get_optional_principal)):
    if not principal or principal.get("role") not in ("buyer","farmer","delivery_partner"):
        raise HTTPException(401,"Sign in with your account to view transaction history.")
    return order_history(principal,limit,offset,q)


@router.get("/admin/history")
def admin_history(limit: int=Query(50,ge=1,le=100),offset: int=Query(0,ge=0),q: str="",
                  principal=Depends(staff_history)):
    return order_history(principal,limit,offset,q)
