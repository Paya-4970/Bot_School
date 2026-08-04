from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters
from telegram.request import HTTPXRequest
from config import BOT_TOKEN, BASE_URL
import database as db
from handlers.auth import build_auth_handler, cancel
from handlers.report import view_admin_reports
from handlers.study import build_study_handler
from handlers.chart import handle_weekly_chart_button
from handlers.student import build_student_handlers
from scheduler import setup_schedulers


def main():
    db.init_db()

    request = HTTPXRequest(
        read_timeout=30,
        write_timeout=30,
        connect_timeout=15,
        pool_timeout=30,
    )
    app = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .base_url(BASE_URL)
        .request(request)
        .build()
    )

    # ConversationHandler ها اول
    app.add_handler(build_auth_handler())
    app.add_handler(build_study_handler())

    # دکمه‌های ساده
    app.add_handler(MessageHandler(filters.Regex("^📊 جواب ابراهیمی$"), view_admin_reports))
    app.add_handler(MessageHandler(filters.Regex("^📈 نمودار هفتگی$"), handle_weekly_chart_button))

    # /cancel به عنوان global command
    app.add_handler(CommandHandler("cancel", cancel))

    for handler in build_student_handlers():
        app.add_handler(handler)

    setup_schedulers(app)

    print("ربات شروع به کار کرد...")
    app.run_polling()


if __name__ == "__main__":
    main()