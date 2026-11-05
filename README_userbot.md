# Kanallardan postlarni ko'chiruvchi userbot

Userbot oddiy bot emas — u **sizning shaxsiy Telegram akkauntingiz** nomidan ishlaydi. Shuning
uchun siz a'zo bo'lgan istalgan kanalni o'qiy oladi (admin bo'lishingiz shart emas) va
postlarni o'zingizning kanalingizga jo'natadi.

Ikki rejimi bor:

- **`live`** — manba kanalga yangi post chiqishi bilan darhol sizning kanalingizga jo'natadi.
- **`daily`** — kuniga bir marta, belgilangan soatda (masalan 09:00) oxirgi 24 soatda
  chiqqan postlarni jo'natadi.

Albomlar (bir nechta rasm/video bitta postda) birgalikda jo'natiladi, xizmat xabarlari
(pin, kanal nomi o'zgarishi) tashlab ketiladi.

## ⚠️ Avval o'qing

- **Sessiya = akkauntingiz kaliti.** `SESSION_STRING` ni bilgan odam akkauntingizga to'liq
  kira oladi. Uni hech kimga bermang, kodga yozmang, GitHub'ga yuklamang. Agar tasodifan
  oshkor bo'lsa: Telegram → Sozlamalar → Qurilmalar → shu sessiyani o'chiring.
- **Bloklanish xavfi.** Telegram spamga o'xshash avtomatik ishni sezsa, akkauntni cheklashi
  mumkin. Juda ko'p kanal va post bilan boshlamang, `DELAY_SECONDS` ni kamaytirmang. Iloji
  bo'lsa, asosiy emas, alohida akkaunt ishlating.
- **Mualliflik huquqi.** Boshqalarning kontentini ruxsatsiz ko'chirish shikoyatga va kanalingiz
  bloklanishiga olib kelishi mumkin. Kanal egasidan ruxsat oling.
- **Himoyalangan kanallar.** Kontentni saqlash taqiqlangan ("Restrict saving content")
  kanallardan postlar jo'natilmaydi — userbot ularni o'tkazib yuboradi.

## 1. API_ID va API_HASH olish

1. [my.telegram.org](https://my.telegram.org) ga telefon raqamingiz bilan kiring.
2. **API development tools** bo'limini oching.
3. Formani to'ldiring (App title: istalgan nom, Platform: Other) va **Create application**ni bosing.
4. Chiqqan **App api_id** va **App api_hash** ni saqlab qo'ying.

## 2. Sozlash (bitta buyruq)

Buni **o'z kompyuteringizda** qiling (Telegram tasdiqlash kodini telefoningizga yuboradi):

```bash
pip install -r requirements.txt
python userbot_login.py
```

Skript ketma-ket so'raydi:

1. `API_ID` va `API_HASH` (1-qadamdan).
2. Telefon raqamingiz, Telegram yuborgan kod va (yoqilgan bo'lsa) 2 bosqichli parol.
3. A'zo bo'lgan kanallaringiz raqamlangan ro'yxatini ko'rsatadi — postlar **olinadigan**
   kanallar raqamlarini (masalan `1,4,7`) va postlar **jo'natiladigan** kanal raqamini yozasiz.
4. Rejim: `live` (darhol) yoki `daily` (kuniga bir marta), `daily` bo'lsa soat nechada.
5. "Forwarded from" manba yozuvi ko'rinsinmi yoki yo'q.

Hammasi shu papkadagi `.env` fayliga yoziladi — `userbot.py` uni o'zi o'qiydi. Keyinroq biror
sozlamani o'zgartirmoqchi bo'lsangiz, `.env` ni oddiy matn muharririda tahrirlang yoki
skriptni qaytadan ishga tushiring.

**Jo'natiladigan kanal**da akkauntingiz post joylash huquqiga ega admin bo'lishi kerak.

## 3. Ishga tushirish

```bash
python userbot.py --once   # sinov: oxirgi POST_TIME gacha bo'lgan 24 soatdagi postlarni hozir jo'natadi
python userbot.py          # doimiy ishlash (live yoki daily)
```

`python userbot.py --list` — akkaunt a'zo bo'lgan barcha kanallarni ID'lari bilan ko'rsatadi.

## 4. Barcha sozlamalar

`.env` faylida yoki muhit o'zgaruvchisi sifatida beriladi (ikkalasi bo'lsa, muhit o'zgaruvchisi
ustun turadi).

| O'zgaruvchi | Majburiy | Tavsif |
|---|---|---|
| `API_ID`, `API_HASH` | ha | 1-qadamdan |
| `SESSION_STRING` | ha | `userbot_login.py` yozadi |
| `SOURCE_CHANNELS` | ha | Manba kanallar, vergul bilan: `@kanal1,https://t.me/kanal2,-1001234567890` |
| `TARGET_CHANNEL` | ha | Postlar jo'natiladigan kanal: `@mening_kanalim` yoki `-100...` |
| `MODE` | yo'q | `live` (standart) yoki `daily` |
| `POST_TIME` | yo'q | `daily` rejimda jo'natish vaqti, standart `09:00` |
| `TIMEZONE` | yo'q | Standart `Asia/Tashkent` |
| `MAX_POSTS` | yo'q | `daily`: har bir kanaldan ko'pi bilan nechta post (eng so'nggilari), standart `20` |
| `HIDE_SOURCE` | yo'q | `1` bo'lsa "Forwarded from ..." yozuvisiz jo'natiladi, standart `0` (manba ko'rinadi) |
| `DELAY_SECONDS` | yo'q | Postlar orasidagi pauza, standart `3` |

Private kanallarni raqamli ID (`-100...`) bilan ko'rsating.

## 5. Kompyuter o'chiq bo'lsa ham 24/7 ishlashi uchun (Render.com)

`README_video_bot.md` dagi 5-bo'lim bilan bir xil, faqat:

- **Start Command**: `python userbot.py`
- **Environment** bo'limida **Add from .env** ni tanlab, `.env` faylingiz ichidagini nusxalab
  qo'ying. `.env` faylining o'zini GitHub'ga yuklamang (`.gitignore` buni oldini oladi).
- Userbot Render bergan `PORT`da oddiy "ok" sahifasini ochadi, shuning uchun UptimeRobot bilan
  ping qilish ishlaydi — Render bepul tarifda uxlab qolmasligi uchun buni albatta sozlang,
  aks holda `daily` rejimda post o'z vaqtida chiqmaydi.

## Eslatmalar

- `live` rejimda Telegram ba'zan uzoq vaqt ochilmagan kanallarning yangilanishlarini kechiktirib
  yuboradi. Agar postlar o'tib ketayotgan bo'lsa, `daily` rejimdan foydalaning.
- `daily` rejim holat faylini saqlamaydi — server qayta ishga tushsa ham postlar ikki marta
  jo'natilmaydi, chunki har kuni aniq bir oraliq (kecha `POST_TIME` → bugun `POST_TIME`)
  olinadi. Lekin server aynan `POST_TIME` da o'chiq bo'lsa, o'sha kungi postlar o'tib ketadi —
  ularni `--once` bilan qo'lda jo'natishingiz mumkin.
