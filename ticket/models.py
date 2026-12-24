from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone


class Ticket(models.Model):
    class Status(models.TextChoices):
        UNRESPONDED = 'URP', 'در انتظار پاسخ'
        INPROGRESS = 'IP', 'در حال بررسی'
        RESPONDED = 'RP', 'پاسخ داده شده'
        CLOSED = 'CL', 'بسته شده'
    # اضافه شد: فیلد user برای اینکه تیکت کاربر لاگین‌کرده به او متصل شود (قبلاً ticket_obj.user در ویو بی‌اثر بود)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                             blank=True, related_name='tickets', verbose_name='کاربر')
    first_name = models.CharField(
        max_length=50, verbose_name='نام', null=True, blank=True)
    last_name = models.CharField(
        max_length=70, verbose_name='نام خانوادگی', null=True, blank=True)
    email = models.EmailField(verbose_name='ایمیل', blank=True, null=True)
    phone = models.CharField(
        max_length=11, verbose_name='تلفن', blank=True, null=True)
    subject = models.CharField(max_length=100, verbose_name='موضوع')
    status = models.CharField(max_length=3,
                              choices=Status.choices, default=Status.UNRESPONDED, verbose_name='وضعیت')
    created_at = models.DateTimeField(
        auto_now_add=True, verbose_name='تاریخ ایجاد')
    updated_at = models.DateTimeField(
        auto_now=True, verbose_name='تاریخ به روز رسانی')

    def clean(self):
        if not self.email and not self.phone:
            raise ValidationError(
                "لطفا یکی از فیلد های تلفن یا ایمیل را پر کنید")

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.subject}"

    class Meta:
        ordering = ['-updated_at', '-id']
        indexes = [models.Index(fields=['subject', 'created_at'])]
        verbose_name = 'تیکت'
        verbose_name_plural = 'تیکت ها'


class TicketMessage(models.Model):
    class SenderType(models.TextChoices):
        USER = ('USR', 'کاربر')
        SUPPORT = ('SUP', 'پشتیبانی')
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name='messages', verbose_name='تیکت')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                               null=True, blank=True, related_name='ticket_messages', verbose_name='فرستنده')
    sender_type = models.CharField(
        max_length=3, choices=SenderType.choices, default=SenderType.USER, verbose_name='نوع فرستنده')
    message = models.TextField(verbose_name='پیام')
    created_at = models.DateTimeField(
        default=timezone.now, verbose_name='تاریخ ایجاد')

    def __str__(self):
        return f'{self.ticket_id} {self.get_sender_type_display()}'

    class Meta:
        ordering = ['created_at', 'id']
        verbose_name = 'پیام تیکت'
        verbose_name_plural = 'پیام های تیکت'
