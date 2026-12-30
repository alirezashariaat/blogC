# blogC

وبلاگ فارسی با Django و PostgreSQL. پروژه امکان ثبت‌نام، مدیریت نوشته‌ها و دسته‌بندی‌ها، جست‌وجو، ثبت دیدگاه و ارسال تیکت پشتیبانی را دارد.

## راه‌اندازی محلی در ویندوز

به Python 3.12 یا بالاتر و یک سرویس PostgreSQL نیاز دارید. در PostgreSQL یک پایگاه داده و یک کاربر با رمز بسازید و کاربر را مالک پایگاه داده کنید. جست‌وجوی نوشته‌ها به افزونهٔ `pg_trgm` نیاز دارد. فرایند مهاجرت آن را فعال می‌کند. اگر کاربر پایگاه داده مجوز لازم را ندارد، مدیر پایگاه داده می‌تواند `CREATE EXTENSION IF NOT EXISTS pg_trgm;` را در همان پایگاه اجرا کند.

در ریشهٔ پروژه با PowerShell اجرا کنید:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item local-settings.example.toml local-settings.toml
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

کلید خروجی را در `DJANGO_SECRET_KEY` و اطلاعات PostgreSQL را در فیلدهای `DB_*` داخل `local-settings.toml` وارد کنید. متغیرهای محیطی هم‌نام اولویت دارند. فایل محلی در `.gitignore` قرار دارد.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

- صفحهٔ وبلاگ در [localhost:8000](http://localhost:8000/)
- پنل مدیریت در [localhost:8000/admin](http://localhost:8000/admin/)
- فرم پشتیبانی در [localhost:8000/ticket](http://localhost:8000/ticket/)

## آزمون‌ها

```powershell
.\.venv\Scripts\python.exe manage.py test
```

کاربر PostgreSQL باید اجازهٔ ساخت پایگاه دادهٔ آزمایشی را داشته باشد.

## ساختار پروژه

- `blog/` شامل نوشته‌ها، حساب‌ها، دیدگاه‌ها و جست‌وجو است.
- `ticket/` فرم پشتیبانی و گفت‌وگوی تیکت‌ها را پیاده‌سازی می‌کند.
- `weblog/` شامل تنظیمات Django و مسیرهای اصلی است.
- `static/` و `templates/` فایل‌های رابط کاربری را نگه می‌دارند.
