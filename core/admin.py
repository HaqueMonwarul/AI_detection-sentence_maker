from django.contrib import admin

# Register your models here.
from .models import *

@admin.register(ProcessingJob)
class ProcessingJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'status', 'progress', 'created_at')
    list_filter = ('status',)
    ordering = ('-created_at',)

admin.site.register(Document)
admin.site.register(DocumentAnalysis)

@admin.register(ProcessingLog)
class ProcessingLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'job', 'log_level', 'triad_type')
    list_filter = ('log_level', 'triad_type')
    search_fields = ('message',)

