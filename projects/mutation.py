import datetime
from users.models import ExtendUser
from graphene_django.types import DjangoObjectType
import graphene
from .models import Projects, UserProject
from customers.models import Client
import os
import posixpath
from users.schema import UserType
from aavanam.settings import FRONTEND_LOCATION
from graphene.relay.node import Node
from django.db import connection
from sqlalchemy import create_engine
from django.core.mail import send_mail
from django.conf import settings
from django_tenants.utils import schema_context, connection as connect
from repository.models import Repository
from files.models import ProjectFile
from legal.models import LegalCases, UserLegalCases

# class ProjectsType(DjangoObjectType):
#     class Meta:
#         model= Projects
#         filter_fields = {
#             'id': ['exact', 'icontains'],
#             'project_name': ['exact', 'icontains'], 
#             'active' : ['exact', 'icontains'],
#         }
#         interfaces = (graphene.relay.Node,)

class ProjectsType(DjangoObjectType):
    progress = graphene.Int()

    class Meta:
        model = Projects
        filter_fields = {
            'id': ['exact', 'icontains'],
            'project_name': ['exact', 'icontains'], 
            'active': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)

    def resolve_progress(self, info):
        total_files = self.total_files or 0

        if total_files == 0:
            return 0

        reviewed_count = ProjectFile.objects.filter(
            project_id=self.id,
            file_status="Review Completed"
        ).count()

        return round((reviewed_count / total_files) * 100)

class UserInput(graphene.InputObjectType):
    user_id = graphene.String(required=True)
    # user_email = graphene.String(required=True)

class ProjectInput(graphene.InputObjectType):
    assign_user = graphene.List(UserInput, required=True)
    project_name=graphene.String()   
    description = graphene.String()
    date_format = graphene.String(required=True)
    active=graphene.Boolean()
    ocr=graphene.Boolean()
    classification_file_id = graphene.Int()
    default_contract_type_id = graphene.Int()
    service_id = graphene.String()
    repository_active=graphene.Boolean()


class ProjectsInput(graphene.InputObjectType):
    project_id = graphene.String(required=True)
    # project_name = graphene.String(required=True)

class UsersInput(graphene.InputObjectType):
    assign_project = graphene.List(ProjectsInput, required=True)
    email=graphene.String()   
    # password = graphene.String()
    username = graphene.String()
    firstname = graphene.String()
    lastname = graphene.String()
    role = graphene.String(required=True)
    active=graphene.Boolean()

class UpdateProjectUserInput(graphene.InputObjectType):
    # id = graphene.Int(required=True)
    project_name=graphene.String(required=True)   
    description = graphene.String()
    classification_file_id = graphene.Int()
    active = graphene.Boolean()
    assign_user = graphene.List(UserInput, required=True)

class UpdateProjectUserInput1(graphene.InputObjectType):
    # id = graphene.Int(required=True)
    project_name=graphene.String(required=True)   
    description = graphene.String()
    classification_file_id = graphene.Int()
    default_contract_type_id = graphene.Int()
    active = graphene.Boolean()
    ocr = graphene.Boolean()
    assign_user = graphene.List(UserInput, required=True)
    service_id = graphene.String()

class UpdateUserProjectInput(graphene.InputObjectType):
    id = graphene.String(required=True)
    assign_project = graphene.List(ProjectsInput, required=True)
    email=graphene.String(required=True)   
    active=graphene.Boolean()
    username = graphene.String()
    firstname = graphene.String()
    lastname = graphene.String()

class CreationProjects(graphene.Mutation):
    projects=graphene.Field(ProjectsType)

    class Arguments:
        input = ProjectInput(required=True)

    def mutate(self, info, input):
        user = info.context.user.id
        print("user_value", user)
        vals = input.assign_user
        id = input.service_id
        print("id", id)
        current_tenant = connect.tenant
        schema_name = connect.schema_name
        print('current schema name ',current_tenant)
        print('schema name ',schema_name)
        _, raw_pk = Node.from_global_id(id)
        pro = Projects.objects.create(project_name = input.project_name, 
                                      description = input.description,
                                      date_format = input.date_format, 
                                      active=input.active, 
                                      ocr=input.ocr,
                                      repository_active=input.repository_active,
                                      catalog_file_id=input.classification_file_id, 
                                      default_contract_type_id=input.default_contract_type_id,
                                      service_id= raw_pk,
                                      created_by_id=user,
                                      modified_by_id=user)
        
       
        pro.save()
        if pro.repository_active:
            repo=Repository.objects.create(
                project_id=pro.id
            )

            repo.save()

        
        name = pro.project_name
        print("project_name", name)
        directory1 = os.getcwd()
        print(directory1)
        basepath=directory1.replace(os.sep, posixpath.sep)
        print(basepath)
        newpath = FRONTEND_LOCATION.replace(os.sep, posixpath.sep)
        print(newpath)
        os.makedirs(os.path.join(newpath, schema_name, name))
        print("project_value", pro)
        data = pro.id
        print("project_id", data)
        pro.project_id = data
        pro.total_files = 0
        pro.save()
        user_ids = [Node.from_global_id(user_id.get("user_id"))[1] for user_id in vals]
        users = ExtendUser.objects.filter(id__in=user_ids)
        pro_user = [UserProject(user = user, project = pro) for user in users]
        UserProject.objects.bulk_create(pro_user)
        return CreationProjects(projects=pro)

class UpdateProjects(graphene.Mutation):
    projects=graphene.Field(ProjectsType)

    class Arguments:
        input = UpdateProjectUserInput(required=True)
        
    def mutate(self, info, input):
        pro = Projects.objects.get(project_name=input.project_name)
        # pro.project_name = input.project_name
        pro.description = input.description
        pro.active = input.active
        vals = input.assign_user
        user_emails = [user_email.get("user_email") for user_email in vals]
        users = ExtendUser.objects.filter(email__in=user_emails)
        removed_users = UserProject.objects.filter(project=pro).exclude(user__in = users)
        existing_users = UserProject.objects.filter(user__in = users, project=pro).all()
        def exist(user):
            return len(list(filter(lambda userproject: userproject.user.email == user.email, existing_users))) > 0
        if removed_users.count() > 0:
            removed_users.delete()

        proj_users = [UserProject(user=user, project=pro) if not exist(user) else None for user in users]
        proj_users = list(filter(lambda proj_user: proj_user != None, proj_users))
        UserProject.objects.bulk_create(proj_users)
        pro.save()
        return UpdateProjects(projects = pro)

class UpdateProject(graphene.Mutation):
    projects=graphene.Field(ProjectsType)

    class Arguments:
        input = UpdateProjectUserInput1(required=True)
        
    def mutate(self, info, input):
        pro = Projects.objects.get(project_name=input.project_name)
        pro.description = input.description
        pro.active = input.active
        pro.ocr = input.ocr
        pro.catalog_file_id = input.classification_file_id
        pro.default_contract_type_id=input.default_contract_type_id
        id = input.service_id
        _, raw_pk = Node.from_global_id(id)
        pro.service_id = raw_pk
        vals = input.assign_user
        user_ids = [Node.from_global_id(user_id.get("user_id"))[1] for user_id in vals]
        users = ExtendUser.objects.filter(id__in=user_ids)
        removed_users = UserProject.objects.filter(project=pro).exclude(user__in = users)
        existing_users = UserProject.objects.filter(user__in = users, project=pro).all()
        def exist(user):
            return len(list(filter(lambda userproject: userproject.user.id == user.id, existing_users))) > 0
        if removed_users.count() > 0:
            removed_users.delete()

        proj_users = [UserProject(user=user, project=pro) if not exist(user) else None for user in users]
        proj_users = list(filter(lambda proj_user: proj_user != None, proj_users))
        UserProject.objects.bulk_create(proj_users)
        pro.save()
        return UpdateProjects(projects = pro)


class CreateUser(graphene.Mutation):
    users=graphene.Field(UserType)

    class Arguments:
        input = UsersInput(required=True)

    def mutate(self, info, input):
        vals = input.assign_project
        print("Value", vals)
        expiration_time = datetime.datetime.now() + datetime.timedelta(hours=72)
        timestamp = expiration_time.timestamp()
        print("timestamp", timestamp)
        schema_name = connect.schema_name
        print("schema_name", schema_name)
        tenant = Client.objects.get(schema_name= schema_name)
        print("tenant", tenant)
        with schema_context('public'):
            new_user = ExtendUser.objects.create(email= input.email, username=input.username, first_name= input.firstname, last_name= input.lastname, is_active=input.active, is_staff=True, tenant=tenant)
            new_user.save()
        usr = ExtendUser.objects.create(email= input.email, username=input.username, role= input.role, first_name= input.firstname, last_name= input.lastname, is_active=input.active, is_staff=True)
        print("create user id to verify mail", usr.id )
        subject = 'Verify Your Email for Aavanam-Document-Viewer'
        verification_link = f'http://192.168.0.105:3005/auth/verify-email/{input.email}/{usr.id}/{timestamp}/'  # Replace with your actual verification link
        button_text = 'Verify Email' 
        message = f"""
        <html>
        <body>
            <p>Hi <b>{input.username}</b>,</p>
            <p>We just need to verify your email address before you can access Aavanam-Document-Viewer.</p>
            <p>
                <a href="{verification_link}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold;">
                    {button_text}
                </a>
            </p>
            <p>Thanks,</p> 
            <p>The Aavanam-Document-Viewer team</p>
        </body>
        </html>
    """
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [input.email]
        
        send_mail(subject, '', from_email, recipient_list, html_message=message)
        print("send email")
        proj_ids = [Node.from_global_id(pro_id.get("project_id"))[1] for pro_id in vals]
        print("project_ids", proj_ids)
        projectids = LegalCases.objects.filter(id__in=proj_ids)
        print(projectids)
        pro_user = [UserLegalCases(user = usr, project = project) for project in projectids]
        UserLegalCases.objects.bulk_create(pro_user)
        usr.save()
        return CreateUser(users=usr)

class UpdateUser(graphene.Mutation):
    users=graphene.Field(UserType)

    class Arguments:
        input = UpdateUserProjectInput(required=True)
        
    def mutate(self, info, input):
        _, raw_pk = Node.from_global_id(input.id)
        usr = ExtendUser.objects.get(id=raw_pk)
        print("update user id to verify mail", input.id, usr.id)
        if usr.email != input.email:
            # Send a verification email
            expiration_time = datetime.datetime.now() + datetime.timedelta(hours=72)
            timestamp = expiration_time.timestamp()
            subject = 'Verify Your Email for Aavanam-Document-Viewer'
            verification_link = f'http://localhost:3005/auth/verify-email/{input.email}/{usr.id}/{timestamp}/'
            button_text = 'Verify Email'
            message = f"""
            <html>
            <body>
                <p>Hi <b>{input.username}</b>,</p>
                <p>We just need to verify your email address before you can access Aavanam-Document-Viewer.</p>
                <p>
                    <a href="{verification_link}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold;">
                        {button_text}
                    </a>
                </p>
                <p>Thanks,</p>
                <p>The Aavanam-Document-Viewer team</p>
            </body>
            </html>
            """
            from_email = settings.DEFAULT_FROM_EMAIL
            recipient_list = [input.email]

            send_mail(subject, '', from_email, recipient_list, html_message=message)

        # usr.email = input.email
        usr.username = input.username
        usr.first_name = input.firstname
        usr.last_name = input.lastname
        usr.is_active = input.active
        vals = input.assign_project
        proj_ids = [Node.from_global_id(pro_id.get("project_id"))[1] for pro_id in vals]
        print("proj_names", proj_ids)
        projectids = Projects.objects.filter(id__in=proj_ids)
        print("projectnames", projectids)
        removed_projects = UserProject.objects.filter(user=usr).exclude(project__in = projectids)
        existing_projects = UserProject.objects.filter(user=usr, project__in = projectids).all()
        def exist(project):
            return len(list(filter(lambda userproject: userproject.project.project_name == project.project_name, existing_projects))) > 0
        if removed_projects.count() > 0:
            removed_projects.delete()

        proj_users = [UserProject(user=usr, project=project) if not exist(project) else None for project in projectids]
        proj_users = list(filter(lambda proj_user: proj_user != None, proj_users))
        UserProject.objects.bulk_create(proj_users)
        usr.save()
        
        return UpdateUser(users= usr)

class DeactiveUser(graphene.Mutation):
    ok = graphene.Boolean()

    class Arguments:
        id = graphene.String(required=True)
        # email=graphene.String()

    @classmethod
    def mutate(cls, root, info, **kwargs ):
        id = kwargs["id"]
        print("id", id)
        _, raw_pk = Node.from_global_id(id)
        obj = ExtendUser.objects.get(id=raw_pk)
        obj.is_active = False
        obj.save()
        print("Obj", obj)
        # obj.delete()
        return cls(ok=True)

class DeactiveProject(graphene.Mutation):
    ok = graphene.Boolean()

    class Arguments:
        id = graphene.String(required=True)
        folder = graphene.String(required=True)

    @classmethod
    def mutate(cls, root, info, **kwargs):
        id = kwargs["id"]
        print("id", id)
        _, raw_pk = Node.from_global_id(id)
        obj = Projects.objects.get(id= raw_pk)
        if kwargs["folder"] == "Delete":
            print("Delete folder")
            conn_string = 'postgresql://postgres:postgres@127.0.0.1:5432/tenantaavanam2'
            db = create_engine(conn_string)
            conn = db.connect()
            drop_trigger_sql = """
            DROP TRIGGER IF EXISTS instead_of_delete_trigger ON barchart_project;
            """
            create_trigger_sql = """
            CREATE OR REPLACE FUNCTION instead_of_delete_trigger_func()
            RETURNS TRIGGER AS $$
            BEGIN
                DELETE FROM barchart_project WHERE project_id = OLD.id;
                RETURN NULL;
            END;
            $$ LANGUAGE plpgsql;

            CREATE TRIGGER instead_of_delete_trigger
            INSTEAD OF DELETE ON barchart_project
            FOR EACH ROW
            EXECUTE FUNCTION instead_of_delete_trigger_func();
            """
            with connection.cursor() as cursor:
                cursor.execute(drop_trigger_sql)
                cursor.execute(create_trigger_sql)
            conn.commit()
            conn.close()
            name = obj.project_name
            newpath = FRONTEND_LOCATION.replace(os.sep, posixpath.sep)
            if os.path.exists(os.path.join(newpath, name)):
                os.rmdir(os.path.join(newpath, name))
            obj.delete()
            return cls(ok=True)
        if kwargs["folder"] == "Deactive":
            obj.active= False
            obj.save()
            return cls(ok=True)

class VerifyEmail(graphene.Mutation):
    success = graphene.Boolean()

    class Arguments:
        user_id = graphene.Int(required=True)
        email = graphene.String(required=True)

    def mutate(self, info, email, user_id):
        # _, raw_pk = Node.from_global_id(user_id)
        user = ExtendUser.objects.get(id=user_id)
        user.email = email
        user.verified = True
        user.save()
        return VerifyEmail(success=True)