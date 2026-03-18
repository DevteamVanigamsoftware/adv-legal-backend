from graphql.execution.base import ResolveInfo
from django.contrib.auth import get_user_model
from django.conf import settings
import graphene
from django.db import connection
import jwt

from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from django_tenants.utils import schema_context, connection

UserModel = get_user_model()

class TenantSchemaMiddleware:
    def _init_(self, get_response=None):
        self.get_response = get_response

    def resolve(self, next, root, info: ResolveInfo, **kwargs):
        request = info.context

        try:
            # Step 1: Extract Authorization header
            auth_header = request.headers.get('Authorization')
            if not auth_header or not auth_header.startswith('Bearer '):
                print("[DEBUG] No valid Authorization header found.")
                return next(root, info, **kwargs)

            # Step 2: Extract token
            token = auth_header.split(' ')[1]
            # print("[DEBUG] Raw token:", token)

            # Step 3: Decode token securely
            decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            # print("[DEBUG] Decoded JWT:", decoded)

            username = decoded.get('username') or decoded.get('user_name')
            if not username:
                print("[ERROR] Username not found in token.")
                return next(root, info, **kwargs)

            # Step 4: Get user from public schema
            with schema_context('public'):
                user = UserModel.objects.get(username=username)
                schema_name = user.tenant.schema_name

            # Step 5: Set tenant schema
            # print(f"[DEBUG] Setting schema to '{schema_name}' for user '{username}'")
            connection.set_schema(schema_name)

        except UserModel.DoesNotExist:
            print(f"[ERROR] User '{username}' not found.")
        except jwt.ExpiredSignatureError:
            print("[ERROR] Token has expired.")
        except jwt.InvalidTokenError:
            print("[ERROR] Invalid JWT token.")
        except Exception as e:
            print(f"[ERROR] Unexpected exception in TenantSchemaMiddleware: {str(e)}")

        return next(root, info, **kwargs)
    


class TenantSwitchMiddleware(MiddlewareMixin):
    def process_request(self, request):
        try:
            auth_header = request.headers.get('Authorization')
            print('auth header for catalog',auth_header)
            if not auth_header or not auth_header.startswith('Bearer '):
                return  # no token, stay on public schema

            token = auth_header.split(' ')[1]
            decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            username = decoded.get('username') or decoded.get('user_name')
            if not username:
                return

            with schema_context('public'):
                user = UserModel.objects.get(username=username)
                schema_name = user.tenant.schema_name
            connection.set_schema(schema_name, include_public=False)
                # request.tenant_user = user  # Optional: use later in views

        except jwt.ExpiredSignatureError:
            print("[ERROR] Token expired.")
        except Exception as e:
            print(f"[TenantSwitchMiddleware Error] {e}")