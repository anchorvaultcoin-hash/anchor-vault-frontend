"""
Telegram-бот канала AnchorVaultCoin: публикует НОВУЮ статью бота блога, каждую ровно один раз.

Откуда берёт: tools/autobot/last.json в репозитории блога (anchor-vault-blog) — его пишет
бот блога после выхода статьи (пн/чт). Если статья уже публиковалась (bot/tg_posted.json)
или страница ещё не открылась — ничего не отправляет. Старой очереди по кругу больше нет.

Секреты (уже заданы в этом репозитории):
  TELEGRAM_BOT_TOKEN — токен от @BotFather
  TELEGRAM_CHAT      — канал, например "@AnchorVaultCoin"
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


def get(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "anchorvaultcoin-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")


def build(posts):
    ru = posts.get("ru") or next(iter(posts.values()))
    parts = [f"🔐 <b>{esc(ru['title'])}</b>\n\n{esc(ru['social'])}\n\n👉 <a href=\"{ru['url']}\">Читать разбор</a>"]
    for lang, flag, name in (("en", "🇬🇧", "English"), ("zh", "🇨🇳", "中文")):
        p = posts.get(lang)
        if p and p is not ru:
            parts.append(f"<blockquote expandable>{flag} <b>{name}: {esc(p['title'])}</b>\n\n{esc(p['social'])}\n\n"
                         f"<a href=\"{p['url']}\">{p['url']}</a></blockquote>")
    text = "\n\n".join(parts)
    while len(text) > LIMIT and len(parts) > 1:
        parts.pop(); text = "\n\n".join(parts)
    return ru["url"], text


def main():
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT")
    if not token or not chat:
        sys.exit("Нет TELEGRAM_BOT_TOKEN или TELEGRAM_CHAT в secrets.")
    try:
        last = json.loads(get(LAST_URL)[1])
    except Exception as e:
        print("Новых статей бота пока нет:", e); return
    url, text = build(last["posts"])
    log = json.load(open(LOG)) if os.path.exists(LOG) else []
    if url in log:
        print("Уже опубликовано, дублей не будет:", url); return
    try:
        if get(url, "HEAD")[0] != 200:
            raise RuntimeError("не 200")
    except Exception as e:
        print("Страница ещё не открылась, попробую в следующий раз:", url, e); return
    payload = {"chat_id": chat, "text": text, "parse_mode": "HTML",
               "link_preview_options": json.dumps({"url": url, "prefer_large_media": True, "show_above_text": True})}
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage",
                                 data=urllib.parse.urlencode(payload).encode())
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.loads(r.read().decode())
    if not res.get("ok"):
        sys.exit(f"Telegram отказал: {res}")
    log.append(url)
    json.dump(log, open(LOG, "w"), ensure_ascii=False, indent=1)
    print("Опубликовано:", url, "message_id", res["result"]["message_id"])


if __name__ == "__main__":
    main()
