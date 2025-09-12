"""
URL configuration for timetracker project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from rest_framework.routers import DefaultRouter
from core.views import (
    ClientViewSet, ProjectViewSet, TagViewSet, TaskViewSet,
    ReportViewSet, CalendarViewSet, NotificationViewSet, DashboardView
)

# Create a router for our viewsets
router = DefaultRouter()
router.register(r'clients', ClientViewSet)
router.register(r'projects', ProjectViewSet)
router.register(r'tags', TagViewSet)
router.register(r'tasks', TaskViewSet, basename='task')
router.register(r'reports', ReportViewSet, basename='report')

urlpatterns = [
    # Admin interface
    path('admin/', admin.site.urls),
    
    # Dashboard
    path('', DashboardView.as_view(), name='dashboard'),
    
    # API endpoints
    path('api/', include(router.urls)),
    path('api/calendar/', CalendarViewSet.as_view({'get': 'list'}), name='calendar'),
    path('api/notifications/', NotificationViewSet.as_view({'get': 'list'}), name='notifications'),
    
    # DRF authentication
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
    
    # Redirect all other requests to the dashboard
    path('<path:path>', RedirectView.as_view(url='/', permanent=False)),
]
