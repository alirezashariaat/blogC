"""
URL configuration for weblog project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.conf.urls.static import static
from django.conf import settings
from django.urls import path, include
from django.views.generic import RedirectView


urlpatterns = [
    # اضافه شد: آدرس ریشه سایت (/) قبلاً 404 می‌داد؛ حالا به صفحه اصلی وبلاگ هدایت می‌شود
    path('', RedirectView.as_view(pattern_name='blog:index'), name='home'),
    path('admin/', admin.site.urls),
    path('blog/', include('blog.urls', namespace='blog')),
    path('ticket/', include('ticket.urls', namespace='ticket')),
    path('ckeditor5/', include('django_ckeditor_5.urls'))
]
# اصلاح شد: static برای media قبلاً دو بار اضافه می‌شد (یک بار بدون شرط و یک بار در DEBUG)؛ فقط نسخه DEBUG نگه داشته شد
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
