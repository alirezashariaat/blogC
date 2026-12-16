from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings


class Ticket(models.Model):
    class Status(models.TextChoices):
        RESPONDED = ('RP', 'RESPONDED')
        UNRESPONDED = ('URP', 'UNRESPONDED')
        INPROGRESS = ('IP', 'IN_PROGRESS')
    # اضافه شد: فیلد user برای اینکه تیکت کاربر لاگین‌کرده به او متصل شود (قبلاً ticket_obj.user در ویو بی‌اثر بود)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                             blank=True, related_name='tickets', verbose_name='کاربر')
    message = models.TextField(verbose_name='متن تیکت')
    first_name = models.CharField(
        max_length=50, verbose_name='نام', null=True, blank=True)
    last_name = models.CharField(
        max_length=70, verbose_name='نام خانوادگی', null=True, blank=True)
    email = models.EmailField(verbose_name='ایمیل', blank=True, null=True)
    phone = models.CharField(
        max_length=11, verbose_name='تلفن', blank=True, null=True)
    subject = models.CharField(max_length=100, verbose_name='موضوع')
    response = models.TextField(verbose_name='پاسخ', blank=True, null=True)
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

    def save(self, *args, **kwargs):
        # اصلاح شد: قبلاً با وجود پاسخ، وضعیت همیشه به‌اجبار INPROGRESS می‌شد و ادمین نمی‌توانست RESPONDED را انتخاب کند؛
        # حالا فقط اگر وضعیت هنوز «بدون پاسخ» باشد خودکار تغییر می‌کند
        if self.response and self.response.strip() and self.status == self.Status.UNRESPONDED:
            self.status = self.Status.INPROGRESS

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.subject}"

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['subject', 'created_at'])]
        verbose_name = 'تیکت'
        verbose_name_plural = 'تیکت ها'
