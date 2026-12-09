from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view
)

from .models import Project, Status, Task
from .serializers import ProjectSerializer, TaskSerializer
from .filters import TaskFilter

VALIDATION_ERROR = OpenApiResponse(description="Datos inválidos. El cuerpo indica el error de cada campo")
NOT_FOUND = OpenApiResponse(description="Recurso inexistente")

#Viewset de proyectos
@extend_schema(tags=["Proyectos"])
@extend_schema_view(
    list=extend_schema(summary="Consultar proyectos"),
    retrieve=extend_schema(
        summary="Consultar un proyecto",
        responses={200: ProjectSerializer, 404: NOT_FOUND}
    ),
    create=extend_schema(
        summary="Registrar proyecto",
        responses={201: ProjectSerializer, 400: VALIDATION_ERROR}
    ),
    update=extend_schema(
        summary="Actualizar proyecto",
        responses={200: ProjectSerializer, 400: VALIDATION_ERROR, 404: NOT_FOUND}
    ),
    partial_update=extend_schema(
        summary="Actualizar proyecto parcialmente",
        responses={200: ProjectSerializer, 400: VALIDATION_ERROR, 404: NOT_FOUND}
    ),
    destroy=extend_schema(
        summary="Eliminar proyecto",
        responses={204: None, 404:NOT_FOUND}
    )
)

class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer

    @extend_schema(
            summary="Consultar las tareas de un proyecto",
            parameters=[
                OpenApiParameter("status", str, enum=Status.values, description="Filtra por estados"),
                OpenApiParameter("priority", str, enum=Task.Priority.values, description="Filtra por prioridad")
            ],
            responses={200: TaskSerializer(many=True), 400: VALIDATION_ERROR, 404: NOT_FOUND}
    )
    @action(detail=True, methods=["get"])
    def tasks(self, request, pk=None):
        project = self.get_object()
        task_filter = TaskFilter(request.query_params, queryset=project.tasks.all())
        if not task_filter.is_valid():
            raise ValidationError(task_filter.errors)
        serializer = TaskSerializer(task_filter.qs, many=True)
        return Response(serializer.data)


#Viewset de tareas
@extend_schema(tags=["Tareas"])
@extend_schema_view(
    list=extend_schema(
        summary="Consultar tareas",
        responses={200: TaskSerializer(many=True), 400: VALIDATION_ERROR}
    ),
    retrieve=extend_schema(
        summary="Consultar una tarea",
        responses={200: TaskSerializer, 404: NOT_FOUND}
    ),
    create=extend_schema(
        summary="Registrar una tarea",
        responses={201: TaskSerializer, 400: VALIDATION_ERROR}
    ),
    update=extend_schema(
        summary="Actualizar tarea",
        responses={200: TaskSerializer, 400: VALIDATION_ERROR, 404: NOT_FOUND}
    ),
    partial_update=extend_schema(
        summary="Actualizar tarea parcialmente",
        responses={200: TaskSerializer, 400: VALIDATION_ERROR, 404: NOT_FOUND}
    ),
    destroy=extend_schema(
        summary="Eliminar tarea",
        responses={204: None, 404: NOT_FOUND}
    )
)
class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.select_related("project")
    serializer_class = TaskSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = TaskFilter