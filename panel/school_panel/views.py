from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Sum, Count, F, Q, Exists, OuterRef
from datetime import date, timedelta
from .models import Student, StudyLog, AdminReport, Subject


def _week_dates(offset=0):
    today    = date.today()
    weekday  = (today.weekday() + 2) % 7
    saturday = today - timedelta(days=weekday) - timedelta(weeks=offset)
    return [(saturday + timedelta(days=i)).isoformat() for i in range(7)]


@staff_member_required
def dashboard(request):
    today       = date.today().isoformat()
    this_week   = _week_dates(0)
    last_week   = _week_dates(1)

    total_students  = Student.objects.count()
    active_students = Student.objects.filter(telegram_id__isnull=False).count()

    reported_today = StudyLog.objects.filter(date=today).values("student").distinct().count()
    missing_today  = active_students - reported_today

    total_this_week = StudyLog.objects.filter(date__in=this_week).aggregate(
        total=Sum("minutes"))["total"] or 0
    total_last_week = StudyLog.objects.filter(date__in=last_week).aggregate(
        total=Sum("minutes"))["total"] or 0

    top_students = (
        StudyLog.objects.filter(date__in=this_week)
        .values("student__full_name")
        .annotate(total=Sum("minutes"))
        .order_by("-total")[:5]
    )
    subject_stats = (
        StudyLog.objects.filter(date__in=this_week)
        .values("subject__name")
        .annotate(total=Sum("minutes"))
        .order_by("-total")
    )
    reported_ids = StudyLog.objects.filter(date=today).values_list("student_id", flat=True)
    missing_list = Student.objects.filter(telegram_id__isnull=False).exclude(id__in=reported_ids)[:10]

    yesterday    = (date.today() - timedelta(days=1)).isoformat()
    reported_ids = StudyLog.objects.filter(date=yesterday).values_list("student_id", flat=True)
    missing_list = Student.objects.filter(
        telegram_id__isnull=False
    ).exclude(id__in=reported_ids)[:10]

    context = {
        "total_students":  total_students,
        "active_students": active_students,
        "reported_today":  reported_today,
        "missing_today":   missing_today,
        "total_this_week": total_this_week,
        "total_last_week": total_last_week,
        "week_diff":       total_this_week - total_last_week,
        "unread_reports":  StudyLog.objects.count(),
        "top_students":    top_students,
        "subject_stats":   subject_stats,
        "missing_list":    missing_list,
        "today":           today,
        "yesterday":       yesterday,
    }
    return render(request, "school_panel/dashboard.html", context)


@staff_member_required
def student_detail(request, student_id):
    student   = get_object_or_404(Student, id=student_id)
    this_week = _week_dates(0)
    last_week = _week_dates(1)

    weekly_logs = (
        StudyLog.objects.filter(student=student, date__in=this_week)
        .values("date").annotate(total=Sum("minutes")).order_by("date")
    )
    subject_logs = (
        StudyLog.objects.filter(student=student, date__in=this_week)
        .values("subject__name").annotate(total=Sum("minutes")).order_by("-total")
    )
    total_this = StudyLog.objects.filter(student=student, date__in=this_week).aggregate(t=Sum("minutes"))["t"] or 0
    total_last = StudyLog.objects.filter(student=student, date__in=last_week).aggregate(t=Sum("minutes"))["t"] or 0
    reports    = student.study_logs.order_by("-date")[:20]
    admin_msgs = student.admin_reports.order_by("-created_at")[:20]

    context = {
        "student":      student,
        "weekly_logs":  weekly_logs,
        "subject_logs": subject_logs,
        "total_this":   total_this,
        "total_last":   total_last,
        "diff":         total_this - total_last,
        "reports":      reports,
        "admin_msgs":   admin_msgs,
        "this_week":    this_week,
    }
    return render(request, "school_panel/student_detail.html", context)


@staff_member_required
def study_log_list(request):
    date_filter = request.GET.get("date", date.today().isoformat())
    study_filter = request.GET.get("study")
    group_filter = request.GET.get("group")
    grade_filter = request.GET.get("grade")

    if study_filter == "missing":
        reported_ids = StudyLog.objects.filter(
            date=date_filter
        ).values_list("student_id", flat=True)

        students = Student.objects.filter(
            telegram_id__isnull=False
        ).exclude(
            id__in=reported_ids
        )

        if group_filter:
            students = students.filter(group_name=group_filter)

        if grade_filter:
            students = students.filter(grade=grade_filter)

        logs = students.values(
            "id",
            "full_name",
            "grade",
            "group_name",
        ).order_by("full_name")

    else:
        logs = StudyLog.objects.filter(date=date_filter)

        if group_filter:
            logs = logs.filter(student__group_name=group_filter)

        if grade_filter:
            logs = logs.filter(student__grade=grade_filter)

        logs = (
            logs.values(
                "student__id",
                "student__full_name",
                "student__grade",
                "student__group_name",
            )
            .annotate(
                total=Sum("minutes"),
                count=Count("subject"),
                has_admin_reports=Exists(
                    AdminReport.objects.filter(
                        student__id= OuterRef("student__id"),
                        created_at__date= date_filter,
                    )
                ),
            )
            .order_by("student__full_name")
        )
    
    grades = Student.objects.exclude(grade="").exclude(grade=None).values_list("grade", flat=True).distinct().order_by("grade")
    groups = Student.objects.exclude(group_name="").exclude(group_name=None).values_list("group_name", flat=True).distinct()


    context = {
        "logs": logs,
        "date_filter": date_filter,
        "study_filter": study_filter,
        "group_filter": group_filter,
        "grade_filter": grade_filter,
        "today": date.today().isoformat(),
        "grades":grades,
        "groups":groups,
    }

    return render(request, "school_panel/study_log_list.html", context)


def _study_log_detail_context(student, date_str, approved=False):
    """context مشترک برای study_log_detail"""
    logs = StudyLog.objects.filter(student=student, date=date_str).select_related("subject")
    completion = logs.exclude(completion_note=None).exclude(completion_note="").first()
    default_msg = f"گزارش مطالعه شما در تاریخ {date_str} دیدم و تاییده. آفرین!همینجوری پر قدرت ادامه بده 💪"
    return {
        "student":         student,
        "logs":            logs,
        "date_str":        date_str,
        "total":           sum(l.minutes for l in logs),
        "completion_note": completion.completion_note if completion else None,
        "approved":        approved,
        "default_msg":     default_msg,
    }


@staff_member_required
def study_log_detail(request, student_id, date_str):
    student = get_object_or_404(Student, id=student_id)
    context = _study_log_detail_context(student, date_str)
    return render(request, "school_panel/study_log_detail.html", context)


@staff_member_required
def approve_study_log(request, student_id, date_str):
    student = get_object_or_404(Student, id=student_id)

    if request.method == "POST":
        default_msg = f"گزارش مطالعه شما در تاریخ {date_str} دیدم و تاییده. آفرین!همینجوری پر قدرت ادامه بده 💪"
        message = request.POST.get("message", "").strip() or default_msg
        AdminReport.objects.create(
            student=student,
            title="✅ گزارش تأیید شد",
            text=message,
        )
        context = _study_log_detail_context(student, date_str, approved=True)
        return render(request, "school_panel/study_log_detail.html", context)

    return redirect("study_log_detail", student_id=student_id, date_str=date_str)