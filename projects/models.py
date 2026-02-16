from setting.models import ServiceDetail
from django.db import models
from django.conf import settings
from files.models import CatalogFile, ProjectFile, UserContractTypeMaster

class Projects(models.Model):
    project_name =models.CharField(max_length=50)
    project_id =models.IntegerField(blank=True, null=True)
    description =models.CharField(max_length=1500, blank=True)
    active = models.BooleanField(default=True)
    ocr = models.BooleanField(default=False, blank=True, null=True)
    repository_active=models.BooleanField(default=False,blank=True,null=True)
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
        related_name="projects",
    )
    catalog_file = models.ForeignKey(CatalogFile, related_name="projects", on_delete=models.SET_NULL, blank=True, null=True)
    default_contract_type = models.ForeignKey(UserContractTypeMaster, related_name="projects", on_delete=models.SET_NULL, blank=True, null=True)
    total_files = models.IntegerField(blank=True, null=True)
    date_format = models.CharField(max_length=25, blank=True)
    service = models.ForeignKey(ServiceDetail, related_name="projects", on_delete=models.SET_NULL, blank=True, null=True)


class UserProject(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        related_name="userprojects",
        on_delete=models.CASCADE,
    )
    project = models.ForeignKey(Projects, related_name="+", on_delete=models.CASCADE)
    file = models.ForeignKey(ProjectFile, blank=True, null=True, related_name="+", on_delete=models.SET_NULL)

class DocData(models.Model):
    project = models.ForeignKey(Projects, related_name="docdata", on_delete=models.CASCADE)
    file = models.ForeignKey(ProjectFile, related_name="docdata", on_delete=models.CASCADE)
    field_name = models.CharField(max_length=50, blank=True, null=True)
    field_id = models.CharField(max_length=50, blank=True, null=True)
    field_value = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    modified_at =models.DateTimeField(auto_now=True, blank=True, null=True)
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
        related_name="+",
    )


class DocDataAudit(models.Model):
    extract_field = models.ForeignKey(DocData, related_name="docdataaudit", on_delete=models.CASCADE)
    project = models.ForeignKey(Projects, related_name="docdataaudit", on_delete=models.CASCADE)
    file = models.ForeignKey(ProjectFile, related_name="docdataaudit", on_delete=models.CASCADE)
    field_name = models.CharField(max_length=50, blank=True, null=True)
    field_id = models.CharField(max_length=50, blank=True, null=True)
    field_value = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    modified_at =models.DateTimeField(auto_now=True, blank=True, null=True)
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
        related_name="+",
    )
    
class ProjectChart(models.Model): 
    id = models.IntegerField(primary_key=True)
    project = models.ForeignKey(Projects, related_name="projectchart", on_delete=models.CASCADE)
    contract_type = models.ForeignKey(UserContractTypeMaster, related_name="projectchart", on_delete=models.CASCADE, blank=True, null=True)
    count = models.IntegerField(blank=True, null=True)
    class Meta:
        managed = False
        db_table='barchart_project'

class DoctypeChart(models.Model): 
    id = models.IntegerField(primary_key=True)
    contract_type = models.ForeignKey(UserContractTypeMaster, related_name="doctypechart", on_delete=models.CASCADE, blank=True, null=True)
    count = models.IntegerField(blank=True, null=True)
    percentage = models.FloatField(blank=True, null=True)
    class Meta:
        managed = False
        db_table='piechart_doctype'

class FileStatusChart(models.Model): 
    id = models.IntegerField(primary_key=True)
    file_status = models.CharField(blank=True, max_length=150)
    count = models.IntegerField(blank=True, null=True)
    percentage = models.FloatField(blank=True, null=True)
    class Meta:
        managed = False
        db_table='piechart_filestatus'

class FileChart(models.Model): 
    id = models.IntegerField(primary_key=True)
    file_status = models.CharField(blank=True, max_length=150)
    contract_type = models.ForeignKey(UserContractTypeMaster, related_name="filechart", on_delete=models.CASCADE, blank=True, null=True)
    count = models.IntegerField(blank=True, null=True)
    class Meta:
        managed = False
        db_table='barchart_file'

class Summary(models.Model):
    projects = models.IntegerField()
    files = models.IntegerField()
    catalog = models.IntegerField()
    contract_type = models.IntegerField()
    reviewer_user = models.IntegerField()   

