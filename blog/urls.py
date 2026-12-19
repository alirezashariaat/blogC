# urls blog
from django.conf.urls.static import static
from django.conf import settings
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView
from . import views
from django.contrib.auth import views as auth_views
app_name = 'blog'
urlpatterns = [
    path('', views.index, name='index'),
    # اضافه شد: صفحه «درباره ما» که در منو لینک داشت ولی وجود نداشت
    path('about/', TemplateView.as_view(template_name='blog/about.html'), name='about'),
    path("posts/<str:slug>/", views.post_detail, name="post_detail"),
    path("posts/", views.PostListView.as_view(), name='post_list'),
    path("posts/<str:slug>/comment", views.post_comment, name='post_comment'),
    path("posts/category/<str:category_slug>/",
         views.PostListView.as_view(), name='post_list_by_category'),
    path("search/", views.post_search, name='post_search'),
    # path('login/', views.user_login, name='user_login'),
    path('login/',  auth_views.LoginView.as_view(template_name='registration/login.html'),
         name='user_login'),
    path('logout/',  auth_views.LogoutView.as_view(), name='user_logout'),

    path("profile/", views.profile, name='profile'),
    path("profile/create_post/", views.create_post, name='create_post'),
    path("profile/delete_post/<str:slug>/",
         views.delete_post, name='delete_post'),
    path("profile/edit_post/<str:slug>/", views.edit_post, name='edit_post'),
    path('editor/upload/', views.editor_image_upload, name='editor_image_upload'),
    path('profile/<str:username>/', views.view_other_profile, name='other_profile'),
    # اصلاح شد: success_url=password_change_done حذف شد؛ آن صفحه لاگین لازم دارد ولی کاربر بعد از تغییر رمز logout می‌شود و هیچ‌وقت آن را نمی‌دید.
    # حالا success_url خود کلاس (صفحه ورود) همراه با پیام استفاده می‌شود
    path('password-change/', views.CustomPasswordChange.as_view(template_name='registration/password_change.html'),
         name='password_change'),
    path('password-change/done/', auth_views.PasswordChangeDoneView.as_view(template_name='registration/password_change_done.html'),
         name='password_change_done'),
    # اصلاح شد: نسخه متنی ایمیل بازیابی رمز قبلاً از همان فایل HTML ساخته می‌شد و تگ‌های خام داشت؛ حالا فایل جدای .txt دارد
    path('password-reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html', email_template_name='registration/password_reset_email.txt', html_email_template_name='registration/password_reset_email.html', success_url=reverse_lazy('blog:password_reset_done')),
         name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'),
         name='password_reset_done'),
    path('password-reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html', success_url=reverse_lazy('blog:password_reset_complete')),
         name='password_reset_confirm'),
    path('password-reset/complete/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'),
         name='password_reset_complete'),
    path('register/', views.register, name='register'),
    path('profile_edit/', views.edit_account, name='edit_account'),



    # path("posts/",views.post_list,name='post_list'),
    # path("posts/<str:slug>/", views.PostDetailView.as_view(), name="post_detail"),
]
