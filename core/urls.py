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
]
