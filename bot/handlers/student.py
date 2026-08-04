import os
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, MessageHandler, filters
import database as db
from config import PDF_DIR


MENU_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["📅 برنامه این هفته"],
        ["📚 گزارش مطالعه", "📈 نمودار هفتگی"],
        ["📊 جواب ابراهیمی"],
        ["🚪 خروج"],
    ],
    resize_keyboard=True
)


async def student_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    student = db.get_student_by_telegram_id(update.effective_user.id)
    unread  = db.count_unread_admin_reports(student["id"]) if student else 0
    text    = "از منوی زیر انتخاب کنید:"
    if unread > 0:
        text = f"🔔 {unread} پیام جدید از ابراهیمی دارید!\n\n" + text
    await update.message.reply_text(text, reply_markup=MENU_KEYBOARD)


def _require_login(func):
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        student = db.get_student_by_telegram_id(update.effective_user.id)
        if not student:
            await update.message.reply_text("ابتدا /start بزنید.")
            return
        return await func(update, context, student)
    return wrapper


@_require_login
async def handle_weekly_schedule(update: Update, context: ContextTypes.DEFAULT_TYPE, student):
    full_name = student["full_name"]
    pdf_path  = os.path.join(PDF_DIR, f"{full_name}.pdf")
    if not os.path.exists(pdf_path):
        await update.message.reply_text(f"فایلی برای «{full_name}» پیدا نشد.")
        return
    await update.message.reply_text("در حال ارسال فایل...")
    try:
        from telegram import InputFile
        with open(pdf_path, "rb") as f:
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=InputFile(f, filename=f"برنامه_{full_name}.pdf"),
                caption=f"📅 برنامه این هفته — {full_name}",
                read_timeout=60, write_timeout=60, connect_timeout=30,
            )
    except Exception as e:
        await update.message.reply_text(f"خطا: {e}")


@_require_login
async def handle_logout(update: Update, context: ContextTypes.DEFAULT_TYPE, student):
    db.logout_student(update.effective_user.id)
    await update.message.reply_text(
        "از حساب خود خارج شدید.\nبرای ورود مجدد /start بزنید.",
        reply_markup=ReplyKeyboardRemove()
    )


async def handle_unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    student = db.get_student_by_telegram_id(update.effective_user.id)
    if student:
        await update.message.reply_text("گزینه‌ای را از منو انتخاب کنید.")
        await student_menu(update, context)
    else:
        await update.message.reply_text("برای شروع /start بزنید.")


def build_student_handlers():
    return [
        MessageHandler(filters.Regex("^📅 برنامه این هفته$"), handle_weekly_schedule),
        MessageHandler(filters.Regex("^🚪 خروج$"), handle_logout),
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_unknown),
    ]