from django import template
import jdatetime
from datetime import date, datetime

register = template.Library()

MONTHS_FA = {
    1: "فروردین", 2: "اردیبهشت", 3: "خرداد",
    4: "تیر", 5: "مرداد", 6: "شهریور",
    7: "مهر", 8: "آبان", 9: "آذر",
    10: "دی", 11: "بهمن", 12: "اسفند",
}

def _to_fa_nums(text: str) -> str:
    mapping = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    return str(text).translate(mapping)


@register.filter
def to_jalali(value):
    """تبدیل تاریخ میلادی به شمسی — مثال: ۱۴۰۴/۰۴/۲۴"""
    try:
        if isinstance(value, str):
            value = date.fromisoformat(value)
        if isinstance(value, datetime):
            value = value.date()
        jd = jdatetime.date.fromgregorian(date=value)
        return _to_fa_nums(f"{jd.year}/{jd.month:02d}/{jd.day:02d}")
    except Exception:
        return value


@register.filter
def to_jalali_full(value):
    """تبدیل با نام ماه — مثال: ۲۴ تیر ۱۴۰۴"""
    try:
        if isinstance(value, str):
            value = date.fromisoformat(value)
        if isinstance(value, datetime):
            value = value.date()
        jd = jdatetime.date.fromgregorian(date=value)
        return f"{_to_fa_nums(str(jd.day))} {MONTHS_FA[jd.month]} {_to_fa_nums(str(jd.year))}"
    except Exception:
        return value


@register.filter
def gregorian_to_jalali(value):
    """تبدیل ISO string به شمسی برای input date"""
    try:
        if isinstance(value, str):
            value = date.fromisoformat(value)
        jd = jdatetime.date.fromgregorian(date=value)
        return f"{jd.year}/{jd.month:02d}/{jd.day:02d}"
    except Exception:
        return value