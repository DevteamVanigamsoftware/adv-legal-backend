from projects.types import UserProjectType
import graphene 
from projects.models import Projects, UserProject
from .models import (
    CatalogDetail,
    ProjectFile, 
    UserContractTypeDetail,  
    CatalogTable, 
    CatalogTableView,
    UserContractTypeMaster,
    CatalogFile,
)
from django.db.models import Q, Count
from graphene_django.filter import DjangoFilterConnectionField
from graphql_jwt.decorators import login_required
from .types import (
    ProjectFileType, 
    CatalogTableType, 
    CatalogTableViewType,
    UserContractTypeMasterType,
    CatalogFileType,
    UserContractTypeDetailType,
)
from .mutation import CreateContract, DeleteCatalog, DeleteFile, DeleteUserContract, FileStatusMutation, UnlockFileMutation, UpdateContract, UserAssignedMutation, UserContract
from graphene.relay.node import Node
from django.db.models import Func
from users.models import ExtendUser

class Trim(Func):
    function = 'TRIM'
    template = "%(function)s(%(expressions)s)"

        
class StatusInput(graphene.InputObjectType):
    status = graphene.String(required=True)


class FilesQueries(graphene.ObjectType):
    files_detail = graphene.List(ProjectFileType)
    all_file = DjangoFilterConnectionField(ProjectFileType, filestatus = graphene.List(StatusInput, required=True))
    file_status = graphene.List(ProjectFileType)
    files = DjangoFilterConnectionField(ProjectFileType, id=graphene.String())
    filess = DjangoFilterConnectionField(ProjectFileType, projectId=graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    chart_files = DjangoFilterConnectionField(ProjectFileType, value=graphene.String(), piechart= graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    barchart_files = DjangoFilterConnectionField(ProjectFileType, value=graphene.String(), barchart= graphene.String(), classification_type= graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    file = DjangoFilterConnectionField(ProjectFileType, id=graphene.String())
    fields = DjangoFilterConnectionField(UserContractTypeDetailType, id=graphene.Int(), documenttype=graphene.String())
    lock = DjangoFilterConnectionField(ProjectFileType, id=graphene.String(), user_id=graphene.String())
    all_catalogs = graphene.List(CatalogTableType)
    all_catalog_fields = graphene.List(CatalogTableType)
    all_catalog_files = graphene.List(CatalogTableViewType)
    all_contract_types = graphene.List(UserContractTypeMasterType, search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    all_catalogfiles = graphene.List(CatalogFileType, search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    active_catalogs = graphene.List(CatalogFileType, isactive=graphene.Boolean())
    viewer_file = graphene.Field(ProjectFileType, id=graphene.String(required=True))
    get_contract = graphene.Field(UserContractTypeMasterType, id=graphene.Int(required=True))
    get_catalog = graphene.Field(CatalogFileType, id=graphene.Int(required=True))
    list_files = graphene.List(ProjectFileType,
                               projectid=graphene.String(),
                               contracttype=graphene.String(),
                               filestatus=graphene.String())
    process_all_file = DjangoFilterConnectionField(ProjectFileType, projectId=graphene.String())
    get_contract_fields = DjangoFilterConnectionField(UserContractTypeDetailType, file_id=graphene.String())
    user_files = DjangoFilterConnectionField(UserProjectType)
    assign_user_file = DjangoFilterConnectionField(UserProjectType, file_id=graphene.String())
    user_filess = DjangoFilterConnectionField(UserProjectType, projectId=graphene.String(), userId=graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String), first=graphene.Int(), skip=graphene.Int())
    list_files_status = graphene.List(ProjectFileType,
                               projectid=graphene.String(),
                               filestatus=graphene.List(graphene.String))

    def resolve_list_files_status(self, info, projectid, filestatus=None):
        _, raw_pk = Node.from_global_id(projectid)
        project = Projects.objects.get(id=raw_pk)
        print("projectId", project)
        print("filestatus", filestatus)
        # Fetch files based on the list of file statuses
        if filestatus and "All" not in filestatus:
            files = ProjectFile.objects.filter(project=project, file_status__in=filestatus)
            print("files if", files)
        else:
            # If "All" or no specific statuses are provided, fetch all files for the project
            files = ProjectFile.objects.filter(project=project)
            print("files else", files)
        return files

    def resolve_user_filess(self, info, search=None, first=None, skip=None, projectId=None, userId=None, *args, **kwargs):
        orderBy = kwargs.get('orderBy', None)
        _, raw_project_pk = Node.from_global_id(projectId)
        _, raw_user_pk = Node.from_global_id(userId)
        print(raw_project_pk, raw_user_pk)
        # Retrieve the associated Project and User records
        project = Projects.objects.get(id=raw_project_pk)
        user = ExtendUser.objects.get(id=raw_user_pk)
        print(user, project)
        # Filter UserProject records based on both project and user
        qs = UserProject.objects.filter(Q(project=project, user=user)).order_by('-id')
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

    def resolve_assign_user_file(self, info, file_id):
        _, raw_pk = Node.from_global_id(file_id)
        print("raw_pk assign user", raw_pk)
        qs = UserProject.objects.filter(file=raw_pk)
        print("assign user qs", qs)
        return qs

    def resolve_user_files(self, info):
        return UserProject.objects.all()
    
    def resolve_get_contract_fields(self, info, file_id):
        _, raw_pk = Node.from_global_id(file_id)
        file = ProjectFile.objects.filter(id=raw_pk)
        values = file.values_list("file_path","project","user_contract_type", flat=False)
        print(values)
        Detail = [] 
        for value in values:
            Detail.append(value)
        print(Detail)
        for val in Detail:
            userCtype = val[2]
            if userCtype is None:
                DefaultType = Projects.objects.get(id=val[1]).default_contract_type.id
                print("default-type", DefaultType)
                contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master= DefaultType)
                return contract_type
            else: 
                print(userCtype)
                userctype_id = UserContractTypeMaster.objects.get(id=userCtype)
                print("Field", userctype_id )
                contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master=userctype_id)
                return contract_type

    def resolve_process_all_file(self, info, projectId):
        _, raw_pk = Node.from_global_id(projectId)
        files = ProjectFile.objects.filter(project=raw_pk, file_status="To be Processed")
        return files
        
    
    def resolve_list_files(self, info, projectid, contracttype=None, filestatus=None):
        _, raw_pk = Node.from_global_id(projectid)
        project = Projects.objects.get(id=raw_pk)

        # Fetch files based on the contract type or all contract types
        if contracttype == "All":
            files = ProjectFile.objects.filter(project=project, file_status=filestatus)
        else:
            # Fetch files associated with the specific contract type and file status
            files = ProjectFile.objects.filter(project=project, file_status=filestatus, contract_type__contract_type_name=contracttype)
        return files
   
    def resolve_get_contract(self, info, id=None):
        qs = UserContractTypeMaster.objects.get(id=id)
        return qs
    
    def resolve_get_catalog(self, info, id=None):
        qs = CatalogFile.objects.get(id=id)
        return qs

    def resolve_fields(self, info, id=None, documenttype=None, **kwargs):
        print("id, documentType", id, documenttype)
        contractType = CatalogDetail.objects.filter(catalog_file=id).filter(user_contract_type_master__contract_type_name=documenttype)
        print("contractType", contractType)
        if contractType.count() != 0:
            contract_type = contractType.values_list("user_contract_type_master", flat=True)
            for contract in contract_type:
                qs2 = UserContractTypeDetail.objects.filter(user_contract_type_master= contract)
                return qs2
        return contractType

    def resolve_active_catalogs(self, info, isactive=None):
        qs2 = CatalogFile.objects.filter(Q(active=isactive))
        return qs2
    
    # # @login_required
    def resolve_lock(self, info, id=None, user_id=None, **kwargs):
        if id:
            _, raw_pk = Node.from_global_id(id)
            _, user = Node.from_global_id(user_id)
            dtype = ProjectFile.objects.filter(id=raw_pk)
            lockfile = ProjectFile.objects.get(id=raw_pk)
            lockfile.file_status = "Being Reviewed"
            lockfile.lock = True
            lockfile.locked_by_id = user
            lockfile.save() 
            return dtype
        return ProjectFile.objects.all()

    def resolve_file(self, info, id=None, **kwargs):
        if id:
            _, raw_pk = Node.from_global_id(id)
            dtype = ProjectFile.objects.filter(Q(id=raw_pk))
            return dtype
        return ProjectFile.objects.all()

    def resolve_files_detail(self, info, **kwargs):
        return ProjectFile.objects.all()
    
    def resolve_all_file(self, info,filestatus=None, **kwargs):
        file_process = [status.get("status") for status in filestatus]
        qs = ProjectFile.objects.exclude(file_status__in = file_process)
        return qs

    def resolve_file_status(self, info):    
        qs = ProjectFile.objects.values('project_name', 'file_status').annotate(project=Count('project_name'), file=Count('file_status'))
        return qs
    
    def resolve_all_catalog_files(self, info):
        return CatalogTableView.objects.all()
    
    def resolve_all_catalogfiles(self, info, first=None, skip=None, search=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        qs = CatalogFile.objects.all().order_by('-id')
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = CatalogFile.objects.all().order_by(*orderBy)
            return qs1
        if search:
            print("search", search)
            qs2 = CatalogFile.objects.filter(Q(catalog_name=search))
            return qs2
        return CatalogFile.objects.all()

    def resolve_all_catalogs(self, info, **kwargs):
        qs = CatalogTable.objects.exclude(contract_type__exact='').distinct('contract_type')
        return qs

    def resolve_all_catalog_fields(self, info, **kwargs):
        qs = CatalogTable.objects.annotate(trimmed_field_name=Trim('field_name')).distinct('trimmed_field_name').order_by('trimmed_field_name')
        print(qs.count())
        return qs

    def resolve_chart_files(self, info, value=None, piechart=None, search=None, first=None, skip=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        if piechart == 'file_status':
            qs2 = ProjectFile.objects.filter(Q(file_status=value)).order_by('-id')
            if skip:
                qs2=qs2[skip:]
                return qs2
            if first:
                qs2=qs2[:first]
                return qs2
            if orderBy:
                qs1 = qs2.order_by(*orderBy)
                return qs1 
            if search:
                print("search", search)
                qs2 = qs2.filter(Q(file_name=search))
                return qs2

        else:
            if value == 'Yet to be Processed':
                qs2 = ProjectFile.objects.filter(contract_type_id__isnull=True).order_by('-id')
            else:
                qs2 = ProjectFile.objects.filter(Q(contract_type__contract_type_name=value)).order_by('-id')
            if skip:
                qs2=qs2[skip:]
                return qs2
            if first:
                qs2=qs2[:first]
                return qs2
            if orderBy:
                qs1 = qs2.order_by(*orderBy)
                return qs1 
            if search:
                print("search", search)
                qs2 = qs2.filter(Q(file_name=search))
                return qs2

        return qs2

    def resolve_barchart_files(self, info, value=None, barchart=None, classification_type=None, search=None, first=None, skip=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        if barchart == 'file_status':
            print("classification type", classification_type)
            if classification_type == 'Yet to be Processed':
                qs2 = ProjectFile.objects.filter(file_status=value, contract_type_id__isnull=True).order_by('-id')
            else:
                qs2 = ProjectFile.objects.filter(Q(file_status=value)).filter(Q(contract_type__contract_type_name=classification_type)).order_by('-id')

            if skip:
                qs2=qs2[skip:]
                return qs2
            if first:
                qs2=qs2[:first]
                return qs2
            if orderBy:
                qs1 = qs2.order_by(*orderBy)
                return qs1 
            if search:
                print("search", search)
                qs2 = qs2.filter(Q(file_name=search))
                return qs2

        else:
            if classification_type == 'Yet to be Processed':
                qs2 = ProjectFile.objects.filter(project__project_name=value, contract_type_id__isnull=True).order_by('-id')
            else:
                qs2 = ProjectFile.objects.filter(Q(project__project_name=value)).filter(Q(contract_type__contract_type_name=classification_type)).order_by('-id')
            if skip:
                qs2=qs2[skip:]
                return qs2
            if first:
                qs2=qs2[:first]
                return qs2
            if orderBy:
                qs1 = qs2.order_by(*orderBy)
                return qs1 
            if search:
                print("search", search)
                qs2 = qs2.filter(Q(file_name=search))
                return qs2
        return qs2

    def resolve_files(self, info, id=None):
        if id:
            _, raw_pk = Node.from_global_id(id)
            qs2 = ProjectFile.objects.filter(Q(project=raw_pk))
            count = qs2.count()
            pro = Projects.objects.get(id=raw_pk)
            pro.total_files =count
            return qs2
        return ProjectFile.objects.all()
    
    def resolve_filess(self, info, search=None, first=None, skip=None, projectId=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        _, raw_pk = Node.from_global_id(projectId)
        print("Raw_pk", raw_pk)
        qs = ProjectFile.objects.filter(Q(project=raw_pk)).order_by('-id')
        count = ProjectFile.objects.filter(Q(project=raw_pk)).count()
        pro = Projects.objects.get(id=raw_pk)
        pro.total_files =count
        pro.save()
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = ProjectFile.objects.filter(Q(project=raw_pk)).order_by(*orderBy)
            return qs1 
        if search:
            print("search", search)
            qs2 = ProjectFile.objects.filter(Q(project=raw_pk)).filter(Q(file_name=search))
            return qs2
        return qs
    
    def resolve_viewer_file(self, info, id=None):
        if id:
            _, raw_pk = Node.from_global_id(id)
            print("Raw_pk", raw_pk)
            qs = ProjectFile.objects.get(id=raw_pk)
            return qs
        return ProjectFile.objects.all()
    
    def resolve_all_contract_types(self, info, first=None, skip=None, search=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        qs = UserContractTypeMaster.objects.all().order_by('-id')
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = UserContractTypeMaster.objects.all().order_by(*orderBy)
            return qs1
        if search:
            print("search", search)
            qs2 = UserContractTypeMaster.objects.filter(Q(contract_type_name=search))
            return qs2
        return UserContractTypeMaster.objects.all()


class FilesMutations(graphene.ObjectType):
    unlock_file = UnlockFileMutation.Field()
    file_status = FileStatusMutation.Field()
    create_contract = CreateContract.Field()
    user_contract_type = UserContract.Field()
    delete_user_contract = DeleteUserContract.Field()
    delete_catalogfile = DeleteCatalog.Field()
    update_contract = UpdateContract.Field()
    delete_file = DeleteFile.Field()
    user_assign = UserAssignedMutation.Field()
