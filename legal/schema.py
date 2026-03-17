import graphene
from django.db.models import Q,Count
from legal.models import LegalCatalogDetail, LegalCatalogFile, LegalOffice,LegalCatalogTable, LegalUserContractTypeDetail,LegalUserContractTypeMaster,LegalCases,LegalFile, UserLegalCases
from graphene_django.types import DjangoObjectType
from django.db.models.functions import Trim
from graphene.relay.node import Node
from graphene_django.filter import DjangoFilterConnectionField
from graphene import Field
from users.models import ExtendUser

class LegalCasesType1(DjangoObjectType):
    class Meta:
        model= LegalCases
        filter_fields = {
            'id': ['exact', 'icontains'],
            'project_name': ['exact', 'icontains'], 
            'active' : ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)
        
class LegalType(DjangoObjectType):
    class Meta:
        model=LegalOffice
        fields='__all__'

class LegalCatalogTableType(DjangoObjectType):
    class Meta:
        model = LegalCatalogTable
        filter_fields = {
            'contract_type'
        }
class LegalUserContractTypeMasterType(DjangoObjectType):
    class Meta:
        model = LegalUserContractTypeMaster

class LegalUserContractTypeDetailType(DjangoObjectType):
    class Meta:
        model = LegalUserContractTypeDetail
        filter_fields = {
            # 'contract_type'
        }
        interfaces = (graphene.relay.Node,)

class LegalFileType(DjangoObjectType):
    class Meta:
        model = LegalFile
        filter_fields = { 
            'file_status': ['exact', 'icontains'],
            'file_name': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)

class LegalUserContractTypeDetailType1(DjangoObjectType):
    class Meta:
        model = LegalUserContractTypeDetail
        filter_fields = {
            # 'contract_type'
        }
        interfaces = (graphene.relay.Node,)

class LegalCatalogFileType(DjangoObjectType):
    class Meta:
        model = LegalCatalogFile

class LegalCatalogDetailType(DjangoObjectType):
    class Meta:
        model = LegalCatalogDetail
        
class UserLegalType(DjangoObjectType):
    class Meta:
        model = UserLegalCases
        filter_fields = {
            # 'project_id': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)

class LegalQueries(graphene.ObjectType):
    # legal_files = graphene.List(LegalType)
    active_legal_cases = DjangoFilterConnectionField(LegalCasesType1, isactive=graphene.Boolean())
    legal_files=DjangoFilterConnectionField(LegalFileType, id=graphene.String())
    filterd_legal_files=graphene.List(LegalType,id=graphene.Int(required=True))
    legal_all_catalog_fields = graphene.List(LegalCatalogTableType)
    legal_all_catalogs = graphene.List(LegalCatalogTableType)
    legal_all_contract_types = graphene.List(LegalUserContractTypeMasterType, search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    legal_get_contract = graphene.Field(LegalUserContractTypeMasterType, id=graphene.Int(required=True))
    legal_all_cases=graphene.List(LegalCasesType1)
    legal_cases=DjangoFilterConnectionField(LegalCasesType1, searchValue=graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String),  first=graphene.Int(), skip=graphene.Int())
    legal_get_case=graphene.Field(LegalCasesType1, id=graphene.String(required=True))
    legal_filess = DjangoFilterConnectionField(LegalFileType, projectId=graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    legal_viewer_file = graphene.Field(LegalFileType, id=graphene.String(required=True))
    legal_fields = DjangoFilterConnectionField(LegalUserContractTypeDetailType1, id=graphene.Int(), documenttype=graphene.String())
    legal_lock = DjangoFilterConnectionField(LegalFileType, id=graphene.String(), user_id=graphene.String())
    legal_all_catalogfiles = graphene.List(LegalCatalogFileType, search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    legal_active_catalogs = graphene.List(LegalCatalogFileType, isactive=graphene.Boolean())
    assign_legal_userid = DjangoFilterConnectionField(UserLegalType, id= graphene.String(), searchValue=graphene.String(), orderBy=graphene.List(of_type=graphene.String),  first=graphene.Int(), skip=graphene.Int())
    review_user_detail = DjangoFilterConnectionField(UserLegalType, project_id = graphene.String())
    user_legal_filess = DjangoFilterConnectionField(UserLegalType, projectId=graphene.String(), userId=graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    

    def resolve_review_user_detail(self, info, project_id):
        _, raw_pk = Node.from_global_id(project_id)
        qs = UserLegalCases.objects.filter(project = raw_pk).filter(user__role='Reviewer')
        return qs
    
    def resolve_legal_files(self,info,*args,**kwargs):
        return LegalOffice.objects.all()
    
    # def resolve_filterd_legal_files(self,info,id,*args,**kwargs):
    #     return LegalOffice.objects.filter(id=id)

    def resolve_active_legal_cases(self, info, isactive=None):
        if isactive:
            qs2 = LegalCases.objects.filter(Q(active__icontains=isactive))
            return qs2
        return LegalCases.objects.all()
    
    def resolve_legal_filess(self, info, search=None, first=None, skip=None, projectId=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        _, raw_pk = Node.from_global_id(projectId)
        print("Raw_pk", raw_pk)
        qs = LegalFile.objects.filter(Q(project=raw_pk)).order_by('-id')
        count = LegalFile.objects.filter(Q(project=raw_pk)).count()
        pro = LegalCases.objects.get(id=raw_pk)
        pro.total_files =count
        pro.save()
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = LegalFile.objects.filter(Q(project=raw_pk)).order_by(*orderBy)
            return qs1 
        if search:
            print("search", search)
            qs2 = LegalFile.objects.filter(Q(project=raw_pk)).filter(Q(file_name=search))
            return qs2
        return qs

    def resolve_all_file(self, info,filestatus=None, **kwargs):
        file_process = [status.get("status") for status in filestatus]
        qs = LegalFile.objects.exclude(file_status__in = file_process)
        return qs
    
    def resolve_legal_all_catalog_fields(self, info, **kwargs):
        qs = LegalCatalogTable.objects.annotate(trimmed_field_name=Trim('field_name')).distinct('trimmed_field_name').order_by('trimmed_field_name')
        print(qs.count())
        return qs

    def resolve_legal_all_contract_types(self, info, first=None, skip=None, search=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        qs = LegalUserContractTypeMaster.objects.all().order_by('-id')
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = LegalUserContractTypeMaster.objects.all().order_by(*orderBy)
            return qs1
        if search:
            print("search", search)
            qs2 = LegalUserContractTypeMaster.objects.filter(Q(contract_type_name=search))
            return qs2
        return LegalUserContractTypeMaster.objects.all()
    
    def resolve_legal_all_catalogs(self, info, **kwargs):
        qs = LegalCatalogTable.objects.exclude(contract_type__exact='').distinct('contract_type')
        return qs
    
    def resolve_legal_get_contract(self, info, id=None):
        qs = LegalUserContractTypeMaster.objects.get(id=id)
        return qs
    
    def resolve_legal_all_cases(self, info):
        return LegalCases.objects.all()
    

    def resolve_legal_cases(self, info, searchValue=None, search=None, first=None, skip=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        qs = LegalCases.objects.all().order_by('-id')
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = LegalCases.objects.order_by(*orderBy)
            return qs1 
        if search:
            print("search", search)
            _, raw_pk = Node.from_global_id(search)
            qs2 = LegalCases.objects.filter(Q(id__icontains=raw_pk))
            return qs2
        if searchValue:
            print("search", searchValue)
            qs2 = LegalCases.objects.filter(Q(project_name__icontains=searchValue))
            return qs2
        return LegalCases.objects.all()
    
    def resolve_legal_get_case(self, info, id):
        if id:
            _, raw_pk = Node.from_global_id(id)
            qs = LegalCases.objects.get(pk=raw_pk)
            return qs
        
    def resolve_legal_viewer_file(self, info, id=None):
        if id:
            _, raw_pk = Node.from_global_id(id)
            print("Raw_pk", raw_pk)
            qs = LegalFile.objects.get(id=raw_pk)
            return qs
        return LegalFile.objects.all()
    
    def resolve_legal_fields(self, info, documenttype=None, **kwargs):
        print("documentType", documenttype)

        # Filter the master type first
        contract_types = LegalUserContractTypeMaster.objects.filter(
            contract_type_name=documenttype
        )

        if contract_types.exists():
            return LegalUserContractTypeDetail.objects.filter(
                user_contract_type_master__in=contract_types
            )

        return LegalUserContractTypeDetail.objects.none()

    def resolve_legal_lock(self, info, id=None, user_id=None, **kwargs):
        if id:
            _, raw_pk = Node.from_global_id(id)
            _, user = Node.from_global_id(user_id)
            dtype = LegalFile.objects.filter(id=raw_pk)
            lockfile = LegalFile.objects.get(id=raw_pk)
            lockfile.file_status = "Being Reviewed"
            lockfile.lock = True
            lockfile.locked_by_id = user
            lockfile.save() 
            return dtype
        return LegalFile.objects.all()
    
    def resolve_legal_all_catalogfiles(self, info, first=None, skip=None, search=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        qs = LegalCatalogFile.objects.all().order_by('-id')
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = LegalCatalogFile.objects.all().order_by(*orderBy)
            return qs1
        if search:
            print("search", search)
            qs2 = LegalCatalogFile.objects.filter(Q(catalog_name=search))
            return qs2
        return LegalCatalogFile.objects.all()
    
    def resolve_legal_active_catalogs(self, info, isactive=None):
        qs2 = LegalCatalogFile.objects.filter(Q(active=isactive))
        return qs2
    
    def resolve_assign_legal_userid(self, info, id, searchValue=None, first=None, skip=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy', None)
        _, pk = Node.from_global_id(id)
        print(pk)
        qs= UserLegalCases.objects.filter(Q(user=pk)).all().order_by('-id')
        # print("assign detail", qs)
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = qs.order_by(*orderBy)
            return qs1 
        if searchValue:
            print("search", searchValue)
            qs2 = UserLegalCases.objects.filter(Q(project__project_name=searchValue))
            return qs2 
        return qs  
    
    def resolve_user_legal_filess(self, info, search=None, first=None, skip=None, projectId=None, userId=None, *args, **kwargs):
        orderBy = kwargs.get('orderBy', None)
        _, raw_project_pk = Node.from_global_id(projectId)
        _, raw_user_pk = Node.from_global_id(userId)
        print(raw_project_pk, raw_user_pk)
        # Retrieve the associated Project and User records
        project = LegalCases.objects.get(id=raw_project_pk)
        user = ExtendUser.objects.get(id=raw_user_pk)
        print(user, project)
        # Filter UserProject records based on both project and user
        qs = UserLegalCases.objects.filter(Q(project=project, user=user)).order_by('-id')
        print("qs", qs)
       
        if skip:
            qs = qs[skip:]
        if first:
            qs = qs[:first]
        if orderBy:
            qs = qs.order_by(*orderBy)
        if search:
            print("search", search)
            qs = qs.filter(Q(file__file_name__icontains=search))

        return qs