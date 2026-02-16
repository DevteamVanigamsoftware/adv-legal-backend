from setting.models import SiteSettings, ServiceMaster, ServiceDetail
from graphene_django.types import DjangoObjectType
import graphene

class SiteSettingsType(DjangoObjectType):
    class Meta:
        model = SiteSettings

class ServiceMasterType(DjangoObjectType):
    class Meta:
        model = ServiceMaster
    
class ServiceDetailType(DjangoObjectType):
    class Meta:
        model = ServiceDetail
        filter_fields = {
            'description': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)