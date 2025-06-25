from django import forms
from django.contrib.auth.models import User
from .models import UserProfile
from django.contrib.auth.forms import UserCreationForm

class UserRegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, 
                                 widget=forms.TextInput(attrs={
                                    'class': 'form-control input-style', 
                                    'placeholder': 'Введите имя'
                                    })
                                )
    last_name = forms.CharField(max_length=30,
                                widget=forms.TextInput(attrs={
                                    'class': 'form-control input-style',
                                    'placeholder': 'Введите фамилию'
                                    })
                                )
    username = forms.CharField(max_length=30,
                                widget=forms.TextInput(attrs={
                                    'class': 'form-control input-style',
                                    'placeholder': 'Введите логин'
                                    })
                                )
    password1 = forms.CharField(widget=forms.PasswordInput(attrs={
                                    'class': 'form-control input-style', 
                                    'placeholder': 'Введите пароль'
                                    })
                                )
    password2 = forms.CharField(widget=forms.PasswordInput(attrs={
                                    'class': 'form-control input-style', 
                                    'placeholder': 'Повторите пароль'
                                    })
                                )
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES, label='Роль',
                                widget=forms.Select(attrs={
                                    'class': 'form-control input-style'
                                    })
                                )
    ROLE_CHOICES = [
        ('worker', 'Складской работник'),
        ('manager', 'Менеджер'),
        ('director', 'Директор')
    ]

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'password1', 'password2', 'role']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            profile, created = UserProfile.objects.get_or_create(user=user)
            profile.role = self.cleaned_data['role']
            profile.save()
        return user
