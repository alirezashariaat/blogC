from django import template
from ..models import Post, Comment
from django.db.models import Count
from django.db.models import Q
register = template.Library()


@register.simple_tag
def total_post():
    return Post.accepted.count()


@register.simple_tag
def total_comment():
    return Comment.objects.filter(active=True).count()


@register.simple_tag
def last_post_date():
    post = Post.accepted.order_by('-published_at').first()
    return post.published_at if post else None


# inclusion tag برای نمایش آخرین پست ها در قالب های دیگر استفاده می شود
@register.inclusion_tag('partials/last_posts.html')
# می توان با استفاده از id یا slug پست را از لیست حذف کرد
# بهبود ظاهر: پارامتر plain برای نمایش بدون کارت و عنوان، وقتی داخل بخشی قرار می‌گیرد که خودش عنوان دارد (جلوگیری از عنوان تکراری و کارت تودرتو)
def latest_posts(count=3, exclude_slug=None, plain=False):
    # استفاده از id سریع تر از slug میباشد اما slug برای انسان قابل فهم تر است
    last_posts = Post.accepted.only(
        'title', 'slug').order_by('-published_at', '-pk')
    if exclude_slug:
        last_posts = last_posts.exclude(slug=exclude_slug)
    last_posts = last_posts[:count]
    return {'last_posts': last_posts, 'plain': plain}


@register.simple_tag
def most_popular_posts():
    popular_posts = Post.accepted.only('title', 'slug').annotate(
        num_comments=Count('comments', filter=Q(comments__active=True))).order_by('-num_comments', '-published_at', '-pk')[:3]
    return popular_posts


@register.simple_tag
def page_numbers(page):
    return page.paginator.get_elided_page_range(page.number, on_each_side=1, on_ends=1)


@register.simple_tag
def home_posts():
    return Post.accepted.select_related('author', 'category').order_by(
        '-published_at', '-pk'
    )[:5]


@register.simple_tag
def most_viewed_posts(count=3):
    return (Post.accepted.filter(view_counts__gt=0).only('title', 'slug', 'view_counts').order_by('-view_counts', 'pk')[:count])
