from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, F, Q, Count
from django.utils import timezone
from datetime import timedelta

from .models import Client, Project, Tag, Task
from .serializers import (
    ClientSerializer, ProjectSerializer, TagSerializer, TaskSerializer,
    TaskStartSerializer, TaskStopSerializer
)


class ClientViewSet(viewsets.ModelViewSet):
    """API endpoint for managing clients."""
    queryset = Client.objects.all().order_by('name')
    serializer_class = ClientSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    """API endpoint for managing projects."""
    queryset = Project.objects.select_related('client').order_by('name')
    serializer_class = ProjectSerializer
    filterset_fields = ['client']


class TagViewSet(viewsets.ModelViewSet):
    """API endpoint for managing tags."""
    queryset = Tag.objects.all().order_by('name')
    serializer_class = TagSerializer
    lookup_field = 'name'
    lookup_value_regex = '[^/]+'  # Allow any character except /


class TaskViewSet(viewsets.ModelViewSet):
    """API endpoint for managing tasks and time tracking."""
    queryset = Task.objects.select_related('project__client').prefetch_related('tags')
    filterset_fields = ['project', 'project__client', 'tags']

    def get_serializer_class(self):
        if self.action == 'start':
            return TaskStartSerializer
        elif self.action == 'stop':
            return TaskStopSerializer
        return TaskSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if start_date:
            queryset = queryset.filter(start_time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(start_time__date__lte=end_date)
            
        return queryset.order_by('-start_time')

    @action(detail=False, methods=['post'])
    def start(self, request):
        """Start a new task."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save()
        return Response(
            TaskSerializer(task, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def stop(self, request, pk=None):
        """Stop a running task."""
        task = self.get_object()
        if task.end_time:
            return Response(
                {'detail': 'Task is already stopped.'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        serializer = self.get_serializer(task, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        task = serializer.save()
        task.stop()  # This will set end_time and calculate duration
        
        return Response(TaskSerializer(task, context={'request': request}).data)

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get the currently active task, if any."""
        active_task = self.get_queryset().filter(end_time__isnull=True).first()
        if not active_task:
            return Response({'detail': 'No active task found.'}, status=status.HTTP_404_NOT_FOUND)
            
        serializer = self.get_serializer(active_task)
        return Response(serializer.data)


class ReportViewSet(viewsets.ViewSet):
    """API endpoint for generating reports."""
    
    def _get_date_range(self, days=7):
        """Helper method to get date range for reports."""
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days-1)
        return start_date, end_date
    
    @action(detail=False, methods=['get'])
    def daily(self, request):
        """Get hours tracked per day."""
        start_date, end_date = self._get_date_range(30)  # Last 30 days
        
        # Get daily totals
        daily_totals = Task.objects.filter(
            start_time__date__range=(start_date, end_date)
        ).values('start_time__date').annotate(
            total_duration=Sum('duration')
        ).order_by('start_time__date')
        
        return Response(daily_totals)
    
    @action(detail=False, methods=['get'])
    def weekly(self, request):
        """Get hours tracked per week."""
        start_date, end_date = self._get_date_range(90)  # Last 90 days
        
        # Get weekly totals
        weekly_totals = Task.objects.filter(
            start_time__date__range=(start_date, end_date)
        ).extra({
            'week': "date_trunc('week', start_time)"
        }).values('week').annotate(
            total_duration=Sum('duration')
        ).order_by('week')
        
        return Response(weekly_totals)
    
    @action(detail=False, methods=['get'])
    def by_project(self, request):
        """Get hours tracked by project."""
        project_totals = Task.objects.values(
            'project__name'
        ).annotate(
            total_duration=Sum('duration')
        ).filter(
            total_duration__isnull=False
        ).order_by('-total_duration')
        
        return Response(project_totals)
    
    @action(detail=False, methods=['get'])
    def by_client(self, request):
        """Get hours tracked by client."""
        client_totals = Task.objects.values(
            'project__client__name'
        ).annotate(
            total_duration=Sum('duration')
        ).filter(
            total_duration__isnull=False
        ).order_by('-total_duration')
        
        return Response(client_totals)
    
    @action(detail=False, methods=['get'])
    def by_tag(self, request):
        """Get hours tracked by tag."""
        tag_totals = Task.tags.through.objects.values(
            'tag__name'
        ).annotate(
            total_duration=Sum('task__duration')
        ).filter(
            total_duration__isnull=False
        ).order_by('-total_duration')
        
        return Response(tag_totals)
