from django import forms
from .models import Category, Comment, Post, Account
from django_ckeditor_5.widgets import CKEditor5Widget
from django.contrib.auth.models import User
from django.contrib.auth import password_validation
from bs4 import BeautifulSoup
from django.utils.text import slugify


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['first_name',
                  'last_name',
                  'content',]
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'نام'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'نام خانوادگی'}),
            'content': forms.Textarea(attrs={'rows': 4, 'placeholder': 'دیدگاه شما'}),
        }


class SearchForm(forms.Form):
    query = forms.CharField(
        label='جستجو', max_length=100, widget=forms.TextInput())


class CreatePostForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].required = False
        self.fields['content'].widget.attrs['required'] = False
        self.fields['category'].queryset = Category.verified.all()
        self.fields['category'].empty_label = 'بدون دسته‌بندی'

    def clean_content(self):
        content = self.cleaned_data.get('content', '')

        soup = BeautifulSoup(content or '', 'html.parser')

        # استخراج متن و حذف فاصله‌های نامرئی
        text = soup.get_text(strip=True).replace('\u200b', '').strip()

        # بررسی وجود حداقل یک تصویر دارای آدرس
        has_image = any(
            img['src'].strip()
            for img in soup.find_all('img', src=True)
        )

        if not text and not has_image:
            raise forms.ValidationError(
                'محتوا نمی‌تواند خالی باشد.'
            )

        return content

    class Meta:
        model = Post
        # اصلاح شد: 'category' به فیلدها اضافه شد؛ __init__ فیلد category را تنظیم می‌کرد ولی در fields نبود
        # و صفحه‌های ساخت و ویرایش پست با خطای KeyError: 'category' کرش می‌کردند
        fields = ['title', 'category', 'content',
                  'thumbnail_file',]
        widgets = {'content': CKEditor5Widget(config_name='default')}


class UniqueEmailMixin:
    def clean_email(self):
        email = self.cleaned_data['email']
        others = User.objects.exclude(pk=self.instance.pk)
        if email and others.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'این ایمیل قبلاً در سیستم ثبت شده است.')
        return email


class UserRegForm(UniqueEmailMixin, forms.ModelForm):
    password = forms.CharField(
        label='رمز عبور', max_length=200, widget=forms.PasswordInput
    )
    password2 = forms.CharField(
        label='تکرار رمز عبور', max_length=200, widget=forms.PasswordInput
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']

    def clean_password2(self):
        cd = self.cleaned_data
        if cd.get('password') and cd.get('password2'):
            if cd['password'] != cd['password2']:
                raise forms.ValidationError(
                    'رمزهای عبور وارد شده مطابقت ندارند.')
            # اضافه شد: اعمال قوانین AUTH_PASSWORD_VALIDATORS (طول حداقل، رمزهای رایج، فقط عدد و ...)؛
            # قبلاً هر رمزی حتی "1" پذیرفته می‌شد
            user = User(username=cd.get('username'), email=cd.get('email'),
                        first_name=cd.get('first_name'), last_name=cd.get('last_name'))
            password_validation.validate_password(cd['password'], user)
        return cd.get('password2')

    # حذف شد: تعریف تکراری دوم clean_email (عین همین متد بالاتر تعریف شده بود)


class UserEditForm(UniqueEmailMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class AccountEditForm(forms.ModelForm):
    class Meta:
        model = Account
        fields = ['bio', 'date_of_birth', 'profile_pic', 'job']


class CreateCategoryForm(forms.ModelForm):
    def clean_name(self):
        name = self.cleaned_data['name']
        if not slugify(name, allow_unicode=True):
            raise forms.ValidationError(
                'نام دسته‌بندی نمی‌تواند خالی یا فقط شامل کاراکترهای غیرقابل استفاده باشد.')
        if Category.objects.filter(name__iexact=name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                'دسته‌بندی با این نام قبلاً در سیستم ثبت شده است.')
        return name

    class Meta:
        model = Category
        fields = ['name', 'description',]
