from django.utils import timezone
from rest_framework import serializers

from .models import Project, Status, Task


#Serializer proyectos
class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "description",
            "start_date",
            "end_date",
            "status",
            "created_at"
        ]

        read_only_fields = ["id", "created_at"]

    def validate(self, attrs):
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({
                "end_date": "La fecha de finalización no puede ser anterior a la fecha de inicio."
            })

        if self.instance is not None:
            tasks = self.instance.tasks

            if start_date and tasks.filter(due_date__lt=start_date).exists():
                raise serializers.ValidationError({
                    "start_date": "Hay tareas con fecha límite anterior a esta fecha de inicio."
                })

            if end_date and tasks.filter(due_date__gt=end_date).exists():
                raise serializers.ValidationError({
                    "end_date": "Hay tareas con fecha límite posterior a esta fecha de finalización."
                })
        return attrs

    def validate_end_date(self, value):
        if value is None:
            return value

        if self.instance is None:
            reference_date = timezone.localdate()
        else:
            reference_date = timezone.localdate(self.instance.created_at)

        if value < reference_date:
            raise serializers.ValidationError(
                "La fecha de finalización no puede ser anterior a la fecha de creación del proyecto"
            )
        return value   


#Serializer Tareas
class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            "id",
            "project",
            "title",
            "description",
            "assignee",
            "due_date",
            "priority",
            "status",
            "created_at"
        ]

        read_only_fields = ["id", "created_at"]  

    def validate_due_date(self, value):
        if self.instance is None:
            reference_date = timezone.localdate()
        else:
            reference_date = timezone.localdate(self.instance.created_at)

        if value < reference_date:
            raise serializers.ValidationError(
                "La fecha límite no puede ser anterior a la fecha de creación de la tarea."
            )
        return value

    def validate(self, attrs):
        self._validate_initial_status(attrs)
        self._validate_due_date_within_project(attrs)
        return attrs

    def _validate_initial_status(self, attrs):
        status = attrs.get("status")
        if self.instance is None and status and status != Status.PENDING:
            raise serializers.ValidationError({
                "status": "Una tarea nueva debe iniciar en estado 'Pendiente'."
            })

    def _validate_due_date_within_project(self, attrs):
        project = attrs.get("project", getattr(self.instance, "project", None))
        due_date = attrs.get("due_date", getattr(self.instance, "due_date", None))

        if not project or not due_date:
            return

        if due_date < project.start_date:
            raise serializers.ValidationError({
                "due_date": f"La fecha límite no puede ser anterior a la fecha de inicio del proyecto ({project.start_date})."
            })

        if project.end_date and due_date > project.end_date:
            raise serializers.ValidationError({
                "due_date": f"La fecha límite no puede ser posterior a la fecha de finalización del proyecto ({project.end_date})."
            })