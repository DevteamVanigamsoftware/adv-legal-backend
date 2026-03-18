import json
from django.db import connection
from django.utils.deprecation import MiddlewareMixin
import requests
from users.models import ExtendUser
from graphene.relay.node import Node

class CustomTenantMiddleware(MiddlewareMixin):
    def process_request(self, request):
        session_data = dict(request.session.items())
        print("[Middleware] Session keys:", session_data)
        print("[Middleware] Session keys:", request.session.items())
        schema_name = request.session.get("tenant_schema", "public")
        print(f"[Middleware] Switching to schema: {schema_name}")
        if not schema_name:
            schema_name = "public"
        connection.set_schema(schema_name)
        request.tenant_schema = schema_name
        print(f"[TenantMiddleware] Using schema: {schema_name}")

    def process_response(self, request, response):
        connection.set_schema("public")  # Always reset
        return response

class TenantMiddleware(MiddlewareMixin):
    """
    Middleware to set the database schema based on the authenticated user's tenant.

    This middleware ensures that each request is processed within the context of the appropriate tenant schema.

    Methods:
        process_request(request):
            Sets the schema based on the user's tenant or a default schema if the user is unauthenticated.
        process_response(request, response):
            Resets the schema to the default schema after processing the response.

    """

    def process_request(self,request):

        """
        Sets the schema based on the authenticated user's tenant.

        Args:
            request (HttpRequest): The request object containing user and tenant information.

        Sets:
            connection.schema_name (str): The schema to be used for the database connection.
            request.tenant_schema (str): The schema name attached to the request object for later use.
        """
        data=json.loads(request.body)
        print("data", data)
        user=None
        if (data.get('variables')):
            email= data.get('variables').get('email')
            user = ExtendUser.objects.get(email=email)

        else:
            print('data userid',data.get('variables').get('userid'))
            user_id = data.get('variables').get('userid')
            _, raw_pk = Node.from_global_id(user_id)
            user= ExtendUser.objects.get(id=raw_pk)
            print('user details',user,user.tenant)
            
        if user:
            tenant = getattr(user,'tenant',None)
            if tenant :
                schema_name = tenant.schema_name
                print("Authenticated user with tenant",tenant)

            else:
                schema_name= 'public'
                print('Authenticated user without tenant, using default schema.',schema_name)

        else:
            schema_name='public'
            print('Unauthenticated user, using default schema.',schema_name)

        connection.set_schema(schema_name)
        request.tenant_schema = schema_name

        print(f"[TenantMiddleware] Set schema to: {connection.schema_name}")

        def process_response(self, request, response):
            """
            Resets the database schema to the default schema after the response has been processed.

            Args:
                request (HttpRequest): The request object.
                response (HttpResponse): The response object.

            Returns:
                HttpResponse: The response object with the schema reset.
            """
            # Reset schema to the default after processing the request
            connection.set_schema('public')
            return response