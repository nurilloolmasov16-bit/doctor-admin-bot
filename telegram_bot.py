import telebot
from telebot.types import ChatPermissions
import json
import os
from datetime import datetime

BOT_TOKEN = "8721121307:AAFep7inWrYMXHgOsCrqtTAKEW8UKlhvbw8"
REQUIRED_INVITES = 5
DATA_FILE = "user_data.json"

bot = telebot.TeleBot(BOT_TOKEN)

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def get_user(data, chat_id, user_id):
    key = f"{chat_id}_{user_id}"
    if key not in data:
        data[key] = {
            "user_id": user_id,
            "chat_id": chat_id,
            "invited_count": 0,
            "can_write": False,
            "join_date": str(datetime.now())
        }
    return data[key]

def restrict_user(chat_id, user_id):
    try:
        bot.restrict_chat_member(
            chat_id, user_id,
            permissions=ChatPermissions(
                can_send_messages=False,
                can_send_media_messages=False,
                can_send_other_messages=False,
                can_add_web_page_previews=False
            )
        )
    except Exception as e:
        print(f"Xato: {e}")

def allow_user(chat_id, user_id):
    try:
        bot.restrict_chat_member(
            chat_id, user_id,
            permissions=ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True
            )
        )
    except Exception as e:
        print(f"Xato: {e}")

@bot.message_handler(content_types=['new_chat_members'])
def new_member(message):
    chat_id = message.chat.id
    data = load_data()

    for new_user in message.new_chat_members:
        if new_user.is_bot:
            continue

        user_id = new_user.id
        username = f"@{new_user.username}" if new_user.username else new_user.first_name
        user = get_user(data, chat_id, user_id)

        inviter = message.from_user
        if inviter and inviter.id != user_id:
            inviter_key = f"{chat_id}_{inviter.id}"
            inviter_data = get_user(data, chat_id, inviter.id)
            inviter_data["invited_count"] += 1
            inviter_name = f"@{inviter.username}" if inviter.username else inviter.first_name

            if inviter_data["invited_count"] >= REQUIRED_INVITES and not inviter_data["can_write"]:
                inviter_data["can_write"] = True
                allow_user(chat_id, inviter.id)
                bot.send_message(
                    chat_id,
                    f"🎉 Tabriklaymiz {inviter_name}!\n"
                    f"{REQUIRED_INVITES} ta odam qo'shdingiz — endi yozish mumkin! ✅"
                )
            else:
                remaining = REQUIRED_INVITES - inviter_data["invited_count"]
                if remaining > 0 and not inviter_data["can_write"]:
                    bot.send_message(
                        chat_id,
                        f"👤 {inviter_name} → {username} qo'shdi\n"
                        f"📊 {inviter_data['invited_count']}/{REQUIRED_INVITES}\n"
                        f"⏳ Yana {remaining} ta odam qo'shing!"
                    )
            data[inviter_key] = inviter_data

        if not user["can_write"]:
            restrict_user(chat_id, user_id)
            bot.send_message(
                chat_id,
                f"👋 Xush kelibsiz, {username}!\n\n"
                f"⚠️ Yozish uchun {REQUIRED_INVITES} ta do'st qo'shing!\n"
                f"📨 Guruhga taklif qiling va yozish huquqiga ega bo'ling!"
            )

        data[f"{chat_id}_{user_id}"] = user
    save_data(data)

@bot.message_handler(content_types=['left_chat_member'])
def left_member(message):
    user = message.left_chat_member
    if user.is_bot:
        return
    username = f"@{user.username}" if user.username else user.first_name
    bot.send_message(message.chat.id, f"👋 {username} guruhdan chiqib ketdi.")

@bot.message_handler(commands=['start', 'help'])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "🤖 *Guruh Boti*\n\n"
        "/mening\\_tarifim — Hisobingiz\n"
        "/statistika — Guruh statistikasi (admin)\n"
        "/ruxsat — Ruxsat berish (admin)\n"
        "/bloklash — Bloklash (admin)\n"
        "/talabni\\_ozgartir 10 — Sonni o'zgartirish (admin)",
        parse_mode="Markdown"
    )

@bot.message_handler(commands=['mening_tarifim'])
def my_stats(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    data = load_data()
    user = get_user(data, chat_id, user_id)
    invited = user["invited_count"]
    can_write = user["can_write"]
    remaining = max(0, REQUIRED_INVITES - invited)
    status = "✅ Yozish mumkin" if can_write else f"⛔ Yana {remaining} ta odam qo'shing"
    bot.send_message(
        chat_id,
        f"📊 *Hisobingiz:*\n\n"
        f"👥 Qo'shilgan: {invited}/{REQUIRED_INVITES}\n"
        f"📝 Holat: {status}",
        parse_mode="Markdown"
    )

@bot.message_handler(commands=['statistika'])
def statistics(message):
    chat_id = message.chat.id
    try:
        member = bot.get_chat_member(chat_id, message.from_user.id)
        if member.status not in ['administrator', 'creator']:
            bot.send_message(chat_id, "⛔ Faqat adminlar uchun!")
            return
    except:
        return
    data = load_data()
    total = sum(1 for k in data if k.startswith(str(chat_id)))
    allowed = sum(1 for k, v in data.items() if k.startswith(str(chat_id)) and v.get("can_write"))
    bot.send_message(
        chat_id,
        f"📊 *Statistika:*\n\n"
        f"👥 Jami: {total}\n"
        f"✅ Yoza oladi: {allowed}\n"
        f"⛔ Hali qo'shishi kerak: {total - allowed}\n"
        f"🎯 Talab: {REQUIRED_INVITES} ta",
        parse_mode="Markdown"
    )

@bot.message_handler(commands=['ruxsat'])
def give_permission(message):
    chat_id = message.chat.id
    try:
        member = bot.get_chat_member(chat_id, message.from_user.id)
        if member.status not in ['administrator', 'creator']:
            bot.send_message(chat_id, "⛔ Faqat adminlar uchun!")
            return
    except:
        return
    if message.reply_to_message:
        target = message.reply_to_message.from_user
        data = load_data()
        key = f"{chat_id}_{target.id}"
        user = get_user(data, chat_id, target.id)
        user["can_write"] = True
        data[key] = user
        save_data(data)
        allow_user(chat_id, target.id)
        name = f"@{target.username}" if target.username else target.first_name
        bot.send_message(chat_id, f"✅ {name} ga ruxsat berildi!")
    else:
        bot.send_message(chat_id, "ℹ️ Xabariga reply qilib /ruxsat yozing.")

@bot.message_handler(commands=['bloklash'])
def restrict_permission(message):
    chat_id = message.chat.id
    try:
        member = bot.get_chat_member(chat_id, message.from_user.id)
        if member.status not in ['administrator', 'creator']:
            bot.send_message(chat_id, "⛔ Faqat adminlar uchun!")
            return
    except:
        return
    if message.reply_to_message:
        target = message.reply_to_message.from_user
        data = load_data()
        key = f"{chat_id}_{target.id}"
        user = get_user(data, chat_id, target.id)
        user["can_write"] = False
        data[key] = user
        save_data(data)
        restrict_user(chat_id, target.id)
        name = f"@{target.username}" if target.username else target.first_name
        bot.send_message(chat_id, f"⛔ {name} bloklandi!")
    else:
        bot.send_message(chat_id, "ℹ️ Xabariga reply qilib /bloklash yozing.")

@bot.message_handler(commands=['talabni_ozgartir'])
def change_requirement(message):
    global REQUIRED_INVITES
    chat_id = message.chat.id
    try:
        member = bot.get_chat_member(chat_id, message.from_user.id)
        if member.status not in ['administrator', 'creator']:
            bot.send_message(chat_id, "⛔ Faqat adminlar uchun!")
            return
    except:
        return
    parts = message.text.split()
    if len(parts) == 2 and parts[1].isdigit():
        REQUIRED_INVITES = int(parts[1])
        bot.send_message(chat_id, f"✅ Endi {REQUIRED_INVITES} ta odam qo'shish shart!")
    else:
        bot.send_message(chat_id, "ℹ️ Foydalanish: /talabni_ozgartir 10")

print("✅ Bot ishga tushdi!")
bot.infinity_polling()
