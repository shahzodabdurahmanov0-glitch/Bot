"""Userbotni sozlash: akkauntga kiradi, kanallarni tanlatadi va hammasini .env fayliga yozadi.

Buni faqat o'z kompyuteringizda bir marta ishga tushiring: python userbot_login.py
"""
import os
import re

from telethon.sessions import StringSession
from telethon.sync import TelegramClient

ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def ask_numbers(prompt: str, count: int) -> list:
    while True:
        answer = input(prompt)
        try:
            numbers = [int(x) for x in answer.replace(" ", "").split(",") if x]
        except ValueError:
            numbers = []
        if numbers and all(1 <= n <= count for n in numbers):
            return numbers
        print(f"  Ro'yxatdagi 1 dan {count} gacha raqamlarni vergul bilan yozing.")


def ask_choice(prompt: str, choices: tuple, default: str) -> str:
    while True:
        answer = input(prompt).strip().lower() or default
        if answer in choices:
            return answer
        print(f"  Faqat: {', '.join(choices)}")


def ask_time(prompt: str, default: str) -> str:
    while True:
        answer = input(prompt).strip() or default
        if re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", answer):
            return answer
        print("  Vaqtni SS:DD ko'rinishida yozing, masalan 09:00")


API_ID = int(os.environ.get("API_ID") or input("API_ID: "))
API_HASH = os.environ.get("API_HASH") or input("API_HASH: ")

# Telefon raqam, Telegram yuborgan kod va (yoqilgan bo'lsa) 2 bosqichli parol so'raladi
with TelegramClient(StringSession(), API_ID, API_HASH) as client:
    me = client.get_me()
    print(f"\nKirildi: {me.first_name} (ID: {me.id})\n")

    channels = [d for d in client.get_dialogs() if d.is_channel]
    if not channels:
        raise SystemExit("Akkauntingiz hech qanday kanalga a'zo emas.")
    for i, d in enumerate(channels, 1):
        print(f"{i:>4}. {d.name}")
    print()

    while True:
        sources = ask_numbers("Postlar OLINADIGAN kanallar raqamlari (masalan 1,4,7): ", len(channels))
        target = ask_numbers("Postlar JO'NATILADIGAN kanal raqami: ", len(channels))[0]
        if target not in sources:
            break
        print("  Jo'natiladigan kanal manbalar ichida bo'lmasligi kerak, qaytadan tanlang.\n")

    mode = ask_choice("Darhol (live) yoki kuniga bir marta (daily)? [live]: ", ("live", "daily"), "live")
    post_time = ask_time("Har kuni soat nechada? [09:00]: ", "09:00") if mode == "daily" else "09:00"
    hide = ask_choice("\"Forwarded from\" manba yozuvi ko'rinsinmi? (ha/yoq) [ha]: ", ("ha", "yoq"), "ha")

    settings = {
        "API_ID": API_ID,
        "API_HASH": API_HASH,
        "SESSION_STRING": client.session.save(),
        "SOURCE_CHANNELS": ",".join(str(channels[n - 1].id) for n in sources),
        "TARGET_CHANNEL": channels[target - 1].id,
        "MODE": mode,
        "POST_TIME": post_time,
        "HIDE_SOURCE": "1" if hide == "yoq" else "0",
    }

with open(ENV_FILE, "w", encoding="utf-8") as f:
    f.write("# SESSION_STRING akkauntingiz kaliti — bu faylni hech kimga bermang, GitHub'ga yuklamang!\n")
    for key, value in settings.items():
        f.write(f"{key}={value}\n")
try:
    os.chmod(ENV_FILE, 0o600)  # faqat siz o'qiy olasiz (Windows'da ta'sir qilmaydi)
except OSError:
    pass

print(f"\n✅ Sozlamalar saqlandi: {ENV_FILE}")
print("Sinab ko'rish:  python userbot.py --once")
print("Doimiy ishga tushirish:  python userbot.py")
