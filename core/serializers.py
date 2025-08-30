from rest_framework import serializers
from .models import Client, Project, Tag, Task


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ['id', 'name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProjectSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source='client.name', read_only=True)

    class Meta:
        model = Project
        fields = ['id', 'name', 'client', 'client_name', 'created_at', 'updated_at']
        read_only_fields = ['id', 'client_name', 'created_at', 'updated_at']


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

    class Meta:
        model = Task
        fields = [
            'id', 'name', 'notes', 'start_time', 'end_time', 'duration',
            'project', 'project_name', 'client_name', 'tags', 'tags_list',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'project_name', 'client_name', 'tags_list', 'is_active',
            'duration', 'created_at', 'updated_at'
        ]
        extra_kwargs = {
            'tags': {'write_only': True},
        }

    def get_client_name(self, obj):
        return obj.project.client.name if obj.project and obj.project.client else None


class TaskStartSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ['id', 'name', 'notes', 'project', 'tags', 'start_time']
        read_only_fields = ['start_time']

    def create(self, validated_data):
        # Set start_time to now if not provided
        if 'start_time' not in validated_data:
            validated_data['start_time'] = serializers.DateTimeField().to_representation(
                serializers.DateTimeField().to_internal_value(None)
            )
        return super().create(validated_data)


class TaskStopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ['id', 'end_time']
        read_only_fields = ['id']

    def update(self, instance, validated_data):
        # Set end_time to now if not provided
        if 'end_time' not in validated_data:
            validated_data['end_time'] = serializers.DateTimeField().to_representation(
                serializers.DateTimeField().to_internal_value(None)
            )
        return super().update(instance, validated_data)
