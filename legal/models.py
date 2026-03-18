from django.db import models
from django.conf import settings
# Create your models here.
def upload_path(instance,filename):
    print("project while upload", instance)
    print("instance", instance.project.project_name, filename)
    return '/'.join([str(instance.project.project_name),"TBProcessed",filename])

class LegalOffice(models.Model):
    filename=models.CharField(max_length=300,null=True,blank=True)
    filepath=models.CharField(max_length=500,null=True,blank=True)
    summarizationText=models.JSONField()
    created_by=models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name='+'
    )

    modified_by=models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        related_name='legaloffice',
        on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)
    modified_at =models.DateTimeField(auto_now=True)
    

class LegalUserContractTypeMaster(models.Model):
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

class LegalUserContractTypeDetail(models.Model):
    user_contract_type_master = models.ForeignKey(LegalUserContractTypeMaster, related_name="legalusercontracttypedetail", on_delete=models.CASCADE)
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


class LegalCatalogTable(models.Model):
    field_name = models.CharField(max_length=500)
    field_id = models.CharField(max_length=500)
    contract_type = models.CharField(max_length=500)
    original_prompt = models.TextField(blank=True, null=True)  # Add this field
    current_prompt = models.TextField(blank=True, null=True)  # Add this field
    field_full_clause = models.BooleanField(default=False)


class LegalCatalogFile(models.Model):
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

class LegalCatalogDetail(models.Model):
    user_contract_type_master = models.ForeignKey(LegalUserContractTypeMaster, related_name="legalcatalogdetail", on_delete=models.CASCADE)
    catalog_file = models.ForeignKey(LegalCatalogFile, related_name="legalcatalogdetail", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )


class LegalFile(models.Model):
    project = models.ForeignKey('legal.LegalCases', related_name="legalfile", on_delete=models.CASCADE, blank=True, null=True)
    file_path = models.FileField(upload_to=upload_path, max_length=1000)
    file_name = models.CharField(max_length=250)
    file_type = models.CharField(max_length=20)
    viewer_path = models.CharField(max_length=150)
    pages = models.IntegerField(blank=True, null=True)
    zuva_file_id = models.CharField(max_length=50)
    file_status = models.CharField(max_length=150)
    height = models.IntegerField(blank=True, null=True)
    width = models.IntegerField(blank=True, null=True)
    contract_type = models.ForeignKey(LegalUserContractTypeMaster, related_name="legalfile", on_delete=models.CASCADE, blank=True, null=True)
    user_contract_type = models.ForeignKey(LegalUserContractTypeMaster, related_name="+", on_delete=models.CASCADE, blank=True, null=True)
    lock = models.BooleanField(default=False, blank=True, null=True)
    locked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        related_name="legalfile", 
        on_delete=models.CASCADE, 
        blank=True,
        null=True
    )
    language = models.CharField(max_length=50, blank=True, null=True)
    document_type = models.CharField(max_length=250, blank=True, null=True)
    clauses_text=models.JSONField(null=True,blank=True)
    embeddings_json = models.JSONField(null=True, blank=True)
    summarizationText=models.JSONField(null=True)

class LegalCases(models.Model):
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
        related_name="legalcases",
    )
    catalog_file = models.ForeignKey(LegalCatalogFile, related_name="legalcases", on_delete=models.SET_NULL, blank=True, null=True)
    default_contract_type = models.ForeignKey(LegalUserContractTypeMaster, related_name="legalcases", on_delete=models.SET_NULL, blank=True, null=True)
    total_files = models.IntegerField(blank=True, null=True)
    date_format = models.CharField(max_length=25, blank=True)
    # service = models.ForeignKey(ServiceDetail, related_name="projects", on_delete=models.SET_NULL, blank=True, null=True)
    chronology=models.JSONField(null=True,blank=True)



class UserLegalCases(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        related_name="legalusercases",
        on_delete=models.CASCADE,
    )
    project = models.ForeignKey(LegalCases, related_name="+", on_delete=models.CASCADE)
    file = models.ForeignKey(LegalFile, blank=True, null=True, related_name="+", on_delete=models.SET_NULL)

class ChatHistory(models.Model):
    legal_case=models.ForeignKey(LegalCases,on_delete=models.CASCADE)
    question=models.TextField()
    answer=models.TextField()
    created_at=models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )