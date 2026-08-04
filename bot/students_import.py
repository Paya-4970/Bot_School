"""
import_students.py
------------------
ستون‌های مورد انتظار در Excel:
  - نام
  - شماره تماس   ← 5 رقم اول = یوزر و پسورد
  - پایه          (اختیاری)
  - گروه بندی    (اختیاری)
"""

import sys
import psycopg2
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.environ.get("DATABASE_URL", "")
EXCEL_PATH   = "students.xlsx"

COL_NAME  = "نام"
COL_PHONE = "شماره تماس"
COL_GRADE = "پایه"
COL_GROUP = "گروه بندی"


def get_conn():
    return psycopg2.connect(DATABASE_URL)


def import_students(excel_path):
    if not Path(excel_path).exists():
        print(f"❌ فایل پیدا نشد: {excel_path}")
        sys.exit(1)

    df = pd.read_excel(excel_path, dtype=str)
    df.columns = df.columns.str.strip()
    df = df.fillna("").map(str.strip)

    required = {COL_NAME, COL_PHONE}
    missing  = required - set(df.columns)
    if missing:
        print(f"❌ ستون‌های لازم پیدا نشدن: {missing}")
        print(f"   ستون‌های موجود: {list(df.columns)}")
        sys.exit(1)

    conn = get_conn()
    cur  = conn.cursor()

    added = skipped = errors = 0

    for i, row in df.iterrows():
        full_name  = row[COL_NAME]
        phone      = row[COL_PHONE].replace("-", "").replace(" ", "")
        grade      = row.get(COL_GRADE, "")
        group_name = row.get(COL_GROUP, "")

        if not full_name or not phone:
            print(f"  ⚠️  ردیف {i+2}: داده ناقص، رد شد.")
            skipped += 1
            continue

        if len(phone) < 5:
            print(f"  ⚠️  ردیف {i+2}: شماره کوتاهه ({phone})، رد شد.")
            skipped += 1
            continue

        username = phone[:5]
        password = phone[:5]

        try:
            cur.execute(
                """INSERT INTO students (username, password, full_name, phone, grade, group_name)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (username, password, full_name, phone, grade, group_name)
            )
            print(f"  ✅ {full_name} | پایه: {grade or '—'} | گروه: {group_name or '—'} | یوزر: {username}")
            added += 1
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            print(f"  ⚠️  {full_name} از قبل وجود داشت، رد شد.")
            skipped += 1
        except Exception as e:
            conn.rollback()
            print(f"  ❌ {full_name} خطا: {e}")
            errors += 1

    conn.commit()
    cur.close()
    conn.close()

    print("\n" + "─" * 40)
    print(f"✅ اضافه شد:  {added}")
    print(f"⚠️  رد شد:    {skipped}")
    print(f"❌ خطا:       {errors}")
    print("─" * 40)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else EXCEL_PATH
    print(f"📂 خواندن فایل: {path}")
    import_students(path)