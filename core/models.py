from django.db import models
from django.utils import timezone
from django.core.validators import MaxLengthValidator
from django.db.models import Sum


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

    @property
    def total_hours(self):
        """Calculate total hours spent on this project's completed tasks."""
        total_seconds = self.tasks.aggregate(
            total_seconds=Sum('duration')
        )['total_seconds'] or 0
        return round(total_seconds / 3600, 2)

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
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACTIVE = 'active', 'Active'
        STOPPED = 'stopped', 'Stopped'
        COMPLETED = 'completed', 'Completed'

    name = models.CharField(max_length=255)
    notes = models.TextField(blank=True, null=True, validators=[MaxLengthValidator(1000)])
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    duration = models.PositiveIntegerField(
        default=0,
        help_text="Duration in seconds"
    )
    
    project = models.ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )
    
    tags = models.ManyToManyField(Tag, blank=True, related_name='tasks')

    def __str__(self):
        return f"{self.name} ({self.status})"

    def save(self, *args, **kwargs):
        # Set status based on times
        if self.start_time and not self.end_time:
            self.status = self.Status.ACTIVE
        elif self.start_time and self.end_time:
            if self.status != self.Status.COMPLETED:
                self.status = self.Status.STOPPED
            # Calculate duration if both times are present
            time_delta = self.end_time - self.start_time
            self.duration = int(time_delta.total_seconds())
        
        super().save(*args, **kwargs)

    def start(self):
        """Start the task if not already started."""
        if self.status == self.Status.ACTIVE:
            return False
            
        self.status = self.Status.ACTIVE
        self.start_time = timezone.now()
        self.end_time = None
        self.save()
        return True

    def stop(self):
        """Stop the task if it's active."""
        if self.status != self.Status.ACTIVE:
            return False
            
        self.end_time = timezone.now()
        self.status = self.Status.STOPPED
        
        # Calculate duration
        if self.start_time:
            time_delta = self.end_time - self.start_time
            self.duration = int(time_delta.total_seconds())
        
        self.save()
        return True

    @property
    def is_active(self):
        """Check if the task is currently active."""
        return self.status == self.Status.ACTIVE
        
    @property
    def duration_hours(self):
        """Return duration in hours with 2 decimal places."""
        return round(self.duration / 3600, 2) if self.duration else 0.0

    class Meta:
        ordering = ['-start_time', '-created_at']
