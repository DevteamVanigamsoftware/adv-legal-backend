import projects
from django.db import models
import os
from django.conf import settings
from pgvector.django import VectorField

def upload_path(instance,filename):
    print("project while upload", instance)
    print("instance", instance.project.project_name, filename)
    return '/'.join([str(instance.project.project_name),"TBProcessed",filename])


class UserContractTypeMaster(models.Model):
    contract_type_name = models.CharField(max_length=250)
    contract_zuva_type = models.CharField(max_length=500, blank=True, null=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

class ProjectFile(models.Model):
    project = models.ForeignKey('projects.Projects', related_name="projectfile", on_delete=models.CASCADE, blank=True, null=True)
    file_path = models.FileField(upload_to=upload_path, max_length=1000)
    file_name = models.CharField(max_length=250)
    file_type = models.CharField(max_length=20)
    viewer_path = models.CharField(max_length=1000)
    pages = models.IntegerField(blank=True, null=True)
    zuva_file_id = models.CharField(max_length=50)
    file_status = models.CharField(max_length=150)
    height = models.IntegerField(blank=True, null=True)
    width = models.IntegerField(blank=True, null=True)
    contract_type = models.ForeignKey(UserContractTypeMaster, related_name="projectfile", on_delete=models.CASCADE, blank=True, null=True)
    user_contract_type = models.ForeignKey(UserContractTypeMaster, related_name="+", on_delete=models.CASCADE, blank=True, null=True)
    lock = models.BooleanField(default=False, blank=True, null=True)
    locked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        related_name="projectfile", 
        on_delete=models.CASCADE, 
        blank=True,
        null=True
    )
    language = models.CharField(max_length=50, blank=True, null=True)
    document_type = models.CharField(max_length=250, blank=True, null=True)
    clauses_text=models.JSONField(null=True,blank=True)
    embeddings_json = models.JSONField(null=True, blank=True)

class CatalogTable(models.Model):
    field_name = models.CharField(max_length=500)
    field_id = models.CharField(max_length=500)
    contract_type = models.CharField(max_length=500)
    original_prompt = models.TextField(blank=True, null=True)  # Add this field
    current_prompt = models.TextField(blank=True, null=True)  # Add this field
    field_full_clause = models.BooleanField(default=False)

class CatalogTableView(models.Model): 
    id = models.IntegerField(primary_key=True)
    catalog_id = models.IntegerField(null=True)
    json_file =models.CharField(max_length=100)
    project_names = models.CharField(blank=True, max_length=250, null=True)
    class Meta:
        managed = False
        db_table='catalog_view'
    

class UserContractTypeDetail(models.Model):
    user_contract_type_master = models.ForeignKey(UserContractTypeMaster, related_name="usercontracttypedetail", on_delete=models.CASCADE)
    # zuva_contract_type = models.CharField(max_length=500)
    field_name = models.CharField(max_length=500)
    field_id = models.CharField(max_length=250)
    created_at = models.DateTimeField(auto_now_add=True)
    current_prompt = models.TextField(max_length=800,blank=True, null=True)
    original_prompt = models.TextField(max_length=800,blank=True, null=True)
    field_full_clause = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

class CatalogFile(models.Model):
    # catalog_json = models.FileField(upload_to='Upload_file/Json', max_length=1000)
    catalog_name = models.CharField(max_length=250, blank=True, null=True)
    active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

class CatalogDetail(models.Model):
    user_contract_type_master = models.ForeignKey(UserContractTypeMaster, related_name="catalogdetail", on_delete=models.CASCADE)
    catalog_file = models.ForeignKey(CatalogFile, related_name="catalogdetail", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    
