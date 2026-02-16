from .mutation import ServiceDetails, CreateSiteSetting, DeleteService, UpdateService
from .types import ServiceMasterType, ServiceDetailType, SiteSettingsType
from .models import ServiceMaster, ServiceDetail, SiteSettings
from django.db.models import Q
import graphene
from graphene_django.filter import DjangoFilterConnectionField
from graphene.relay.node import Node

class ServiceInput(graphene.InputObjectType):
    id = graphene.Int(required=True)

class SiteSettingQueries(graphene.ObjectType):
    all_site_setting = graphene.List(SiteSettingsType)
    all_services = graphene.List(ServiceMasterType)
    active_service = graphene.List(ServiceMasterType, ids=graphene.List(ServiceInput, required=True))
    service_detail = DjangoFilterConnectionField(ServiceDetailType, search=graphene.String(), orderBy=graphene.List(of_type=graphene.String),  first=graphene.Int(), skip=graphene.Int())
    get_service_token = graphene.List(ServiceDetailType, id = graphene.Int(required=True))
    services = graphene.List(ServiceMasterType, status=graphene.Boolean(required=True))
    get_service = graphene.Field(ServiceDetailType, id = graphene.String(required=True))

    def resolve_all_site_setting(self, info):
        qs = SiteSettings.objects.all()
        return qs
    
    def resolve_all_services(self, info):
        qs = ServiceMaster.objects.all()
        return qs
    
    def resolve_active_service(self, info, ids):
        print("service id-->", ids)
        service_id = [id.get("id") for id in ids]
        print("service_id-->", service_id)
        qs = ServiceMaster.objects.filter(Q(id__in=service_id))
        qs.update(active=True) 
        return qs

    def resolve_service_detail(self, info, search=None, first=None, skip=None, *args, **kwargs):
        orderBy =kwargs.get('orderBy',None)
        qs = ServiceDetail.objects.all().order_by('-id')
        if skip:
             qs=qs[skip:]
             return qs
        if first:
             qs=qs[:first]
             return qs
        if orderBy:
            qs1 = ServiceDetail.objects.order_by(*orderBy)
            print(qs1.query)
            return qs1 
        if search:
            print("search", search)
            qs2 = ServiceDetail.objects.filter(Q(description=search))
            print(qs2.query)
            return qs2
        return qs
    
    def resolve_get_service_token(self, info, id):
        qs = ServiceDetail.objects.filter(service__id=id)
        return qs
    
    def resolve_services(self, info, status):
        qs = ServiceMaster.objects.filter(active = status)
        return qs
    
    def resolve_get_service(self, info, id):
        _, raw_pk = Node.from_global_id(id)
        detail = ServiceDetail.objects.get(id=raw_pk)
        return detail
    
class SiteSettingMutations(graphene.ObjectType):
    # create_new_service = CreateNewService.Field()
    service_details = ServiceDetails.Field()
    create_site = CreateSiteSetting.Field()
    delete_service = DeleteService.Field()
    update_service = UpdateService.Field()