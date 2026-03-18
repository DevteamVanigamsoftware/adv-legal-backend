from django_tenants.models import TenantMixin, DomainMixin
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta

class Client(TenantMixin):
    name = models.CharField(max_length=100)
    paid_until = models.DateField(null=True, blank=True, default=timezone.now() + timedelta(days=180)) # 6 month since create.
    on_trial = models.BooleanField(default=True, blank=True)
    created_on = models.DateField(auto_now_add=True)


    auto_create_schema = False

class Domain(DomainMixin):     
    pass



