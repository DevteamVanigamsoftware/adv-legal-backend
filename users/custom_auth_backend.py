from django.contrib.auth.backends import ModelBackend
from graphql import GraphQLError
from .models import ExtendUser
from django.utils import timezone

class CustomAuthenticationBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            user = ExtendUser.objects.get(username=username)
        except ExtendUser.DoesNotExist:
            return None


        if not user.check_password(password):
            return None


        if not user.is_active:
            raise GraphQLError("User has been deactivated")
        
        user.last_login = timezone.now()
        user.save()
        return user
