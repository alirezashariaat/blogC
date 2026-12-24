from django.contrib import admin
from .models import Post, Comment, Account, Category

# Register your models here.
admin.sites.AdminSite.site_header = "پنل مدیریت"


class CommentInline(admin.StackedInline):
    model = Comment
    extra = 0
    readonly_fields = ['first_name', 'last_name',
                       'content', 'created_at', 'updated_at']


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    inlines = [CommentInline]
    list_display = ['title', 'status', 'created_at',
                    'category', 'author', 'view_counts']
    list_filter = ['status', 'created_at', 'category']
    date_hierarchy = 'published_at'
    list_editable = ['status']
    list_display_links = ['created_at', 'title']


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ['user', 'date_of_birth', 'job']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'author', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    list_editable = ['status']

    search_fields = ['name', 'description', 'author__username']

    prepopulated_fields = {'slug': ('name',)}
    ordering = ['-created_at']
