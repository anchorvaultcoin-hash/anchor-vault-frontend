"""
Боты каналов AnchorVaultCoin (Telegram + MAX): публикуют НОВУЮ статью бота блога, каждую в каждый канал ровно один раз.

Откуда берёт: tools/autobot/last.json в репозитории блога (anchor-vault-blog) — его пишет
бот блога после выхода статьи (пн/чт). Если статья уже публиковалась (bot/tg_posted.json)
или страница ещё не открылась — ничего не отправляет. Старой очереди по кругу больше нет.

Секреты (уже заданы в этом репозитории):
  TELEGRAM_BOT_TOKEN — токен от @BotFather
  TELEGRAM_CHAT      — канал, например "@AnchorVaultCoin"
  MAX_BOT_TOKEN, MAX_CHAT_ID — бот и канал MAX (те же, что у hack_bot.py)
"""
import json
import os
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "tg_posted.json")
LAST_URL = "https://raw.githubusercontent.com/anchorvaultcoin-hash/anchor-vault-blog/main/tools/autobot/last.json"
LIMIT = 4096


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def utm(url, source, campaign="blog"):
    """Метка площадки для статистики: только сеть и тип поста, никаких данных о человеке."""
    return f"{url}{'&' if '?' in url else '?'}utm_source={source}&utm_medium=social&utm_campaign={campaign}"


def get(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "anchorvaultcoin-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")


def build(posts):
    ru = posts.get("ru") or next(iter(posts.values()))
    parts = [f"🔐 <b>{esc(ru['title'])}</b>\n\n{esc(ru['social'])}\n\n👉 <a href=\"{esc(utm(ru['url'], 'telegram'))}\">Читать разбор</a>"]
    for lang, flag, name in (("en", "🇬🇧", "English"), ("zh", "🇨🇳", "中文")):
        p = posts.get(lang)
        if p and p is not ru:
            parts.append(f"<blockquote expandable>{flag} <b>{name}: {esc(p['title'])}</b>\n\n{esc(p['social'])}\n\n"
                         f"<a href=\"{esc(utm(p['url'], 'telegram'))}\">{p['url']}</a></blockquote>")
    text = "\n\n".join(parts)
    while len(text) > LIMIT and len(parts) > 1:
        parts.pop(); text = "\n\n".join(parts)
    return ru["url"], text


def send_telegram(token, chat, url, text):
    payload = {"chat_id": chat, "text": text, "parse_mode": "HTML",
               "link_preview_options": json.dumps({"url": url, "prefer_large_media": True, "show_above_text": True})}
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage",
                                 data=urllib.parse.urlencode(payload).encode())
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.loads(r.read().decode())
    if not res.get("ok"):
        raise RuntimeError(res)
    return res["result"]["message_id"]


def send_max(token, chat, posts, image_url):
    import tempfile
    sys.path.insert(0, HERE)
    from hack_bot import post_max  # проверенная загрузка картинки в MAX
    ru = posts.get("ru") or next(iter(posts.values()))
    text = f"🔐 {ru['title']}\n\n{ru['social']}\n\n👉 {utm(ru['url'], 'max')}"
    path = os.path.join(tempfile.mkdtemp(), "card.jpg")
    req = urllib.request.Request(image_url, headers={"User-Agent": "anchorvaultcoin-bot"})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        f.write(r.read())
    post_max(token, chat, text, path)
    return "ok"


def main():
    try:
        last = json.loads(get(LAST_URL)[1])
    except Exception as e:
        print("Новых статей бота пока нет:", e); return
    url, text = build(last["posts"])
    log = json.load(open(LOG)) if os.path.exists(LOG) else []
    E = os.environ.get
    nets = []
    if E("TELEGRAM_BOT_TOKEN") and E("TELEGRAM_CHAT"):
        nets.append(("telegram", lambda: send_telegram(E("TELEGRAM_BOT_TOKEN"), E("TELEGRAM_CHAT"), url, text)))
    if E("MAX_BOT_TOKEN") and E("MAX_CHAT_ID"):
        nets.append(("max", lambda: send_max(E("MAX_BOT_TOKEN"), E("MAX_CHAT_ID"), last["posts"], last["image_url"])))
    # старая запись «просто url» = уже ушло в Telegram
    todo = [(n, f) for n, f in nets if f"{url}|{n}" not in log and not (n == "telegram" and url in log)]
    if not todo:
        print("Уже опубликовано везде, дублей не будет:", url); return
    try:
        if get(url, "HEAD")[0] != 200:
            raise RuntimeError("не 200")
    except Exception as e:
        print("Страница ещё не открылась, попробую в следующий раз:", url, e); return
    for n, f in todo:
        try:
            print(n, "— опубликовано", f())
            log.append(f"{url}|{n}")
        except Exception as e:
            print(n, "— ошибка:", e)
        json.dump(log, open(LOG, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
