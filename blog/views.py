# from multiprocessing import context
# from django.core.paginator import Paginator
#
# from .models import Post
#
#
# def post_list(request):
#     posts = Post.accepted.all()
#     paginator = Paginator(posts, 2)
#     page_number = request.GET.get('page', 1)
#     posts = paginator.page(page_number)
#
#     return render(request, 'blog/post_list.html', {'posts': posts})
#
#


# from django.core.paginator import Paginator

# from django.shortcuts import render
# from django.template import context
# views
# اصلاح شد: ایمپورت‌های تکراری (require_POST و query) و بی‌استفاده (DetailView، SearchQuery، HttpResponse، authenticate و ...) حذف شدند
from django.core.paginator import Paginator
from django.db.models import Count, Q, F, Func, Value, TextField
from django.db.models.functions import Greatest

from .models import Category, Post, Account
from django.views.generic import ListView
from django.views.decorators.http import require_POST
from django.shortcuts import redirect, render, get_object_or_404
from .forms import CommentForm, CreatePostForm, UserRegForm, UserEditForm, AccountEditForm
from django.contrib.postgres.search import TrigramSimilarity
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import logout
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy
from django.contrib import messages
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from PIL import Image as PILImage
from io import BytesIO
from uuid import uuid4
ALLOWED_TYPES = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}
MAX_SIZE = 5 * 1024 * 1024  # ۵ مگابایت


def index(request):
    return render(request, 'blog/index.html')


class PostListView(ListView):
    paginate_by = 5
    template_name = 'blog/post_list.html'
    context_object_name = 'posts'

    def get_queryset(self):

        queryset = Post.accepted.select_related(
            'author', 'category')
        category_slug = self.kwargs.get('category_slug')
        if category_slug:
            self.category = get_object_or_404(Category, slug=category_slug)
            queryset = queryset.filter(category=self.category)
        else:
            self.category = None
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context


def post_detail(request, slug):
    post = get_object_or_404(Post.accepted.select_related(
        'author', 'category'), slug=slug)
    # اصلاح شد: قبلاً با هر رفرش صفحه تعداد بازدید زیاد می‌شد؛ حالا هر پست در هر session فقط یک بار شمرده می‌شود
    viewed_posts = request.session.get('viewed_posts', [])
    if post.pk not in viewed_posts:
        Post.objects.filter(pk=post.pk).update(
            view_counts=F('view_counts') + 1)
        post.view_counts += 1  # Update the view count in the instance
        viewed_posts.append(post.pk)
        request.session['viewed_posts'] = viewed_posts
    form = CommentForm()
    comments = post.comments.filter(active=True)
    context = {'post': post, 'form': form, 'comments': comments}
    return render(request, 'blog/post-detail.html', context)
# class PostDetailView(DetailView):
#     model = Post
#     template_name = 'blog/post-detail.html'
#     context_object_name = 'post'

#     def get_queryset(self):
#         return Post.accepted.all()


def post_comment(request, slug):
    """
    Handles the creation of comments for a specific post.
    Args:
        request: The HTTP request object.
        slug: The slug of the post for which the comment is being created.
    Returns:
        Renders the comment form template with the form and post context.
    """
    # تمام فرم های دارای foreign key به این صورت میباشد
    post = get_object_or_404(Post, status=Post.Status.ACCEPTED, slug=slug)
    # post = Post.accepted.get(slug=slug) این خط میتواند جایگزین خط بالا باشد
    if request.method == 'POST':

        form = CommentForm(data=request.POST)
        if form.is_valid():
            # commit زمانی استفاده میشود که فرم در دیتابیس ساخته شود اما سیو نه
            comment = form.save(commit=False)
            comment.post = post
            comment.save()
            # اضافه شد: دیدگاه با active=False ذخیره می‌شود و نمایش داده نمی‌شود؛ قبلاً کاربر هیچ پیامی نمی‌دید و فکر می‌کرد ثبت نشده
            messages.success(
                request, 'دیدگاه شما ثبت شد و پس از تایید مدیر نمایش داده می‌شود.')
            return redirect('blog:post_detail', slug=post.slug)
    else:
        form = CommentForm()
    comments = post.comments.filter(active=True)
    context = {'post': post, 'form': form, 'comments': comments}
    return render(request, 'blog/post-detail.html', context)


# def post_search(request):
#     query = request.GET.get('q').strip()
#     if not query:
#         return render(request, 'post_search.html', {'posts': [], 'q': query})

#     search_query = SearchQuery(query, config='english', search_type='plain')
#     # config='english' برای جستجو در زبان انگلیسی استفاده میشود

#     vector = SearchVector('title', weight='A') + \
#         SearchVector('content', weight='B')

    # posts = Post.accepted.annotate(search=vector, rank=SearchRank(
    #     vector, search_query)).filter(search=search_query).order_by('-rank')
    # context = {'posts': posts, 'q': query}
    # return render(request, 'blog/post_search.html', context)
#################################################################


def post_search(request):
    search_text = request.GET.get('q', '').strip()

    posts = Post.accepted.none()

    if search_text:
        # اصلاح شد: قبلاً جستجو روی HTML خام انجام می‌شد و کلماتی مثل strong یا class همه پست‌ها را برمی‌گرداند؛
        # حالا با REGEXP_REPLACE در PostgreSQL تگ‌های HTML حذف و فقط روی متن ساده جستجو می‌شود
        plain_content = Func(
            F('content'), Value('<[^>]+>'), Value(' '), Value('g'),
            function='REGEXP_REPLACE', output_field=TextField())
        posts = (
            Post.accepted.select_related('author', 'category')
            .annotate(plain_content=plain_content)
            .annotate(
                title_similarity=TrigramSimilarity(
                    'title', search_text
                ),
                content_similarity=TrigramSimilarity(
                    'plain_content', search_text
                ),

                category_name_similarity=TrigramSimilarity(
                    'category__name', search_text
                )
            )
            .annotate(
                similarity=Greatest(
                    F('title_similarity'),
                    F('content_similarity'),
                    F('category_name_similarity'),
                )
            )
            .filter(
                Q(title__icontains=search_text) |
                Q(plain_content__icontains=search_text) |
                Q(similarity__gt=0.05) |
                Q(category__name__icontains=search_text)
            )
            .order_by('-similarity', '-pk')
        )

    page = Paginator(posts, 10).get_page(request.GET.get('page'))
    return render(
        request,
        'blog/post_search.html',
        {
            'posts': page.object_list,
            'page_obj': page,
            'q': search_text,
        }
    )


@login_required
def profile(request):
    user = request.user
    posts = Post.objects.filter(author=user)
    status = Post.Status
    context = {'user': user, 'posts': posts, 'status': status}
    return render(request, 'blog/profile.html', context)


@login_required
def create_post(request):
    if request.method == 'POST':
        # زمانی که فرم شامل فایل باشد از "request.FILES" استفاده میکنیم
        form = CreatePostForm(request.POST, request.FILES)
        if form.is_valid():
            # commit false بخاطر وجود فارن کی میباشد
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            # حذف شد: بلوک ست کردن دوباره thumbnail_file و save دوم؛ چون thumbnail_file جزو فیلدهای فرم است و
            # form.save(commit=False) + post.save() خودش آن را ذخیره می‌کند
            # اضافه شد: پیام موفقیت (با نمایش messages در base.html)
            messages.success(
                request, 'پست شما ثبت شد و پس از تایید مدیر منتشر می‌شود.')
            return redirect('blog:profile')
    else:
        form = CreatePostForm()
    # اضافه شد: is_edit برای اینکه تمپلیت مشترک بداند در حالت ساخت است یا ویرایش
    return render(request, 'blog/forms/create_post.html', {'form': form, 'is_edit': False})


@login_required
def delete_post(request, slug):
    post = get_object_or_404(Post, slug=slug, author=request.user)
    if request.method == 'POST':
        post.delete()
        # اضافه شد: پیام موفقیت حذف
        messages.success(request, 'پست حذف شد.')
        return redirect('blog:profile')
    # اصلاح شد: قبلاً برای درخواست GET چیزی return نمی‌شد و خطا رخ می‌داد؛ حالا صفحه تایید حذف نمایش داده می‌شود
    return render(request, 'blog/forms/delete_post.html', {'post': post})


@login_required
def edit_post(request, slug):
    post = get_object_or_404(Post, slug=slug, author=request.user)
    if request.method == 'POST':
        form = CreatePostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            post = form.save(commit=False)
            post.status = Post.Status.DRAFT  # Set the status to DRAFT when editing
            # post.author = request.user

            post.save()
            # حذف شد: بلوک ست کردن دوباره thumbnail_file و save دوم؛ چون thumbnail_file جزو فیلدهای فرم است و
            # form.save(commit=False) + post.save() خودش آن را ذخیره می‌کند
            # اضافه شد: پیام موفقیت؛ یادآوری اینکه پست ویرایش‌شده دوباره پیش‌نویس می‌شود
            messages.success(
                request, 'تغییرات ذخیره شد. پست شما تا تایید دوباره مدیر به حالت پیش‌نویس رفت.')
            return redirect('blog:profile')
    else:
        form = CreatePostForm(instance=post)
    # اصلاح شد: قبلاً صفحه ویرایش هم عنوان «ایجاد پست جدید» داشت؛ حالا با is_edit=True عنوان و دکمه مخصوص ویرایش نمایش داده می‌شود
    return render(request, 'blog/forms/create_post.html', {'form': form, 'is_edit': True, 'post': post})


@login_required
@require_POST
def editor_image_upload(request):
    # حذف شد: بررسی تکراری is_authenticated؛ دکوریتور login_required همین کار را انجام می‌دهد
    # (مشکل اصلی آپلود که خطای instance.post.title بود در models.py/image_upload_path اصلاح شد)
    file = request.FILES.get('upload')
    if not file:
        return JsonResponse({'error': {'message': 'فایلی ارسال نشد.'}}, status=400)
    if file.content_type not in ALLOWED_TYPES:
        return JsonResponse({'error': {'message': 'فرمت عکس مجاز نیست.'}}, status=400)
    if file.size > MAX_SIZE:
        return JsonResponse({'error': {'message': 'حجم عکس بیشتر از ۵ مگابایت است.'}}, status=400)
    try:
        with PILImage.open(file) as img:
            img.thumbnail((1200, 900))
            buffer = BytesIO()
            img.save(buffer, format='WEBP', quality=85)
            file_name = f'uploads/editor_images/{uuid4().hex}.webp'
            path = default_storage.save(
                file_name, ContentFile(buffer.getvalue()))
    except (OSError, ValueError):
        return JsonResponse({'error': {'message': 'فایل عکس معتبر نیست.'}}, status=400)
    return JsonResponse({'url': default_storage.url(path)})

    # try:
    #     image = Image.objects.create(image_file=file, uploaded_by=request.user)
    # except Exception:
    #     return JsonResponse({'error': {'message': 'فایل عکس معتبر نیست.'}}, status=400)

    # return JsonResponse({'url': image.image_file.url})


def view_other_profile(request, username):
    user = get_object_or_404(User, username=username)
    posts = Post.accepted.filter(author=user).annotate(comments_count=Count(
        'comments', filter=Q(comments__active=True), distinct=True)).order_by('-created_at')

    # اصلاح شد: کلید context از 'user' به 'profile_user' تغییر کرد؛ 'user' متغیر کاربر لاگین‌کرده را در تمپلیت می‌پوشاند
    # و تمپلیت هم برای عنوان صفحه از profile_user استفاده می‌کرد که قبلاً ارسال نمی‌شد
    context = {'profile_user': user, 'posts': posts}
    return render(request, 'blog/other_profile.html', context)


class CustomPasswordChange(PasswordChangeView):
    def form_valid(self, form):
        response = super().form_valid(form)
        logout(self.request)
        # اصلاح شد: قبلاً بعد از logout به password_change_done می‌رفت که لاگین لازم دارد، پس کاربر بدون هیچ پیامی
        # به صفحه ورود پرت می‌شد؛ حالا پیام نمایش داده می‌شود و مستقیم به صفحه ورود می‌رود (success_url در urls.py دیگر override نمی‌شود)
        messages.success(
            self.request, 'رمز عبور شما تغییر کرد. لطفاً با رمز جدید دوباره وارد شوید.')
        return response
    # اصلاح شد: نام 'blog:login' وجود نداشت؛ نام درست مسیر ورود 'blog:user_login' است
    success_url = reverse_lazy('blog:user_login')


def register(request):
    if request.method == 'POST':
        form = UserRegForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            Account.objects.create(user=user)
            return render(request, 'registration/register_done.html', {'user': user})
    else:
        form = UserRegForm()
    # اصلاح شد: این return قبلاً داخل else بود و اگر فرم POST نامعتبر بود ویو None برمی‌گرداند و خطا می‌داد؛
    # حالا فرم همراه با خطاهایش دوباره نمایش داده می‌شود
    return render(request, 'registration/register.html', {'form': form})


@login_required
def edit_account(request):
    # اصلاح شد: کاربرانی که Account نداشتند (مثلاً superuser) خطای RelatedObjectDoesNotExist می‌گرفتند؛ حالا در صورت نبود ساخته می‌شود
    account, _ = Account.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=request.user)
        acc_form = AccountEditForm(
            request.POST, instance=account, files=request.FILES)
        if user_form.is_valid() and acc_form.is_valid():
            user_form.save()
            acc_form.save()
            # اضافه شد: پیام موفقیت
            messages.success(request, 'اطلاعات حساب شما به‌روز شد.')
            # اصلاح شد: بعد از ذخیره موفق redirect انجام می‌شود تا با رفرش صفحه فرم دوباره ارسال نشود
            return redirect('blog:profile')
    else:
        user_form = UserEditForm(instance=request.user)
        # اصلاح شد: در حالت GET نیازی به ارسال files نیست
        acc_form = AccountEditForm(instance=account)
    context = {'account_form': acc_form, 'user_form': user_form}
    return render(request, 'registration/edit_account.html', context)
# def user_login(request):
#     if request.user.is_authenticated:
#         return redirect('blog:profile')
#     if request.method == 'POST':
#         form = LoginForm(request.POST)
#         if form.is_valid():
#             cd = form.cleaned_data
#             user = authenticate(
#                 request, username=cd['username'], password=cd['password'])
#             if user is not None:
#                 if user.is_active:
#                     login(request, user)
#                     return redirect('blog:profile')
#                 else:
#                     return HttpResponse('حساب کاربری شما غیر فعال است.')
#             else:
#                 return HttpResponse('حساب کاربری نامعتبر است.')
#     else:
#         form = LoginForm()
#         return render(request, 'blog/forms/login.html', {'form': form})

    ########################################
    # def create_post(request):
    #     if request.method == 'POST':
    #         # زمانی که فرم شامل فایل باشد از "request.FILES" استفاده میکنیم
    #         form = CreatePostForm(request.POST, request.FILES)
    #         if form.is_valid():
    #             # commit false بخاطر وجود فارن کی میباشد
    #             post = form.save(commit=False)
    #             post.author = request.user
    #             post.images.add(form.cleaned_data['image_1'])
    #             post.images.add(form.cleaned_data['image_2'])
    #             post.save()
    #             return redirect('blog:profile')
    #     else:
    #         form = CreatePostForm()
    #     return render(request, 'blog/forms/create_post.html', {'form': form})
    #################################################################
    # کد view

    # def post_search(request):
    #     search_text = request.GET.get('q', '').strip()

    #     posts = Post.accepted.none()

    #     if search_text:
    #         posts = Post.accepted.filter(
    #             Q(title__icontains=search_text) |
    #             Q(content__icontains=search_text) |
    #             Q(images__description__icontains=search_text)
    #         ).distinct()

    #     return render(
    #         request,
    #         'blog/post_search.html',
    #         {'posts': posts, 'q': search_text}
    # )
    # trigram search
    # res_1 = Post.accepted.annotate(similarity=TrigramSimilarity(
    #     'title', search_text)).filter(similarity__gt=0.1).order_by('-similarity')
    # res_2 = Post.accepted.annotate(similarity=TrigramSimilarity(
    #     'content', search_text)).filter(similarity__gt=0.1).order_by('-similarity')
    # posts = res_1 | res_2
    # context = {'posts': posts, 'q': search_text}
    # return render(request, 'blog/post_search.html', context)

    # انواع مختلف جستجو در django
    # 1. جستجو با استفاده از Q
    # posts = Post.accepted.filter(
    #     # دز صورت استفاده از Q باید از | برای or و & برای and استفاده شود همچنین میتوان از ~ برای not استفاده کرد
    #     Q(title__search=query) | Q(content__search=query))
    # posts = Post.accepted.annotate(search=SearchVector(title__search=query))
    # weight A برای title و weight B برای content میباشد
    # 2. جستجو با استفاده از SearchVector و SearchQuery

    #     vector = SearchVector('title', weight='A') + \
    #         SearchVector('content', weight='B')

    #     posts = Post.accepted.annotate(search=vector, rank=SearchRank(
    #         vector, search_query)).filter(search=search_query).order_by('-rank')
    # 3. سرچ ساده
    # posts = Post.accepted.filter(
    #     # distinct() برای جلوگیری از تکراری شدن پست ها در صورت وجود در title و content استفاده میشود
    #     title__icontains=query, content__icontains=query).distinct()
    # reuslt_1 = Post.accepted.filter(title__icontains=query)
    # reuslt_2 = Post.accepted.filter(content__icontains=query)
    # title__icontains کیس insensitive و title__contains کیس sensitive میباشد
    # posts = reuslt_1.union(reuslt_2)
    # posts = Post.accepted.annotate(search=vector).filter(
    #     search=query).annotate(search=vector)
