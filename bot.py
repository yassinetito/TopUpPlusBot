import json
import os
import hashlib
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Updater, CommandHandler, CallbackQueryHandler,
    MessageHandler, Filters, CallbackContext
)

# ========== CONFIGURATION ==========
TOKEN = "8158639818:AAFaY8Wjs15syZ5wHmW0VIXQ_OecQLietUc"
ADMIN_ID = 7350778579  # ⚠️ ضع ID الأدمن الصحيح هنا
ADMIN_WHATSAPP = "https://wa.me/212680825623"

print("=" * 50)
print("🤖 STARTING BOT...")
print("=" * 50)

# ========== JSON FILES MANAGEMENT ==========
def load_json(filename, default=None):
    """Load JSON file with error handling"""
    try:
        if not os.path.exists(filename):
            default_value = default if default is not None else {}
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(default_value, f, indent=2, ensure_ascii=False)
            print(f"✅ Created {filename}")
            return default_value
        
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
            print(f"📂 Loaded {filename}")
            return data
    except Exception as e:
        print(f"❌ Error loading {filename}: {e}")
        return default if default is not None else {}

def save_json(filename, data):
    """Save JSON file with error handling"""
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"💾 Saved {filename}")
    except Exception as e:
        print(f"❌ Error saving {filename}: {e}")

# File loaders
def load_users():
    """users.json - Login credentials only"""
    return load_json("users.json")

def save_users(data):
    save_json("users.json", data)

def load_accounts():
    """accounts.json - Name and balance only"""
    return load_json("accounts.json")

def save_accounts(data):
    save_json("accounts.json", data)

def load_products():
    """products.json - Available products"""
    return load_json("products.json")

def save_products(data):
    save_json("products.json", data)

def load_orders():
    """orders.json - Statistics and history"""
    return load_json("orders.json")

def save_orders(data):
    save_json("orders.json", data)

def load_user_codes():
    """user_codes.json - PERMANENT user codes storage"""
    return load_json("user_codes.json")

def save_user_codes(data):
    save_json("user_codes.json", data)

# ========== PASSWORD ENCRYPTION ==========
def hash_password(password):
    """Hash password with SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password, hashed):
    """Verify password against hash"""
    return hash_password(password) == hashed

# ========== USER STATUS CHECK ==========
def is_approved(user_id):
    """Check if user is approved by admin"""
    users = load_users()
    user_id = str(user_id)
    return user_id in users and users[user_id].get("approved", False)

def show_not_approved_message(update, context):
    """Show message for non-approved users"""
    keyboard = [
        [InlineKeyboardButton("📱 Contact Admin on WhatsApp", url=ADMIN_WHATSAPP)]
    ]
    
    text = (
        "🔒 Access Denied\n\n"
        "Your account is pending approval.\n\n"
        "📞 Please contact the admin on WhatsApp to activate your account.\n"
        "After approval, you can access all features!"
    )
    
    if hasattr(update, 'message'):
        update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    elif hasattr(update, 'callback_query'):
        update.callback_query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

# ========== START & REGISTRATION ==========
def start(update: Update, context: CallbackContext):
    """Handle /start command"""
    user_id = str(update.message.from_user.id)
    users = load_users()
    
    print(f"🔔 /start from user {user_id}")
    
    if user_id not in users:
        # New user - start registration
        context.user_data["registration_step"] = "email"
        update.message.reply_text(
            "👋 **Welcome to the Store!**\n\n"
            "📝 To register, please enter your **email address**:"
        )
    elif not is_approved(user_id):
        show_not_approved_message(update, context)
    else:
        show_main_menu(update, context)

def handle_registration(update: Update, context: CallbackContext):
    """Handle registration process"""
    user_id = str(update.message.from_user.id)
    users = load_users()
    accounts = load_accounts()
    text = update.message.text.strip()
    
    step = context.user_data.get("registration_step")
    
    if step == "email":
        # Save email
        context.user_data["email"] = text
        context.user_data["registration_step"] = "password"
        update.message.reply_text(
            "✅ Email saved!\n\n"
            "🔐 Now enter your **password**:\n"
            "(Choose a strong password)"
        )
        print(f"📧 User {user_id} registered email: {text}")
    
    elif step == "password":
        # Save password
        context.user_data["password"] = hash_password(text)
        context.user_data["registration_step"] = "name"
        update.message.reply_text(
            "✅ Password saved!\n\n"
            "👤 Finally, enter your **full name**:"
        )
        print(f"🔐 User {user_id} set password")
    
    elif step == "name":
        # Complete registration
        email = context.user_data.get("email")
        password = context.user_data.get("password")
        name = text
        
        # Save to users.json (login credentials)
        users[user_id] = {
            "email": email,
            "password": password,
            "approved": False,
            "registered_at": datetime.now().isoformat()
        }
        save_users(users)
        
        # Save to accounts.json (name and balance)
        accounts[user_id] = {
            "name": name,
            "balance": 0.0
        }
        save_accounts(accounts)
        
        # Clear registration data
        context.user_data.clear()
        
        print(f"✅ User {user_id} ({name}) registered successfully!")
        
        # Notify user
        update.message.reply_text(
            f"✅ Registration Complete!\n\n"
            f"👤 Name: {name}\n"
            f"📧 Email: {email}\n\n"
            f"⏳ Your account is pending approval.\n"
            f"📞 Please contact the admin on WhatsApp.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("💬 Contact Admin", url=ADMIN_WHATSAPP)
            ]])
        )
        
        # Notify admin
        try:
            context.bot.send_message(
                chat_id=ADMIN_ID,
                text=
                f"🆕 New Registration!\n\n"
                f"👤 Name: {name}\n"
                f"📧 Email: {email}\n"
                f"🆔 ID: {user_id}\n\n"
                f"Use: /approve {user_id}",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("✅ Approve", callback_data=f"approve_{user_id}")
                ]])
            )
            print(f"📨 Notified admin about new registration")
        except Exception as e:
            print(f"❌ Failed to notify admin: {e}")

# ========== MAIN MENU ==========
def show_main_menu(update, context, edit=False):
    """Show main menu for approved users"""
    user_id = str(update.effective_user.id)
    accounts = load_accounts()
    
    account = accounts.get(user_id, {"name": "User", "balance": 0})
    
    keyboard = [
        [InlineKeyboardButton("🛍 Buy Products", callback_data="buy")],
        [InlineKeyboardButton("💰 My Balance", callback_data="balance"),
         InlineKeyboardButton("📦 My Codes", callback_data="my_codes")],
        [InlineKeyboardButton("👤 Account", callback_data="account"),
         InlineKeyboardButton("➕ Top Up", callback_data="topup")]
    ]
    
    text = (
        f"👋 Hello, {account['name']}!\n\n"
        f"💰 Balance: ${account['balance']:.2f}\n\n"
        "Choose an option:"
    )
    
    if edit and hasattr(update, 'callback_query'):
        update.callback_query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    elif hasattr(update, 'message'):
        update.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    elif hasattr(update, 'callback_query'):
        update.callback_query.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

# ========== SHOW MY CODES (PERMANENT) ==========
def show_my_codes(query):
    """Show all user's purchased codes (PERMANENT)"""
    user_id = str(query.from_user.id)
    
    # Check approval
    if not is_approved(user_id):
        query.answer("❌ Access denied")
        return
    
    user_codes = load_user_codes()
    
    if user_id not in user_codes or not user_codes[user_id]:
        query.edit_message_text(
            "📦 My Codes\n\n"
            "You haven't purchased any codes yet.\n"
            "Start shopping to see your codes here!",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🛍 Shop Now", callback_data="buy"),
                InlineKeyboardButton("◀️ Back", callback_data="menu")
            ]])
        )
        return
    
    codes = user_codes[user_id]
    text = "📦 My Codes\n\n"
    text += f"Total codes: {len(codes)}\n\n"
    
    # Show last 20 codes
    for i, code_data in enumerate(codes[-20:], 1):
        text += (
            f"{i}. {code_data['product']}\n"
            f"📅 Date: {code_data['date']}\n"
            f"🔑 Code: {code_data['code']}\n"
            f"💰 Price: ${code_data['price']:.2f}\n\n"
        )
    
    if len(codes) > 20:
        text += f"...and {len(codes) - 20} more codes\n"
    
    query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("◀️ Back", callback_data="menu")
        ]])
    )
    
    print(f"📦 User {user_id} viewed their codes")

# ========== SHOPPING ==========
def show_categories(query):
    """Show product categories"""
    user_id = str(query.from_user.id)
    
    if not is_approved(user_id):
        query.answer("❌ Access denied")
        return
    
    products = load_products()
    
    keyboard = []
    for category in products.keys():
        keyboard.append([InlineKeyboardButton(
            category,
            callback_data=f"cat_{category}"
        )])
    
    keyboard.append([InlineKeyboardButton("◀️ Back", callback_data="menu")])
    
    query.edit_message_text(
        "🛍 Choose a category:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

def show_products(query, category):
    """Show products in category"""
    user_id = str(query.from_user.id)
    
    if not is_approved(user_id):
        query.answer("❌ Access denied")
        return
    
    products = load_products()
    
    if category not in products:
        query.edit_message_text("❌ Category not found")
        return
    
    keyboard = []
    for product, details in products[category].items():
        price = details['price']
        stock = len(details.get('codes', []))
        
        keyboard.append([InlineKeyboardButton(
            f"{product} - ${price:.2f} (Stock: {stock})",
            callback_data=f"buy_{category}|{product}"
        )])
    
    keyboard.append([InlineKeyboardButton("◀️ Back", callback_data="buy")])
    
    query.edit_message_text(
        f"🛍 {category}\n\nChoose a product:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

def process_purchase(query, category, product):
    """Process purchase and save code PERMANENTLY"""
    user_id = str(query.from_user.id)
    
    if not is_approved(user_id):
        query.answer("❌ Access denied")
        return
    
    accounts = load_accounts()
    products = load_products()
    user_codes = load_user_codes()
    orders = load_orders()
    
    # Check product exists
    if category not in products or product not in products[category]:
        query.edit_message_text("❌ Product not found")
        return
    
    price = products[category][product]['price']
    codes = products[category][product].get('codes', [])
    
    # Check balance
    balance = accounts[user_id]['balance']
    if balance < price:
        query.edit_message_text(
            f"❌ Insufficient Balance\n\n"
            f"💰 Your balance: ${balance:.2f}\n"
            f"💵 Required: ${price:.2f}\n"
            f"❌ Short: ${price - balance:.2f}",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("➕ Top Up", callback_data="topup"),
                InlineKeyboardButton("◀️ Back", callback_data="menu")
            ]])
        )
        return
    
    # Check stock
    if not codes:
        query.edit_message_text(
            "❌ Out of Stock\n\nThis product is currently unavailable.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ Back", callback_data=f"cat_{category}")
            ]])
        )
        return
    
    # Process purchase
    code = codes.pop(0)
    accounts[user_id]['balance'] -= price
    
    # Save to PERMANENT codes storage
    if user_id not in user_codes:
        user_codes[user_id] = []
    
    code_data = {
        "product": product,
        "category": category,
        "code": code,
        "price": price,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    user_codes[user_id].append(code_data)
    
    # Save to orders history (statistics)
    if user_id not in orders:
        orders[user_id] = []
    
    orders[user_id].append(code_data)
    
    # Save all data
    save_accounts(accounts)
    save_products(products)
    save_user_codes(user_codes)
    save_orders(orders)
    
    print(f"✅ User {user_id} purchased {product} for ${price:.2f}")
    
    # Send confirmation
    query.edit_message_text(
        f"✅ Purchase Successful!\n\n"
        f"🎮 Product: {product}\n"
        f"💰 Price: ${price:.2f}\n\n"
        f"🔑 Your Code:\n{code}\n\n"
        f"💳 New Balance: ${accounts[user_id]['balance']:.2f}\n\n"
        f"📦 Note: You can view this code anytime in 'My Codes'",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📦 My Codes", callback_data="my_codes")],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="menu")]
        ])
    )
    
    # Notify admin
    try:
        query._bot.send_message(
            chat_id=ADMIN_ID,
            text=
            f"🛒 New Purchase\n\n"
            f"👤 {accounts[user_id]['name']}\n"
            f"🆔 ID: {user_id}\n\n"
            f"🎮 {product}\n"
            f"💰 ${price:.2f}\n"
            f"🔑 {code}"
        )
    except:
        pass

# ========== ACCOUNT INFO ==========
def show_account(query):
    """Show account information"""
    user_id = str(query.from_user.id)
    
    if not is_approved(user_id):
        query.answer("❌ Access denied")
        return
    
    accounts = load_accounts()
    user_codes = load_user_codes()
    
    account = accounts[user_id]
    total_codes = len(user_codes.get(user_id, []))
    
    query.edit_message_text(
        f"👤 Account Information\n\n"
        f"👤 Name: {account['name']}\n"
        f"🆔 ID: {user_id}\n"
        f"💰 Balance: ${account['balance']:.2f}\n"
        f"📦 Total Codes: {total_codes}",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📦 My Codes", callback_data="my_codes")],
            [InlineKeyboardButton("◀️ Back", callback_data="menu")]
        ])
    )

# ========== TOP UP ==========
def show_topup(query):
    """Show top up information"""
    user_id = str(query.from_user.id)
    
    if not is_approved(user_id):
        query.answer("❌ Access denied")
        return
    
    accounts = load_accounts()
    
    query.edit_message_text(
        f"➕ Top Up Account\n\n"
        f"📞 Contact admin on WhatsApp\n\n"
        f"🧾 Your Info:\n"
        f"👤 Name: {accounts[user_id]['name']}\n"
        f"🆔 ID: {user_id}\n\n"
        f"💰 Current Balance: ${accounts[user_id]['balance']:.2f}",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("💬 WhatsApp", url=ADMIN_WHATSAPP)],
            [InlineKeyboardButton("◀️ Back", callback_data="menu")]
        ])
    )

# ========== CALLBACK HANDLER ==========
def button_callback(update: Update, context: CallbackContext):
    """Handle all button callbacks"""
    query = update.callback_query
    query.answer()
    data = query.data
    user_id = str(query.from_user.id)
    
    print(f"🔘 Button: {data} from user {user_id}")
    
    # Check approval for all actions except approve
    if not data.startswith("approve_") and not is_approved(user_id):
        show_not_approved_message(update, context)
        return
    
    if data == "menu":
        show_main_menu(update, context, edit=True)
    
    elif data == "balance":
        accounts = load_accounts()
        balance = accounts[user_id]['balance']
        query.edit_message_text(
            f"💰 Your Balance: ${balance:.2f}",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("◀️ Back", callback_data="menu")
            ]])
        )
    
    elif data == "my_codes":
        show_my_codes(query)
    
    elif data == "buy":
        show_categories(query)
    
    elif data.startswith("cat_"):
        category = data.replace("cat_", "")
        show_products(query, category)
    
    elif data.startswith("buy_"):
        parts = data.replace("buy_", "").split("|")
        if len(parts) == 2:
            category, product = parts
            process_purchase(query, category, product)
    
    elif data == "account":
        show_account(query)
    
    elif data == "topup":
        show_topup(query)
    
    elif data.startswith("approve_"):
        # Admin approval
        if query.from_user.id == ADMIN_ID:
            target_user_id = data.replace("approve_", "")
            approve_user_command(query, context, target_user_id)

# ========== ADMIN COMMANDS ==========
def approve_user_command(query_or_update, context, target_user_id=None):
    """Approve a user"""
    # Handle both callback and command
    if hasattr(query_or_update, 'callback_query'):
        admin_id = query_or_update.from_user.id
        is_callback = True
    else:
        admin_id = query_or_update.message.from_user.id
        is_callback = False
    
    if admin_id != ADMIN_ID:
        return
    
    users = load_users()
    accounts = load_accounts()
    
    if target_user_id and target_user_id in users:
        users[target_user_id]["approved"] = True
        users[target_user_id]["approved_at"] = datetime.now().isoformat()
        save_users(users)
        
        name = accounts[target_user_id]['name']
        
        # Notify admin
        text = f"✅ User {name} (ID: {target_user_id}) has been approved!"
        
        if is_callback:
            query_or_update.edit_message_text(text)
        else:
            query_or_update.message.reply_text(text)
        
        # Notify user
        try:
            context.bot.send_message(
                chat_id=int(target_user_id),
                text=
                f"🎉 Account Approved!\n\n"
                f"Your account has been approved by the admin.\n"
                f"You can now access all features!\n\n"
                f"Use /start to begin.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🏠 Start", callback_data="menu")
                ]])
            )
            print(f"✅ Approved and notified user {target_user_id}")
        except:
            print(f"❌ Could not notify user {target_user_id}")

def admin_approve(update: Update, context: CallbackContext):
    """Admin command: /approve USER_ID"""
    if update.message.from_user.id != ADMIN_ID:
        return
    
    try:
        target_user_id = context.args[0]
        approve_user_command(update, context, target_user_id)
    except:
        update.message.reply_text("❌ Usage: /approve USER_ID")

def admin_addbalance(update: Update, context: CallbackContext):
    """Admin command: /addbalance USER_ID AMOUNT"""
    if update.message.from_user.id != ADMIN_ID:
        return
    
    try:
        target_user_id = str(context.args[0])
        amount = float(context.args[1])
        
        accounts = load_accounts()
        
        if target_user_id not in accounts:
            update.message.reply_text("❌ User not found")
            return
        
        accounts[target_user_id]['balance'] += amount
        save_accounts(accounts)
        
        name = accounts[target_user_id]['name']
        new_balance = accounts[target_user_id]['balance']
        
        update.message.reply_text(
            f"✅ Added ${amount:.2f} to {name}\n"
            f"New balance: ${new_balance:.2f}"
        )
        
        # Notify user
        try:
            context.bot.send_message(
                chat_id=int(target_user_id),
                text=
                f"💰 Balance Updated!\n\n"
                f"Added: ${amount:.2f}\n"
                f"New Balance: ${new_balance:.2f}"
            )
            print(f"💰 Added ${amount:.2f} to user {target_user_id}")
        except:
            pass
    
    except:
        update.message.reply_text("❌ Usage: /addbalance USER_ID AMOUNT")

def admin_search(update: Update, context: CallbackContext):
    """Admin command: /search NAME"""
    if update.message.from_user.id != ADMIN_ID:
        return
    
    try:
        search_name = " ".join(context.args).lower()
        accounts = load_accounts()
        users = load_users()
        user_codes = load_user_codes()
        
        results = []
        for user_id, account in accounts.items():
            if search_name in account['name'].lower():
                user_info = users.get(user_id, {})
                codes_count = len(user_codes.get(user_id, []))
                
                results.append(
                    f"👤 {account['name']}\n"
                    f"🆔 ID: {user_id}\n"
                    f"📧 Email: {user_info.get('email', 'N/A')}\n"
                    f"💰 Balance: ${account['balance']:.2f}\n"
                    f"📦 Codes: {codes_count}\n"
                    f"✅ Approved: {'Yes' if user_info.get('approved') else 'No'}\n"
                )
        
        if results:
            text = "🔍 Search Results:\n\n" + "\n".join(results)
        else:
            text = "❌ No users found"
        
        update.message.reply_text(text)
        print(f"🔍 Admin searched for: {search_name}")
    
    except:
        update.message.reply_text("❌ Usage: /search NAME")

def admin_listusers(update: Update, context: CallbackContext):
    """Admin command: /listusers"""
    if update.message.from_user.id != ADMIN_ID:
        return
    
    accounts = load_accounts()
    users = load_users()
    
    text = f"👥 Total Users: {len(accounts)}\n\n"
    
    for user_id, account in list(accounts.items())[:20]:
        user_info = users.get(user_id, {})
        status = "✅" if user_info.get('approved') else "⏳"
        
        text += (
            f"{status} {account['name']}\n"
            f"   ID: {user_id} | ${account['balance']:.2f}\n\n"
        )
    
    if len(accounts) > 20:
        text += f"...and {len(accounts) - 20} more users"
    
    update.message.reply_text(text)

# ========== TEXT HANDLER ==========
def handle_text(update: Update, context: CallbackContext):
    """Handle text messages"""
    if context.user_data.get("registration_step"):
        handle_registration(update, context)

# ========== MAIN ==========
def main():
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher
    
    # Set commands
    try:
        updater.bot.set_my_commands([
            ("start", "🏠 Start / Login"),
            ("approve", "✅ [Admin] Approve user"),
            ("addbalance", "💰 [Admin] Add balance"),
            ("search", "🔍 [Admin] Search user"),
            ("listusers", "👥 [Admin] List all users")
        ])
        print("✅ Bot commands configured")
    except Exception as e:
        print(f"⚠️ Could not set commands: {e}")
    
    # Handlers
    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("approve", admin_approve))
    dp.add_handler(CommandHandler("addbalance", admin_addbalance))
    dp.add_handler(CommandHandler("search", admin_search))
    dp.add_handler(CommandHandler("listusers", admin_listusers))
    
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_text))
    dp.add_handler(CallbackQueryHandler(button_callback))
    
    print("=" * 50)
    print("✅ BOT IS RUNNING!")
    print("📋 All features loaded:")
    print("   🔐 Secure login system")
    print("   📦 Permanent code storage")
    print("   👥 Admin approval system")
    print("   🔍 Search functionality")
    print("   💰 Balance management")
    print("=" * 50)
    
    updater.start_polling()
    print("🔄 Polling started...")
    updater.idle()

if __name__ == "__main__":
    main()