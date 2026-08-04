import jdatetime
from datetime import date, datetime
import pytz

TEHRAN = pytz.timezone("Asia/Tehran")

DAYS_FA = {
    "Saturday":  "شنبه",
    "Sunday":    "یکشنبه",
    "Monday":    "دوشنبه",
    "Tuesday":   "سه‌شنبه",
    "Wednesday": "چهارشنبه",
    "Thursday":  "پنجشنبه",
    "Friday":    "جمعه",
}

MONTHS_FA = {
    1: "فروردین", 2: "اردیبهشت", 3: "خرداد",
    4: "تیر", 5: "مرداد", 6: "شهریور",
    7: "مهر", 8: "آبان", 9: "آذر",
    10: "دی", 11: "بهمن", 12: "اسفند",
}


def _now_tehran() -> datetime:
    return datetime.now(TEHRAN)


def to_jalali(d) -> jdatetime.date:
    if isinstance(d, str):
        # فقط ۱۰ کاراکتر اول رو بگیر (YYYY-MM-DD)
        d = d[:10]
        d = date.fromisoformat(d)
    if isinstance(d, datetime):
        d = d.date()
    return jdatetime.date.fromgregorian(date=d)


def fa_date(d, show_day=False) -> str:
    """تبدیل تاریخ به فرمت فارسی — اگه داده نامعتبر بود، همون رو برمی‌گردونه"""
    try:
        if not d or not str(d).strip():
            return "—"
        jd = to_jalali(d)
        nums = _to_fa_nums(f"{jd.year}/{jd.month:02d}/{jd.day:02d}")
        if show_day:
            day_name   = DAYS_FA.get(jd.strftime("%A"), "")
            month_name = MONTHS_FA[jd.month]
            day_num    = _to_fa_nums(str(jd.day))
            year_num   = _to_fa_nums(str(jd.year))
            return f"{day_name} {day_num} {month_name} {year_num}"
        return nums
    except Exception:
        return str(d)[:10] if d else "—"


def fa_datetime(dt) -> str:
    try:
        if isinstance(dt, str):
            dt = datetime.fromisoformat(dt[:19])
        jd       = to_jalali(dt.date())
        date_str = _to_fa_nums(f"{jd.year}/{jd.month:02d}/{jd.day:02d}")
        time_str = _to_fa_nums(dt.strftime("%H:%M"))
        return f"{date_str} ساعت {time_str}"
    except Exception:
        return str(dt)


def today_fa(show_day=False) -> str:
    return fa_date(_now_tehran().date(), show_day=show_day)


def today_iso() -> str:
    return _now_tehran().date().isoformat()


def _to_fa_nums(text: str) -> str:
    mapping = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    return str(text).translate(mapping)