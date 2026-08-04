from django.db import models


class Student(models.Model):
    username    = models.TextField(unique=True)
    password    = models.TextField()
    phone       = models.TextField(null=True, blank=True, unique=True)
    grade       = models.TextField(null=True, blank=True)     
    group_name  = models.TextField(null=True, blank=True)
    full_name   = models.TextField()
    telegram_id = models.IntegerField(null=True, blank=True, unique=True)

    class Meta:
        managed          = False
        db_table         = "students"
        verbose_name     = "دانش‌آموز"
        verbose_name_plural = "دانش‌آموزان"

    def __str__(self):
        return self.full_name


class Subject(models.Model):
    name   = models.TextField(unique=True)
    active = models.BooleanField(default=True)

    class Meta:
        managed          = False
        db_table         = "subjects"
        verbose_name     = "درس"
        verbose_name_plural = "درس‌ها"

    def __str__(self):
        return self.name


class StudyLog(models.Model):
    student         = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="study_logs")
    subject         = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="study_logs")
    minutes         = models.IntegerField()
    date            = models.TextField()
    completion_note = models.TextField(null=True, blank=True)  # ← اضافه شد
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed          = False
        db_table         = "study_logs"
        verbose_name     = "گزارش مطالعه"
        verbose_name_plural = "گزارش‌های مطالعه"

    def __str__(self):
        return f"{self.student} — {self.subject} — {self.date}"



class AdminReport(models.Model):
    student    = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="admin_reports")
    title      = models.TextField()
    text       = models.TextField()
    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed          = False
        db_table         = "admin_reports"
        verbose_name     = "پیام به دانش‌آموز"
        verbose_name_plural = "پیام‌های به دانش‌آموزان"
        ordering         = ["-created_at"]

    def __str__(self):
        return f"به {self.student} — {self.title}"