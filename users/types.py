import graphene
from .models import ExtendUser
from graphene_django.types import DjangoObjectType
from customers.models import Client

class UserType(DjangoObjectType):
    class Meta:
        model = ExtendUser
        filter_fields = {
            'role': ['exact', 'icontains'],
            'email': ['exact', 'icontains'], 
        }
        interfaces = (graphene.relay.Node,)
        exclude = ("password",)  # 👈 Exclude password from GraphQL


class ClientType(DjangoObjectType):
    class Meta:
        model = Client
        fields = "__all__"
        interfaces = (graphene.relay.Node,)