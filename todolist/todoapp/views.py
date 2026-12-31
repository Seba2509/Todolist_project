from django.contrib.auth.models import User, Group
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib import messages
from django.utils import timezone
from .forms import TaskForm

from .models import Task, Category, Persons


# Check whether user can view all tasks
def can_view_all_tasks(user):

    return (
        user.is_superuser or
        user.has_perm('todolist.view_all_tasks')
    )


# Check whether user can manage all tasks
def can_manage_all_tasks(user):

    return (
        user.is_superuser or
        user.has_perm('todolist.manage_all_tasks')
    )


# Get tasks based on user permission
def get_user_tasks(user):

    tasks = Task.objects.select_related(
        'category'
    ).prefetch_related(
        'persons'
    ).all()

    if can_view_all_tasks(user):
        return tasks

    return tasks.filter(
        persons__name__iexact=user.username
    ).distinct()


# Login View
def login_page(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            login(request, user)

            messages.success(
                request,
                'Login successful!'
            )

            return redirect('dashboard')

        else:
            messages.error(
                request,
                'Invalid username or password!'
            )

    return render(
        request,
        'todolist/login.html'
    )

# Registration View
def register_page(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        # Check empty fields
        if not username or not email or not password:
            messages.error(request, 'All fields are required!')

        # Check username
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')

        # Check email
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists!')

        # Check password
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match!')

        elif len(password) < 8:
            messages.error(request, 'Password must contain at least 8 characters!')

        else:

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )

            # Assign Normal User group
            normal_group = Group.objects.filter(
                name='Normal User'
            ).first()

            if normal_group:
                user.groups.add(normal_group)

            messages.success(
                request,
                'Registration successful! Please login.'
            )

            return redirect('login')

    return render(
        request,
        'todolist/register.html'
    )
    
# Logout View
def logout_page(request):

    if request.method == 'POST':

        logout(request)

        messages.success(
            request,
            'Logout successful!'
        )

    return redirect('login')

# Task List, Search, Filters and Pagination
@login_required
def task_list(request):
    tasks = get_user_tasks(request.user).order_by('-id')
    tasks = Task.objects.select_related(
        'category'
    ).prefetch_related(
        'persons'
    ).all().order_by('-id')
    # authorization
    if not request.user.is_superuser:
        tasks=tasks.filter(persons__name__iexact=request.user.username).distinct()
    
    

    persons = Persons.objects.all().order_by('name')
    categories = Category.objects.all()

    # Search
    search = request.GET.get('search', '').strip()

    if search:
        tasks = tasks.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(persons__name__icontains=search)
        ).distinct()

    # Priority Filter
    priority = request.GET.get('priority', '')

    if priority:
        tasks = tasks.filter(priority=priority)

    # Status Filter
    status = request.GET.get('status', '')

    if status:
        tasks = tasks.filter(status=status)

    # Category Filter
    selected_category = request.GET.get('category', '')

    if selected_category:
        tasks = tasks.filter(category_id=selected_category)

    # Persons / Assignee Filter
    selected_person = request.GET.get('person', '')

    if selected_person:
        tasks = tasks.filter(
            persons__id=selected_person
        ).distinct()

    # Pagination
    paginator = Paginator(tasks, 5)

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'tasks': page_obj,
        'persons': persons,
        'categories': categories,
        'search': search,
        'selected_priority': priority,
        'selected_status': status,
        'selected_category': selected_category,
        'selected_person': selected_person,
        'priority_choices': Task.PRIORITY_CHOICES,
        'status_choices': Task.STATUS_CHOICES,
        
          # Permission variables
        'can_manage_all': can_manage_all_tasks(request.user),
        'can_view_all': can_view_all_tasks(request.user),
    }

    return render(
        request,
        'todolist/task_list.html',
        context
    )

# Add New Task
@login_required
def add_task(request):

    categories = Category.objects.all()
    persons = Persons.objects.all().order_by('name')

    if request.method == 'POST':

        category_id = request.POST.get('category')
        category = None

        if category_id:
            category = get_object_or_404(
                Category,
                id=category_id
            )

        task = Task.objects.create(
            title=request.POST.get('title'),
            description=request.POST.get('description'),
            due_date=request.POST.get('due_date'),
            priority=request.POST.get('priority'),
            status=request.POST.get('status'),
            category=category
        )

        # Multiple selected persons
        person_ids = request.POST.getlist('persons')

        selected_persons = list(
            Persons.objects.filter(id__in=person_ids)
        )

        # Add a new person typed in the input box
        new_person_name = request.POST.get(
            'new_person', ''
        ).strip()

        if new_person_name:

            person = Persons.objects.filter(
                name__iexact=new_person_name
            ).first()

            if not person:
                person = Persons.objects.create(
                    name=new_person_name
                )

            if person not in selected_persons:
                selected_persons.append(person)

        # Save Many-to-Many relationship
        task.persons.set(selected_persons)

        messages.success(
            request,
            'Task added successfully!'
        )

        return redirect('task_list')

    return render(
        request,
        'todolist/add_task.html',
        {
            'categories': categories,
            'persons': persons,
        }
    )



# Edit Task
@login_required
def edit_task(request, id):
    tasks=get_user_tasks(request.user)
    task = get_object_or_404(Task, id=id)
    if not can_manage_all_tasks(request.user):
        if not request.user.has_perm('todolist.change_task'):
            return redirect('task_list')

    categories = Category.objects.all()

    persons = Persons.objects.all().order_by('name')

    if request.method == 'POST':

        # Category ForeignKey
        category_id = request.POST.get('category')

        category = None

        if category_id:
            category = get_object_or_404(
                Category,
                id=category_id
            )

        # Update task fields
        task.title = request.POST.get('title')
        task.description = request.POST.get('description')
        task.due_date = request.POST.get('due_date')
        task.priority = request.POST.get('priority')
        task.status = request.POST.get('status')

        task.category = category

        task.save()

        # Existing persons
        person_ids = request.POST.getlist('persons')

        selected_persons = list(
            Persons.objects.filter(id__in=person_ids)
        )

        # Add new person
        new_person_name = request.POST.get(
            'new_person', ''
        ).strip()

        if new_person_name:

            person, created = Persons.objects.get_or_create(
                name=new_person_name
            )

            if person not in selected_persons:
                selected_persons.append(person)

        # Update Many-to-Many relationship
        task.persons.set(selected_persons)

        messages.success(
            request,
            'Task updated successfully!'
        )

        return redirect('task_list')

    return render(
        request,
        'todolist/edit.task.html',
        {
            'task': task,
            'categories': categories,
            'persons': persons,
        }
    )



# Delete Task
@login_required
def delete_task(request, id):

    tasks = get_user_tasks(request.user)

    task = get_object_or_404(tasks, id=id)

    if not can_manage_all_tasks(request.user):

        if not request.user.has_perm('todolist.delete_task'):
            messages.error(
                request,
                'You do not have permission to delete tasks!'
            )

            return redirect('task_list')

    if request.method == 'POST':

        task.delete()

        messages.success(
            request,
            'Task deleted successfully!'
        )

        return redirect('task_list')

    return render(
        request,
        'todolist/delete_task.html',
        {'task': task}
    )


# Bulk Delete Page
@login_required
def bulk_delete_page(request):

    tasks = Task.objects.all().order_by('-id')

    return render(
        request,
        'todolist/bulk_delete_page.html',
        {'tasks': tasks}
    )


# Dashboard
@login_required
def dashboard(request):

    tasks = get_user_tasks(request.user)

    today = timezone.localdate()

    # Task Counts
    total_tasks = tasks.count()
    todo_tasks = tasks.filter(status='TODO').count()
    pending_tasks = tasks.filter(status='PENDING').count()
    progress_tasks = tasks.filter(status='PROGRESS').count()
    completed_tasks = tasks.filter(status='DONE').count()

    # Overdue Tasks
    overdue_tasks = tasks.filter(
        due_date__lt=today
    ).exclude(status='DONE').count()

    # Priority Counts
    high_priority = tasks.filter(priority='HIGH').count()
    medium_priority = tasks.filter(priority='MEDIUM').count()
    low_priority = tasks.filter(priority='LOW').count()

    # Completion Percentage
    completion_percentage = (
        round((completed_tasks / total_tasks) * 100, 2)
        if total_tasks > 0 else 0
    )

    # Recent 5 Tasks
    recent_tasks = tasks.order_by('-created_at')[:5]

    context = {
        'total_tasks': total_tasks,
        'todo_tasks': todo_tasks,
        'pending_tasks': pending_tasks,
        'progress_tasks': progress_tasks,
        'completed_tasks': completed_tasks,
        'overdue_tasks': overdue_tasks,
        'high_priority': high_priority,
        'medium_priority': medium_priority,
        'low_priority': low_priority,
        'completion_percentage': completion_percentage,
        'recent_tasks': recent_tasks,
    }

    return render(
        request,
        'todolist/dashboard.html',
        context
    )
