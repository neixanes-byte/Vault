import telebot
import secrets
from telebot.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
import os, json, time, datetime, re, traceback
import random, string

# ---------------- CONFIG (Railway Safe Override) ----------------
# Added fallback values so the bot NEVER crashes due to NoneType errors!
API_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '8314902900:AAGju9FIg2C6lV52sr2ouT1-a4X1x7drvZQ')
ADMIN_SECRET_CODE = os.getenv('ADMIN_SECRET_CODE', 'makemeadmin30')
BOT_USERNAME = os.getenv('BOT_USERNAME', 'Mr_Bad_Guy_Vault_bot')

# Safe fallback conversion for the integer ID
raw_admin_id = os.getenv('MAIN_ADMIN_ID')
MAIN_ADMIN_ID = int(raw_admin_id) if raw_admin_id else 1603461441
# paths
FILES_DIR = 'files'
DATA_FILE = 'data.json'
USERS_FILE = 'users.json'
ADMINS_FILE = 'admins.json'
CHANNELS_FILE = 'channels.json'
BANNED_FILE = 'bans.json'
BLOCKED_FILE = 'blocked.json'
SHARE_LINKS_FILE = 'share_links.json'

BOT_START = time.time()
bot = telebot.TeleBot(API_TOKEN)
user_states = {}

def ensure_files():
    os.makedirs(FILES_DIR, exist_ok=True)
    defaults = {
        ADMINS_FILE: [MAIN_ADMIN_ID],
        USERS_FILE: [],
        DATA_FILE: {},
        CHANNELS_FILE: [
            {'name': 'Mr Bad Guy Vault', 'id': -1002150374644, 'link': 'https://t.me/+7NYbDK1L__U5OGZk', 'required_to_join': True},
            {'name': 'MR. BAD GUY DROPS', 'id': -1002449919948, 'link': 'https://t.me/+HiT1L5ays_Y3OTk8', 'required_to_join': True}
        ],
        BANNED_FILE: [],
        BLOCKED_FILE: []
    }
    for path, default in defaults.items():
        if not os.path.exists(path):
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(default, f, indent=4, ensure_ascii=False)

def load_json(path, default=None):
    try:
        if not os.path.exists(path):
            return default
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path, data):
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print("Save error", e)
        return False

def add_user(uid):
    users = load_json(USERS_FILE, [])
    if users is None: users = []
    if uid not in users:
        users.append(uid)
        save_json(USERS_FILE, users)

def is_admin(uid):
    admins = load_json(ADMINS_FILE, [MAIN_ADMIN_ID]) or [MAIN_ADMIN_ID]
    return uid in admins

def add_admin(uid):
    admins = set(load_json(ADMINS_FILE, [MAIN_ADMIN_ID]) or [MAIN_ADMIN_ID])
    admins.add(uid)
    save_json(ADMINS_FILE, list(admins))

def load_channels():
    return load_json(CHANNELS_FILE, []) or []

def get_data():
    return load_json(DATA_FILE, {}) or {}

def save_data(data):
    return save_json(DATA_FILE, data)

def get_banned():
    return load_json(BANNED_FILE, []) or []

def ban_user(uid):
    bans = get_banned()
    if uid not in bans:
        bans.append(uid); save_json(BANNED_FILE, bans)

def unban_user(uid):
    bans = get_banned()
    if uid in bans:
        bans.remove(uid); save_json(BANNED_FILE, bans)

def add_blocked(uid):
    blocked = load_json(BLOCKED_FILE, []) or []
    if uid not in blocked:
        blocked.append(uid); save_json(BLOCKED_FILE, blocked)

def get_blocked():
    return load_json(BLOCKED_FILE, []) or []
    
# ---- SHARE LINK HELPERS ----
def save_link(token, fname):
    links = load_json(SHARE_LINKS_FILE, {}) or {}
    links[token] = fname
    save_json(SHARE_LINKS_FILE, links)

def get_filename_from_token(token):
    links = load_json(SHARE_LINKS_FILE, {}) or {}
    return links.get(token, None)

WELCOME_TEXT = ("👋 Welcome {first_name} to • Mr Bad Guy Configs •\n\n"
                "We’re not responsible for what you do with these configs —\n"
                "it's just for educational purposes ❗❗")

def main_menu_kb(user_id=None):
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton("📁 List files", callback_data="kb_list_files|0"),
           InlineKeyboardButton("🏆 Top Configs", callback_data="kb_top_configs"))
    kb.row(InlineKeyboardButton("📖 Commands", callback_data="kb_user_cmds"),
           InlineKeyboardButton("📢 My Channel", url=load_channels()[0].get('link') if load_channels() else "https://t.me/+ArgzAs3yG3hiODY0"))
    if user_id and is_admin(user_id):
        kb.row(InlineKeyboardButton("⚙️ Admin Panel", callback_data="kb_admin_panel"))
    return kb

def check_membership(uid):
    channels = load_channels()
    for ch in channels:
        if ch.get('required_to_join'):
            try:
                member = bot.get_chat_member(ch['id'], uid)
                if member.status in ('left', 'kicked'):
                    return False
            except Exception:
                return False
    return True

@bot.message_handler(commands=['start'])
def cmd_start(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) == 2 and len(args[1]) > 0:
        token = args[1].strip()
        fname = get_filename_from_token(token)
        if fname:
            uid = message.from_user.id
            # Check if joined both channels
            if not check_membership(uid):
                channels = load_channels()
                kb = InlineKeyboardMarkup()
                for ch in channels:
                    if ch.get('required_to_join'):
                        kb.row(InlineKeyboardButton(f"🔗 Join {ch['name']}", url=ch['link']))
                # Button will resend with the token
                kb.row(InlineKeyboardButton("✅ Try Again", callback_data=f"verify_link|{token}"))
                bot.send_message(uid, "❗️ You must join both required channels before accessing this config!", reply_markup=kb)
                return
            # If joined, send config **with description**, not just file
            show_file_details(uid, fname)
            return
    # The rest of your /start as before...
    uid = message.from_user.id
    if uid in get_banned():
        bot.reply_to(message, "❌ You are banned from using this bot.")
        return
    
    # The rest of your /start as before...
    uid = message.from_user.id
    if uid in get_banned():
        bot.reply_to(message, "❌ You are banned from using this bot.")
        return

    add_user(uid)
    joined = check_membership(uid)

    if not joined:
        channels = load_channels()
        kb = InlineKeyboardMarkup()
        for ch in channels:
            if ch.get('required_to_join'):
                kb.row(InlineKeyboardButton(f"🔗 Join {ch['name']}", url=ch['link']))
        kb.row(InlineKeyboardButton("✅ Verify Membership", callback_data="verify_membership"))

        bot.send_message(uid, "🔐 Access restricted — please join all required channels first:", reply_markup=kb)
        return

    bot.send_message(uid, WELCOME_TEXT.format(first_name=message.from_user.first_name), reply_markup=main_menu_kb(uid))
    user_states.pop(uid, None)

@bot.callback_query_handler(func=lambda call: call.data and call.data.startswith("verify_link|"))
def cb_verify_link(call):
    token = call.data.split("|", 1)[1]
    fname = get_filename_from_token(token)
    uid = call.from_user.id
    if not check_membership(uid):
        bot.answer_callback_query(call.id, "❌ You still need to join both channels!", show_alert=True)
        return
    # Already joined, send config description and download buttons etc.
    show_file_details(uid, fname)
    bot.answer_callback_query(call.id, "✅ Verified! Here’s your config.")


@bot.callback_query_handler(func=lambda call: call.data == "verify_membership")
def verify_membership(call):
    uid = call.from_user.id
    joined = check_membership(uid)
    if joined:
        bot.edit_message_text("✅ Membership verified! Welcome to the bot.",
                              chat_id=uid, message_id=call.message.message_id,
                              reply_markup=main_menu_kb(uid))
    else:
        bot.answer_callback_query(call.id, "❌ You still need to join all channels.", show_alert=True)


@bot.message_handler(commands=['help'])
def cmd_help(message: Message):
    text = ("📜 User Commands\n\n"
            "• /list — Browse all configs 📂\n"
            "• /download <filename> — tracks views & downloads\n\n"
            "• /top — Show top downloaded configs 🏆\n"
            "• /start — Restart the menu 👋")
    bot.reply_to(message, text)

@bot.message_handler(func=lambda m: m.text and m.text.strip().lower() == f"/{ADMIN_SECRET_CODE}")
def make_admin(m: Message):
    add_admin(m.from_user.id)
    bot.reply_to(m, "✅ You are now an admin.")

@bot.message_handler(commands=['uploadfile'])
def cmd_uploadfile(m: Message):
    uid = m.from_user.id
    if not is_admin(uid):
        bot.reply_to(m, "❌ Admin only.")
        return
    user_states[uid] = {'action': 'awaiting_file'}
    bot.reply_to(m, "📤 Send the config file as a document now (.svb/.ob2/.zip/.txt).")

@bot.message_handler(content_types=['document'])
def doc_handler(m: Message):
    uid = m.from_user.id
    st = user_states.get(uid, {})
    if st.get('action') == 'awaiting_file' and is_admin(uid):
        try:
            file_info = bot.get_file(m.document.file_id)
            fname = m.document.file_name
            local_path = os.path.join(FILES_DIR, fname)
            with open(local_path, 'wb') as f:
                f.write(bot.download_file(file_info.file_path))
            data = get_data()
            if data is None: data = {}
            base = os.path.splitext(fname)[0]
            keyword = re.split(r'[^A-Za-z0-9]+', base)[0].lower() if base else base
            data[fname] = {
                'title': fname,
                'keyword': keyword,
                'proxy': '',
                'bots': 0,
                'maker': '',
                'notes': '',
                'date': datetime.datetime.utcnow().strftime("%Y-%m-%d"),
                'uploader': uid,
                'telegram_file_id': m.document.file_id,
                'views': 0,
                'downloads': 0
            }
            save_data(data)
            # --- GENERATE PERMANENT SHAREABLE LINK (admin only) ---
            if is_admin(uid):
                token = secrets.token_urlsafe(6)
                save_link(token, fname)
                shareable_link = f"https://t.me/{BOT_USERNAME}?start={token}"
                bot.reply_to(m, f"✅ File saved. Permanent shareable link:\n{shareable_link}\nAnyone can use this link any time.")
            user_states[uid] = {'action': 'await_proxy', 'file_name': fname}
            kb = InlineKeyboardMarkup()
            kb.row(InlineKeyboardButton("Proxyless", callback_data="upload_proxy|proxyless"),
                   InlineKeyboardButton("Proxy Required", callback_data="upload_proxy|proxyreq"))
            kb.row(InlineKeyboardButton("❌ Cancel", callback_data="upload_cancel"))
            bot.reply_to(m, "File saved. Choose proxy type:", reply_markup=kb)
        except Exception as e:
            bot.reply_to(m, f"❌ Failed to save file: {e}")
            traceback.print_exc()
        return
    add_user(uid)

@bot.message_handler(content_types=['text'])
def text_handler(m: Message):
    uid = m.from_user.id
    text = m.text.strip()
    st = user_states.get(uid)
    if st:
        action = st.get('action')
        if action == 'await_bots' and is_admin(uid):
            try:
                bots = int(text)
                st['bots'] = bots
                st['action'] = 'await_maker'
                user_states[uid] = st
                bot.reply_to(m, "Who is the Maker / Author? (send name or @username)")
            except:
                bot.reply_to(m, "❌ Invalid number. Send how many bots (integer).")
            return
        if action == 'await_maker' and is_admin(uid):
            st['maker'] = text
            st['action'] = 'await_notes_choice'
            user_states[uid] = st
            kb = InlineKeyboardMarkup()
            kb.row(InlineKeyboardButton("➕ Add Note", callback_data="upload_add_note"),
                   InlineKeyboardButton("⏭️ Skip", callback_data="upload_skip_note"))
            kb.row(InlineKeyboardButton("❌ Cancel", callback_data="upload_cancel"))
            bot.reply_to(m, "Do you want to add notes/description or skip?", reply_markup=kb)
            return
        if action == 'await_note_text' and is_admin(uid):
            st['notes'] = text
            finalize_admin_upload(uid, m)
            return
        if action == 'await_broadcast' and is_admin(uid):
            broadcast_text = text
            users = load_json(USERS_FILE, []) or []
            sent = 0; failed = 0
            for u in users:
                try:
                    bot.send_message(u, broadcast_text)
                    sent += 1
                except Exception:
                    failed += 1
                    add_blocked(u)
            bot.reply_to(m, f"✅ Broadcast done. Sent: {sent}. Failed/blocked: {failed}")
            user_states.pop(uid, None)
            return
        if action == 'await_ban' and is_admin(uid):
            try:
                target = int(text)
                ban_user(target)
                bot.reply_to(m, f"✅ Banned user {target}")
            except:
                bot.reply_to(m, "❌ Invalid user id.")
            user_states.pop(uid, None)
            return
        if action == 'await_unban' and is_admin(uid):
            try:
                target = int(text)
                unban_user(target)
                bot.reply_to(m, f"✅ Unbanned user {target}")
            except:
                bot.reply_to(m, "❌ Invalid user id.")
            user_states.pop(uid, None)
            return
    if text.startswith('/download'):
        parts = text.split(maxsplit=1)
        if len(parts) == 2:
            send_file_to_user(parts[1].strip(), uid)
        else:
            bot.reply_to(m, "Usage: /download <filename>")
        return
    if text.strip() == '/list':
        show_files_list(uid, 0)
        return
    if text.startswith('/search'):
        parts = text.split(maxsplit=1)
        if len(parts) == 2:
            show_search_results(uid, parts[1].strip())
        else:
            bot.reply_to(m, "Usage: /search {keyword}")
        return
    if text.strip() == '/top':
        show_top_configs(uid)
        return
    if text.strip() == '/panel' and is_admin(uid):
        send_admin_panel(uid)
        return

def finalize_admin_upload(uid, message_obj):
    st = user_states.get(uid, {})
    fname = st.get('file_name')
    if not fname:
        bot.reply_to(message_obj, "❌ Upload session expired or missing.")
        user_states.pop(uid, None)
        return
    data = get_data() or {}
    entry = data.get(fname, {})
    entry['title'] = st.get('title', entry.get('title', fname))
    entry['proxy'] = st.get('proxy', entry.get('proxy', ''))
    entry['bots'] = st.get('bots', entry.get('bots', 0))
    entry['maker'] = st.get('maker', entry.get('maker', ''))
    entry['notes'] = st.get('notes', entry.get('notes', ''))
    entry['date'] = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    entry['uploader'] = uid
    entry.setdefault('views', 0)
    entry.setdefault('downloads', 0)
    data[fname] = entry
    save_data(data)
    bot.reply_to(message_obj, f"✅ Config uploaded: *{entry['title']}* (saved).", parse_mode='HTML')
    user_states.pop(uid, None)
    
# --- FUNCTION TO SHOW REMOVE FILE MENU ---
def admin_remove_file_menu(uid):
    data_dict = get_data() or {}
    if not data_dict:
        bot.send_message(uid, "📂 No configs to remove.")
        return
    kb = InlineKeyboardMarkup()
    for fname in data_dict.keys():
        kb.add(InlineKeyboardButton(fname, callback_data=f"admin_remove|{fname}"))
    kb.row(InlineKeyboardButton("⬅️ Back to Admin", callback_data="kb_admin_panel"))
    bot.send_message(uid, "⚠️ Select a config to remove:", reply_markup=kb)


def show_files_list(chat_id, page=0, message_obj=None):
    data = get_data() or {}
    fnames = list(data.keys())
    if not fnames:
        bot.send_message(chat_id, "📂 No configs available yet.")
        return
    per_page = 16
    total = len(fnames)
    total_pages = (total - 1) // per_page + 1
    page = max(0, min(page, total_pages - 1))
    start = page * per_page
    end = start + per_page
    kb = InlineKeyboardMarkup()
    for fname in fnames[start:end]:
        title = data.get(fname, {}).get('title', fname)
        kb.add(InlineKeyboardButton(title, callback_data=f"showfile|{fname}"))
    nav = []
    if page > 0: nav.append(InlineKeyboardButton("⬅️ Prev", callback_data=f"kb_list_files|{page-1}"))
    if page < total_pages - 1: nav.append(InlineKeyboardButton("Next ➡️", callback_data=f"kb_list_files|{page+1}"))
    if nav:
        kb.row(*nav)
    kb.row(InlineKeyboardButton("⬅️ Back to Menu", callback_data="kb_back_to_menu"))
    text = f"📁 Available configs — Page {page+1}/{total_pages}"
    try:
        if message_obj:
            bot.edit_message_text(text, message_obj.chat.id, message_obj.message_id, reply_markup=kb)
        else:
            bot.send_message(chat_id, text, reply_markup=kb)
    except Exception:
        bot.send_message(chat_id, text, reply_markup=kb)

def show_search_results(chat_id, keyword):
    data = get_data() or {}
    results = []
    k = keyword.lower()
    for fname, meta in data.items():
        if k in fname.lower() or k in meta.get('title','').lower() or k in (meta.get('keyword','') or '').lower() or k in (meta.get('notes','') or '').lower():
            results.append((fname, meta))
    if not results:
        bot.send_message(chat_id, f"🔎 No results for '{keyword}'.")
        return
    kb = InlineKeyboardMarkup()
    for fname, meta in results[:50]:
        kb.add(InlineKeyboardButton(meta.get('title', fname), callback_data=f"showfile|{fname}"))
    kb.add(InlineKeyboardButton("⬅️ Back to Menu", callback_data="kb_back_to_menu"))
    bot.send_message(chat_id, f"🔎 Search results for '{keyword}':", reply_markup=kb)

def show_top_configs(chat_id):
    data = get_data() or {}
    if not data:
        bot.send_message(chat_id, "No configs yet.")
        return
    sorted_items = sorted(data.items(), key=lambda kv: kv[1].get('downloads', 0), reverse=True)
    lines = ["🏆 Top Configs by Downloads:\n"]
    for fname, meta in sorted_items[:20]:
        lines.append(f"{meta.get('title', fname)} — {meta.get('downloads',0)} downloads")
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("⬅️ Back to Menu", callback_data="kb_back_to_menu"))
    bot.send_message(chat_id, "\n".join(lines), reply_markup=kb)

def show_file_details(chat_id, fname, message_obj=None):
    data = get_data() or {}
    entry = data.get(fname)
    if not entry:
        bot.send_message(chat_id, "❌ File not found.")
        return
    entry['views'] = entry.get('views', 0) + 1
    save_data(data)
    title = entry.get('title', fname)
    proxy = entry.get('proxy', 'Unknown')
    bots = entry.get('bots', 0)
    maker = entry.get('maker', '')
    date = entry.get('date', '')
    notes = entry.get('notes', '')
    text_lines = [
        f"📄 *{title}*",
        f"• Filename: `{fname}`",
        f"• Proxy: {proxy}",
        f"• Bots: {bots}",
        f"• Maker: {maker}",
        f"• Uploaded: {date}",
        "",
        f"📝 Notes:\n{notes}" if notes else "📝 Notes: (none)"
    ]
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton("📥 Download", callback_data=f"download_confirm|{fname}"),
           InlineKeyboardButton("⬅️ Back to List", callback_data="kb_list_files|0"))
    kb.row(InlineKeyboardButton("⬅️ Back to Menu", callback_data="kb_back_to_menu"))
    text = "\n".join(text_lines)
    try:
        if message_obj:
            bot.edit_message_text(text, message_obj.chat.id, message_obj.message_id, parse_mode='HTML', reply_markup=kb)
        else:
            bot.send_message(chat_id, text, parse_mode='HTML', reply_markup=kb)
    except Exception:
        bot.send_message(chat_id, text, parse_mode='HTML', reply_markup=kb)

def send_file_to_user(fname, user_id):
    data = get_data() or {}
    entry = data.get(fname)
    print(f"Sending file: {fname}, entry: {entry}")  # ---DEBUG---
    if not entry:
        try: bot.send_message(user_id, "❌ File not found.")
        except: add_blocked(user_id)
        return
    if user_id in get_banned():
        try: bot.send_message(user_id, "❌ You are banned from using this bot.")
        except: add_blocked(user_id)
        return
    try:
        if entry.get('telegram_file_id'):
            try:
                bot.send_document(user_id, entry['telegram_file_id'])
            except Exception as e:
                print(f"Error sending document by file_id: {e}")  # ---DEBUG---
                # If file_id sending fails, fallback
                path = os.path.join(FILES_DIR, fname)
                if os.path.exists(path):
                    with open(path, 'rb') as f:
                        bot.send_document(user_id, f)
                else:
                    bot.send_message(user_id, "❌ File missing on server.")
                    return
        else:
            path = os.path.join(FILES_DIR, fname)
            print(f"File path: {path}, exists: {os.path.exists(path)}")  # ---DEBUG---
            if os.path.exists(path):
                with open(path, 'rb') as f:
                    bot.send_document(user_id, f)
            else:
                bot.send_message(user_id, "❌ File missing on server.")
                return
        entry['downloads'] = entry.get('downloads', 0) + 1
        save_data(data)
    except Exception as e:
        print(f"Send file error: {e}")  # ---DEBUG---
        bot.send_message(user_id, f"❌ Error occurred: {e}")
        add_blocked(user_id)

@bot.callback_query_handler(func=lambda call: True)
def callback_router(call):
    uid = call.from_user.id
    data = call.data or ""
    try:
        if data == "verify_membership":
            joined, missing = check_membership(uid)
            if joined:
                bot.answer_callback_query(call.id, "🎉 Verified — access granted.")
                bot.edit_message_text(WELCOME_TEXT.format(first_name=call.from_user.first_name),
                                      call.message.chat.id, call.message.message_id,
                                      reply_markup=main_menu_kb(uid))
            else:
                bot.answer_callback_query(call.id, "❌ Not yet joined the required channel.")
            return
        if data == "kb_back_to_menu":
            bot.edit_message_text(WELCOME_TEXT.format(first_name=call.from_user.first_name),
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=main_menu_kb(uid))
            bot.answer_callback_query(call.id)
            return
        if data == "kb_user_cmds":
            text = ("📜 User Commands\n\n"
                    "• /list — Browse all configs 📂\n"
                    "• /download <filename> — tracks views & downloads\n\n"
                    "• /top — Show top downloaded configs 🏆\n"
                    "• /start — Restart the menu 👋")
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("⬅️ Back to Menu", callback_data="kb_back_to_menu"))
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)
            bot.answer_callback_query(call.id)
            return
        if data == "kb_top_configs":
            show_top_configs(uid)
            bot.answer_callback_query(call.id)
            return
        if data.startswith("kb_list_files"):
            page = int(data.split("|")[1]) if "|" in data else 0
            show_files_list(uid, page, call.message)
            bot.answer_callback_query(call.id)
            return
        if data.startswith("showfile|"):
            fname = data.split("|", 1)[1]
            show_file_details(call.from_user.id, fname, call.message)
            bot.answer_callback_query(call.id)
            return
        if data.startswith("download_confirm|"):
            fname = data.split("|",1)[1]
            send_file_to_user(fname, uid)
            bot.answer_callback_query(call.id, "📥 Download started (if available).")
            return
        if data == "kb_admin_panel":
            if not is_admin(uid):
                bot.answer_callback_query(call.id, "❌ Admins only.")
                return
            send_admin_panel_inline(call.message, uid)
            bot.answer_callback_query(call.id)
            return
        if data == "admin_upload" and is_admin(uid):
            user_states[uid] = {'action': 'awaiting_file'}
            bot.edit_message_text("📤 Upload Config — send the config file as a document now.",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            return
        if data.startswith("upload_proxy|") and is_admin(uid):
            proxy_choice = data.split("|",1)[1]
            st = user_states.get(uid, {})
            if not st or not st.get('file_name'):
                bot.answer_callback_query(call.id, "❌ Upload session missing.")
                return
            st['proxy'] = "Proxyless" if proxy_choice == "proxyless" else "Proxy Required"
            st['action'] = 'await_bots'
            user_states[uid] = st
            bot.edit_message_text("How many bots does this config have? Send a number (e.g., 1, 2, 3).",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            return
        if data == "upload_add_note" and is_admin(uid):
            st = user_states.get(uid, {})
            st['action'] = 'await_note_text'
            user_states[uid] = st
            bot.edit_message_text("Send the note/description for this config now (text).",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            return
        if data == "upload_skip_note" and is_admin(uid):
            st = user_states.get(uid, {})
            st['notes'] = ""
            finalize_admin_upload(uid, call.message)
            bot.answer_callback_query(call.id, "✅ Skipped notes and finalized upload.")
            return
        if data == "upload_cancel" and is_admin(uid):
            user_states.pop(uid, None)
            bot.edit_message_text("❌ Upload canceled. Returning to Admin Panel.",
                                  call.message.chat.id, call.message.message_id,
                                  reply_markup=InlineKeyboardMarkup().add(
                                      InlineKeyboardButton("⬅️ Back to Admin", callback_data="kb_admin_panel")))
            bot.answer_callback_query(call.id)
            return
        if data == "admin_broadcast" and is_admin(uid):
            user_states[uid] = {'action': 'await_broadcast'}
            bot.edit_message_text("📝 Send the broadcast message (text).",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            return
        if data == "admin_ban" and is_admin(uid):
            user_states[uid] = {'action': 'await_ban'}
            bot.edit_message_text("🔒 Send numeric user id to ban.",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            return
        if data == "admin_unban" and is_admin(uid):
            user_states[uid] = {'action': 'await_unban'}
            bot.edit_message_text("🔓 Send numeric user id to unban.",
                                  call.message.chat.id, call.message.message_id)
            bot.answer_callback_query(call.id)
            return
        if data == "admin_stats" and is_admin(uid):
            users = load_json(USERS_FILE, []) or []
            data_dict = get_data() or {}
            total_downloads = sum(v.get('downloads',0) for v in data_dict.values())
            total_views = sum(v.get('views',0) for v in data_dict.values())
            uptime = str(datetime.timedelta(seconds=int(time.time() - BOT_START)))
            text = (f"📊 Bot Stats\n\n👥 Users: {len(users)}\n⬇️ Total downloads: {total_downloads}\n"
                    f"👀 Total views: {total_views}\n⏱ Uptime: {uptime}\n🚫 Banned: {len(get_banned())}\n"
                    f"🔕 Blocked/Failed: {len(get_blocked())}")
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton("⬅️ Back to Admin", callback_data="kb_admin_panel"))
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)
            bot.answer_callback_query(call.id)
            return
        if data == "admin_blocked" and is_admin(uid):
            blocked = get_blocked()
            text = "🚫 Blocked / Failed users:\n\n" + ("\n".join(str(x) for x in blocked) if blocked else "(none)")
            kb = InlineKeyboardMarkup(); kb.add(InlineKeyboardButton("⬅️ Back to Admin", callback_data="kb_admin_panel"))
            bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=kb)
            bot.answer_callback_query(call.id)
            return
        if data == "admin_remove_menu" and is_admin(uid):
            admin_remove_file_menu(uid)
            bot.answer_callback_query(call.id)
            return

        # Admin selected a config to actually remove
        if data.startswith("admin_remove|") and is_admin(uid):
            try:
                fname = data.split("|",1)[1]
                data_dict = get_data() or {}
                if fname in data_dict:
                    # Remove from data
                    data_dict.pop(fname)
                    save_data(data_dict)
                    # Remove physical file
                    path = os.path.join(FILES_DIR, fname)
                    if os.path.exists(path):
                        os.remove(path)
                    # Remove share links
                    links = load_json(SHARE_LINKS_FILE, {}) or {}
                    tokens_to_delete = [t for t,f in links.items() if f == fname]
                    for t in tokens_to_delete:
                        links.pop(t)
                    save_json(SHARE_LINKS_FILE, links)
                    bot.answer_callback_query(call.id, f"✅ {fname} removed from store.")
                    send_admin_panel_inline(call.message, uid)
                else:
                    bot.answer_callback_query(call.id, "❌ File not found.")
            except Exception as e:
                print("Callback router error:", e)
                traceback.print_exc()
                try:
                    bot.answer_callback_query(call.id, "❌ Error occurred.")
                except:
                    pass

    except Exception as e:
        print("Callback router outer error:", e)
        traceback.print_exc()
        try:
            bot.answer_callback_query(call.id, "❌ Critical error occurred.")
        except:
            pass


def send_admin_panel_inline(message_obj, uid):
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton("📤 Upload Config", callback_data="admin_upload"))
    kb.row(InlineKeyboardButton("🗑 Remove Config", callback_data="admin_remove_menu"))
    kb.row(InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"))
    kb.row(InlineKeyboardButton("🔒 Ban user", callback_data="admin_ban"),
           InlineKeyboardButton("🔓 Unban user", callback_data="admin_unban"))
    kb.row(InlineKeyboardButton("📊 Stats", callback_data="admin_stats"),
           InlineKeyboardButton("🚫 Blocked list", callback_data="admin_blocked"))
    kb.row(InlineKeyboardButton("⬅️ Back to Menu", callback_data="kb_back_to_menu"))
    try:
        bot.edit_message_text("⚙️ Admin Panel — choose action:", message_obj.chat.id, message_obj.message_id, reply_markup=kb)
    except Exception:
        bot.send_message(uid, "⚙️ Admin Panel — choose action:", reply_markup=kb)

def send_admin_panel(uid):
    kb = InlineKeyboardMarkup()
    kb.row(InlineKeyboardButton("📤 Upload Config", callback_data="admin_upload"))
    kb.row(InlineKeyboardButton("🗑 Remove Config", callback_data="admin_remove_menu"))
    kb.row(InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"))
    kb.row(InlineKeyboardButton("🔒 Ban user", callback_data="admin_ban"),
           InlineKeyboardButton("🔓 Unban user", callback_data="admin_unban"))
    kb.row(InlineKeyboardButton("📊 Stats", callback_data="admin_stats"),
           InlineKeyboardButton("🚫 Blocked list", callback_data="admin_blocked"))
    kb.row(InlineKeyboardButton("⬅️ Back to Menu", callback_data="kb_back_to_menu"))
    bot.send_message(uid, "⚙️ Admin Panel — choose action:", reply_markup=kb)

if __name__ == "__main__":
    ensure_files()
    print("🤖 Bot starting... (admin panel + upload + metadata enabled)")
    while True:
        try:
            bot.polling(non_stop=True)
        except Exception as e:
            print("Polling error:", e)
            time.sleep(5)
