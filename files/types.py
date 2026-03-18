import graphene 
from graphene_django.types import DjangoObjectType
from .models import (
    ProjectFile, 
    CatalogTable, 
    CatalogTableView, 
    UserContractTypeMaster, 
    UserContractTypeDetail,
    CatalogFile,
    CatalogDetail,
)
from graphene import Field
from pgvector.django import VectorField

class VectorType(graphene.Scalar):
    """Custom GraphQL Scalar type to handle pgvector VectorField."""

    @staticmethod
    def serialize(value):
        # Convert the vector to a list (or whatever format you need)
        if isinstance(value, list):
            return value
        return list(value)

    @staticmethod
    def parse_literal(ast):
        # How to handle the literal value passed in the query
        if isinstance(ast, graphene.language.ast.ListValue):
            return [item.value for item in ast.values]
        return []

    @staticmethod
    def parse_value(value):
        # Convert value from query to Python type
        return list(value)
    

class ProjectFileType(DjangoObjectType):
    clause_embeddings = Field(VectorType)
    class Meta:
        model = ProjectFile
        filter_fields = { 
            'file_status': ['exact', 'icontains'],
            'file_name': ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)
        exclude = ("clause_embeddings",)

    @staticmethod
    def resolve_clause_embeddings(root, info):
        # Define how to resolve the clause_embeddings field.
        # Assuming `root.clause_embeddings` is a list or vector
        return root.clause_embeddings

class CatalogTableType(DjangoObjectType):
    class Meta:
        model = CatalogTable
        filter_fields = {
            'contract_type'
        }

class CatalogTableViewType(DjangoObjectType):
    class Meta:
        model = CatalogTableView

class UserContractTypeMasterType(DjangoObjectType):
    class Meta:
        model = UserContractTypeMaster

class UserContractTypeDetailType(DjangoObjectType):
    class Meta:
        model = UserContractTypeDetail
        filter_fields = {
            # 'contract_type'
        }
        interfaces = (graphene.relay.Node,)
        
class CatalogFileType(DjangoObjectType):
    class Meta:
        model = CatalogFile

class CatalogDetailType(DjangoObjectType):
    class Meta:
        model = CatalogDetail
        