from django.utils import timezone
from datetime import date
from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.text import slugify
import os
from django_resized import ResizedImageField
from django_ckeditor_5.fields import CKEditor5Field
import nh3
import uuid
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.files.storage import default_storage
import re


def image_upload_path(instance, filename):
    today = date.today().strftime('%Y/%m/%d')
    extension = os.path.splitext(filename)[1].lower()
    # اصلاح شد: عکس‌هایی که از داخل CKEditor آپلود می‌شوند هنوز post ندارند و instance.post.title خطا می‌داد؛
    # در این حالت از پوشه editor و نام فایل اصلی استفاده می‌شود
    if instance.post is None:
        name_slug = slugify(os.path.splitext(filename)[
                            0], allow_unicode=True) or 'image'
        return f"post_images/{today}/editor/{name_slug}-{uuid.uuid4().hex[:8]}{extension}"
    post_title = instance.post.title
    filename_slug = slugify(post_title, allow_unicode=True)
    return f"post_images/{today}/{filename_slug}-{uuid.uuid4().hex[:8]}{extension}"


def image_upload_thumbnail_path(instance, filename):
    today = date.today().strftime('%Y/%m/%d')
    post_title = instance.title
    filename_slug = slugify(post_title, allow_unicode=True)
    extension = os.path.splitext(filename)[1].lower()
    return f"post_images/{today}/thumbnail/{filename_slug}{extension}"


class AcceptedPost(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status=Post.Status.ACCEPTED)


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True,
                            verbose_name="نام دسته بندی")
    slug = models.SlugField(max_length=150, unique=True,
                            allow_unicode=True, verbose_name="اسلاگ")
    description = models.TextField(
        blank=True, null=True, verbose_name="توضیحات دسته بندی")
    created_at = models.DateTimeField(
        auto_now_add=True, verbose_name="تاریخ ایجاد")

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('blog:post_list_by_category', args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name, allow_unicode=True)
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['name']
        verbose_name = 'دسته بندی'
        verbose_name_plural = 'دسته بندی ها'


class Post(models.Model):
    """
    This class manages the fields of post DB
    """

    class Status(models.TextChoices):
        """
        This class manages the situation(status) of post
        """
        DRAFT = 'DF', 'پیش نویس'
        REJECTED = 'RJ', 'رد شده'
        ACCEPTED = 'ACC', 'تایید شده'

    # Post context
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True,
                                 blank=True, related_name='posts', verbose_name='دسته بندی')
    title = models.CharField(max_length=150, verbose_name='عنوان')
    content = CKEditor5Field('محتوا', config_name='default')
    slug = models.SlugField(max_length=200, unique=True,
                            blank=True, verbose_name='اسلاگ', allow_unicode=True)
    status = models.CharField(max_length=3, choices=Status.choices,
                              default=Status.DRAFT, verbose_name='وضعیت انتشار')
    reading_time = models.PositiveIntegerField(
        default=5, verbose_name='زمان مطالعه')
    # Date related
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='posts')
    thumbnail_file = ResizedImageField(
        upload_to=image_upload_thumbnail_path, verbose_name='تصویر تامنیل', size=[300, 400], quality=80, blank=True, null=True, keep_meta=False)
    objects = models.Manager()
    accepted = AcceptedPost()
    view_counts = models.PositiveIntegerField(
        default=0, verbose_name='تعداد بازدید')

    def get_editor_images(self):
        soup = BeautifulSoup(self.content or '', 'html.parser')
        images = soup.find_all('img', src=True)
        paths = []
        for image in images:
            src = image['src']
            if src.startswith(settings.MEDIA_URL):
                path = src.removeprefix(settings.MEDIA_URL)
                if re.fullmatch(r'uploads/editor_images/[0-9a-f]{32}\.webp', path):
                    paths.append(path)

        return paths

    def get_first_image(self):
        images = self.get_editor_images()
        return images[0] if images else None

    def save(self, *args, **kwargs):
        # اصلاح شد: قبلاً دو پست با عنوان یکسان اسلاگ یکسان می‌گرفتند و چون slug یکتاست خطای IntegrityError رخ می‌داد؛
        # حالا مثل Category در صورت تکراری بودن یک شماره به انتهای اسلاگ اضافه می‌شود
        if not self.slug:
            base_slug = slugify(self.title, allow_unicode=True) or 'post'
            slug = base_slug
            counter = 1
            while Post.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        if self.status == Post.Status.ACCEPTED and not self.published_at:
            self.published_at = timezone.now()
        # اصلاح شد: وقتی پست از حالت تایید شده خارج می‌شود (مثلاً بعد از ویرایش پیش‌نویس می‌شود) تاریخ انتشار قبلی پاک می‌شود
        elif self.status != Post.Status.ACCEPTED:
            self.published_at = None
        ALLOWED_TAGS = {
            'p', 'br', 'strong', 'b', 'em', 'i', 'u', 's', 'a', 'ul', 'ol', 'li',
            'blockquote', 'h2', 'h3', 'h4', 'img', 'figure', 'figcaption',
            'table', 'thead', 'tbody', 'tr', 'th', 'td', 'pre', 'code', 'span',
        }
        ALLOWED_ATTRIBUTES = {
            'a': {'href', 'title'},
            'img': {'src', 'alt', 'width', 'height'},
            'figure': {'class'},
            'span': {'class'},
            'p': {'style'},
            'td': {'colspan', 'rowspan'},
            'th': {'colspan', 'rowspan'},
            'code': {'class'},
            'pre': {'class'},
        }
        # اصلاح شد (امنیتی - XSS): لیست تگ‌های مجاز تعریف شده بود ولی هیچ‌وقت استفاده نمی‌شد و محتوا با |safe نمایش داده می‌شد؛
        # حالا محتوا قبل از ذخیره با nh3 پاک‌سازی می‌شود و تگ‌هایی مثل <script> و ویژگی‌هایی مثل onerror حذف می‌شوند
        if self.content:
            self.content = nh3.clean(
                self.content, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRIBUTES)
        if not self.thumbnail_file and self.content:
            path = self.get_first_image()
            if path and default_storage.exists(path):
                with default_storage.open(path, 'rb') as image:
                    self.thumbnail_file.save(
                        os.path.basename(path), image, save=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title}"

    def get_absolute_url(self):
        return reverse("blog:post_detail", args=[self.slug])

    class Meta:
        ordering = ['-published_at']
        indexes = [models.Index(fields=['title', 'published_at'])]
        verbose_name = 'پست'
        verbose_name_plural = 'پست ها'


class Comment(models.Model):
    first_name = models.CharField(max_length=50, verbose_name='نام')
    last_name = models.CharField(max_length=70, verbose_name=' نام خانوادگی')
    content = models.TextField(verbose_name='محتوا')
    post = models.ForeignKey(
        Post, on_delete=models.CASCADE, related_name='comments', verbose_name='پست')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    active = models.BooleanField(
        default=False, verbose_name='نمایش / عدم نمایش')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'دیدگاه'
        verbose_name_plural = 'دیدگاه ها'
        indexes = [models.Index(fields=['first_name', 'created_at'])]


# class Image(models.Model):
#     image_file = ResizedImageField(
#         upload_to=image_upload_path, verbose_name='تصویر پست', size=[1200, 900], quality=80, blank=True, null=True)

#     title = models.CharField(
#         max_length=150, verbose_name='عنوان', blank=True)
#     post = models.ForeignKey(
#         Post, on_delete=models.CASCADE, related_name='images', verbose_name='پست', null=True, blank=True)
#     description = models.TextField(
#         verbose_name='توضیحات', blank=True, null=True)
#     created_at = models.DateTimeField(
#         auto_now_add=True, verbose_name='تاریخ ایجاد')
#     uploaded_by = models.ForeignKey(
#         User, on_delete=models.CASCADE, null=True, blank=True, related_name='uploaded_images')

#     def save(self, *args, **kwargs):
#         super().save(*args, **kwargs)
#         # اصلاح شد: قبلاً تامنیل پست به همان فایل عکس اشاره می‌کرد و با حذف عکس (سیگنال pre_delete) تامنیل پست خراب می‌شد؛
#         # حالا یک کپی مستقل از فایل برای تامنیل ساخته می‌شود (که در اندازه تامنیل هم resize می‌شود)
#         if self.post and not self.post.thumbnail_file and self.image_file:
#             with self.image_file.open('rb') as f:
#                 self.post.thumbnail_file.save(
#                     os.path.basename(self.image_file.name), ContentFile(f.read()), save=False)
#             self.post.save(update_fields=['thumbnail_file'])

#     # def delete(self, *args, **kwargs):
#     #     if self.image_file:
#     #         self.image_file.delete(save=False)
#     #         super().delete(*args, **kwargs)

#     def __str__(self):
#         return f"{self.title}"

#     class Meta:
#         verbose_name = 'تصویر'
#         verbose_name_plural = 'تصاویر'


class Account(models.Model):
    user = models.OneToOneField(
        User, related_name='account', on_delete=models.CASCADE)
    bio = models.TextField(null=True, blank=True, verbose_name="بایو")
    date_of_birth = models.DateField(
        null=True, blank=True, verbose_name="تاریخ تولد")
    profile_pic = models.ImageField(upload_to='account/', height_field=None,
                                    width_field=None, max_length=None, null=True, blank=True, verbose_name='عکس پروفایل')
    job = models.CharField(max_length=100, null=True,
                           blank=True, verbose_name="شغل")

    def __str__(self):
        return self.user.username

    class Meta:
        verbose_name = 'حساب کاربری'
        verbose_name_plural = 'حسابهای کاربری'


# برای resize کردن دو روش میتوان استفاده کرد:
# 1. Rewrite کردن method save به صورت زیر
    # def save(self, *args, **kwargs):
    #     super().save(*args, **kwargs)

    #     if self.image_file:
    #         with ImagePackage.open(self.image_file.path) as img:
    #             img.thumbnail((800, 600))
    #             img.save(self.image_file.path)
# 2. استفاده ار package django_resize
# from django_resized import ResizedImageField
#  image = ResizedImageField(
#         size=[1200, 900],
#         quality=80,
#         upload_to='posts/',
#         blank=True,
#         null=True,
#     )
