import graphene
import pandas as pd 
from graphene_django.filter import DjangoFilterConnectionField
from django.db.models import Q
from graphene.relay.node import Node
from graphql_jwt.decorators import login_required
from django.contrib.auth.decorators import permission_required
from graphql import GraphQLError
from files.models import CatalogFile, ProjectFile, UserContractTypeMaster
from users.models import ExtendUser
from django.db.models import Count, Q
from .models import (  
    Projects, 
    UserProject, 
    DocData,  
    ProjectChart, 
    DoctypeChart, 
    FileStatusChart, 
    FileChart,
    Summary
)
from .mutation import ( 
    CreateUser, 
    CreationProjects, 
    ProjectsInput, 
    ProjectsType, 
    UpdateProjects, 
    UpdateUser, 
    DeactiveUser, 
    DeactiveProject,
    UpdateProject,
    VerifyEmail,
)
from .types import (
    DocDataType, 
    DoctypeChartType, 
    ProjectChartType, 
    FileChartType, 
    FileStatusChartType, 
    ProjectWithUserType, 
    UserProjectType, 
    UserWithProjectType,
    SummaryType,
    )
from .permissions import IsAuthenticatedOrReadOnly

class ProjectQueries(object):
    all_projects=graphene.List(ProjectsType)
    get_project=graphene.Field(ProjectsType, id=graphene.String(required=True))
    projects=DjangoFilterConnectionField(ProjectsType, searchValue=graphene.String(), search=graphene.String(), orderBy=graphene.List(of_type=graphene.String),  first=graphene.Int(), skip=graphene.Int())
    active_project = DjangoFilterConnectionField(ProjectsType, isactive=graphene.Boolean())
    project_with_user = DjangoFilterConnectionField(ProjectWithUserType, search=graphene.String())
    user_with_project = DjangoFilterConnectionField(UserWithProjectType, search=graphene.String())
    data_view = DjangoFilterConnectionField(DocDataType,project=graphene.String(), file=graphene.String())
    dataview_by_id = DjangoFilterConnectionField(DocDataType, file_id= graphene.String())
    project_barchart = graphene.List(ProjectChartType)
    file_barchart = graphene.List(FileChartType)
    doctype_piechart = graphene.List(DoctypeChartType)
    file_status_piechart = graphene.List(FileStatusChartType)
    assign_project_userid = DjangoFilterConnectionField(UserProjectType, id= graphene.String(), searchValue=graphene.String(), orderBy=graphene.List(of_type=graphene.String),  first=graphene.Int(), skip=graphene.Int())
    reviewed_projects = graphene.List(ProjectsType, userid=graphene.String(required=True))
    summary = graphene.List(SummaryType)
    # review_user_detail = DjangoFilterConnectionField(UserProjectType, project_id = graphene.String())

    # def resolve_review_user_detail(self, info, project_id):
    #     _, raw_pk = Node.from_global_id(project_id)
    #     qs = UserProject.objects.filter(project = raw_pk).filter(user__role='Reviewer')
    #     return qs

    def resolve_summary(self, info):
        summary = Summary.objects.first()

        if not summary:
            # If no summary record exists, create one
            summary = Summary(
                projects=Projects.objects.count(),
                files=ProjectFile.objects.count(),
                catalog=CatalogFile.objects.count(),
                contract_type=UserContractTypeMaster.objects.count(),
                reviewer_user=ExtendUser.objects.filter(role='Reviewer').count()
            )
            summary.save()
        else:
            # Update the existing record with the current counts
            summary.projects = Projects.objects.count()
            summary.files = ProjectFile.objects.count()
            summary.catalog = CatalogFile.objects.count()
            summary.contract_type = UserContractTypeMaster.objects.count()
            summary.reviewer_user = ExtendUser.objects.filter(role='Reviewer').count()
            summary.save()

        return [summary]

    def resolve_reviewed_projects(self, info, userid):
        _, raw_pk = Node.from_global_id(userid)
        user = ExtendUser.objects.get(id=raw_pk)
        Role = user.role
        print("Role", Role)
        file_status = "Review Completed"
        if Role == "Admin":
            qs = ProjectFile.objects.filter(file_status=file_status)
            projects = [pf.project for pf in qs]
            return projects
        else :
            qs = UserProject.objects.filter(Q(user=raw_pk), Q(project__projectfile__file_status=file_status))
            projects = [up.project for up in qs]
            return projects
    
    def resolve_get_project(self, info, id):
        if id:
            _, raw_pk = Node.from_global_id(id)
            qs = Projects.objects.get(pk=raw_pk)
            return qs
        
    
    def resolve_file_barchart(self, info):
        qs = FileChart.objects.all()
        return qs
    
    def resolve_file_status_piechart(self, info):
        qs = FileStatusChart.objects.all()
        return qs
    
    def resolve_doctype_piechart(self, info):
        qs = DoctypeChart.objects.all()
        return qs
    
    def resolve_project_barchart(self, info):
        qs = ProjectChart.objects.all()
        return qs

    def resolve_dataview_by_id(self, info, file_id, **kwargs):
        if file_id:
            _, file_pk = Node.from_global_id(file_id)
            # print(file_pk)
        qs= DocData.objects.filter(Q(file=file_pk)).all()
        return qs      

    def resolve_assign_project_userid(self, info, id, searchValue=None, first=None, skip=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy', None)
        _, pk = Node.from_global_id(id)
        print(pk)
        qs= UserProject.objects.filter(Q(user=pk)).all().order_by('-id')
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
            qs2 = UserProject.objects.filter(Q(project__project_name=searchValue))
            return qs2 
        return qs  

    def resolve_data_view(self,info,project=None, file=None, **kwargs):
        pro = Projects.objects.get(project_name=project)
        profile = ProjectFile.objects.get(project=pro,file_name=file)
        pro1 = DocData.objects.filter(project=pro).filter(file=profile)
        print("PRo, PROfile ->", pro, profile, pro1)
        return pro1


    # @login_required
    def resolve_all_projects(self, info):
        user = info.context.user
        print("user", user)
        if not info.context.user.is_authenticated:
            raise Exception("User not authenticated")
        return Projects.objects.all()

    # def resolve_projects(self, info, searchValue=None, search=None, first=None, skip=None, *args, **kwargs):
    #     orderBy =kwargs.get('orderBy',None)
    #     qs = Projects.objects.all().order_by('-id')
    #     if skip:
    #          qs=qs[skip:]
    #          return qs
    #     if first:
    #          qs=qs[:first]
    #          return qs
    #     if orderBy:
    #         qs1 = Projects.objects.order_by(*orderBy)
    #         return qs1 
    #     if search:
    #         print("search", search)
    #         _, raw_pk = Node.from_global_id(search)
    #         qs2 = Projects.objects.filter(Q(id__icontains=raw_pk))
    #         return qs2
    #     if searchValue:
    #         print("search", searchValue)
    #         qs2 = Projects.objects.filter(Q(project_name__icontains=searchValue))
    #         return qs2
    #     return Projects.objects.all()
    

    def resolve_projects(self, info, searchValue=None, search=None, first=None, skip=None, *args, **kwargs):
        orderBy = kwargs.get('orderBy', None)

        qs = Projects.objects.annotate(
            reviewed_files=Count(
                "projectfile",
                filter=Q(projectfile__file_status="Review Completed")
            )
        ).order_by('-id')

        if skip:
            return qs[skip:]
        if first:
            return qs[:first]
        if orderBy:
            return qs.order_by(*orderBy)
        if search:
            _, raw_pk = Node.from_global_id(search)
            return qs.filter(id__icontains=raw_pk)
        if searchValue:
            return qs.filter(project_name__icontains=searchValue)

        return qs

    def resolve_active_project(self, info, isactive=None):
        if isactive:
            qs2 = Projects.objects.filter(Q(active__icontains=isactive))
            return qs2
        return Projects.objects.all()

    def resolve_project_with_user(self, info, search=None):
        if search:
            _, raw_pk = Node.from_global_id(search)
            qs = Projects.objects.filter(Q(id__icontains=raw_pk))
            return qs
        return Projects.objects.all()
    
    def resolve_user_with_project(self, info, search=None):
        if search:
            _, raw_pk = Node.from_global_id(search)
            qs = ExtendUser.objects.filter(Q(id__icontains=raw_pk))
            return qs
        return ExtendUser.objects.all()

class ProjectMutations(graphene.ObjectType):
    create_projects=CreationProjects.Field()
    update_projects=UpdateProjects.Field()
    update_project=UpdateProject.Field()
    deactive_project= DeactiveProject.Field()
    create_user = CreateUser.Field()
    update_user = UpdateUser.Field()
    deactive_user = DeactiveUser.Field()
    verify_email = VerifyEmail.Field()