from django.db import models
from django.contrib.auth.models import AbstractUser
from customers.models import Client
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth import get_user_model
import jwt
import base64
import json

def upload_profile_picture_path(instance, filename):
    username = instance.username
    return f'ProfilePictures/{username}/{filename}'

def get_tenant_for_token(token):
    try:
        # Extract base64-encoded part (before first colon)
        base64_part = token.split(":")[0]

        # Add base64 padding if needed
        missing_padding = len(base64_part) % 4
        if missing_padding:
            base64_part += "=" * (4 - missing_padding)

        # Decode JSON payload
        decoded_bytes = base64.urlsafe_b64decode(base64_part)
        payload_json = decoded_bytes.decode('utf-8')
        payload = json.loads(payload_json)
        
        print("payload", payload)

        username = payload.get("username")
        print("username", username)
        tenant_map = ExtendUser.objects.get(username=username)
        return tenant_map.tenant
    except Exception:
        return None

class ExtendUser(AbstractUser):

    tenant = models.ForeignKey(
        Client, related_name="tenant", on_delete=models.CASCADE, null=True, blank=True
    )
    email = models.EmailField(unique=True, blank=False, max_length=255, verbose_name="email")
    role = models.CharField(max_length=256, blank=True)
    modified_at =models.DateTimeField(auto_now=True, blank=True)
    verified = models.BooleanField(default=False)
    profile_picture = models.ImageField(upload_to=upload_profile_picture_path, blank=True, null=True)

    USERNAME_FIELD = "username"
    EMAIL_FIELD = "email"

class UserSignUpDetails(models.Model):
    company_name = models.CharField(max_length=200,blank=True,null=True)
    company_website = models.CharField(max_length=200,blank=True,null=True)
    country = models.CharField(max_length=100,blank=True,null=True)
    full_name= models.CharField(max_length=200,blank=True,null=True)
    email= models.EmailField(unique=False,blank=True,max_length=300,verbose_name="user_email")
    phone_number = models.CharField(max_length=15,blank=True,null=True)
    job_title = models.CharField(max_length=200,blank=True,null=True)
    preffered_language =models.CharField(max_length=100,blank=True,null=True)
    document_volume = models.IntegerField(blank=True,null=True)
    use_case = models.CharField(max_length=250,blank=True,null=True)
    is_viewed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=15,default='pending')