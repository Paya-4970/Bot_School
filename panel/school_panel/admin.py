from django.contrib import admin
from django.utils.html import format_html
from .models import Student, Subject, StudyLog, AdminReport


# ── فیلتر سفارشی پایه ────────────────────────────────────────

class GradeFilter(admin.SimpleListFilter):
    title         = "پایه"
    parameter_name = "grade"

    def lookups(self, request, model_admin):
        grades = Student.objects.exclude(grade="").exclude(grade=None)\
                        .values_list("grade", flat=True).distinct().order_by("grade")
        return [(g, g) for g in grades]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(grade=self.value())
        return queryset


# ── فیلتر سفارشی گروه‌بندی ───────────────────────────────────

class GroupFilter(admin.SimpleListFilter):
    title          = "گروه‌بندی"
    parameter_name = "group_name"

    def lookups(self, request, model_admin):
        groups = Student.objects.exclude(group_name="").exclude(group_name=None)\
                        .values_list("group_name", flat=True).distinct().order_by("group_name")
        return [(g, g) for g in groups]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(group_name=self.value())
        return queryset


# ── فیلتر وضعیت گزارش امروز ──────────────────────────────────

class ReportedTodayFilter(admin.SimpleListFilter):
    title          = "گزارش امروز"
    parameter_name = "reported_today"

    def lookups(self, request, model_admin):
        return [("yes", "✅ گزارش داده"), ("no", "❌ گزارش نداده")]

    def queryset(self, request, queryset):
        from datetime import date
        today = date.today()
        reported_ids = StudyLog.objects.filter(date=today)\
                               .values_list("student_id", flat=True).distinct()
        if self.value() == "yes":
            return queryset.filter(id__in=reported_ids)
        if self.value() == "no":
            return queryset.exclude(id__in=reported_ids)\
                           .filter(telegram_id__isnull=False)
        return queryset


# ── فیلتر وضعیت گزارش دیروز ──────────────────────────────────

class ReportedYesterdayFilter(admin.SimpleListFilter):
    title          = "گزارش دیروز"
    parameter_name = "reported_yesterday"

    def lookups(self, request, model_admin):
        return [("yes", "✅ گزارش داده"), ("no", "❌ گزارش نداده")]

    def queryset(self, request, queryset):
        from datetime import date, timedelta
        yesterday = date.today() - timedelta(days=1)
        reported_ids = StudyLog.objects.filter(date=yesterday)\
                               .values_list("student_id", flat=True).distinct()
        if self.value() == "yes":
            return queryset.filter(student_id__in=reported_ids)
        if self.value() == "no":
            return queryset.exclude(student_id__in=reported_ids)
        return queryset


# ── فیلتر گروه در StudyLog ───────────────────────────────────

class StudyLogGroupFilter(admin.SimpleListFilter):
    title          = "گروه‌بندی"
    parameter_name = "group_name"

    def lookups(self, request, model_admin):
        groups = Student.objects.exclude(group_name="").exclude(group_name=None)\
                        .values_list("group_name", flat=True).distinct().order_by("group_name")
        return [(g, g) for g in groups]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(student__group_name=self.value())
        return queryset


# ── Inlines ───────────────────────────────────────────────────

class StudyLogInline(admin.TabularInline):
    model           = StudyLog
    extra           = 0
    fields          = ("date", "subject", "minutes")
    readonly_fields = ("date", "subject", "minutes")
    can_delete      = False
    max_num         = 10
    verbose_name_plural = "۱۰ گزارش آخر مطالعه"

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("-date")


class AdminReportInline(admin.TabularInline):
    model           = AdminReport
    extra           = 1
    fields          = ("title", "text", "is_read")
    readonly_fields = ("is_read",)
    verbose_name_plural = "ارسال پیام به دانش‌آموز"


# ── Student ───────────────────────────────────────────────────

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display    = ("full_name", "grade", "group_name", "status",
                       "total_study_this_week", "unread_msgs", "report_count")
    search_fields   = ("full_name", "username", "phone", "grade", "group_name")
    list_filter     = (GradeFilter, GroupFilter, ReportedTodayFilter)
    readonly_fields = ("username", "password", "full_name", "telegram_id", "phone")
    inlines         = [StudyLogInline, AdminReportInline]
    list_per_page   = 30

    def status(self, obj):
        if obj.telegram_id:
            return format_html('<span style="color:green">● فعال</span>')
        return format_html('<span style="color:gray">○ لاگین نکرده</span>')
    status.short_description = "وضعیت"

    def unread_msgs(self, obj):
        count = obj.admin_reports.filter(is_read=False).count()
        if count:
            return format_html('<b style="color:red">{}</b>', count)
        return "—"
    unread_msgs.short_description = "نخوانده"

    def report_count(self, obj):
        return obj.study_logs.count()
    report_count.short_description = "گزارش‌ها"

    def total_study_this_week(self, obj):
        from datetime import date, timedelta
        today    = date.today()
        weekday  = (today.weekday() + 2) % 7
        saturday = today - timedelta(days=weekday)
        week_dates = [(saturday + timedelta(days=i)).isoformat() for i in range(7)]
        total = sum(log.minutes for log in obj.study_logs.filter(date__in=week_dates))
        return f"{total} دقیقه" if total else "—"
    total_study_this_week.short_description = "مطالعه این هفته"


# ── Subject ───────────────────────────────────────────────────

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display  = ("name", "active", "log_count")
    list_editable = ("active",)

    def log_count(self, obj):
        return obj.study_logs.count()
    log_count.short_description = "تعداد گزارش"


# ── AdminReport ───────────────────────────────────────────────

@admin.register(AdminReport)
class AdminReportAdmin(admin.ModelAdmin):
    list_display  = ("student", "title", "is_read", "created_at")
    list_filter   = ("is_read", "created_at")
    list_editable = ("is_read",)
    search_fields = ("student__full_name", "title")


# ── StudyLog ──────────────────────────────────────────────────

@admin.register(StudyLog)
class StudyLogAdmin(admin.ModelAdmin):
    list_display  = ("student", "subject", "minutes", "date", "completion_note")
    list_filter   = ("subject", "date", StudyLogGroupFilter, ReportedYesterdayFilter)
    search_fields = ("student__full_name", "completion_note")

    def has_add_permission(self, request):
        return False