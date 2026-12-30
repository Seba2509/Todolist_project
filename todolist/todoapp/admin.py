
from django.contrib import admin
from .models import Task, Category, Persons


@admin.register(Persons)
class PersonsAdmin(admin.ModelAdmin):

    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = ('id', 'name')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'title',
        'priority',
        'status',
        'category'
    )

    filter_horizontal = ('persons',)
