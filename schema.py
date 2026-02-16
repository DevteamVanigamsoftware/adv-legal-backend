import graphene
from projects.schema import ProjectQueries, ProjectMutations
from files.schema import FilesMutations, FilesQueries
from graphql_auth.schema import MeQuery
from users.schema import AuthMutation, AuthQuery, SignupDetailsQuery
from setting.schema import SiteSettingMutations, SiteSettingQueries
from repository.schema import RepoQueries
from repository.mutation import RepositoryMutations
class Query(ProjectQueries, FilesQueries, AuthQuery , MeQuery, SiteSettingQueries, SignupDetailsQuery,RepoQueries, graphene.ObjectType):
    pass

class Mutation(ProjectMutations, FilesMutations, AuthMutation, SiteSettingMutations,RepositoryMutations, graphene.ObjectType):
    pass  

schema=graphene.Schema(query=Query,mutation=Mutation) 
