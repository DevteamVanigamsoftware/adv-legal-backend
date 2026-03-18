from users.models import ExtendUser
import graphene
import datetime
from users.schema import UserType
from graphene.relay.node import Node
from django.core.mail import send_mail
from django.conf import settings
from customers.models import Client
from django_tenants.utils import schema_context
from django.db import connection


sql_queries = [
    """
    CREATE VIEW barchart_project AS 
    SELECT row_number() over (order by project_id) as id, 
           project_id, 
           contract_type_id, 
           count(*) 
    FROM files_projectfile 
    GROUP BY project_id, contract_type_id;
    """,
    """
    CREATE VIEW piechart_doctype AS 
    SELECT row_number() over (order by contract_type_id) AS id, 
           contract_type_id, 
           count(*), 
           ((count(*) / (SELECT count(*) FROM files_projectfile)::float) * 100) AS percentage  
    FROM files_projectfile 
    GROUP BY contract_type_id;
    """,
    """
    CREATE VIEW piechart_filestatus AS 
    SELECT row_number() over (order by file_status) AS id, 
           file_status, 
           count(*), 
           ((count(*) / (SELECT count(*) FROM files_projectfile)::float) * 100) AS percentage 
    FROM files_projectfile 
    GROUP BY file_status;
    """,
    """
    CREATE VIEW barchart_file AS 
    SELECT row_number() over (order by file_status) AS id, 
           file_status, 
           contract_type_id, 
           count(*) 
    FROM files_projectfile 
    GROUP BY file_status, contract_type_id;
    """
]

def create_views():
    with connection.cursor() as cursor:
        try:
            # Execute each SQL query
            for query in sql_queries:
                cursor.execute(query)
                print(f"Executed: {query[:30]}...")  # Optionally log the query

            # Commit the changes (usually not necessary for DDL queries in PostgreSQL)
            # connection.commit()  # Not required here, but you can include it if you prefer

        except Exception as e:
            print(f"Error occurred: {e}")
            # Rollback if needed (not typically necessary for DDL)
            connection.rollback()
        finally:
            cursor.close()  # Ensure cursor is closed




class AdminUsersInput(graphene.InputObjectType):
    email=graphene.String()   
    username = graphene.String()
    firstname = graphene.String()
    lastname = graphene.String()
    companyname = graphene.String(required=True)
    active=graphene.Boolean()

class CreateAdminUser(graphene.Mutation):
    users=graphene.Field(UserType)

    class Arguments:
        input = AdminUsersInput(required=True)

    def mutate(self, info, input):
        # Determine the next schema number
        try:
            current_max = Client.objects.order_by('-id').first()  # Get the latest tenant
            if current_max and current_max.schema_name.startswith('tenant_'):
                last_number = int(current_max.schema_name.split('_')[-1])
                next_number = last_number + 1
            else:
                next_number = 1  # Start from 1 if no tenants exist or schema name does not match
        except (AttributeError, ValueError) as e:
            next_number = 1

        print("user input", input)
        schema_name = f'tenant_{next_number:05}'  # Format with leading zeros
        
        # tenant = Client(
        #     name=input.companyname,
        #     schema_name=schema_name,
        #     paid_until=datetime.date.today() + datetime.timedelta(days=365),
        #     on_trial=True,
        #     created_on=datetime.datetime.now()
        # )
        # tenant.save()
        
        tenant, created = Client.objects.get_or_create(
            schema_name=schema_name,
            name=input.companyname,
            paid_until=datetime.date.today() + datetime.timedelta(days=365),
            on_trial = True,
            created_on=datetime.datetime.now()
        )
        if created:
            tenant.save()
            # tenant.create_schema()
            

        # Update schema name after saving tenant
            tenant_id = tenant.id
            schema_name = f'tenant_{tenant_id:05}'  # Format with leading zeros
            tenant.schema_name = schema_name
            tenant.save()
            # Migrate tables for the new tenant schema
            tenant.create_schema()
            print(f'schema created successfully. The schema name is {tenant.schema_name}')

            with schema_context(tenant.schema_name):
                create_views()

                
        expiration_time = datetime.datetime.now() + datetime.timedelta(hours=72)
        timestamp = expiration_time.timestamp()
        print("timestamp", timestamp)
        public_usr = ExtendUser.objects.create(tenant= tenant, email= input.email, username=input.username, first_name= input.firstname, last_name= input.lastname, is_active=input.active, is_staff=True)
        public_usr.save()
        with schema_context(schema_name):
            usr = ExtendUser.objects.create(email= input.email, username=input.username, role= 'Admin', first_name= input.firstname, last_name= input.lastname, is_active=input.active, is_staff=True)
            print("create user id to verify mail", public_usr.id )
            subject = 'Verify Your Email for Aavanam-Document-Viewer'
            verification_link = f'http://localhost:3005/auth/verify-email/{input.email}/{public_usr.id}/{timestamp}/'  # Replace with your actual verification link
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
            usr.save()
        return CreateAdminUser(users=usr)