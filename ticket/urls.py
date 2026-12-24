from . import views
from django.urls import path
app_name = "ticket"
urlpatterns = [
    path("", views.ticket, name="ticket"),
    # اضافه شد: آدرس لیست تیکت‌های کاربر که قبلاً ثبت نشده بود
    path("my-tickets/", views.my_tickets, name="my_tickets"),
    path('<int:pk>/', views.ticket_detail, name='ticket_detail'),
    path('<int:pk>/close/', views.close_ticket, name='close_ticket'),
    path('support/', views.support_tickets, name='support_tickets'),

]
