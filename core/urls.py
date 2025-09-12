from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# Create a router for our viewsets
router = DefaultRouter()
router.register(r'clients', views.ClientViewSet)
router.register(r'projects', views.ProjectViewSet)
router.register(r'tags', views.TagViewSet)
router.register(r'tasks', views.TaskViewSet, basename='task')
router.register(r'reports', views.ReportViewSet, basename='report')

# The API URLs are now determined automatically by the router
urlpatterns = [
    path('', include(router.urls)),
    
    # Add calendar and notifications as non-viewset endpoints
    path('calendar/', views.CalendarViewSet.as_view({'get': 'list'}), name='calendar'),
    path('notifications/', views.NotificationViewSet.as_view({'get': 'list'}), name='notifications'),
    
    # Include DRF's login/logout views for the browsable API
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework'))
]
