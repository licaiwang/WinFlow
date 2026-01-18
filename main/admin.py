from django.contrib import admin
from main.models import Task,Stage

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        db_used = self.get_queryset(request).db
        extra_context = extra_context or {}
        extra_context['title'] = f"當前數據庫: {db_used}"
        return super().changelist_view(request, extra_context=extra_context)
    
@admin.register(Stage)
class Stagedmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        db_used = self.get_queryset(request).db
        extra_context = extra_context or {}
        extra_context['title'] = f"當前數據庫: {db_used}"
        return super().changelist_view(request, extra_context=extra_context)