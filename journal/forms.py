from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Attendance, Group

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label='Email', required=True)
    group = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        label='Группа',
        required=True,
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email', 'password1', 'password2')


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ('student', 'date', 'present')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get('student')
        date = cleaned_data.get('date')

        if student and date:
            if Attendance.objects.filter(student=student, date=date).exists():
                raise forms.ValidationError(
                    'Для этого студента на эту дату уже есть отметка.'
                )

        return cleaned_data


class StatsFilterForm(forms.Form):
    date_start = forms.DateField(
        label='Начало периода',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=False,
    )
    date_end = forms.DateField(
        label='Конец периода',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=False,
    )

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('date_start')
        end = cleaned_data.get('date_end')
        if start and end and start > end:
            raise forms.ValidationError('Начало периода не может быть позже окончания.')
        return cleaned_data