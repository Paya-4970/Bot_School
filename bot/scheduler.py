import asyncio
from datetime import date, time, timedelta
from telegram.ext import Application
import database as db
from handlers.chart import send_weekly_chart
from utils.date import today_fa, today_iso
import pytz

TEHRAN     = pytz.timezone("Asia/Tehran")
BATCH_SIZE = 10
BATCH_WAIT = 2


async def _send_batch(bot, students, message_fn):
    for i in range(0, len(students), BATCH_SIZE):
        batch = students[i:i + BATCH_SIZE]
        for student in batch:
            for attempt in range(3):  # 3 بار retry
                try:
                    await bot.send_message(
                        chat_id=student["telegram_id"],
                        text=message_fn(student)
                    )
                    await asyncio.sleep(0.05)
                    break
                except Exception as e:
                    if attempt < 2:
                        await asyncio.sleep(2)
                    else:
                        print(f"[scheduler] خطا — {student['full_name']}: {e}")
        if i + BATCH_SIZE < len(students):
            await asyncio.sleep(BATCH_WAIT)


async def job_daily_reminder(context):
    """هر شب ۲۳:۰۰ — فقط به کسایی که قبلاً گزارش داده‌اند"""
    today = today_iso()
    students_with_log = {s["id"] for s in db.get_students_with_any_log()}
    missing = [s for s in db.get_students_missing_report(today)
               if s["id"] in students_with_log]

    await _send_batch(
        context.bot, missing,
        lambda s: (
            f"⏰ یادآوری — {today_fa(show_day=True)}\n\n"
            f"سلام {s['full_name']} عزیز،\n"
            "امروز هنوز گزارش مطالعه‌ات رو ثبت نکردی.\n\n"
            "📚 دکمه «گزارش مطالعه» رو بزن و دقایق مطالعه‌ات رو وارد کن."
        )
    )
    print(f"[scheduler] یادآوری روزانه → {len(missing)} نفر")


async def job_absence_warning(context):
    """هر روز ۱۲:۰۰ — هشدار ۲ روز غیبت"""
    today  = date.today()
    last_2 = [(today - timedelta(days=i)).isoformat() for i in range(1, 3)]
    students_with_log = db.get_students_with_any_log()
    warned = [s for s in students_with_log
              if db.get_student_missing_days(s["id"], last_2) >= 2]

    await _send_batch(
        context.bot, warned,
        lambda s: (
            "⚠️ هشدار — عدم ارسال گزارش\n\n"
            f"سلام {s['full_name']} عزیز،\n"
            "متوجه شدیم ۲ روز متوالی گزارش مطالعه‌ات رو ثبت نکردی.\n\n"
            "ثبت منظم گزارش برای پیشرفت تحصیلی‌ات خیلی مهمه.\n"
            "لطفاً هر روز دقایق مطالعه‌ات رو وارد کن. 📚\n\n"
            "اگه مشکلی داری با استاد در تماس باش."
        )
    )
    print(f"[scheduler] هشدار ۲ روز غیبت → {len(warned)} نفر")


async def job_schedule_notification(context):
    """پنجشنبه ۱۸:۰۰ — اطلاع‌رسانی برنامه هفتگی"""
    from datetime import datetime
    now_tehran = datetime.now(TEHRAN)
    if now_tehran.weekday() != 3:  # 3 = پنجشنبه
        return
    students = db.get_all_active_students()

    await _send_batch(
        context.bot, students,
        lambda s: (
            f"📅 برنامه هفته جدید آماده شد! — {today_fa(show_day=True)}\n\n"
            f"سلام {s['full_name']} عزیز،\n"
            "برنامه مطالعاتی هفته آینده‌ات آماده‌ست.\n\n"
            "دکمه «📅 برنامه این هفته» رو بزن تا فایلت رو دریافت کنی."
        )
    )
    print(f"[scheduler] اطلاع‌رسانی برنامه → {len(students)} نفر")


async def job_weekly_chart(context):
    """جمعه ۲۰:۰۰ — نمودار هفتگی"""
    from datetime import datetime
    now_tehran = datetime.now(TEHRAN)
    if now_tehran.weekday() != 4:  # 4 = جمعه
        return
    students = db.get_all_active_students()
    print(f"[scheduler] شروع ارسال نمودار برای {len(students)} نفر...")

    for i in range(0, len(students), BATCH_SIZE):
        batch = students[i:i + BATCH_SIZE]
        for student in batch:
            for attempt in range(3):
                try:
                    await send_weekly_chart(context.bot, student)
                    await asyncio.sleep(0.3)
                    break
                except Exception as e:
                    if attempt < 2:
                        await asyncio.sleep(2)
                    else:
                        print(f"[scheduler] خطا نمودار — {student['full_name']}: {e}")
        if i + BATCH_SIZE < len(students):
            await asyncio.sleep(BATCH_WAIT)

    print(f"[scheduler] نمودار هفتگی → {len(students)} نفر")
    

def setup_schedulers(app: Application):
    jq = app.job_queue

    jq.run_daily(job_daily_reminder,
                 time=time(hour=23, minute=0, tzinfo=TEHRAN),
                 name="daily_reminder")

    jq.run_daily(job_absence_warning,
                 time=time(hour=12, minute=0, tzinfo=TEHRAN),
                 name="absence_warning")

    jq.run_daily(job_schedule_notification,
                 time=time(hour=18, minute=0, tzinfo=TEHRAN),
                 days=(3,),
                 name="schedule_notification")

    jq.run_daily(job_weekly_chart,
                 time=time(hour=20, minute=0, tzinfo=TEHRAN),
                 days=(5,),
                 name="weekly_chart")

    print("✅ Scheduler ها فعال شدن.")