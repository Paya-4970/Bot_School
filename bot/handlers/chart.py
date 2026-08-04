import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from datetime import date, timedelta
from telegram import Update
from telegram.ext import ContextTypes
import database as db
from handlers.student import MENU_KEYBOARD
from utils.date import fa_date, today_fa, _to_fa_nums

DAYS_FA = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]


def _get_week_dates(offset_weeks=0):
    today   = date.today()
    weekday = (today.weekday() + 2) % 7
    saturday = today - timedelta(days=weekday) - timedelta(weeks=offset_weeks)
    return [(saturday + timedelta(days=i)).isoformat() for i in range(7)]


def _build_chart(student_name, this_week, last_week, by_subject):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.patch.set_facecolor("#f8f9fa")

    this_map = {r["date"]: r["total"] for r in this_week}
    last_map = {r["date"]: r["total"] for r in last_week}

    week_dates_this = _get_week_dates(0)
    week_dates_last = _get_week_dates(1)

    this_vals = [this_map.get(d, 0) for d in week_dates_this]
    last_vals = [last_map.get(d, 0) for d in week_dates_last]

    # برچسب روزها به فارسی + تاریخ شمسی
    x_labels = [f"{DAYS_FA[i]}\n{fa_date(week_dates_this[i])}" for i in range(7)]

    x = range(7)
    bars1 = ax1.bar([i - 0.2 for i in x], last_vals, 0.4,
                    label="هفته قبل", color="#b0bec5", alpha=0.8)
    bars2 = ax1.bar([i + 0.2 for i in x], this_vals, 0.4,
                    label="این هفته", color="#42a5f5", alpha=0.9)

    ax1.set_xticks(list(x))
    ax1.set_xticklabels(x_labels, fontsize=8)
    ax1.set_ylabel("دقیقه")
    ax1.set_title("مقایسه مطالعه هفتگی", fontsize=11, fontweight="bold")
    ax1.legend()
    ax1.set_facecolor("white")
    ax1.grid(axis="y", alpha=0.3)

    for bar in bars2:
        h = bar.get_height()
        if h > 0:
            ax1.text(bar.get_x() + bar.get_width()/2, h + 1,
                     _to_fa_nums(str(int(h))), ha="center", va="bottom", fontsize=8)

    if by_subject:
        labels = [r["name"] for r in by_subject]
        values = [r["total"] for r in by_subject]
        colors = ["#ef5350","#42a5f5","#66bb6a","#ffa726","#ab47bc",
                  "#26c6da","#d4e157","#ec407a"][:len(labels)]
        ax2.pie(values, labels=labels, colors=colors,
                autopct="%1.0f%%", startangle=90,
                textprops={"fontsize": 9})
        ax2.set_title("سهم هر درس این هفته", fontsize=11, fontweight="bold")
    else:
        ax2.text(0.5, 0.5, "هنوز گزارشی نیست", ha="center", va="center",
                 transform=ax2.transAxes, fontsize=12, color="gray")
        ax2.axis("off")

    total_this = sum(this_vals)
    total_last = sum(last_vals)
    diff       = total_this - total_last

    if total_last > 0:
        percent = round((diff / total_last) * 100)
        diff_text = (f"▲ {_to_fa_nums(str(abs(percent)))}٪ | +{_to_fa_nums(str(diff))} دقیقه"
                     if diff >= 0 else
                     f"▼ {_to_fa_nums(str(abs(percent)))}٪ | {_to_fa_nums(str(diff))} دقیقه")
    else:
        diff_text = "هفته اول"
    diff_color = "#2e7d32" if diff >= 0 else "#c62828"

    fig.suptitle(
        f"گزارش هفتگی — {student_name}\n"
        f"این هفته: {_to_fa_nums(str(total_this))} دقیقه  |  هفته قبل: {_to_fa_nums(str(total_last))} دقیقه  |  {diff_text}",
        fontsize=11, y=1.02, color=diff_color, fontweight="bold"
    )

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


async def send_weekly_chart(bot, student):
    this_dates = _get_week_dates(0)
    last_dates = _get_week_dates(1)

    this_week  = db.get_weekly_study(student["id"], this_dates)
    last_week  = db.get_weekly_study(student["id"], last_dates)
    by_subject = db.get_weekly_by_subject(student["id"], this_dates)

    chart_buf  = _build_chart(student["full_name"], this_week, last_week, by_subject)

    total_this = sum(r["total"] for r in this_week)
    total_last = sum(r["total"] for r in last_week)
    diff       = total_this - total_last

    if total_last > 0:
        percent = round((diff / total_last) * 100)
        percent_str = _to_fa_nums(str(abs(percent)))
        if diff >= 0:
            compare = f"✅ {percent_str}٪ بیشتر از هفته قبل"
        else:
            compare = f"⚠️ {percent_str}٪ کمتر از هفته قبل"
    else:
        compare = "📊 هفته قبل گزارشی ثبت نشده بود"

    caption = (
        f"📊 گزارش هفتگی — {today_fa(show_day=True)}\n\n"
        f"این هفته: {_to_fa_nums(str(total_this))} دقیقه\n"
        f"هفته قبل: {_to_fa_nums(str(total_last))} دقیقه\n"
        f"تفاوت: {'+' if diff >= 0 else ''}{_to_fa_nums(str(diff))} دقیقه\n"
        f"{compare}"
    )

    await bot.send_photo(
        chat_id=student["telegram_id"],
        photo=chart_buf,
        caption=caption
    )


async def handle_weekly_chart_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    student = db.get_student_by_telegram_id(update.effective_user.id)
    if not student:
        await update.message.reply_text("ابتدا /start بزنید.")
        return
    await update.message.reply_text("⏳ در حال ساخت نمودار...")
    try:
        await send_weekly_chart(context.bot, student)
    except Exception as e:
        await update.message.reply_text(f"خطا: {e}")