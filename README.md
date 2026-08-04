# 🎓 سیستم مدیریت آموزشی — ربات بله + پنل مدیریت

یک سیستم جامع برای مدیریت دانش‌آموزان، ثبت گزارش مطالعه روزانه و ارتباط بین استاد و دانش‌آموز از طریق ربات بله و پنل وب Django.

---

## 📋 فهرست مطالب

- [ویژگی‌ها](#ویژگیها)
- [معماری](#معماری)
- [پیش‌نیازها](#پیشنیازها)
- [نصب و راه‌اندازی](#نصب-و-راهاندازی)
- [تنظیمات](#تنظیمات)
- [استفاده](#استفاده)
- [ساختار پروژه](#ساختار-پروژه)
- [دیتابیس](#دیتابیس)
- [Scheduler](#scheduler)
- [بکاپ](#بکاپ)
- [Deploy](#deploy)

---

## ✨ ویژگی‌ها

### ربات بله (دانش‌آموز)
- 🔐 احراز هویت با یوزرنیم و پسورد
- 📚 ثبت گزارش مطالعه روزانه به تفکیک درس
- 📊 دریافت نمودار هفتگی مقایسه‌ای
- 📅 دریافت برنامه هفتگی (PDF)
- 💬 مشاهده پیام‌های استاد
- 📝 ثبت یادداشت تکمیل برنامه

### پنل مدیریت Django (استاد/ادمین)
- 📊 داشبورد با آمار لحظه‌ای
- 👥 مدیریت دانش‌آموزان با فیلتر پایه و گروه
- 📋 مشاهده گزارش‌های مطالعه به تفکیک دانش‌آموز و تاریخ
- ✅ تأیید گزارش و ارسال پیام به دانش‌آموز
- 🏆 رتبه‌بندی بر اساس میانگین مطالعه هفتگی
- ⚠️ لیست دانش‌آموزانی که گزارش نداده‌اند

### Scheduler خودکار
- ⏰ یادآوری شبانه به کسایی که گزارش ندادن (۲۳:۰۰)
- 🚨 هشدار ۲ روز غیبت متوالی (۱۲:۰۰)
- 📅 اطلاع‌رسانی برنامه هفتگی (پنجشنبه ۱۸:۰۰)
- 📈 ارسال نمودار هفتگی (جمعه ۲۰:۰۰)

---

## 🏗 معماری

```
┌─────────────────────────────────────────────┐
│                   VPS                        │
│                                             │
│  ┌──────────┐    ┌──────────┐               │
│  │  school  │    │  school  │               │
│  │   _bot   │    │  _panel  │               │
│  │ (Python) │    │ (Django) │               │
│  └────┬─────┘    └────┬─────┘               │
│       │               │                     │
│       └───────┬────────┘                    │
│               │                             │
│      ┌────────▼────────┐                    │
│      │  school_postgres │                   │
│      │  (PostgreSQL)    │                   │
│      └─────────────────┘                    │
│                                             │
│  ┌──────────────────────┐                   │
│  │    school_nginx       │                  │
│  │    (Nginx + SSL)      │                  │
│  └──────────────────────┘                   │
└─────────────────────────────────────────────┘
```

---

## 📦 پیش‌نیازها

- Docker + Docker Compose
- Git

---

## 🚀 نصب و راه‌اندازی

### ۱. Clone پروژه

```bash
git clone https://github.com/Paya-4970/BALE_BOT.git
cd BALE_BOT
```

### ۲. فایل‌های `.env` بساز

**`bot/.env`:**
```env
BOT_TOKEN=توکن_ربات_بله
DATABASE_URL=postgresql://schoolbot:SchoolBot2026@postgres/schooldb
BACKUP_BOT_TOKEN=توکن_ربات_تلگرام_برای_بکاپ
BACKUP_CHAT_ID=chat_id_خودت
```

**`panel/.env`:**
```env
DJANGO_SECRET_KEY=یه_کلید_تصادفی_طولانی
DEBUG=False
ALLOWED_HOSTS=your-domain.ir,www.your-domain.ir,your-vps-ip,localhost
DATABASE_URL=postgresql://schoolbot:SchoolBot2026@postgres/schooldb
```

### ۳. اجرا

```bash
docker compose up --build -d
```

### ۴. ساخت superuser برای پنل

```bash
docker exec -it school_panel python manage.py createsuperuser
```

### ۵. collectstatic

```bash
docker exec -it school_panel python manage.py collectstatic --noinput
```

---

## ⚙️ تنظیمات

### اضافه کردن دانش‌آموزان از Excel

فایل Excel باید این ستون‌ها رو داشته باشه:

| ستون | توضیح | اجباری |
|------|-------|--------|
| نام | نام کامل | ✅ |
| شماره تماس | ۵ رقم اول = یوزر و پسورد | ✅ |
| پایه | پایه تحصیلی | ❌ |
| گروه بندی | گروه (پریمیوم، طلایی...) | ❌ |

```bash
# آپلود Excel به container
docker cp students.xlsx school_bot:/app/students.xlsx

# اجرای import
docker exec -it school_bot python3 students_import.py students.xlsx
```

### اضافه کردن درس‌ها

از پنل Django → **درس‌ها** → افزودن درس

### آپلود PDF برنامه هفتگی

نام فایل باید **دقیقاً** برابر نام کامل دانش‌آموز باشد:

```
bot/pdfs/علی رضایی.pdf
bot/pdfs/سارا محمدی.pdf
```

```bash
# آپلود از ویندوز
scp "علی رضایی.pdf" root@your-vps-ip:~/BALE_BOT/bot/pdfs/
```

---

## 📱 استفاده

### دانش‌آموز

```
/start → ورود با یوزر و پسورد
📅 برنامه این هفته → دریافت PDF
📚 گزارش مطالعه → ثبت دقایق مطالعه هر درس
📈 نمودار هفتگی → مشاهده آمار هفته
💬 پیام‌های استاد → مشاهده پیام‌های ادمین
/cancel → لغو عملیات جاری
```

### استاد (پنل وب)

```
/dashboard → آمار کلی
/study-logs → گزارش‌های روزانه با فیلتر
/admin → مدیریت کامل
```

---

## 📁 ساختار پروژه

```
BALE_BOT/
├── docker-compose.yaml
├── nginx/
│   └── nginx.conf
├── bot/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env
│   ├── bot.py              # نقطه ورود ربات
│   ├── config.py           # تنظیمات
│   ├── database.py         # لایه دیتابیس (PostgreSQL)
│   ├── scheduler.py        # job های خودکار
│   ├── backup.py           # بکاپ خودکار
│   ├── students_import.py  # import از Excel
│   ├── pdfs/               # فایل‌های PDF برنامه هفتگی
│   ├── handlers/
│   │   ├── auth.py         # لاگین/لاگ‌اوت
│   │   ├── student.py      # منوی دانش‌آموز
│   │   ├── study.py        # ثبت گزارش مطالعه
│   │   ├── chart.py        # نمودار هفتگی
│   │   └── report.py       # مشاهده پیام‌های ادمین
│   └── utils/
│       └── date.py         # تبدیل تاریخ شمسی
└── panel/
    ├── Dockerfile
    ├── requirements.txt
    ├── .env
    ├── manage.py
    ├── core/               # تنظیمات Django
    │   ├── settings.py
    │   └── urls.py
    └── school_panel/
        ├── models.py       # مدل‌های Django
        ├── views.py        # ویوها
        ├── admin.py        # پنل ادمین
        ├── urls.py
        └── templates/
            └── school_panel/
                ├── base.html
                ├── dashboard.html
                ├── study_log_list.html
                ├── study_log_detail.html
                └── student_detail.html
```

---

## 🗄 دیتابیس

### جداول اصلی

```sql
students      -- دانش‌آموزان
subjects      -- درس‌ها
study_logs    -- گزارش‌های مطالعه
admin_reports -- پیام‌های ادمین به دانش‌آموز
```

### اطلاعات اتصال

```
Host:     postgres (داخل Docker)
Port:     5432
Database: schooldb
User:     postgresUser
Password: postgresPassword
```

### بکاپ دستی

```bash
docker exec -t school_postgres pg_dump -U schoolbot schooldb > backup_$(date +%Y%m%d).sql
```

### ریستور

```bash
docker exec -i school_postgres psql -U schoolbot -d schooldb < backup.sql
```

---

## ⏱ Scheduler

| زمان | عملیات |
|------|---------|
| هر روز ۱۲:۰۰ | هشدار ۲ روز غیبت متوالی |
| هر روز ۲۳:۰۰ | یادآوری به کسایی که گزارش ندادن |
| پنجشنبه ۱۸:۰۰ | اطلاع‌رسانی برنامه هفته جدید |
| جمعه ۲۰:۰۰ | ارسال نمودار هفتگی |

---

## 💾 بکاپ خودکار

بکاپ هر روز از PostgreSQL گرفته میشه و به Telegram ارسال میشه.

```bash
# تست دستی
docker exec -it school_bot python3 backup.py

# cron job (هر روز ساعت ۳ صبح)
0 3 * * * docker exec school_bot python3 /app/backup.py >> /var/log/backup.log 2>&1
```

---

## 🌐 Deploy

### دستورات پرکاربرد

```bash
# بالا آوردن همه سرویس‌ها
docker compose up -d

# rebuild و بالا آوردن
docker compose up --build -d

# فقط یه سرویس rebuild
docker compose up --build -d panel

# لاگ‌ها
docker logs school_bot --tail=50
docker logs school_panel --tail=50

# restart
docker compose restart bot
docker compose restart panel

# وضعیت
docker ps
```

### آپدیت کد

```bash
git pull
docker compose up --build -d
```

### SSL تمدید (Let's Encrypt)

```bash
docker compose stop nginx
certbot renew
docker compose start nginx
```

---

## 🔧 عیب‌یابی

| مشکل | راه‌حل |
|------|---------|
| ربات جواب نمیده | `docker compose restart bot` |
| پنل 502 میده | `docker compose restart panel nginx` |
| دانش‌آموز گیر کرده | کاربر باید `/cancel` بزنه |
| بکاپ گرفته نشد | `docker logs school_bot \| grep backup` |

---

## 👨‍💻 توسعه‌دهنده

**پایا حاتمی** — وب‌بوم  
Backend Developer | Django | PostgreSQL | Docker
