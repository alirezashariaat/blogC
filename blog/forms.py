from django import forms
from .models import Category, Comment, Post, Account
from django_ckeditor_5.widgets import CKEditor5Widget
from django.contrib.auth.models import User
from django.contrib.auth import password_validation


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
        self.fields['category'].queryset = Category.objects.all().order_by(
            'name')
        self.fields['category'].empty_label = 'بدون دسته‌بندی'

    def clean_content(self):
        content = self.cleaned_data.get('content', '')
        if not content or not content.strip():
            raise forms.ValidationError('محتوا نمی‌تواند خالی باشد.')
        return content
    image_1 = forms.ImageField(label="تصویر 1 ", required=False)
    image_2 = forms.ImageField(label="تصویر 2 ", required=False)

    class Meta:
        model = Post
        fields = ['title', 'content', 'thumbnail_file', 'image_1', 'image_2']
        widgets = {'content': CKEditor5Widget(config_name='default')}


class UserRegForm(forms.ModelForm):
    password = forms.CharField(
        label='رمز عبور', max_length=200, widget=forms.PasswordInput
    )
    password2 = forms.CharField(
        label='تکرار رمز عبور', max_length=200, widget=forms.PasswordInput
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError(
                'این ایمیل قبلاً در سیستم ثبت شده است.')
        return email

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
# class LoginForm(forms.Form):
#     username = forms.CharField(
#         label='نام کاربری', max_length=100, required=True)
#     password = forms.CharField(
#         label='رمز عبور', widget=forms.PasswordInput, max_length=200, required=True)


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']


class AccountEditForm(forms.ModelForm):
    class Meta:
        model = Account
        fields = ['bio', 'date_of_birth', 'profile_pic', 'job']
