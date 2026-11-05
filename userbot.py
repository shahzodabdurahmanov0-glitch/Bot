import argparse
import asyncio
import logging
import os
import re
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from telethon import TelegramClient, events
from telethon.errors import ChatForwardsRestrictedError, FloodWaitError
from telethon.sessions import StringSession

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def load_env_file():
    """userbot_login.py yozgan .env faylini o'qiydi; muhit o'zgaruvchilari (masalan Render'da) ustun turadi."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


load_env_file()

# Bu qiymatlarni .env faylida yoki muhit o'zgaruvchisi sifatida bering, kodga to'g'ridan-to'g'ri yozmang.
API_ID = int(os.environ.get("API_ID", "0"))  # my.telegram.org dan olinadi
API_HASH = os.environ.get("API_HASH", "")
SESSION_STRING = os.environ.get("SESSION_STRING", "")  # userbot_login.py beradi

# Vergul bilan ajrating: @kanal1,https://t.me/kanal2,-1001234567890
SOURCE_CHANNELS = os.environ.get("SOURCE_CHANNELS", "")
TARGET_CHANNEL = os.environ.get("TARGET_CHANNEL", "")  # postlar jo'natiladigan kanal

MODE = os.environ.get("MODE", "live")  # live — darhol, daily — kuniga bir marta
POST_TIME = os.environ.get("POST_TIME", "09:00")  # daily rejimda jo'natish vaqti
POST_HOUR, POST_MINUTE = map(int, POST_TIME.split(":"))
TIMEZONE = ZoneInfo(os.environ.get("TIMEZONE", "Asia/Tashkent"))
MAX_POSTS = int(os.environ.get("MAX_POSTS", "20"))  # daily: har bir kanaldan ko'pi bilan
HIDE_SOURCE = os.environ.get("HIDE_SOURCE", "0") == "1"  # 1 — "Forwarded from" yozuvisiz
DELAY_SECONDS = float(os.environ.get("DELAY_SECONDS", "3"))  # postlar orasidagi pauza


def parse_chat(value: str):
    """'@kanal', 't.me/kanal' yoki '-100...' ko'rinishidagi qiymatni Telethon tushunadigan holga keltiradi."""
    value = re.sub(r"^(https?://)?t\.me/", "", value.strip())
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


def group_posts(messages: list) -> list:
    """Albom qismlarini (bir xil grouped_id) bitta postga birlashtiradi."""
    posts = []
    for msg in messages:
        if msg.grouped_id and posts and posts[-1][-1].grouped_id == msg.grouped_id:
            posts[-1].append(msg)
        else:
            posts.append([msg])
    return posts


def last_window_end(now: datetime) -> datetime:
    """Hozirgacha bo'lgan eng oxirgi POST_TIME (bugungi yoki kechagi)."""
    end = now.replace(hour=POST_HOUR, minute=POST_MINUTE, second=0, microsecond=0)
    if end > now:
        end -= timedelta(days=1)
    return end


async def repost(client, target, source, messages: list):
    """Bitta postni (yoki albomni) manba kanaldan maqsad kanalga jo'natadi."""
    ids = [m.id for m in messages]
    try:
        await client.forward_messages(target, ids, from_peer=source, drop_author=HIDE_SOURCE)
    except FloodWaitError as e:
        # Telegram juda tez ishlayotganimizni aytdi — so'ralgan vaqtcha kutib, bir marta qayta urinamiz
        logger.warning("Telegram %s soniya kutishni so'radi", e.seconds)
        await asyncio.sleep(e.seconds + 1)
        await client.forward_messages(target, ids, from_peer=source, drop_author=HIDE_SOURCE)
    except ChatForwardsRestrictedError:
        logger.warning("Manba kanal kontentni ko'chirishni taqiqlagan, post o'tkazib yuborildi: %s", ids)
        return
    logger.info("Jo'natildi: %s", ids)
    await asyncio.sleep(DELAY_SECONDS)


async def send_daily(client, sources: list, target, end: datetime):
    """[end - 24 soat, end) oralig'ida manba kanallarga chiqqan postlarni jo'natadi."""
    start = end - timedelta(days=1)
    for source in sources:
        messages = []
        # offset_date dan oldingi xabarlar yangidan eskiga qarab keladi
        async for msg in client.iter_messages(source, offset_date=end):
            if msg.date < start:
                break
            if msg.action is None:  # xizmat xabarlarini (pin, nom o'zgarishi) tashlab ketamiz
                messages.append(msg)
        messages.reverse()
        posts = group_posts(messages)[-MAX_POSTS:]
        logger.info("%s: %d ta post topildi", getattr(source, "title", source), len(posts))
        for post in posts:
            try:
                await repost(client, target, source, post)
            except Exception:  # bitta xato post qolganlarini to'xtatib qo'ymasin
                logger.exception("Post jo'natilmadi: %s", [m.id for m in post])


async def daily_loop(client, sources: list, target):
    while True:
        next_run = last_window_end(datetime.now(TIMEZONE)) + timedelta(days=1)
        logger.info("Keyingi jo'natish vaqti: %s", next_run)
        # Kichik bo'laklarda kutamiz — kompyuter uxlab qolsa ham vaqt to'g'ri hisoblanadi
        while (remaining := (next_run - datetime.now(TIMEZONE)).total_seconds()) > 0:
            await asyncio.sleep(min(remaining, 60))
        await send_daily(client, sources, target, next_run)


def setup_live(client, sources: list, target):
    @client.on(events.NewMessage(chats=sources))
    async def on_post(event):
        if event.message.grouped_id:  # albomlar pastdagi handlerda birgalikda jo'natiladi
            return
        await repost(client, target, await event.get_input_chat(), [event.message])

    @client.on(events.Album(chats=sources))
    async def on_album(event):
        await repost(client, target, await event.get_input_chat(), event.messages)


async def start_health_server():
    """Render kabi xostinglar uchun: PORT berilgan bo'lsa, oddiy "ok" sahifasini ochadi."""
    port = os.environ.get("PORT")
    if not port:
        return None

    async def handle(reader, writer):
        await reader.read(1024)
        writer.write(
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 2\r\nConnection: close\r\n\r\nok"
        )
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(handle, "0.0.0.0", int(port))
    logger.info("Health-check %s-portda ishlayapti", port)
    return server


async def resolve(client, value: str):
    try:
        return await client.get_entity(parse_chat(value))
    except ValueError:
        sys.exit(f"Kanal topilmadi: {value}. Akkauntingiz shu kanalga a'zo ekanini tekshiring.")


async def main():
    parser = argparse.ArgumentParser(description="Kanallardan postlarni boshqa kanalga jo'natuvchi userbot")
    parser.add_argument("--list", action="store_true",
                        help="akkaunt a'zo bo'lgan kanallar va ularning ID'larini ko'rsatadi")
    parser.add_argument("--once", action="store_true",
                        help="oxirgi kunlik postlarni hozir bir marta jo'natib, to'xtaydi")
    args = parser.parse_args()

    if not (API_ID and API_HASH and SESSION_STRING):
        sys.exit("API_ID, API_HASH va SESSION_STRING berilmagan. README_userbot.md ga qarang.")

    client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            sys.exit("SESSION_STRING yaroqsiz yoki eskirgan — userbot_login.py ni qayta ishga tushiring.")

        # Yangi serverda Telethon kanallarni hali "tanimaydi" — ro'yxatni bir marta yuklab olamiz,
        # shunda raqamli ID bilan berilgan kanallar ham topiladi.
        dialogs = await client.get_dialogs()

        if args.list:
            for d in dialogs:
                if d.is_channel:
                    print(f"{d.id}\t{d.name}")
            return

        if not (SOURCE_CHANNELS and TARGET_CHANNEL):
            sys.exit("SOURCE_CHANNELS va TARGET_CHANNEL berilmagan. README_userbot.md ga qarang.")
        sources = [await resolve(client, s) for s in SOURCE_CHANNELS.split(",") if s.strip()]
        target = await resolve(client, TARGET_CHANNEL)
        if any(s.id == target.id for s in sources):
            sys.exit("TARGET_CHANNEL manba kanallar ro'yxatida bo'lmasligi kerak.")

        if args.once:
            await send_daily(client, sources, target, last_window_end(datetime.now(TIMEZONE)))
            return

        health_server = await start_health_server()  # havolani saqlab qo'yamiz, server yopilib qolmasin
        if MODE == "daily":
            await daily_loop(client, sources, target)
        elif MODE == "live":
            setup_live(client, sources, target)
            logger.info("Userbot ishga tushdi, %d ta kanal kuzatilmoqda", len(sources))
            await client.run_until_disconnected()
        else:
            sys.exit("MODE faqat 'live' yoki 'daily' bo'lishi mumkin.")
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
