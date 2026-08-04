from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    ContextTypes, ConversationHandler,
    CommandHandler, MessageHandler, filters
)
import database as db
from handlers.student import student_menu

ASK_USERNAME, ASK_PASSWORD = range(2)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # پاک کردن state قبلی
    context.user_data.clear()

    telegram_id = update.effective_user.id
    student = db.get_student_by_telegram_id(telegram_id)

    if student:
        await update.message.reply_text(f"👋 خوش برگشتی {student['full_name']}!")
        await student_menu(update, context)
        return ConversationHandler.END

    await update.message.reply_text(
        "سلام! 👋\nبرای ورود، لطفاً نام کاربری خود را وارد کنید:\n(برای لغو /cancel بزنید)",
        reply_markup=ReplyKeyboardRemove()
    )
    return ASK_USERNAME


async def ask_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["username"] = update.message.text.strip()
    await update.message.reply_text("🔑 رمز عبور را وارد کنید:")
    return ASK_PASSWORD


async def check_login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = context.user_data.get("username", "")
    password = update.message.text.strip()
    telegram_id = update.effective_user.id

    student = db.get_student_by_credentials(username, password)

    if not student:
        await update.message.reply_text(
            "❌ نام کاربری یا رمز عبور اشتباه است.\nدوباره /start بزنید."
        )
        return ConversationHandler.END

    db.save_telegram_id(student["id"], telegram_id)
    await update.message.reply_text(f"✅ خوش آمدید، {student['full_name']}!")
    await student_menu(update, context)
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    from handlers.student import MENU_KEYBOARD
    student = db.get_student_by_telegram_id(update.effective_user.id)
    if student:
        await update.message.reply_text(
            "عملیات لغو شد.",
            reply_markup=MENU_KEYBOARD
        )
        await student_menu(update, context)
    else:
        await update.message.reply_text(
            "عملیات لغو شد.\nبرای شروع /start بزنید.",
            reply_markup=ReplyKeyboardRemove()
        )
    return ConversationHandler.END


def build_auth_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_password)],
            ASK_PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, check_login)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )