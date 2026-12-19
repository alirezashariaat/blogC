import re
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.core.files.storage import default_storage
from django.utils import timezone

from blog.signals import is_image_used


class Command(BaseCommand):

    help = 'شناسایی تصاویر بلااستفاده ادیتور'

    def add_arguments(self, parser):
        parser.add_argument('--delete', action='store_true',
                            help='حذف تصاویر بلا استفاده')
        parser.add_argument(
            '--days',
            type=int,
            default=1,
            help='حداقل سن تصاویر برای پاک‌سازی برحسب روز'
        )

    def handle(self, *args, **options):

        folder = 'uploads/editor_images'
        days = options['days']

        if days < 1:
            raise CommandError('تعداد روز باید حداقل یک باشد.')

        cutoff = timezone.now() - timedelta(days=days)

        if not default_storage.exists(folder):
            self.stdout.write('پوشه تصاویر وجود ندارد')
            return

        _, files = default_storage.listdir(folder)

        count = 0

        for filename in files:

            if not re.fullmatch(r'[0-9a-f]{32}\.webp', filename):
                continue

            path = f'{folder}/{filename}'

            modified_time = default_storage.get_modified_time(path)

            if modified_time > cutoff:
                continue

            if not is_image_used(path):
                if options['delete']:
                    default_storage.delete(path)
                    self.stdout.write(self.style.WARNING(f'حذف شد:{path}'))
                else:
                    self.stdout.write(path)
                count += 1

        if options['delete']:
            message = f'{count} تصویر حذف شد.'
        else:
            message = f'{count} تصویر بلااستفاده پیدا شد.'

        self.stdout.write(self.style.SUCCESS(message))
