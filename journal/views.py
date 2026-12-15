from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .decorators import student_required, teacher_required
from .forms import AttendanceForm, RegisterForm, StatsFilterForm
from .models import Attendance, Group, Lesson, Student


def index(request):
    return render(request, 'journal/index.html', {'welcome': 'Добро пожаловать в систему!'})


def about(request):
    return render(request, 'journal/about.html')


def contacts(request):
    return render(request, 'journal/contacts.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Student.objects.create(
                name=user.get_full_name() or user.username,
                group=form.cleaned_data['group'],
                user_profile=user,
            )
            login(request, user)
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'journal/register.html', {'form': form})


@login_required
def profile(request):
    if request.user.is_teacher():
        return redirect('home')
    student = request.user.student_profile if request.user.is_student() else None
    return render(request, 'journal/profile.html', {'student': student})


@teacher_required
def add_attendance(request):
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('attendance_list')
    else:
        form = AttendanceForm()
    return render(request, 'journal/add_attendance.html', {'form': form})


@login_required
def attendance_list(request):
    attendances = Attendance.objects.select_related('student__group').order_by('-date')
    return render(request, 'journal/attendance_list.html', {'attendances': attendances})


@teacher_required
def attendance_stats(request):
    form = StatsFilterForm(request.GET or None)
    stats = Student.objects.none()
    if form.is_valid():
        start = form.cleaned_data.get('date_start')
        end = form.cleaned_data.get('date_end')
        date_filter = Q()
        if start:
            date_filter &= Q(attendance__date__gte=start)
        if end:
            date_filter &= Q(attendance__date__lte=end)
        stats = Student.objects.select_related('group').annotate(
            total=Count('attendance', filter=date_filter),
            attended=Count('attendance', filter=date_filter & Q(attendance__present=True)),
            absences=Count('attendance', filter=date_filter & Q(attendance__present=False)),
        ).order_by('-absences', 'name')
        for student in stats:
            student.attendance_percent = (
                student.attended * 100 / student.total if student.total else None
            )
    return render(request, 'journal/stats.html', {'stats': stats, 'form': form})


@teacher_required
def group_stats(request):
    group_data = Group.objects.annotate(
        student_count=Count('student', distinct=True),
        present_count=Count(
            'student__attendance',
            filter=Q(student__attendance__present=True),
        ),
    ).order_by('name', 'pk')
    return render(request, 'journal/group_stats.html', {'group_stats': group_data})


@teacher_required
def teacher_groups(request):
    teacher = request.user.teacher_profile
    groups = Group.objects.filter(lessons__teacher=teacher).distinct().order_by('name', 'pk')
    page_obj = Paginator(groups, 10).get_page(request.GET.get('page'))
    return render(request, 'journal/teacher_groups.html', {'page_obj': page_obj})


@teacher_required
def teacher_group_students(request, group_id):
    teacher = request.user.teacher_profile
    allowed = Group.objects.filter(lessons__teacher=teacher).distinct()
    group = get_object_or_404(allowed, pk=group_id)
    students = Student.objects.filter(group=group).select_related('user_profile').order_by('name', 'pk')
    page_obj = Paginator(students, 20).get_page(request.GET.get('page'))
    return render(request, 'journal/teacher_group_students.html', {'group': group, 'page_obj': page_obj})


@teacher_required
def teacher_lessons(request):
    lessons = Lesson.objects.filter(teacher=request.user.teacher_profile).order_by('-date')
    return render(request, 'journal/teacher_lessons.html', {'lessons': lessons})


@student_required
def student_attendance(request):
    student = request.user.student_profile
    attendances = Attendance.objects.filter(student=student).select_related('lesson', 'lesson__subject').order_by('-date')
    return render(request, 'journal/student_attendance.html', {'attendances': attendances})


@student_required
def student_lessons(request):
    student = request.user.student_profile
    lessons = Lesson.objects.filter(group=student.group).select_related('subject', 'teacher').order_by('-date')
    page_obj = Paginator(lessons, 15).get_page(request.GET.get('page'))
    return render(request, 'journal/student_lessons.html', {'page_obj': page_obj})

@teacher_required
def teacher_lesson_attendance(request, lesson_id):
    teacher = request.user.teacher_profile
    lesson = get_object_or_404(
        Lesson.objects.select_related('group', 'subject', 'teacher'),
        pk=lesson_id,
        teacher=teacher,
    )

    students = Student.objects.filter(group=lesson.group).order_by('name', 'pk')
    existing = {
        a.student_id: a.present
        for a in Attendance.objects.filter(lesson=lesson)
    }

    if request.method == 'POST':
        for student in students:
            present = f'present_{student.pk}' in request.POST
            Attendance.objects.update_or_create(
                student=student,
                lesson=lesson,
                defaults={
                    'date': lesson.date,
                    'present': present,
                },
            )
        return redirect('teacher_lesson_attendance', lesson_id=lesson.pk)

    records = [
        {
            'student': student,
            'present': existing.get(student.pk, True),
        }
        for student in students
    ]

    return render(
        request,
        'journal/teacher_lesson_attendance.html',
        {'lesson': lesson, 'records': records},
    )