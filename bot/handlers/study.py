from datetime import date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes, ConversationHandler,
    MessageHandler, CallbackQueryHandler,
    CommandHandler, filters,
)
import database as db
from handlers.student import student_menu, MENU_KEYBOARD
from utils.date import today_fa, today_iso, _to_fa_nums

SELECT_SUBJECT, ENTER_MINUTES, ASK_COMPLETION = range(3)


def _subjects_keyboard(exclude_ids: list = None):
    subjects    = db.get_active_subjects()
    exclude_ids = exclude_ids or []
    buttons = [
        InlineKeyboardButton(s["name"], callback_data=f"subj_{s['id']}")
        for s in subjects if s["id"] not in exclude_ids
    ]
    rows = [buttons[i:i+2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton("✅ اتمام گزارش", callback_data="done")])
    rows.append([InlineKeyboardButton("❌ لغو", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)


def _all_subjects_done(logged_ids: list) -> bool:
    all_ids = {s["id"] for s in db.get_active_subjects()}
    return all_ids.issubset(set(logged_ids))


async def start_study_log(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    student = db.get_student_by_telegram_id(update.effective_user.id)
    if not student:
        await update.message.reply_text("ابتدا /start بزنید.")
        return ConversationHandler.END

    subjects = db.get_active_subjects()
    if not subjects:
        await update.message.reply_text(
            "هیچ درسی تعریف نشده. با ادمین تماس بگیرید.",
            reply_markup=MENU_KEYBOARD
        )
        return ConversationHandler.END

    context.user_data.update({
        "student_id":      student["id"],
        "date":            today_iso(),
        "logged_subjects": [],
        "total_minutes":   0,
    })

    await update.message.reply_text(
        f"📚 گزارش مطالعه — {today_fa(show_day=True)}\n\nکدام درس مطالعه کردید؟\n"
        f"(برای لغو /cancel بزنید)",
        reply_markup=_subjects_keyboard(),
        read_timeout=30,
        write_timeout=30,
        connect_timeout=15,
    )
    return SELECT_SUBJECT


async def subject_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query

    try:
        await query.answer()
    except Exception:
        pass

    if query.data == "cancel":
        context.user_data.clear()
        try:
            await query.edit_message_text("❌ گزارش لغو شد.")
        except Exception:
            pass
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="از منوی زیر انتخاب کنید:",
            reply_markup=MENU_KEYBOARD
        )
        return ConversationHandler.END

    if query.data == "done":
        return await ask_completion(update, context)

    subject_id = int(query.data.replace("subj_", ""))
    subject    = db.get_subject_by_id(subject_id)
    context.user_data["current_subject_id"]   = subject_id
    context.user_data["current_subject_name"] = subject["name"]

    try:
        await query.edit_message_text(
            f"درس: {subject['name']}\n\nچند دقیقه مطالعه کردید؟\n(برای لغو /cancel بزنید)"
        )
    except Exception:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"درس: {subject['name']}\n\nچند دقیقه مطالعه کردید؟"
        )
    return ENTER_MINUTES


async def _ignore_text_in_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """وقتی دانش‌آموز توی انتخاب درس متن تایپ کرد"""
    await update.message.reply_text(
        "⚠️ لطفاً از دکمه‌های بالا درس رو انتخاب کن یا /cancel بزن."
    )
    return SELECT_SUBJECT


async def minutes_entered(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if not text.isdigit() or int(text) <= 0:
        await update.message.reply_text("لطفاً یک عدد مثبت وارد کنید:")
        return ENTER_MINUTES

    minutes    = int(text)
    subject_id = context.user_data.get("current_subject_id")
    subj_name  = context.user_data.get("current_subject_name", "")
    student_id = context.user_data.get("student_id")
    today      = context.user_data.get("date")

    if not subject_id or not student_id or not today:
        context.user_data.clear()
        await update.message.reply_text(
            "⚠️ مشکلی پیش اومد. لطفاً دوباره گزارش بده.",
            reply_markup=MENU_KEYBOARD
        )
        return ConversationHandler.END

    db.save_study_log(student_id, subject_id, minutes, today)

    context.user_data["logged_subjects"].append(subject_id)
    context.user_data["total_minutes"] += minutes

    logged = context.user_data["logged_subjects"]
    total  = context.user_data["total_minutes"]

    if _all_subjects_done(logged):
        await update.message.reply_text(
            f"✅ {subj_name}: {_to_fa_nums(str(minutes))} دقیقه ثبت شد.\n"
            f"📊 مجموع امروز: {_to_fa_nums(str(total))} دقیقه\n\n"
            f"🎉 همه درس‌ها ثبت شدن!\n\n"
            f"📝 چقدر از برنامه امروز رو تونستی تکمیل کنی؟"
        )
        return ASK_COMPLETION

    await update.message.reply_text(
        f"✅ {subj_name}: {_to_fa_nums(str(minutes))} دقیقه ثبت شد.\n"
        f"📊 مجموع امروز: {_to_fa_nums(str(total))} دقیقه\n\n"
        f"درس دیگری مطالعه کردید؟",
        reply_markup=_subjects_keyboard(exclude_ids=logged)
    )
    return SELECT_SUBJECT


async def ask_completion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    total = context.user_data.get("total_minutes", 0)

    msg = (
        f"📊 مجموع امروز: {_to_fa_nums(str(total))} دقیقه\n\n"
        f"📝 چقدر از برنامه امروز رو تونستی تکمیل کنی؟"
    )

    try:
        await query.edit_message_text(msg)
    except Exception:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=msg
        )
    return ASK_COMPLETION


async def save_completion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    note       = update.message.text.strip()
    student_id = context.user_data.get("student_id")
    today      = context.user_data.get("date")
    total      = context.user_data.get("total_minutes", 0)
    logged     = context.user_data.get("logged_subjects", [])

    if not student_id or not today:
        context.user_data.clear()
        await update.message.reply_text(
            "⚠️ مشکلی پیش اومد. لطفاً دوباره گزارش بده.",
            reply_markup=MENU_KEYBOARD
        )
        return ConversationHandler.END

    if note:
        db.save_completion_note(student_id, today, note)

    context.user_data.clear()
    await update.message.reply_text(
        f"✅ گزارش {today_fa(show_day=True)} ثبت شد!\n"
        f"📚 {_to_fa_nums(str(len(logged)))} درس — {_to_fa_nums(str(total))} دقیقه مجموع"
        + (f"\n📝 یادداشت: {note}" if note else ""),
        reply_markup=MENU_KEYBOARD
    )
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ گزارش لغو شد.", reply_markup=MENU_KEYBOARD)
    return ConversationHandler.END


async def timeout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    if update and update.effective_chat:
        try:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="⏰ زمان ورود گزارش تموم شد. برای شروع مجدد دکمه گزارش مطالعه رو بزن.",
                reply_markup=MENU_KEYBOARD
            )
        except Exception:
            pass


def build_study_handler() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^📚 گزارش مطالعه$"), start_study_log)
        ],
        states={
            SELECT_SUBJECT: [
                CallbackQueryHandler(subject_selected, pattern="^(subj_[0-9]+|done|cancel)$"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, _ignore_text_in_select),
            ],
            ENTER_MINUTES: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, minutes_entered)
            ],
            ASK_COMPLETION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, save_completion)
            ],
            ConversationHandler.TIMEOUT: [
                MessageHandler(filters.ALL, timeout_handler),
                CallbackQueryHandler(timeout_handler),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_message=False,
        conversation_timeout=300,
    )