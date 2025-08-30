from django.db import models
from django.utils import timezone
from django.core.validators import MaxLengthValidator


class TimestampModel(models.Model):
    """Abstract base class with created_at and updated_at fields."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Client(TimestampModel):
    """Client model to store client information."""
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class Project(TimestampModel):
    """Project model to group related tasks."""
    name = models.CharField(max_length=255)
    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='projects'
    )

    def __str__(self):
        return f"{self.name} ({self.client.name if self.client else 'No Client'})"

    class Meta:
        ordering = ['name']


class Tag(TimestampModel):
    """Tag model to categorize tasks."""
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class Task(TimestampModel):
    """Task model to track time spent on activities."""
    name = models.CharField(max_length=255)
    notes = models.TextField(blank=True, null=True, validators=[MaxLengthValidator(1000)])
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(blank=True, null=True)
    duration = models.PositiveIntegerField(blank=True, null=True, help_text="Duration in seconds")
    
    project = models.ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )
    
    tags = models.ManyToManyField(Tag, blank=True, related_name='tasks')

    def __str__(self):
        return f"{self.name} ({self.duration or 'in progress'}s)"

    def save(self, *args, **kwargs):
        # Calculate duration if end_time is set
        if self.end_time and self.start_time:
            self.duration = (self.end_time - self.start_time).seconds
        super().save(*args, **kwargs)

    @property
    def is_active(self):
        """Check if the task is currently active (has start_time but no end_time)."""
        return bool(self.start_time and not self.end_time)

    def stop(self):
        """Stop the task by setting end_time to now."""
        if not self.end_time:
            self.end_time = timezone.now()
            self.save()

    class Meta:
        ordering = ['-start_time']
