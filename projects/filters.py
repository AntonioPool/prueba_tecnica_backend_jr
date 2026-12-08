import django_filters

from .models import Task


class TaskFilter(django_filters.FilterSet):
    class Meta:
        model = Task
        field = [
            'project',
            'priority',
            'status'
        ]