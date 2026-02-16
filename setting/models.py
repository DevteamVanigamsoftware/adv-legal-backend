from django.db import models
from django.conf import settings

class SiteSettings(models.Model):
    company_name =models.CharField(max_length=50)
    company_logo =models.ImageField(upload_to='Upload_file/Logo', max_length=1000, blank=True, null=True)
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
        related_name="settings",
    )

class ServiceMaster(models.Model):
    service_name = models.CharField(max_length=25)
    active = models.BooleanField(default=False)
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
        related_name="servicemaster",
    )

class ServiceDetail(models.Model):
    service = models.ForeignKey(ServiceMaster, on_delete=models.CASCADE)
    service_api_url = models.URLField(max_length=100, blank=True, null=True) 
    service_api_key = models.CharField(max_length=400, blank=True, null=True)
    access_key = models.CharField(max_length=200, blank=True, null=True)
    region_name = models.CharField(max_length=100, blank=True, null=True)
    secret_key = models.CharField(max_length=200, blank=True, null=True)
    description =models.CharField(max_length=1500, blank=True)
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
        related_name="servicedetail",
    )
