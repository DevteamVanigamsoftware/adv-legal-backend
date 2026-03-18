from django.db import connection
from .models import ExtendUser, UserSignUpDetails, get_tenant_for_token
from graphene_django.filter import DjangoFilterConnectionField
import graphene
from django.db.models import Q
from graphql_auth import mutations
from graphene.relay.node import Node
from .types import UserType
from django.contrib.auth import authenticate, login
from graphql import GraphQLError
from django.core.mail import send_mail
from django.conf import settings
from .mutations import CreateAdminUser
from django_tenants.utils import schema_context
from graphene_django.types import DjangoObjectType

import graphene
import graphql_jwt
from django.contrib.auth import authenticate, get_user_model
from django_tenants.utils import schema_context
from graphql_auth.bases import MutationMixin
# from graphql_auth.schema import UserNode
from graphql_auth.settings import graphql_auth_settings as app_settings
from graphql_auth.models import UserStatus
from django.core.exceptions import ObjectDoesNotExist
from graphql_auth.constants import Messages
from graphql_jwt.exceptions import JSONWebTokenError
from graphql_auth.bases import Output
from graphql_auth.exceptions import (
    UserNotVerified,
    WrongUsage,
    InvalidCredentials,
)

class SignupdetailsType(DjangoObjectType):
    class Meta:
        model = UserSignUpDetails
        filter_fields = {
            'status': ['exact', 'icontains'],
            'email': ['exact', 'icontains'], 
        }
        interfaces = (graphene.relay.Node,)
        fields = '__all__'

class AuthQuery(graphene.ObjectType):
    users=DjangoFilterConnectionField(UserType, first=graphene.Int(), skip=graphene.Int())
    get_user = graphene.Field(UserType, id=graphene.String(required=True))
    review_user = DjangoFilterConnectionField(UserType, position=graphene.String())
    user=DjangoFilterConnectionField(UserType, orderBy=graphene.List(of_type=graphene.String))
    user_detail = DjangoFilterConnectionField(UserType, userEmail=graphene.String())
    user_tenant = graphene.Field(UserType, username=graphene.String(required=True))
    

    def resolve_user(self, info, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        if orderBy:
            qs1 = ExtendUser.objects.order_by(*orderBy)
            return qs1 
        return ExtendUser.objects.all()

    def resolve_get_user(self, info, id):
        if id:
            _, raw_pk = Node.from_global_id(id)
            print("Raw_pk", raw_pk)
        qs = ExtendUser.objects.get(pk=raw_pk)
        return qs

    def resolve_users(self,info, first=None, skip=None, **kwargs,):
        qs = ExtendUser.objects.all().order_by('-id')
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        return qs
    
    def resolve_review_user(self, info, position=None):
        if position:
            qs2 = ExtendUser.objects.filter(Q(role__icontains=position))
            return qs2
        return ExtendUser.objects.all()
    
    def resolve_user_detail(self, info, userEmail=None):
        if userEmail:
            qs2 = ExtendUser.objects.filter(Q(email__icontains=userEmail))
            return qs2
        return ExtendUser.objects.all()
    
    def resolve_user_tenant(self, info, username):
        if username:
            with schema_context('public'):
                qs = ExtendUser.objects.get(username=username)
                return qs


class SignupDetailsQuery(graphene.ObjectType):
    unread_signup_requests = DjangoFilterConnectionField(
        SignupdetailsType,
        signup_status=graphene.String()  # Add this line
    )

    def resolve_unread_signup_requests(self, info, signup_status=None):
        with schema_context('public'):
            queryset = UserSignUpDetails.objects.filter(is_viewed=False).order_by('-created_at')
            if signup_status:
                queryset = UserSignUpDetails.objects.filter(Q(status__icontains=signup_status))
            return queryset

class ChangePasswordMutation(graphene.Mutation):
    success = graphene.Boolean()
    message = graphene.String()


    class Arguments:
        email = graphene.String(required=True)
        current_password = graphene.String(required=True)
        new_password = graphene.String(required=True)
        verify_password = graphene.String(required=True)


    def mutate(self, info, email, current_password, new_password, verify_password):
        if email:
            print("email", email)
            # Get the user making the request
            user = ExtendUser.objects.get(Q(email__icontains=email))
            print("user", user.username)
            # Check if the user is authenticated
            if not user:
                raise GraphQLError("You must be logged in to change your password.")

            # Check if the current password is correct
            if not user.check_password(current_password):
                raise GraphQLError("Current password is incorrect.")

            # Check if the new password and verify password match
            if new_password != verify_password:
                raise GraphQLError("New password and verify password do not match.")
           
            subject = 'Password Changed'
            message = f"""
            <html>
            <head>
                <style>
                    body {{
                        text-align: center;
                        background-color: #f0f0f0;
                        font-family: Arial, sans-serif;
                    }}
                    h2 {{
                        color: #007bff;
                    }}
                    .container {{
                        background-color: #ffffff;
                        border-radius: 10px;
                        padding: 20px;
                        margin: 0 auto;
                        width: 80%;
                        box-shadow: 0 4px 8px 0 rgba(0, 0, 0, 0.2);
                    }}
                    .thanks {{
                        margin-top: 20px;
                        color: #333;
                    }}
                    .team {{
                        color: #777;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <p>Hi <b>{user.username}</b>,</p>
                    <h1>Your password has been changed.</h1>
                    <p><b>Your password has been changed, as you asked.</b></p>
                    <p>Thanks,</p>
                    <p>The Aavanam-Document-Viewer team</p>
                </div>
            </body>
            </html>
        """  
            from_email = settings.DEFAULT_FROM_EMAIL
            recipient_list = [email]
            send_mail(subject, '', from_email, recipient_list, html_message=message)

            # Update the user's password
            user.set_password(new_password)
            user.save()

            # Log the user in with the new password
            user = authenticate(username=user.username, password=new_password)
            if user:
                login(info.context, user)
            print("current password changed successfully")
        # Return success and a message
        return ChangePasswordMutation(success=True, message="Password changed successfully.")


class CustomPasswordResetConfirm(mutations.PasswordReset):
    @classmethod
    def resolve_mutation(cls, root, info, **kwargs):
        token = kwargs.get('token')
        print("token", token)
        tenant = get_tenant_for_token(token)
        
        print("Tenant---->", tenant)

        if not tenant:
            raise GraphQLError("Tenant not found for provided token.")

        with schema_context(tenant.schema_name):
            print(" switched schema", tenant.schema_name)
            # This will run inside the correct tenant schema
            return super().resolve_mutation(root, info, **kwargs)
        
#####################################

UserModel=get_user_model()

def get_user_to_login(**kwargs):
    """
    get user by kwargs or secondary email
    to perform login
    raise ObjectDoesNotExist
    """
    try:
        user = UserModel._default_manager.get(**kwargs)
        # if user.is_superuser:

        #     return user
        
        # else:
        #     with schema_context(user.tenant.schema_name):
        #         user = UserModel._default_manager.get(**kwargs)
        #         return user

        return user 
    
    except ObjectDoesNotExist:
        if app_settings.ALLOW_LOGIN_WITH_SECONDARY_EMAIL:
            email = kwargs.get(UserModel.EMAIL_FIELD, None)
            if email:
                status = UserStatus._default_manager.get(secondary_email=email)
                return status.user
        raise ObjectDoesNotExist



class CustomObtainJSONWebTokenMixin(Output):
    """
    Obtain JSON web token for given user.

    Allow to perform login with different fields,
    and secondary email if set. The fields are
    defined on settings.

    Not verified users can login by default. This
    can be changes on settings.

    If user is archived, make it unarchive and
    return unarchiving=True on output.
    """

    @classmethod
    def resolve(cls, root, info, **kwargs):
        unarchiving = kwargs.get("unarchiving", False)
        return cls(user=info.context.user, unarchiving=unarchiving)

    @classmethod
    def resolve_mutation(cls, root, info, **kwargs):
        if len(kwargs.items()) != 2:
            raise WrongUsage(
                "Must login with password and one of the following fields %s."
                % (app_settings.LOGIN_ALLOWED_FIELDS)
            )

        try:
            next_kwargs = None
            USERNAME_FIELD = UserModel.USERNAME_FIELD
            unarchiving = False

            # extract USERNAME_FIELD to use in query
            if USERNAME_FIELD in kwargs:
                query_kwargs = {USERNAME_FIELD: kwargs[USERNAME_FIELD]}
                next_kwargs = kwargs
                password = kwargs.get("password")
            else:  # use what is left to query
                password = kwargs.pop("password")
                query_field, query_value = kwargs.popitem()
                query_kwargs = {query_field: query_value}

            user = get_user_to_login(**query_kwargs)
            print("Current schema:", connection.schema_name)
            print('user values ...',user.username, user,user.role, user.tenant_id)
            # tenant = Client.objects.get(id=user.tenant_id)
            
            if (not user.is_superuser):  
                with schema_context(user.tenant.schema_name):
                    print("switched schema-----------", user.tenant.schema_name)
                    # RE-FETCH user from the tenant schema here
                    user = UserModel._default_manager.get(**{USERNAME_FIELD: getattr(user, USERNAME_FIELD)})


                    if not next_kwargs:
                        next_kwargs = {
                            "password": password,
                            USERNAME_FIELD: getattr(user, USERNAME_FIELD),
                        }
                    if user.status.archived is True:  # unarchive on login
                        UserStatus.unarchive(user)
                        unarchiving = True

                    if user.status.verified or app_settings.ALLOW_LOGIN_NOT_VERIFIED:
                        print('user.status',user.status.verified)
                        print('user check password1',user.check_password(password),password)
                        return cls.parent_resolve(
                            
                            root, info, unarchiving=unarchiving, **next_kwargs
                        )
                    if user.check_password(password):
                        print('user check password',user.check_password(password))
                        raise UserNotVerified
                    raise InvalidCredentials
                
            else:
                if not next_kwargs:
                        next_kwargs = {
                            "password": password,
                            USERNAME_FIELD: getattr(user, USERNAME_FIELD),
                        }
                if user.status.archived is True:  # unarchive on login
                    UserStatus.unarchive(user)
                    unarchiving = True

                if user.status.verified or app_settings.ALLOW_LOGIN_NOT_VERIFIED:
                    print('user.status',user.status.verified)
                    print('user check password1',user.check_password(password),password)
                    return cls.parent_resolve(
                        
                        root, info, unarchiving=unarchiving, **next_kwargs
                    )
                if user.check_password(password):
                    print('user check password',user.check_password(password))
                    raise UserNotVerified
                raise InvalidCredentials

        except (JSONWebTokenError, ObjectDoesNotExist, InvalidCredentials):
            return cls(success=False, errors=Messages.INVALID_CREDENTIALS)
        except UserNotVerified:
            return cls(success=False, errors=Messages.NOT_VERIFIED) 

class CustomObtainJSONWebToken(MutationMixin,CustomObtainJSONWebTokenMixin,graphql_jwt.JSONWebTokenMutation):
    __doc__ = CustomObtainJSONWebTokenMixin.__doc__
    user = graphene.Field(UserType)
    unarchiving = graphene.Boolean(default_value=False)

    @classmethod
    def Field(cls, *args, **kwargs):
        cls._meta.arguments.update({"password": graphene.String(required=True)})
        for field in app_settings.LOGIN_ALLOWED_FIELDS:
            cls._meta.arguments.update({field: graphene.String()})
        return super(graphql_jwt.JSONWebTokenMutation, cls).Field(*args, **kwargs)
    

class LogoutMutation(graphene.Mutation):
    success = graphene.Boolean()

    def mutate(self, info):
        request = info.context

        # 🧹 Remove 'tenant_schema' if it exists
        request.session.pop("tenant_schema", None)

        # 🧹 Log out the user
        # logout(request)

        # 🧹 Save session changes
        request.session.save()

        return LogoutMutation(success=True)
    



class SignUpInput(graphene.InputObjectType):
    company_name = graphene.String()
    company_website = graphene.String()
    country = graphene.String()
    full_name = graphene.String()
    email = graphene.String()
    phone_number = graphene.String()
    job_title = graphene.String()
    preffered_language = graphene.String()
    document_volume = graphene.Int()
    use_case = graphene.String()
    status = graphene.String()

class SignUpUpdateInput(graphene.InputObjectType):
    id = graphene.ID(required=True)
    status = graphene.String()


class SingupDetails(graphene.Mutation):
    Details = graphene.Field(SignupdetailsType)

    class Arguments:
        input = SignUpInput(required = True)

    def mutate(self,info,input):
        details = UserSignUpDetails.objects.create(
            company_name = input.company_name,
            company_website = input.company_website,
            country = input.country,
            full_name = input.full_name,
            email = input.email,
            phone_number = input.phone_number,
            job_title = input.job_title,
            preffered_language = input.preffered_language,
            document_volume = input.document_volume,
            use_case = input.use_case)
        
        subject = 'New Admin user request for Aavanam-Document-Viewer'
        # verification_link = f'http://localhost:3005/auth/verify-email/{input.email}/{usr.id}/{timestamp}/'  # Replace with your actual verification link
        button_text = 'Verify Email' 
        message = f"""
        <html>
        <body>
            <p>Hi <b>Super Admin</b>,</p>
            <p>Please check the new admin user request from {input.full_name} for the company {input.company_name}.</p>
            <p>
                Review it through logging into the aavanam document viewer using super admin credentials and do the need full
            </p>
            <p>Thanks,</p> 
            <p>The Aavanam-Document-Viewer team</p>
        </body>
        </html>
        """
        from_email = settings.DEFAULT_FROM_EMAIL
        # recipient_list = [from_email]
        recipient_list=["sudheer@vanigamsoftware.com"]

        send_mail(subject, '', from_email, recipient_list, html_message=message)
        print("send email")
        with schema_context('public'):
            details.save()



        return SingupDetails(Details = details)
    
import base64

class SingupDetailsUpdate(graphene.Mutation):
    Details = graphene.Field(SignupdetailsType)
    class Arguments:
        input = SignUpUpdateInput(required = True)
    
    def mutate(self,info,input):
        decoded_id = base64.b64decode(input.id).decode('utf-8')
        numeric_id = decoded_id.split(":")[1]
        instance = UserSignUpDetails.objects.get(id=numeric_id)
        for field in [
            "status"
        ]:
            value = getattr(input,field,None)
            if value is not None:
                setattr(instance,field,value)

        instance.save()

        return(SingupDetailsUpdate(Details = instance))


        
class AuthMutation(graphene.ObjectType):
    # register = mutations.Register.Field()
    verify_account = mutations.VerifyAccount.Field()
    # token_auth = mutations.ObtainJSONWebToken.Field()
    update_account = mutations.UpdateAccount.Field()
    resend_activation_email = mutations.ResendActivationEmail.Field()
    send_password_reset_email = mutations.SendPasswordResetEmail.Field()
    password_reset = mutations.PasswordReset.Field()
    change_password = ChangePasswordMutation.Field()
    create_admin_user = CreateAdminUser.Field()
    password_reset_confirm = CustomPasswordResetConfirm.Field()
    token_auth = CustomObtainJSONWebToken.Field()
    logout = LogoutMutation.Field()
    sign_up_details = SingupDetails.Field()
    singup_details_update = SingupDetailsUpdate.Field()
   


