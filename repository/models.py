from django.db import models
from projects.models import Projects,ProjectFile
from django.conf import settings
# Create your models here.
class Repository(models.Model):
    project=models.ForeignKey(Projects,on_delete=models.CASCADE,blank=True,null=True,related_name='repositroy_project')
    created_at = models.DateTimeField(auto_now_add=True)
    modified_at =models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    modified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="repositroy",
    )
    contract_name=models.CharField(max_length=300,null=True,blank=True)
    clauses_text = models.JSONField(null=True,blank=True)
    file_path = models.CharField(max_length=500,null=True,blank=True)
    parties = models.CharField(max_length=300,null=True,blank=True)
    Expirey_date = models.CharField(max_length=300,null=True,blank=True)
    Effective_date=models.CharField(max_length=300,null=True,blank=True)
    document_name=models.CharField(max_length=300,null=True,blank=True)
    # project_id = models.ForeignKey(ProjectFile, on_delete=models.CASCADE,related_name='Repository_project_file',null=True,blank=True)
    


class NotificationRule(models.Model):
    rule_type = models.CharField(max_length=100, choices=[
        ("EXPIRY_REMINDER", "Expiry Reminder"),
        ("PAYMENT_DUE", "Payment Due"),
        ("COMPLIANCE", "Compliance"),
        ("PERFORMANCE", "Performance Milestone"),
        ("AMENDMENT", "Amendment Request"),
        ("RISK", "Risk Clause Trigger"),
        ("AUDIT", "Review/Audit Schedule"),
    ])
    days_before = models.IntegerField(default=15)
    enabled = models.BooleanField(default=True)
    notification_email = models.EmailField(null=True, blank=True)

    
    
class Notification(models.Model):
    repository = models.ForeignKey(Repository, on_delete=models.CASCADE)
    rule_type = models.CharField(max_length=100)
    title = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    filename=models.CharField(max_length=255,blank=True,null=True)
