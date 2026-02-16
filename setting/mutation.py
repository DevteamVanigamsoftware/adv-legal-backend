import graphene
from .models import ServiceMaster, ServiceDetail, SiteSettings
from .types import ServiceMasterType, ServiceDetailType, SiteSettingsType
from django.db.models import Q
from graphene.relay.node import Node

class ServiceInput(graphene.InputObjectType):
    service_name = graphene.String()

class ServiceDetailInput(graphene.InputObjectType):
    id = graphene.Int(required=True)
    zuva_url = graphene.String()
    zuva_token = graphene.String()
    nanonet_url = graphene.String()
    nanonet_token = graphene.String()
    access_key = graphene.String()
    secret_key = graphene.String()
    region_name = graphene.String()
    zuva_description = graphene.String()
    nanonet_description = graphene.String()
    aws_description = graphene.String()
    ai_description = graphene.String()

class UpdateServiceInput(graphene.InputObjectType):
    service_id = graphene.String(required=True)
    zuva_url = graphene.String()
    zuva_token = graphene.String()
    nanonet_url = graphene.String()
    nanonet_token = graphene.String()
    access_key = graphene.String()
    secret_key = graphene.String()
    region_name = graphene.String()
    zuva_description = graphene.String()
    nanonet_description = graphene.String()
    aws_description = graphene.String()

    
class CreateSiteSetting(graphene.Mutation):
    site = graphene.Field(SiteSettingsType)

    class Arguments:
        company_name = graphene.String()
        company_logo = graphene.String()

    def mutate(self, info, **kwargs):
        print(kwargs)
        name = kwargs["company_logo"]
        image_path = 'Upload_file/Logo/' + name 
        sitesetting = SiteSettings.objects.create(company_name=kwargs["company_name"], company_logo = image_path)
        sitesetting.save()
        print(sitesetting)
        return CreateSiteSetting(site = sitesetting)
    

class ServiceDetails(graphene.Mutation):
    services = graphene.Field(ServiceDetailType)

    class Arguments:
        service_detail=graphene.List(ServiceDetailInput, required=True)
        
    def mutate(self, info, service_detail):
        created_services = []
        for detail in service_detail:
            service = ServiceMaster.objects.get(id=detail.id)
            service_name = service.service_name
            normalized_service_name = ' '.join(service_name.split())  # removes extra/malformed spaces
            if service_name == "ZuvaDocAI":
                ser_detail = ServiceDetail(
                    service=service,
                    service_api_url=detail.zuva_url,
                    service_api_key=detail.zuva_token,
                    description=detail.zuva_description
                )
                created_services.append(ser_detail)
            
            # if service_name == "Table Extraction AI":
            #     ser_detail = ServiceDetail(
            #         service=service,
            #         service_api_url=detail.nanonet_url,
            #         service_api_key=detail.nanonet_token,
            #         description=detail.nanonet_description
            #     )
            #     created_services.append(ser_detail)

            if normalized_service_name == "Table Extraction AI":
                ser_detail = ServiceDetail(
                    service=service,
                    description=detail.nanonet_description
                )
                created_services.append(ser_detail)
            
            if service_name == "AWS Textract":
                ser_detail = ServiceDetail(
                    service=service,
                    access_key=detail.access_key,
                    secret_key=detail.secret_key,
                    region_name=detail.region_name,
                    description=detail.aws_description
                )
                created_services.append(ser_detail)
                
            if service_name == "Aavanam AI":
                ser_detail = ServiceDetail(
                    service=service,
                    description=detail.ai_description
                )
                created_services.append(ser_detail)
        print("created_service", created_services)
        ServiceDetail.objects.bulk_create(created_services)
        print("created_service", created_services)
        return ServiceDetails(services = created_services[0])
    
class DeleteService(graphene.Mutation):
    ok = graphene.Boolean()
   
    class Arguments:
        id = graphene.String(required=True)
       
    @classmethod
    def mutate(cls, root, info, **kwargs):
        id = kwargs["id"]
        print("id", id)
        _, raw_pk = Node.from_global_id(id)
        obj = ServiceDetail.objects.get(id= raw_pk)
        print("delete catalog file", obj)
        obj.delete()
        return cls(ok=True)
    
class UpdateService(graphene.Mutation):
    service = graphene.Field(ServiceDetailType)

    class Arguments:
        input = UpdateServiceInput(required = True)
        
    def mutate(self, info, input):
        print("input", input)
        id = input.service_id
        print("id", id)
        _, raw_pk = Node.from_global_id(id)
        detail = ServiceDetail.objects.get(id=raw_pk)
        print("service detail", detail)
        service_name = detail.service.service_name
        print("service_name", service_name)
        if service_name == "ZuvaDocAI":
            detail.service_api_url=input.zuva_url
            detail.service_api_key=input.zuva_token
            detail.description=input.zuva_description
            detail.save()
        if service_name == "Table Extraction AI":
            detail.service_api_url=input.nanonet_url
            detail.service_api_key=input.nanonet_token
            detail.description=input.nanonet_description
            detail.save()
        if service_name == "AWS Textract":
            detail.access_key=input.access_key
            detail.secret_key=input.secret_key
            detail.region_name=input.region_name
            detail.description=input.aws_description
            detail.save()
        print("updated successfully", detail)
        return UpdateService(service=detail)