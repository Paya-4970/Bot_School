from telegram import Update
from telegram.ext import ContextTypes
import database as db
from handlers.student import student_menu, MENU_KEYBOARD
from utils.date import fa_date


async def view_admin_reports(update: Update, context: ContextTypes.DEFAULT_TYPE):
    student = db.get_student_by_telegram_id(update.effective_user.id)
    if not student:
        await update.message.reply_text("ابتدا /start بزنید.")
        return

    reports = db.get_admin_reports(student["id"])
    if not reports:
        await update.message.reply_text(
            "📭 هیچ پیامی از طرف مدرسه برای شما ثبت نشده.",
            reply_markup=MENU_KEYBOARD
        )
        return

    db.mark_admin_reports_read(student["id"])

    messages = []
    for r in reports:
        messages.append(
            f"📌 {r['title']}\n"
            f"🗓 {fa_date(r['created_at'])}\n"
            f"{r['text']}"
        )

    await update.message.reply_text(
        "📊 پیام‌های ابراهیمی:\n\n" + "\n\n─────────────\n\n".join(messages),
        reply_markup=MENU_KEYBOARD
    )