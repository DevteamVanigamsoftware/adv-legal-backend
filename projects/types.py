from graphene_django.types import DjangoObjectType
import graphene
from .models import ( 
    Projects, 
    UserProject, 
    DocData, 
    ProjectChart, 
    DoctypeChart, 
    FileStatusChart, 
    FileChart,
    DocDataAudit,
    Summary,
)
from users.schema import UserType
from users.models import ExtendUser
from .mutation import ProjectsType
from legal.models import UserLegalCases

class UserProjectType(DjangoObjectType):
    class Meta:
        model = UserLegalCases
        filter_fields = {
            # 'project_id': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)
        
class ProjectChartType(DjangoObjectType):
    class Meta:
        model = ProjectChart

class FileChartType(DjangoObjectType):
    class Meta:
        model = FileChart
        
class DoctypeChartType(DjangoObjectType):
    class Meta:
        model = DoctypeChart
        
class FileStatusChartType(DjangoObjectType):
    class Meta:
        model = FileStatusChart

class DocDataType(DjangoObjectType):
    class Meta:
        model = DocData
        filter_fields = {
            # 'project_id': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)

class DocDataAuditType(DjangoObjectType):
    class Meta:
        model = DocDataAudit
        filter_fields = {
            # 'project_id': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)


class ProjectWithUserType(ProjectsType):    
    users = graphene.List(UserType)
    class Meta:
        model= Projects
        filter_fields = {
            'project_name': ['exact', 'icontains'], 
        }
        interfaces = (graphene.relay.Node,)

    def resolve_users(root: Projects, info):
        qs1 = UserProject.objects.filter(project=root.id)
        print("QS1", qs1.query)
        user = []
        for val in qs1:
            user.append(val.user)
        return user

class UserWithProjectType(UserType):    
    projects = graphene.List(ProjectsType)
    class Meta:
        model = ExtendUser
        filter_fields = {
            'email': ['exact', 'icontains'],
            'id': ['exact', 'icontains'], 
        }
        interfaces = (graphene.relay.Node,)
    
    def resolve_projects(root: ExtendUser, info):
        qs1 = UserProject.objects.filter(user=root.id)
        print("QS1", qs1.query)
        project = []
        for val in qs1:
            project.append(val.project)
        return project

class SummaryType(DjangoObjectType):
    class Meta:
        model = Summary