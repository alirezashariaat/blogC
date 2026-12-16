from . import views
from django.urls import path
app_name = "ticket"
urlpatterns = [
    path("", views.ticket, name="ticket"),
    # اضافه شد: آدرس لیست تیکت‌های کاربر که قبلاً ثبت نشده بود
    path("my-tickets/", views.my_tickets, name="my_tickets"),
]
