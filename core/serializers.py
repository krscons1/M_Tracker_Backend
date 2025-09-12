from rest_framework import serializers
from .models import Client, Project, Tag, Task
from django.utils import timezone


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ['id', 'name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProjectSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source='client.name', read_only=True)
    total_hours = serializers.FloatField(read_only=True)

    class Meta:
        model = Project
        fields = [
            'id', 'name', 'client', 'client_name', 'total_hours',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'client_name', 'total_hours', 'created_at', 'updated_at']


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class TaskSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source='project.name', read_only=True)
    client_name = serializers.SerializerMethodField()
    tags_list = TagSerializer(source='tags', many=True, read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    duration_hours = serializers.FloatField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Task
        fields = [
            'id', 'name', 'notes', 'status', 'status_display',
            'start_time', 'end_time', 'duration', 'duration_hours',
            'project', 'project_name', 'client_name', 'tags', 'tags_list',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'project_name', 'client_name', 'tags_list', 'is_active',
            'duration', 'duration_hours', 'status_display', 'created_at', 'updated_at'
        ]
        extra_kwargs = {
            'tags': {'write_only': True},
        }

    def get_client_name(self, obj):
        return obj.project.client.name if obj.project and obj.project.client else None

    def validate(self, data):
        """Validate that end_time is after start_time if both are provided."""
        if 'start_time' in data and 'end_time' in data and data['start_time'] and data['end_time']:
            if data['start_time'] > data['end_time']:
                raise serializers.ValidationError({
                    'end_time': 'End time must be after start time.'
                })
        return data


class TaskStartSerializer(serializers.ModelSerializer):
    """Serializer for starting a task."""
    class Meta:
        model = Task
        fields = ['id', 'name', 'notes', 'project', 'tags', 'start_time']
        read_only_fields = ['id', 'start_time']

    def create(self, validated_data):
        """Set start_time to now and status to active."""
        validated_data['start_time'] = timezone.now()
        task = super().create(validated_data)
        task.status = Task.Status.ACTIVE
        task.save()
        return task


class TaskStopSerializer(serializers.ModelSerializer):
    """Serializer for stopping a task."""
    class Meta:
        model = Task
        fields = ['id', 'end_time']
        read_only_fields = ['id']

    def update(self, instance, validated_data):
        """Set end_time to now and update status."""
        validated_data['end_time'] = timezone.now()
        instance = super().update(instance, validated_data)
        instance.status = Task.Status.STOPPED
        
        # Calculate duration
        if instance.start_time and instance.end_time:
            time_delta = instance.end_time - instance.start_time
            instance.duration = int(time_delta.total_seconds())
            
        instance.save()
        return instance
