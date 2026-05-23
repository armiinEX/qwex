"""
VPN Sales Telegram Bot
Built with python-telegram-bot v20.x (Async)
"""

import logging
import os
import re
from typing import Dict, Any

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot Token from environment
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not found in .env file!")

# Proxy settings from environment (defaults to 127.0.0.1:8085 as requested)
HTTP_PROXY_HOST = os.getenv("HTTP_PROXY_HOST", "127.0.0.1")
HTTP_PROXY_PORT = os.getenv("HTTP_PROXY_PORT", "8085")
PROXY_URL = f"http://{HTTP_PROXY_HOST}:{HTTP_PROXY_PORT}"
logger.info(f"Using proxy: {PROXY_URL}")

# Constants for subscription types
SUBSCRIPTION_TYPES = {
    "vip": {"name": "پرسرعت", "price_multiplier": 1},
    "eco": {"name": "اقتصادی", "price_multiplier": 0.8},
}

VOLUMES = {
    1: 200_000,
    2: 400_000,
    3: 600_000,
    4: 800_000,
    5: 1_000_000,
}


def format_price(price: int) -> str:
    """Format price with thousand separators."""
    return f"{price:,}".replace(",", ",")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    user = update.effective_user
    logger.info(f"User {user.id} ({user.username}) started the bot.")

    keyboard = [
        [InlineKeyboardButton("🛍 خرید اشتراک", callback_data="buy")],
        [InlineKeyboardButton("📦 اشتراک‌های من", callback_data="my_subs")],
        [InlineKeyboardButton("📚 آموزش اتصال", callback_data="tutorial")],
        [InlineKeyboardButton("🆘 پشتیبانی", callback_data="support")],
        [InlineKeyboardButton("🤝 همکاری", callback_data="collaboration")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    welcome_text = (
        f"سلام {user.first_name}! 👋\n\n"
        "به ربات فروش VPN خوش آمدید.\n"
        "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:"
    )

    await update.message.reply_text(welcome_text, reply_markup=reply_markup)


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle all inline button callbacks."""
    query = update.callback_query
    await query.answer()

    data = query.data
    user_data = context.user_data

    try:
        if data == "buy":
            # Step 2: Buy subscription menu
            keyboard = [
                [InlineKeyboardButton("خرید اشتراک vpn", callback_data="buy_vpn")],
                [InlineKeyboardButton("بازگشت", callback_data="home")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(
                "🛍 فروش سرویس ها \n 🫴🏻 در این بخش نوع سرویس خود را انتخاب کنید",
                reply_markup=reply_markup,
            )

        elif data == "buy_vpn":
            # Step 3: Subscription type selection
            keyboard = [
                [
                    InlineKeyboardButton(
                        "خرید اشتراک پرسرعت", callback_data="type:vip"
                    )
                ],
                [
                    InlineKeyboardButton(
                        "خرید اشتراک اقتصادی", callback_data="type:eco"
                    )
                ],
                [InlineKeyboardButton("بازگشت", callback_data="buy")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(
                "لطفاً نوع اشتراک خود را انتخاب کنید:", reply_markup=reply_markup
            )

        elif data.startswith("type:"):
            # Step 4: Volume selection
            sub_type = data.split(":")[1]
            user_data["sub_type"] = sub_type
            type_name = SUBSCRIPTION_TYPES[sub_type]["name"]

            keyboard = []
            for vol, price in VOLUMES.items():
                final_price = int(price * SUBSCRIPTION_TYPES[sub_type]["price_multiplier"])
                button_text = f"{vol} گیگ - {format_price(final_price)} تومان"
                keyboard.append(
                    [InlineKeyboardButton(button_text, callback_data=f"vol:{vol}")]
                )
            keyboard.append([InlineKeyboardButton("بازگشت", callback_data="buy_vpn")])
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.edit_message_text(
                f"نوع اشتراک: {type_name}\nلطفاً حجم مورد نظر را انتخاب کنید:",
                reply_markup=reply_markup,
            )

        elif data.startswith("vol:"):
            # Step 5: Payment method selection
            volume = int(data.split(":")[1])
            user_data["volume"] = volume

            sub_type = user_data.get("sub_type", "vip")
            type_name = SUBSCRIPTION_TYPES[sub_type]["name"]
            base_price = VOLUMES[volume]
            final_price = int(base_price * SUBSCRIPTION_TYPES[sub_type]["price_multiplier"])

            user_data["final_price"] = final_price

            message_text = (
                f"🎯 | در این بخش شیوه پرداخت خود را انتخاب کنید\n\n"
                f"🎛 | جزییات سرویس انتخابی :\n\n"
                f"🧩 | بسته انتخابی : 💎 {volume} گیگ {type_name} - کاربر نامحدود\n"
                f"💰 | قیمت : {format_price(final_price)} تومان\n"
                f"📊 | حجم : {volume} GB\n"
                f"⏰ | تعداد ماه : 1 ماه\n"
                f"🚀 | محدودیت سرعت : ندارد\n"
                f"👥 | محدودیت کاربر : ندارد\n\n"
                f"📑 | توضیحات :\n"
                f"تمامی اشتراک ها بدون محدودیت زمانی میباشد ; اما به صورت پیشفرض بر روی 1 ماه تنظیم شده است ، چنانچه نیاز به زمان بیشتری داشته باشید پشتیبان ما رایگان زمان مصرف شما را افزایش خواهد داد."
            )

            keyboard = [
                [InlineKeyboardButton("کارت به کارت", callback_data="pay:card")],
                [InlineKeyboardButton("کیف پول", callback_data="pay:wallet")],
                [InlineKeyboardButton("با کد تخفیف", callback_data="pay:discount")],
                [InlineKeyboardButton("صفحه اول", callback_data="home")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await query.edit_message_text(message_text, reply_markup=reply_markup)

        elif data == "pay:card":
            # Step 6: Card-to-card payment
            price = user_data.get("final_price", 0)
            message_text = (
                f"🔰 | لطفا ابتدا به این شماره کارت مبلغ را واریز کنید \n\n"
                f"🔔 | دقت کنید بعد از پرداخت لطفا رسید خود را برای بات ارسال کنید سپس بعد از تایید ادمین سرویس برای شما ارسال خواهد شد   \n\n"
                f"💰 | قیمت : {format_price(price)} \n\n"
                f"💳 | شمارت کارت : برای دریافت شماره کارت به پشتیبانی پیام دهید\n\n"
                f"👤 | نام : پشتیبانی : @YOUPINGHELP"
            )
            await query.edit_message_text(message_text)

        elif data in ["pay:wallet", "pay:discount"]:
            # Other payment methods (not implemented yet)
            await query.edit_message_text("این درگاه به زودی فعال می‌شود.")

        elif data == "home":
            # Return to home menu
            user = update.effective_user
            keyboard = [
                [InlineKeyboardButton("🛍 خرید اشتراک", callback_data="buy")],
                [InlineKeyboardButton("📦 اشتراک‌های من", callback_data="my_subs")],
                [InlineKeyboardButton("📚 آموزش اتصال", callback_data="tutorial")],
                [InlineKeyboardButton("🆘 پشتیبانی", callback_data="support")],
                [InlineKeyboardButton("🤝 همکاری", callback_data="collaboration")],
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            welcome_text = (
                f"سلام {user.first_name}! 👋\n\n"
                "به ربات فروش VPN خوش آمدید.\n"
                "لطفاً یکی از گزینه‌های زیر را انتخاب کنید:"
            )
            await query.edit_message_text(welcome_text, reply_markup=reply_markup)

        # Handle other menu options (placeholders)
        elif data == "my_subs":
            await query.edit_message_text("📦 لیست اشتراک‌های شما خالی است.")
        elif data == "tutorial":
            await query.edit_message_text("📚 آموزش اتصال به زودی اضافه می‌شود.")
        elif data == "support":
            await query.edit_message_text("🆘 برای پشتیبانی به @YOUPINGHELP پیام دهید.")
        elif data == "collaboration":
            await query.edit_message_text("🤝 اطلاعات همکاری به زودی اضافه می‌شود.")

    except Exception as e:
        logger.error(f"Error handling callback {data}: {e}")
        await query.answer("خطایی رخ داد. لطفاً دوباره تلاش کنید.", show_alert=True)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log errors caused by updates."""
    logger.error(f"Update {update} caused error: {context.error}")


def main() -> None:
    """Start the bot."""
    # Create the Application with proxy settings
    application = (
        Application.builder()
        .token(BOT_TOKEN)
        .proxy_url(PROXY_URL)  # Configure HTTP proxy
        .build()
    )

    # Command handler for /start
    application.add_handler(CommandHandler("start", start))

    # Callback query handler for all inline buttons
    application.add_handler(CallbackQueryHandler(button_callback))

    # Error handler
    application.add_error_handler(error_handler)

    # Start the Bot
    logger.info("Bot is starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
