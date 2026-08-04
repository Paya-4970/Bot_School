import psycopg2
import psycopg2.extras
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ.get("DATABASE_URL", "")

def get_conn():
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    return conn


def fetchone(cursor):
    row = cursor.fetchone()
    if row is None:
        return None
    columns = [desc[0] for desc in cursor.description]
    return dict(zip(columns, row))


def fetchall(cursor):
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    return [dict(zip(columns, row)) for row in rows]


def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id          SERIAL PRIMARY KEY,
                    username    TEXT UNIQUE NOT NULL,
                    password    TEXT NOT NULL,
                    full_name   TEXT NOT NULL,
                    telegram_id BIGINT UNIQUE,
                    phone       TEXT,
                    grade       TEXT,
                    group_name  TEXT
                );
                CREATE TABLE IF NOT EXISTS subjects (
                    id      SERIAL PRIMARY KEY,
                    name    TEXT UNIQUE NOT NULL,
                    active  INTEGER DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS study_logs (
                    id              SERIAL PRIMARY KEY,
                    student_id      INTEGER NOT NULL REFERENCES students(id),
                    subject_id      INTEGER NOT NULL REFERENCES subjects(id),
                    minutes         INTEGER NOT NULL,
                    date            TEXT NOT NULL,
                    completion_note TEXT,
                    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS admin_reports (
                    id         SERIAL PRIMARY KEY,
                    student_id INTEGER NOT NULL REFERENCES students(id),
                    title      TEXT NOT NULL,
                    text       TEXT NOT NULL,
                    is_read    BOOLEAN DEFAULT false,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
        conn.commit()
    print("دیتابیس آماده شد.")


# ── students ──────────────────────────────────────────────────

def get_student_by_credentials(username, password):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM students WHERE username=%s AND password=%s",
                (username, password)
            )
            return fetchone(cur)

def get_student_by_telegram_id(telegram_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM students WHERE telegram_id=%s", (telegram_id,)
            )
            return fetchone(cur)

def save_telegram_id(student_id, telegram_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE students SET telegram_id=%s WHERE id=%s",
                (telegram_id, student_id)
            )
        conn.commit()

def logout_student(telegram_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE students SET telegram_id=NULL WHERE telegram_id=%s",
                (telegram_id,)
            )
        conn.commit()

def get_all_active_students():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM students WHERE telegram_id IS NOT NULL")
            return fetchall(cur)


# ── subjects ──────────────────────────────────────────────────

def get_active_subjects():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM subjects WHERE active=1 ORDER BY name")
            return fetchall(cur)

def get_subject_by_id(subject_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM subjects WHERE id=%s", (subject_id,))
            return fetchone(cur)


# ── study_logs ────────────────────────────────────────────────

def save_study_log(student_id, subject_id, minutes, date):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM study_logs WHERE student_id=%s AND subject_id=%s AND date=%s",
                (student_id, subject_id, date)
            )
            existing = fetchone(cur)
            if existing:
                cur.execute(
                    "UPDATE study_logs SET minutes=minutes+%s WHERE id=%s",
                    (minutes, existing["id"])
                )
            else:
                cur.execute(
                    "INSERT INTO study_logs (student_id, subject_id, minutes, date) VALUES (%s,%s,%s,%s)",
                    (student_id, subject_id, minutes, date)
                )
        conn.commit()

def save_completion_note(student_id, date, note):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE study_logs SET completion_note=%s
                   WHERE student_id=%s AND date=%s AND id=(
                       SELECT MAX(id) FROM study_logs WHERE student_id=%s AND date=%s
                   )""",
                (note, student_id, date, student_id, date)
            )
        conn.commit()

def get_weekly_study(student_id, week_dates: list):
    placeholders = ",".join(["%s"] * len(week_dates))
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""SELECT date, SUM(minutes) as total
                    FROM study_logs
                    WHERE student_id=%s AND date IN ({placeholders})
                    GROUP BY date ORDER BY date""",
                (student_id, *week_dates)
            )
            return fetchall(cur)

def get_weekly_by_subject(student_id, week_dates: list):
    placeholders = ",".join(["%s"] * len(week_dates))
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""SELECT su.name, SUM(sl.minutes) as total
                    FROM study_logs sl
                    JOIN subjects su ON sl.subject_id = su.id
                    WHERE sl.student_id=%s AND sl.date IN ({placeholders})
                    GROUP BY su.name ORDER BY total DESC""",
                (student_id, *week_dates)
            )
            return fetchall(cur)

def has_reported_today(student_id, date):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM study_logs WHERE student_id=%s AND date=%s",
                (student_id, date)
            )
            return cur.fetchone()[0] > 0

def get_students_missing_report(date):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT * FROM students
                   WHERE telegram_id IS NOT NULL
                   AND id NOT IN (
                       SELECT DISTINCT student_id FROM study_logs WHERE date=%s
                   )""",
                (date,)
            )
            return fetchall(cur)

def get_student_missing_days(student_id: int, dates: list) -> int:
    placeholders = ",".join(["%s"] * len(dates))
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT COUNT(DISTINCT date) FROM study_logs WHERE student_id=%s AND date IN ({placeholders})",
                (student_id, *dates)
            )
            return len(dates) - cur.fetchone()[0]

def get_students_with_any_log():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT DISTINCT s.* FROM students s
                   INNER JOIN study_logs sl ON s.id = sl.student_id
                   WHERE s.telegram_id IS NOT NULL"""
            )
            return fetchall(cur)


# ── admin_reports ─────────────────────────────────────────────

def get_admin_reports(student_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM admin_reports WHERE student_id=%s ORDER BY created_at DESC",
                (student_id,)
            )
            return fetchall(cur)

def mark_admin_reports_read(student_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE admin_reports SET is_read=true WHERE student_id=%s",
                (student_id,)
            )
        conn.commit()

def count_unread_admin_reports(student_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) FROM admin_reports WHERE student_id=%s AND is_read=false",
                (student_id,)
            )
            return cur.fetchone()[0]