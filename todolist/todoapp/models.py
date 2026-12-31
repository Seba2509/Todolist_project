
from django.db import models


class Category(models.Model):

    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Persons(models.Model):

    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Task(models.Model):

    # One-to-Many relationship
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )

    # Many-to-Many relationship
    persons = models.ManyToManyField(
        Persons,
        blank=True,
        related_name='tasks'
    )

    PRIORITY_CHOICES = [
        ('HIGH', 'High'),
        ('MEDIUM', 'Medium'),
        ('LOW', 'Low'),
    ]

    STATUS_CHOICES = [
        ('TODO', 'TODO'),
        ('PENDING', 'PENDING'),
        ('PROGRESS', 'PROGRESS'),
        ('DONE', 'DONE'),
    ]

    title = models.CharField(max_length=200)

    description = models.TextField(blank=True)

    due_date = models.DateField()

    priority = models.CharField(
        max_length=100,
        choices=PRIORITY_CHOICES,
        default='LOW'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='TODO'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )
    class Meta:
        permissions = [
            ('view_all_tasks', 'Can view all users tasks'),
            ('manage_all_tasks', 'Can manage all users tasks'),
        ]

    def __str__(self):
        return self.title
