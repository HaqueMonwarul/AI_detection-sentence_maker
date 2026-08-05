from django.db import models
import uuid
from django.contrib.auth.models import User


# Create your models here.

class JobStatus(models.TextChoices):
    PENDING = 'PENDING','Pending'
    ACTIVE = 'ACTIVE', 'Active'
    COMPLETED = 'COMPLETED', 'Completed'
    FAILED = 'FAILED','Failed'

class AITriadLayer(models.TextChoices):
    EXECUTING = 'EXECUTING', 'Executing'
    OBSERVING = 'OBSERVING', 'Observing'
    CONTROLLING = 'CONTROLLING', 'Controlling'

class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='documents')
    file_path = models.ImageField(upload_to='Uploads/%y/%m/%d/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Doc{self.id} by {self.user.username}"


class ProcessingJob(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False) 
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='jobs')
    status = models.CharField(max_length=20,choices=JobStatus.choices, default=JobStatus.PENDING)
    celery_task_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    progress = models.IntegerField(default=0)
    error_trace = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class DocumentAnalysis(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='analysis')
    detected_label = models.CharField(max_length=255)
    gemini_sentence = models.TextField()
    translation = models.TextField()
    pitch_curve_data = models.JSONField()

class ProcessingLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    job = models.ForeignKey(ProcessingJob, on_delete=models.CASCADE, related_name='logs', null=True, blank = True)
    log_level = models.CharField(max_length=20)
    triad_type = models.CharField(max_length=20, choices=AITriadLayer.choices)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    latency_ms = models.IntegerField(null=True, blank=True)




