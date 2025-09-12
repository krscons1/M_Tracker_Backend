from rest_framework import viewsets, status, mixins
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db.models import Q, Sum, Count
from django.utils import timezone
from datetime import timedelta, datetime

from .models import Client, Project, Tag, Task
from .serializers import (
    ClientSerializer, ProjectSerializer, TagSerializer, TaskSerializer,
    TaskStartSerializer, TaskStopSerializer
)


class ClientViewSet(viewsets.ModelViewSet):
    """API endpoint for managing clients."""
    queryset = Client.objects.all().order_by('name')
    serializer_class = ClientSerializer
    permission_classes = [AllowAny]  # Temporary for development


class ProjectViewSet(viewsets.ModelViewSet):
    """API endpoint for managing projects."""
    queryset = Project.objects.select_related('client').order_by('name')
    serializer_class = ProjectSerializer
    filterset_fields = ['client']
    permission_classes = [AllowAny]  # Temporary for development


class TagViewSet(viewsets.ModelViewSet):
    """API endpoint for managing tags."""
    queryset = Tag.objects.all().order_by('name')
    serializer_class = TagSerializer
    lookup_field = 'name'
    lookup_value_regex = '[^/]+'  # Allow any character except /
    permission_classes = [AllowAny]  # Temporary for development


class TaskViewSet(viewsets.ModelViewSet):
    """API endpoint for managing tasks and time tracking."""
    queryset = Task.objects.select_related('project__client').prefetch_related('tags')
    filterset_fields = ['project', 'project__client', 'tags', 'status']
    permission_classes = [AllowAny]  # Temporary for development
    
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

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        """Start a task."""
        task = self.get_object()
        
        if task.status == Task.Status.ACTIVE:
            return Response(
                {'detail': 'Task is already active'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        if task.status == Task.Status.COMPLETED:
            return Response(
                {'detail': 'Cannot start a completed task'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        task.start()
        return Response(
            TaskSerializer(task, context={'request': request}).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def stop(self, request, pk=None):
        """Stop a running task."""
        task = self.get_object()
        
        if task.status != Task.Status.ACTIVE:
            return Response(
                {'detail': 'Task is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
        task.stop()
        return Response(
            TaskSerializer(task, context={'request': request}).data,
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active tasks."""
        active_tasks = self.get_queryset().filter(status=Task.Status.ACTIVE)
        page = self.paginate_queryset(active_tasks)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
            
        serializer = self.get_serializer(active_tasks, many=True)
        return Response(serializer.data)


class ReportViewSet(viewsets.ViewSet):
    """API endpoint for generating reports."""
    permission_classes = [AllowAny]  # Temporary for development
    
    def list(self, request):
        """Get summary report."""
        from_date = request.query_params.get('start')
        to_date = request.query_params.get('end')
        project_id = request.query_params.get('project_id')
        client_id = request.query_params.get('client_id')
        
        # Build base queryset with date filtering
        tasks = Task.objects.filter(status=Task.Status.STOPPED)
        
        if from_date:
            tasks = tasks.filter(end_time__date__gte=from_date)
        if to_date:
            tasks = tasks.filter(end_time__date__lte=to_date)
        if project_id:
            tasks = tasks.filter(project_id=project_id)
        if client_id:
            tasks = tasks.filter(project__client_id=client_id)
        
        # Calculate summary data
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        
        today_tasks = tasks.filter(end_time__date=today)
        weekly_tasks = tasks.filter(end_time__date__gte=week_ago)
        
        today_hours = round(sum(t.duration_hours for t in today_tasks), 2)
        weekly_hours = round(sum(t.duration_hours for t in weekly_tasks), 2)
        
        # Find most active project
        project_stats = tasks.values('project__id', 'project__name')\
            .annotate(total_hours=Sum('duration') / 3600.0)\
            .order_by('-total_hours').first()
            
        most_active_project = None
        if project_stats:
            most_active_project = {
                'id': project_stats['project__id'],
                'name': project_stats['project__name'],
                'hours': round(project_stats['total_hours'], 2)
            }
            
        return Response({
            'today_hours': today_hours,
            'weekly_hours': weekly_hours,
            'most_active_project': most_active_project
        })
    
    @action(detail=False, methods=['get'])
    def activity(self, request):
        """Get recent activity."""
        limit = int(request.query_params.get('limit', 20))
        project_id = request.query_params.get('project_id')
        client_id = request.query_params.get('client_id')
        tag_id = request.query_params.get('tag_id')
        from_date = request.query_params.get('start')
        to_date = request.query_params.get('end')
        
        tasks = Task.objects.select_related('project', 'project__client')\
            .prefetch_related('tags')\
            .filter(status=Task.Status.STOPPED)\
            .order_by('-end_time')
            
        if project_id:
            tasks = tasks.filter(project_id=project_id)
        if client_id:
            tasks = tasks.filter(project__client_id=client_id)
        if tag_id:
            tasks = tasks.filter(tags__id=tag_id)
        if from_date:
            tasks = tasks.filter(end_time__date__gte=from_date)
        if to_date:
            tasks = tasks.filter(end_time__date__lte=to_date)
            
        tasks = tasks[:limit]
        
        data = []
        for task in tasks:
            data.append({
                'id': task.id,
                'title': task.name,
                'project': {
                    'id': task.project.id if task.project else None,
                    'name': task.project.name if task.project else None
                },
                'client': {
                    'id': task.project.client.id if task.project and task.project.client else None,
                    'name': task.project.client.name if task.project and task.project.client else None
                },
                'start_time': task.start_time,
                'end_time': task.end_time,
                'duration_hours': task.duration_hours,
                'tags': [
                    {'id': tag.id, 'name': tag.name}
                    for tag in task.tags.all()
                ]
            })
            
        return Response(data)


class CalendarViewSet(viewsets.ViewSet):
    """API endpoint for calendar view."""
    permission_classes = [AllowAny]  # Temporary for development
    
    def list(self, request):
        """Get tasks grouped by date."""
        start_date = request.query_params.get('start')
        end_date = request.query_params.get('end')
        project_id = request.query_params.get('project_id')
        client_id = request.query_params.get('client_id')
        tag_id = request.query_params.get('tag_id')
        
        tasks = Task.objects.select_related('project', 'project__client')\
            .prefetch_related('tags')
            
        # Apply filters
        if start_date:
            tasks = tasks.filter(Q(start_time__date__gte=start_date) | Q(end_time__date__gte=start_date))
        if end_date:
            tasks = tasks.filter(Q(start_time__date__lte=end_date) | Q(end_time__date__lte=end_date))
        if project_id:
            tasks = tasks.filter(project_id=project_id)
        if client_id:
            tasks = tasks.filter(project__client_id=client_id)
        if tag_id:
            tasks = tasks.filter(tags__id=tag_id)
            
        # Group tasks by date
        result = {}
        for task in tasks:
            if task.start_time:
                date_key = task.start_time.date().isoformat()
            else:
                date_key = 'unscheduled'
                
            if date_key not in result:
                result[date_key] = []
                
            result[date_key].append({
                'id': task.id,
                'title': task.name,
                'project': {
                    'id': task.project.id if task.project else None,
                    'name': task.project.name if task.project else None
                },
                'start_time': task.start_time,
                'end_time': task.end_time,
                'duration_hours': task.duration_hours,
                'status': task.status
            })
            
        return Response(result)


class NotificationViewSet(viewsets.ViewSet):
    """API endpoint for notifications."""
    permission_classes = [AllowAny]  # Temporary for development
    
    def list(self, request):
        """Get notifications."""
        since = request.query_params.get('since')
        notifications = []
        
        # Add long-running task warnings
        long_running_tasks = Task.objects.filter(
            status=Task.Status.ACTIVE,
            start_time__lt=timezone.now() - timedelta(hours=4)  # Tasks running > 4 hours
        )
        
        for task in long_running_tasks:
            notifications.append({
                'id': f'task-{task.id}-long',
                'message': f"Task '{task.name}' has been running for more than 4 hours",
                'type': 'warning',
                'task_id': task.id,
                'timestamp': timezone.now().isoformat()
            })
        
        # Add static notifications (example)
        notifications.extend([
            {
                'id': 'static-1',
                'message': 'Project deadline tomorrow: Website Redesign',
                'type': 'info',
                'timestamp': timezone.now().isoformat()
            },
            {
                'id': 'static-2',
                'message': 'Weekly report is ready',
                'type': 'info',
                'timestamp': (timezone.now() - timedelta(hours=2)).isoformat()
            }
        ])
        
        # Filter by 'since' timestamp if provided
        if since:
            try:
                since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
                notifications = [n for n in notifications if datetime.fromisoformat(n['timestamp'].replace('Z', '+00:00')) > since_dt]
            except (ValueError, AttributeError):
                pass
                
        return Response(notifications)


from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin


class DashboardView(LoginRequiredMixin, TemplateView):
    """View for the main dashboard page."""
    template_name = 'dashboard.html'
    login_url = '/admin/login/'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get current date range for calendar (this week)
        today = timezone.now().date()
        start_date = today - timedelta(days=today.weekday())  # Start of week (Monday)
        end_date = start_date + timedelta(days=6)  # End of week (Sunday)
        
        # Get calendar data
        calendar_view = CalendarViewSet()
        calendar_view.request = self.request
        calendar_data = calendar_view.list(self.request).data
        
        # Get notifications
        notifications_view = NotificationViewSet()
        notifications_view.request = self.request
        notifications_data = notifications_view.list(self.request).data
        
        # Add data to context
        context.update({
            'calendar_data': calendar_data,
            'notifications': notifications_data,
            'current_week_start': start_date,
            'current_week_end': end_date,
        })
        
        return context
