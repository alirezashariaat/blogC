from django import forms
from .models import Comment, Post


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
    image_1 = forms.ImageField(label="تصویر 1 ")
    image_2 = forms.ImageField(label="تصویر 2 ")

    class Meta:
        model = Post
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'عنوان پست'}),
            'content': forms.Textarea(attrs={'rows': 5, 'placeholder': 'متن پست'}),
            'status': forms.Select(),
        }
