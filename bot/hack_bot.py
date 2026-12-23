"""
Бот разборов взломов: сам находит свежую новость о взломе в крипте,
рисует карточку и публикует пост в MAX и/или Telegram.

Что делает за один запуск (GitHub Actions, без своих серверов):
  1. Читает RSS (русские и английские ленты), отбирает новости о взломах.
  2. Берёт самую свежую неопубликованную (не старше MAX_AGE_HOURS).
  3. Определяет тип атаки по ключевым словам.
  4. Рисует карточку 1080x1080 (bot/out/card.jpg).
  5. Собирает текст: новость своими словами-шаблонами + чем устроен иначе
     AnchorVaultCoin. Аргументы — только факты из кода контракта
     и BTC/LTC-сейфа (см. ARGS ниже), без обещаний «неуязвимости».
  6. Публикует туда, где заданы секреты, и запоминает ссылку в hack_state.json.

Чужой текст не копируем: из новости берём только заголовок, сумму, дату и ссылку.

Секреты (GitHub → Settings → Secrets → Actions), любые можно не задавать:
  MAX_BOT_TOKEN, MAX_CHAT_ID         — бот MAX и id канала
  TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT  — уже есть у телеграм-автопостинга
Без секретов бот ничего не публикует (режим проверки), только рисует карточку.

Запуск:  python3 bot/hack_bot.py            — обычный
         python3 bot/hack_bot.py --dry      — без публикации, печать поста
"""
import email.utils
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(HERE, "hack_state.json")
FEED_FILE = os.path.join(HERE, "..", "docs", "max", "news.json")  # лента для мини-приложения
OUT_DIR = os.path.join(HERE, "out")
FONT_B = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
FONT_R = os.path.join(HERE, "fonts", "DejaVuSans.ttf")
LOGO = os.path.join(HERE, "assets", "logo.png")

MAX_AGE_HOURS = 96
MAX_API = "https://platform-api2.max.ru"
CHANNEL_LINK = "https://max.ru/channel_anchorvaultcoin"
SITE = "https://anchorvaultcoin.com"

# (название, адрес, язык, лента только про крипту)
FEEDS = [
    ("ForkLog", "https://forklog.com/feed", "ru", True),
    ("The Defiant", "https://thedefiant.io/api/feed", "en", True),
    ("Cointelegraph", "https://cointelegraph.com/rss", "en", True),
    ("Decrypt", "https://decrypt.co/feed", "en", True),
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/", "en", True),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews", "en", False),
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/", "en", False),
]

# для общих лент (не только про крипту) такое слово обязано быть в заголовке
CRYPTO = [
    "crypto", "bitcoin", "ethereum", "defi", "web3", "token", "blockchain", "stablecoin",
    "solana", "nft", "dex", "seed phrase", "metamask",
    "крипт", "биткоин", "эфир", "токен", "блокчейн", "стейблкоин", "defi",
]
THEFT = [
    "hack", "hacked", "exploit", "drain", "stolen", "steal", "stole", "heist", "theft",
    "attacker", "phishing", "drainer", "compromised", "rug pull", "bounty to recover",
    "взлом", "хакер", "похитил", "украл", "украден", "эксплойт", "эксплоит",
    "фишинг", "дрейнер", "увел", "увёл", "скомпрометир", "атаковал", "атаке подвер",
]
STOP = [
    "price prediction", "etf", "rally", "bull run", "forecast", "all-time high", "quantum",
    "ransom", "extort", "watchdog", "fatf", "recap", "patches", "warns",
    "прогноз", "курс биткоина", "аналитик", "квант", "вымогат", "потребовали", "выкуп",
]

# ---------------------------------------------------------------------------
# Типы атак. Слова ищутся в заголовке и описании новости (нижний регистр).
# root — коротко, в чём обычно корень такой атаки.
# arg  — ключ из ARGS: чем устроен иначе AnchorVaultCoin.
# ---------------------------------------------------------------------------
KINDS = [
    ("oracle", "Манипуляция ценой", ["oracle", "оракул", "price manipulation", "манипуляц", "flash loan", "flashloan",
                                      "флэш", "флеш", "price feed"],
     "протокол брал цену из источника, который можно сдвинуть или подделать, и выдавал деньги под «раздутый» залог.",
     "no_prices"),
    ("bridge", "Атака на мост", ["bridge", "мост", "cross-chain", "кроссчейн", "layerzero", "wormhole"],
     "мост между сетями держит крупные суммы в одном месте, и одна ошибка в проверке сообщений открывает доступ ко всем.",
     "no_bridges"),
    ("mint", "Печать токенов из воздуха", ["mint", "минт", "infinite", "бесконечн", "inflat", "из воздуха", "yield bug"],
     "ошибка в учёте позволила создать токены без обеспечения и обменять их на настоящие.",
     "solvency"),
    ("phishing", "Фишинг и вредные подписи", ["phish", "фишинг", "drainer", "дрейнер", "approval", "permit", "signature",
                                             "подпис", "poisoning", "отравлен", "fake", "поддельн", "malware", "вредонос",
                                             "social engineering", "социальн", "impersonat"],
     "пользователя уговорили подписать или отправить то, что он не проверил, — сам код при этом мог быть исправен.",
     "signatures"),
    ("keys", "Утечка ключей", ["private key", "приватн", "ключ", "key", "hot wallet", "горяч", "multisig", "мультисиг",
                               "compromised", "скомпрометир", "exchange", "бирж", "seed", "сид"],
     "у злоумышленника оказались ключи, которыми подписывают переводы, — и деньги ушли сразу, без паузы на реакцию.",
     "keys"),
    ("rug", "Вывод средств командой", ["rug", "exit scam", "скам", "insider", "инсайдер", "admin key", "owner"],
     "у команды был технический доступ к деньгам пользователей.",
     "creator"),
    ("bug", "Ошибка в смарт-контракте", ["reentran", "реентран", "logic", "логик", "bug", "уязвим", "vulnerab", "exploit",
                                         "эксплойт", "access control"],
     "в коде контракта нашлась проверка, которую можно обойти.",
     "contract"),
]
DEFAULT_KIND = ("other", "Взлом", [],
                "подробности ещё выясняются — ниже ссылка на первоисточник.", "keys")

# Факты проверены по коду: src/AnchorVaultCoin.sol (Ethereum) и anchorvaultcoin-utxo (BTC/LTC).
ARGS = {
    "no_prices": "сейф ничего не обменивает, не выдаёт займов и не спрашивает цены — оракулов в контракте нет. "
                 "Вывод возвращает ровно внесённое и только по подписи ключа сейфа.",
    "no_bridges": "мостов нет: биткоин и лайткоин лежат в своих сетях на Taproot-выходе, "
                  "токены Ethereum — в контракте в Ethereum. Ничего не переводится между сетями.",
    "solvency": "сейф не начисляет доход и не выпускает токены. В контракте есть правило: на балансе всегда "
                "не меньше суммы всех вкладов и резервов, и его проверяют тесты на случайных данных (фаззинг).",
    "signatures": "у сейфа свои ключи, отдельные от ключа кошелька, поэтому утёкшая фраза кошелька сейф не открывает. "
                  "Каждая подпись сейфа (EIP-712) привязана к операции, сети, контракту, номеру и сроку — "
                  "её нельзя переиграть в другом месте.",
    "keys": "у сейфа два раздельных ключа: основной для обычных операций и ключ восстановления для экстренных. "
            "В BTC/LTC-сейфе вывод идёт через промежуточное состояние с задержкой в блоках, "
            "и сторож может отменить чужой вывод заранее подписанной транзакцией — без ключей.",
    "creator": "Creator не может забрать вклады пользователей: снимать он может только свою комиссию и резерв, "
               "через публичный запрос с 7-дневным таймлоком. Спасение чужих токенов запрещено для любого "
               "токена, который сейф когда-либо принимал.",
    "contract": "контракт сейфа построен на модулях OpenZeppelin с защитой от повторного входа (ReentrancyGuard), "
                "без прокси и обновляемого кода. Код прошёл внешний аудит Hexens, отчёт опубликован на сайте.",
}

DISCLAIMER = "Неуязвимого кода не бывает — поэтому разбираем чужие ошибки и проверяем свои."


# ---------------------------------------------------------------------------
def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (AnchorVaultCoin news bot)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def strip_tags(t):
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').replace("&#8217;", "'")
    return re.sub(r"\s+", " ", t).strip()


def parse_date(s):
    if not s:
        return None
    try:
        d = email.utils.parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def parse_feed(raw):
    root = ElementTree.fromstring(raw)
    out = []
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"):
            continue
        rec = {"title": "", "link": "", "date": None, "desc": ""}
        for c in it:
            tag = c.tag.split("}")[-1]
            if tag == "title":
                rec["title"] = strip_tags(c.text)
            elif tag == "link":
                rec["link"] = (c.text or c.attrib.get("href", "")).strip()
            elif tag in ("pubDate", "published", "updated") and not rec["date"]:
                rec["date"] = parse_date((c.text or "").strip())
            elif tag in ("description", "summary"):
                rec["desc"] = strip_tags(c.text)[:600]
        if rec["title"] and rec["link"]:
            out.append(rec)
    return out


def relevant(title, desc, crypto_only):
    t = title.lower()
    if any(s in t for s in STOP) or t.rstrip().endswith("?"):
        return False
    if not any(w in t for w in THEFT):
        return False
    if any(w in t for w in CRYPTO):
        return True
    # у крипто-лент слово про крипту может быть только в описании
    return crypto_only and any(w in desc.lower() for w in CRYPTO + ["exploit", "протокол", "кошел", "бирж"])


AMOUNT_RE = [
    re.compile(r"\$\s?(\d+(?:[.,]\d+)?)\s?(billion|bn|million|mln|m)\b", re.I),
    re.compile(r"(\d+(?:[.,]\d+)?)\s?(млрд|млн)\.?\s?(?:долл|\$)", re.I),
    re.compile(r"\$\s?(\d+(?:[.,]\d+)?)\s?(млрд|млн)", re.I),
]


def amount_of(text):
    for rx in AMOUNT_RE:
        m = rx.search(text)
        if m:
            num = m.group(1).replace(",", ".")
            unit = m.group(2).lower()
            big = unit in ("billion", "bn", "млрд")
            return f"${num.replace('.', ',')} {'млрд' if big else 'млн'}"
    return ""


def kind_of(text):
    low = text.lower()
    best, score = DEFAULT_KIND, 0
    for k in KINDS:
        s = sum(1 for w in k[2] if w in low)
        if s > score:
            best, score = k, s
    return best


# ---------------------------------------------------------------------------
def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"posted": [], "history": [], "skip": []}


def save_state(st):
    st["posted"] = st["posted"][-500:]
    st["history"] = st["history"][-60:]
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)
        f.write("\n")


def norm_title(t):
    return re.sub(r"[^a-zа-я0-9]+", " ", t.lower()).strip()[:60]


def pick(state):
    now = datetime.now(timezone.utc)
    seen = set(state["posted"])
    seen_titles = {h.get("key") for h in state["history"]}
    skip = [w.lower() for w in state.get("skip", [])]  # проекты, о которых уже писали
    cands = []
    for src, url, lang, crypto_only in FEEDS:
        try:
            items = parse_feed(fetch(url))
        except Exception as e:
            print(f"[{src}] лента недоступна: {e}")
            continue
        n = 0
        for it in items:
            if it["link"] in seen or norm_title(it["title"]) in seen_titles:
                continue
            if any(w in it["title"].lower() for w in skip):
                continue
            if not it["date"] or now - it["date"] > timedelta(hours=MAX_AGE_HOURS):
                continue
            if not relevant(it["title"], it["desc"], crypto_only):
                continue
            # без понятного типа атаки и без суммы — не пишем: нечего разбирать
            if kind_of(it["title"] + " " + it["desc"])[0] == "other" and not amount_of(it["title"] + " " + it["desc"]):
                continue
            it.update(source=src, lang=lang)
            cands.append(it)
            n += 1
        print(f"[{src}] подходящих: {n}")
    if not cands:
        return None
    # Сначала — с суммой, потом русские, потом самые свежие
    cands.sort(key=lambda c: (bool(amount_of(c["title"] + " " + c["desc"])), c["lang"] == "ru", c["date"]),
               reverse=True)
    return cands[0]


# ---------------------------------------------------------------------------
def with_utm(text, source):
    """Метка площадки в ссылке на сайт: только сеть и тип поста, никаких данных о человеке."""
    return text.replace(f"Сайт: {SITE}\n", f"Сайт: {SITE}/?utm_source={source}&utm_medium=social&utm_campaign=hacks\n")


def build_text(it, kind):
    amount = amount_of(it["title"] + " " + it["desc"])
    date = it["date"].strftime("%d.%m.%Y")
    head = it["title"].rstrip(".")
    if it["lang"] != "ru":
        head = f"«{head}»"
    lines = [
        f"🚨 {kind[1]}{(': ' + amount) if amount else ''}",
        "",
        f"{date}, {it['source']}: {head}",
        "",
        f"🔎 Что обычно стоит за такой атакой: {kind[3]}",
        "",
        f"⚓ Как устроен AnchorVaultCoin: {ARGS[kind[4]]}",
        "",
        DISCLAIMER,
        "",
        f"Источник: {it['link']}",
        f"Сайт: {SITE}",
        "#взлом #безопасность #AnchorVaultCoin",
    ]
    return "\n".join(lines), amount


def wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_card(it, kind, amount, path):
    from PIL import Image, ImageDraw, ImageFont
    W = 1080
    img = Image.new("RGB", (W, W), (11, 16, 28))
    d = ImageDraw.Draw(img)
    # мягкий градиент сверху
    for y in range(420):
        a = int(38 * (1 - y / 420))
        d.line([(0, y), (W, y)], fill=(11 + a // 3, 16 + a // 3, 28 + a))
    f = lambda s, b=True: ImageFont.truetype(FONT_B if b else FONT_R, s)

    # плашка ВЗЛОМ + дата
    badge = "ВЗЛОМ"
    bf = f(40)
    bw = d.textlength(badge, font=bf) + 56
    d.rounded_rectangle([72, 72, 72 + bw, 140], radius=16, fill=(214, 48, 49))
    d.text((72 + 28, 82), badge, font=bf, fill=(255, 255, 255))
    d.text((72 + bw + 28, 86), it["date"].strftime("%d.%m.%Y"), font=f(36, False), fill=(170, 180, 200))

    # тип атаки
    d.text((72, 190), kind[1].upper(), font=f(38), fill=(242, 182, 50))

    # сумма
    y = 250
    if amount:
        size = 150
        while d.textlength(amount, font=f(size)) > W - 144 and size > 70:
            size -= 6
        d.text((72, y), amount, font=f(size), fill=(242, 182, 50))
        y += size + 40

    # заголовок новости, подбор размера
    title = it["title"]
    size = 64
    while size > 34:
        lines = wrap(d, title, f(size), W - 144)
        if len(lines) * (size + 14) <= 840 - y:
            break
        size -= 4
    lines = wrap(d, title, f(size), W - 144)
    max_lines = max(1, (840 - y) // (size + 14))
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" ,.;:") + "…"
    for ln in lines:
        d.text((72, y), ln, font=f(size), fill=(240, 244, 250))
        y += size + 14

    # подвал
    d.line([(72, 880), (W - 72, 880)], fill=(40, 52, 76), width=2)
    try:
        logo = Image.open(LOGO).convert("RGB").resize((112, 112))
        mask = Image.new("L", (112, 112), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 111, 111], fill=255)
        img.paste(logo, (72, 912), mask)
    except Exception:
        pass
    d.text((206, 922), "AnchorVaultCoin", font=f(46), fill=(255, 255, 255))
    d.text((206, 980), "разбор взломов в криптоиндустрии", font=f(32, False), fill=(150, 162, 186))
    d.text((W - 72 - d.textlength(it["source"], font=f(28, False)), 1000), it["source"],
           font=f(28, False), fill=(110, 122, 146))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "JPEG", quality=90)


# ---------------------------------------------------------------------------
def http_json(method, url, body=None, headers=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json"} if body is not None else {}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code} {e.read()[:400]!r}")


def multipart(url, field, filename, blob, ctype, extra=None, headers=None):
    b = uuid.uuid4().hex
    parts = []
    for k, v in (extra or {}).items():
        parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
                 f"Content-Type: {ctype}\r\n\r\n".encode() + blob + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    h = {"Content-Type": f"multipart/form-data; boundary={b}"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=b"".join(parts), method="POST", headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            try:
                return json.loads(raw or b"{}")
            except ValueError:
                return {"raw": raw.decode(errors="replace")}
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code} {e.read()[:400]!r}")


def post_max(token, chat_id, text, image_path):
    auth = {"Authorization": token}
    up = http_json("POST", f"{MAX_API}/uploads?type=image", headers=auth)
    with open(image_path, "rb") as fh:
        res = multipart(up["url"], "data", "card.jpg", fh.read(), "image/jpeg", headers=auth)
    payload = None
    photos = res.get("photos") if isinstance(res, dict) else None
    if photos:
        first = next(iter(photos.values()))
        payload = {"token": first.get("token")}
    elif isinstance(res, dict) and res.get("token"):
        payload = {"token": res["token"]}
    if not payload:
        raise RuntimeError(f"MAX: не понял ответ загрузки: {str(res)[:300]}")
    body = {"text": text[:4000], "attachments": [{"type": "image", "payload": payload}]}
    for attempt in range(6):
        try:
            return http_json("POST", f"{MAX_API}/messages?chat_id={chat_id}", body, auth)
        except RuntimeError as e:
            if "attachment.not.ready" in str(e) and attempt < 5:
                time.sleep(2 + attempt * 2)
                continue
            raise


def post_telegram(token, chat, text, image_path):
    base = f"https://api.telegram.org/bot{token}"
    with open(image_path, "rb") as fh:
        blob = fh.read()
    if len(text) <= 1024:
        return multipart(f"{base}/sendPhoto", "photo", "card.jpg", blob, "image/jpeg",
                         extra={"chat_id": chat, "caption": text})
    multipart(f"{base}/sendPhoto", "photo", "card.jpg", blob, "image/jpeg", extra={"chat_id": chat})
    return http_json("POST", f"{base}/sendMessage",
                     {"chat_id": chat, "text": text, "disable_web_page_preview": True})


MINIAPP_HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "max", "index.html")


def render_static(feed):
    """Те же карточки, что рисует мини-приложение, но прямо в HTML — чтобы страницу видели Google и Яндекс."""
    from html import escape as e
    cards = []
    for n in feed[:15]:
        d = ".".join(reversed(n["date"].split("-")))
        cards.append(
            '<div class="card news"><div><span class="badge">ВЗЛОМ</span><span class="m">' + e(d) + '</span></div>'
            '<div class="k" style="margin-top:8px">' + e(n["kind"]) + '</div>'
            + ('<div class="a">' + e(n["amount"]) + '</div>' if n.get("amount") else '')
            + '<h3>' + e(n["title"]) + '</h3>'
            '<p><b>Корень проблемы:</b> ' + e(n["root"]) + '</p>'
            '<p><b>Как устроен AnchorVaultCoin:</b> ' + e(n["arg"]) + '</p>'
            '<div class="src">Источник: <a href="' + e(n["link"]) + '" data-link="' + e(n["link"])
            + '" rel="nofollow noopener" target="_blank">' + e(n["source"]) + '</a></div></div>')
    try:
        with open(MINIAPP_HTML, encoding="utf-8") as f:
            page = f.read()
    except OSError:
        return
    a, b = page.find("<!--NEWS-->"), page.find("<!--/NEWS-->")
    if a < 0 or b < 0:
        return
    page = page[:a + len("<!--NEWS-->")] + "\n".join(cards) + page[b:]
    with open(MINIAPP_HTML, "w", encoding="utf-8") as f:
        f.write(page)


def update_feed(it, kind, amount, text):
    """Короткая лента для мини-приложения: последние 30 разборов."""
    try:
        with open(FEED_FILE, encoding="utf-8") as f:
            feed = json.load(f)
    except Exception:
        feed = []
    feed.insert(0, {
        "date": it["date"].strftime("%Y-%m-%d"),
        "kind": kind[1],
        "amount": amount,
        "title": it["title"],
        "source": it["source"],
        "link": it["link"],
        "root": kind[3],
        "arg": ARGS[kind[4]],
    })
    os.makedirs(os.path.dirname(FEED_FILE), exist_ok=True)
    with open(FEED_FILE, "w", encoding="utf-8") as f:
        json.dump(feed[:30], f, ensure_ascii=False, indent=1)
        f.write("\n")
    render_static(feed)


def post_backlog():
    """Разовая выкладка готовых постов из bot/backlog (NN_имя.txt + NN_имя.jpg) в Telegram.
    Опубликованный пост удаляется из папки, коммит делает workflow."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT")
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backlog")
    if not (token and chat and os.path.isdir(folder)):
        return
    for name in sorted(f for f in os.listdir(folder) if f.endswith(".txt")):
        txt = os.path.join(folder, name)
        img = txt[:-4] + ".jpg"
        if not os.path.exists(img):
            continue
        with open(txt, encoding="utf-8") as f:
            text = f.read().strip()
        try:
            post_telegram(token, chat, text, img)
            print("Telegram: опубликован", name)
            os.remove(txt)
            os.remove(img)
            time.sleep(3)
        except Exception as e:
            print("Telegram: ошибка", name, e)
            break


def main():
    dry = "--dry" in sys.argv
    if not dry:
        post_backlog()
    state = load_state()
    it = pick(state)
    if not it:
        print("Свежих новостей о взломах нет — пропускаю.")
        return
    kind = kind_of(it["title"] + " " + it["desc"])
    text, amount = build_text(it, kind)
    card = os.path.join(OUT_DIR, "card.jpg")
    draw_card(it, kind, amount, card)
    print("----\n" + text + "\n----\nкарточка:", card)
    if dry:
        return

    sent = []
    mt, mc = os.environ.get("MAX_BOT_TOKEN"), os.environ.get("MAX_CHAT_ID")
    if mt and mc:
        try:
            post_max(mt, mc, with_utm(text, 'max'), card)
            sent.append("max")
        except Exception as e:
            print("MAX: ошибка:", e)
    tt, tc = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT")
    if tt and tc and os.environ.get("HACK_TO_TELEGRAM", "1") == "1":
        try:
            post_telegram(tt, tc, with_utm(text, 'telegram'), card)
            sent.append("telegram")
        except Exception as e:
            print("Telegram: ошибка:", e)

    if not sent:
        print("Никуда не отправлено (нет секретов или ошибки).")
        if (mt and mc) or (tt and tc):
            sys.exit(1)
        return
    state["posted"].append(it["link"])
    state["history"].append({"key": norm_title(it["title"]), "link": it["link"],
                             "at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "to": sent})
    save_state(state)
    update_feed(it, kind, amount, text)
    print("Опубликовано:", ", ".join(sent))


if __name__ == "__main__":
    main()
