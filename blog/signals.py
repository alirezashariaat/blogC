import logging
from urllib.parse import quote

from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Q
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from .models import Post

logger = logging.getLogger(__name__)


# مسیر فایل را در متن و تصویر شاخص همهٔ پست‌ها، از جمله پیش‌نویس‌ها، بررسی می‌کند.
def is_image_used(path, using='default'):
    references = Q(content__contains=path) | Q(thumbnail_file=path)
    # آدرس فایل‌هایی با نام فارسی یا فاصله ممکن است در متن کدگذاری شده باشد.
    encoded = quote(path)
    if encoded != path:
        references |= Q(content__icontains=encoded)
    return Post.objects.using(using).filter(references).exists()


# بررسی فایل‌ها را تا ثبت نهایی تراکنش عقب می‌اندازد تا در صورت برگشت، فایلی حذف نشود.
def schedule_image_cleanup(thumbnail, images, using, *, post_deleted=False):
    if not thumbnail and not images:
        return

    # قبل از حذف هر فایل، ارجاع‌های باقی‌مانده در همهٔ پست‌ها را بررسی می‌کند.
    def cleanup():
        paths = images | {thumbnail} if thumbnail else images
        for path in paths:
            if is_image_used(path, using):
                continue
            if path == thumbnail:
                storage = Post._meta.get_field('thumbnail_file').storage
            elif post_deleted:
                storage = default_storage
            else:
                # هنگام ویرایش، حذف عکس‌های متن را به دستور cleanup_images می‌سپاریم.
                logger.info('تصویر ادیتور بدون ارجاع در پست‌های ذخیره‌شده: %s', path)
                continue
            try:
                storage.delete(path)
            except OSError:
                logger.exception('حذف فایل تصویر ناموفق بود: %s', path)

    transaction.on_commit(cleanup, using=using, robust=True)


# پس از حذف پست، تصویر شاخص و آدرس‌های یکتای تصاویر داخل متن را برای بررسی می‌فرستد.
@receiver(post_delete, sender=Post)
def check_deleted_post_images(sender, instance, using, **kwargs):
    schedule_image_cleanup(
        instance.thumbnail_file.name, set(instance.get_editor_images()), using,
        post_deleted=True,
    )


# قبل از ویرایش، فقط مقادیر قبلی فیلدهایی را می‌خواند که قرار است ذخیره شوند.
@receiver(pre_save, sender=Post)
def get_old_images(sender, instance, using, update_fields, raw, **kwargs):
    instance._old_image_fields = None
    if raw or instance._state.adding:
        return

    fields = {'content', 'thumbnail_file'}
    if update_fields is not None:
        fields.intersection_update(update_fields)
    if not fields:
        return

    instance._old_image_fields = (
        sender.objects.using(using).only(*fields).filter(pk=instance.pk).first()
    )


# پس از ویرایش، فقط تصویر شاخص جایگزین‌شده و تصاویر حذف‌شده از متن را بررسی می‌کند.
@receiver(post_save, sender=Post)
def check_removed_images(sender, instance, created, raw, using, update_fields, **kwargs):
    old = instance.__dict__.pop('_old_image_fields', None)
    if raw or created or old is None:
        return

    thumbnail = None
    if update_fields is None or 'thumbnail_file' in update_fields:
        if old.thumbnail_file.name != instance.thumbnail_file.name:
            thumbnail = old.thumbnail_file.name

    removed = set()
    if update_fields is None or 'content' in update_fields:
        if old.content != instance.content:
            removed = set(old.get_editor_images()) - set(instance.get_editor_images())

    schedule_image_cleanup(thumbnail, removed, using)
