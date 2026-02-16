import graphene
from django.db.models import Q, Count
from repository.models import Notification, Repository,NotificationRule
from graphene_django.types import DjangoObjectType
from projects.models import Projects,ProjectFile
from repository.mutation import NotificationRuleType
class RepoType(DjangoObjectType):
    class Meta:
        model=Repository
        fields = '__all__'

class NotificationType(DjangoObjectType):
    class Meta:
        model=Notification
        fields = '__all__'

# class NotificationRuleType(DjangoObjectType):
#     class Meta:
#         model=NotificationRule
#         fields='__all__'

class RepoQueries(graphene.ObjectType):
    repo_files_detail = graphene.List(RepoType)
    filterd_repo_file_detail = graphene.List(RepoType,search =graphene.String())
    get_notifications = graphene.List(NotificationType)
    get_notifications_rule=graphene.List(NotificationRuleType)

    def resolve_repo_files_detail(self,info,**kwargs):
        return Repository.objects.all()

    
    def resolve_filterd_repo_file_detail(self,info,search=None,**kwargs):        
        
        return Repository.objects.filter(
            Q(contract_name__icontains=search)|
            Q(document_name__icontains=search)|
            Q(parties__icontains=search)|
            Q(Expirey_date__icontains=search)
        )
    
    def resolve_get_notifications(self,info,**kwargs):
        qs = Notification.objects.all()
        return qs

    def resolve_get_notifications_rule(self,info,**kwargs):
        qs=NotificationRule.objects.all()
        return qs