import graphene
from django.db.models import Q, Count
from repository.models import NotificationRule, Repository
from graphene_django.types import DjangoObjectType

class RepoDeleteFile(graphene.Mutation):
    ok = graphene.Boolean()

    class Arguments:
        id = graphene.Int(required=True)

    @classmethod
    def mutate(cls,root,info,**kwargs):
        obj = Repository.objects.get(id=kwargs['id'])
        obj.delete()
        print('file deleted successfully')
        return cls(ok=True)
    
class NotificationRuleType(DjangoObjectType):
    class Meta:
        model = NotificationRule
        fields = "__all__"

class NotificationInput(graphene.InputObjectType):
    rule_type = graphene.String()
    days_before = graphene.Int()
    enabled = graphene.Boolean()
    notificationEmail=graphene.String()


# class NotificationConfig(graphene.Mutation):
#     success = graphene.Boolean()
#     rule = graphene.Field(NotificationRuleType)
    
#     class Arguments:
#         input = NotificationInput(required=True)
        
#     def mutate(self, info, input):
#         rule = NotificationRule.objects.create(
#             rule_type=input.rule_type,
#             days_before=input.days_before,
#             enabled=input.enabled
#         )
#         return NotificationConfig(success=True, rule=rule)
class NotificationConfig(graphene.Mutation):
    class Arguments:
        input = NotificationInput(required=True)

    success = graphene.Boolean()
    rule = graphene.Field(NotificationRuleType)

    def mutate(self, info, input):
        rule_type = input.get("rule_type")
        days_before = input.get("days_before")
        enabled = input.get("enabled")
        notificationEmail=input.get('notificationEmail')
        # Check if rule exists for the given rule_type
        rule, created = NotificationRule.objects.update_or_create(
            rule_type=rule_type,
            defaults={
                "days_before": days_before,
                "notification_email":notificationEmail,
                "enabled": enabled
            }
        )

        return NotificationConfig(success=True, rule=rule)
class RepositoryMutations:
    RepoDeleteFile = RepoDeleteFile.Field()
    notification_config = NotificationConfig.Field()

