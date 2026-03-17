import os
import posixpath
import shutil
# from xml.dom import Node
from graphene.relay.node import Node
from legal.models import LegalOffice,LegalUserContractTypeMaster,LegalCatalogDetail,LegalCatalogTable,LegalUserContractTypeDetail,LegalCases,UserLegalCases,LegalFile
from graphene_django.types import DjangoObjectType
import graphene
from legal.schema import LegalUserContractTypeMasterType,LegalUserContractTypeDetailType
from django.db.models import Q
from aavanam.settings import LEGAL_FRONTEND_LOCATION
from django_tenants.utils import schema_context, connection as connect
from django.db import connection
from users.models import ExtendUser
from projects.mutation import UserInput
from sqlalchemy import create_engine


##############################Types#########################################################
class LegalFieldsInput(graphene.InputObjectType):
    field_id = graphene.String(required=True)
    field_name = graphene.String(required=True)
    current_prompt = graphene.String()
    original_prompt = graphene.String()
    field_full_clause = graphene.Boolean()
    # zuva_contract_type = graphene.String(required=True) 

class LegalContractInput(graphene.InputObjectType):
    assign_field = graphene.List(LegalFieldsInput, required=True)
    zuva_type = graphene.String()  
    contract_type = graphene.String()


class LegalUpdateContractInput(graphene.InputObjectType):
    assign_field = graphene.List(LegalFieldsInput, required=True)  
    contract_id = graphene.Int()
    contract_type = graphene.String()
    zuva_type = graphene.String()

class LegalCasesType(DjangoObjectType):
    class Meta:
        model= LegalCases
        filter_fields = {
            'id': ['exact', 'icontains'],
            'project_name': ['exact', 'icontains'], 
            'active' : ['exact', 'icontains'],
        }
        interfaces = (graphene.relay.Node,)


class LegalCaseInput(graphene.InputObjectType):
    assign_user = graphene.List(UserInput, required=True)
    project_name=graphene.String()   
    description = graphene.String()
    date_format = graphene.String(required=True)
    active=graphene.Boolean()
    ocr=graphene.Boolean()
    classification_file_id = graphene.Int()
    default_contract_type_id = graphene.Int()
    service_id = graphene.String()
    repository_active=graphene.Boolean()

class UpdateCaseUserInput(graphene.InputObjectType):
    # id = graphene.Int(required=True)
    project_name=graphene.String(required=True)   
    description = graphene.String()
    classification_file_id = graphene.Int()
    active = graphene.Boolean()
    assign_user = graphene.List(UserInput, required=True)

class UpdateCaseUserInput1(graphene.InputObjectType):
    # id = graphene.Int(required=True)
    project_name=graphene.String(required=True)   
    description = graphene.String()
    classification_file_id = graphene.Int()
    default_contract_type_id = graphene.Int()
    active = graphene.Boolean()
    ocr = graphene.Boolean()
    assign_user = graphene.List(UserInput, required=True)
    service_id = graphene.String()
############################################################################################


class LegaFileDelete(graphene.Mutation):
    ok=graphene.Boolean()
    class Arguments:
        id = graphene.Int(required=True)

    @classmethod
    def mutate(cls,root,info,**kwargs):
        obj = LegalOffice.objects.get(id=kwargs['id'])
        obj.delete()
        print('file deleted successfully')
        return cls(ok=True)
    
class LegalCreateContract(graphene.Mutation):
    contract = graphene.Field(LegalUserContractTypeMasterType)

    class Arguments:
        input = LegalContractInput(required=True)

    def mutate(self, info, input):
        vals = input.assign_field
        print("Value", vals)
        ctype = LegalUserContractTypeMaster.objects.create(contract_type_name= input.contract_type, contract_zuva_type = input.zuva_type)
        # ctype.save()
        field_names = [field_name.get("field_name") for field_name in vals]
        print("field_names", field_names)
        field_ids = [field_id.get("field_id") for field_id in vals]
        print("field_ids", field_ids)
        original_prompts = [original_prompt.get("original_prompt") for original_prompt in vals]
        current_prompts = [current_prompt.get("current_prompt") for current_prompt in vals]
        field_full_clauses = [field_full_clause.get("field_full_clause") for field_full_clause in vals]
        contract_detail_to_create = []
        catalog_update_ids = []
        catalog_current_prompts = {}
        catalog_full_clauses = {}
        
        for fname, fid, cid, oid, ffc in zip(field_names, field_ids, current_prompts, original_prompts, field_full_clauses):
            ffc = ffc if ffc is not None else False  # Default to False if None
            contract_detail_to_create.append(
                LegalUserContractTypeDetail(
                    user_contract_type_master=ctype,
                    field_name=fname,
                    field_id=fid,
                    current_prompt=cid,
                    original_prompt=oid,
                    field_full_clause=ffc if ffc is not None else False

                )
            )
            
            # Add to catalog update list
            catalog_update_ids.append(fid)
            catalog_current_prompts[fid] = cid
            catalog_full_clauses[fid] = ffc
        # ctype_detail = [LegalCatalogDetail(user_contract_type_master = ctype, field_name = fname, field_id = fid) for fname, fid in zip(field_names, field_ids)]
        # LegalCatalogDetail.objects.bulk_create(ctype_detail)
        # Bulk create new objects
        if contract_detail_to_create:
            LegalUserContractTypeDetail.objects.bulk_create(contract_detail_to_create)
            
        # Update catalog table current_prompt values
        if catalog_update_ids:
            catalog_records = LegalCatalogTable.objects.filter(field_id__in=catalog_update_ids)
            for catalog in catalog_records:
                if catalog.field_id in catalog_current_prompts:
                    catalog.current_prompt = catalog_current_prompts[catalog.field_id]
                
                if catalog.field_id in catalog_full_clauses:
                    catalog.field_full_clause = catalog_full_clauses[catalog.field_id]
            LegalCatalogTable.objects.bulk_update(catalog_records, ['current_prompt', 'field_full_clause'])
            
        return LegalCreateContract(contract=ctype)

class LegalDeleteUserContract(graphene.Mutation):
    ok = graphene.Boolean()

    class Arguments:
        id = graphene.Int(required=True)
       
    @classmethod
    def mutate(cls, root, info, **kwargs ):
        obj = LegalUserContractTypeMaster.objects.get(id=kwargs["id"])
        print("obj", obj)
        # Find related ProjectFiles through project_id and contract_type_id
        # from files.models import ProjectFile
        # from projects.models import UserProject

        # # Find related ProjectFiles based on contract_type_id (adjust if necessary)
        # related_files = ProjectFile.objects.filter(contract_type_id=obj.id)

        # # Step 1: Unlink the files by setting them to NULL in UserProject
        # UserProject.objects.filter(file__in=related_files).update(file=None)

        # # Step 2: Delete the related ProjectFiles
        # related_files.delete()
        
        obj.delete()
        return cls(ok=True)
class LegalUpdateContract(graphene.Mutation):
    update_contract = graphene.Field(LegalUserContractTypeMasterType)

    class Arguments:
        input = LegalUpdateContractInput(required=True)

    def mutate(self, info, input):
        vals = input.assign_field
        print("Value", vals)
        contract = LegalUserContractTypeMaster.objects.get(id= input.contract_id)
        print("contract", contract)
        contract.contract_type_name = input.contract_type
        contract.contract_zuva_type = input.zuva_type
        field_names = [field_name.get("field_name") for field_name in vals]
        print("field_names", field_names)
        field_ids = [field_id.get("field_id") for field_id in vals]
        print("field_ids", field_ids)
        original_prompts = [original_prompt.get("original_prompt") for original_prompt in vals]
        current_prompts = [current_prompt.get("current_prompt") for current_prompt in vals]
        field_full_clauses = [field_full_clause.get("field_full_clause") for field_full_clause in vals]
        # zuva_contract_types = [zuva_type.get("zuva_contract_type") for zuva_type in vals]
        # print("zuva_contract_types", zuva_contract_types)
        removed_values = LegalUserContractTypeDetail.objects.filter(user_contract_type_master=contract).exclude(Q(field_id__in=field_ids))
        existing_values = LegalUserContractTypeDetail.objects.filter(user_contract_type_master=contract).all()
        existing_value_map = {val.field_id: val for val in existing_values}
        print("exist value", existing_values)
        print("removed value", removed_values)
        def exist(id):
            print("len", len(list(filter(lambda ctype: ctype.field_id == id, existing_values))))
            return len(list(filter(lambda ctype: ctype.field_id == id, existing_values))) > 0
        if removed_values.count() > 0:
            print("obj delete")
            removed_values.delete()
            
        contract_detail_to_create = []
        contract_detail_to_update = []
        catalog_update_ids = []
        catalog_current_prompts = {}
        catalog_full_clauses = {}
        
        for fname, fid, cid, oid, ffc in zip(field_names, field_ids, current_prompts, original_prompts, field_full_clauses):
            ffc = ffc if ffc is not None else False  # Default to False if None
            
            if fid in existing_value_map:
                # Update the existing object
                obj = existing_value_map[fid]
                has_changed = False
                
                if obj.current_prompt != cid:
                    obj.current_prompt = cid
                    has_changed = True
                    
                    # Add to catalog update list
                    catalog_update_ids.append(fid)
                    catalog_current_prompts[fid] = cid
                    
                if obj.field_full_clause != ffc:
                    obj.field_full_clause = ffc
                    has_changed = True
                    
                    # Add to catalog update list
                    catalog_update_ids.append(fid)
                    catalog_full_clauses[fid] = ffc
                   
                if has_changed:
                    contract_detail_to_update.append(obj) 
                    # contract_detail_to_update.append(obj)
            else:
                # Create a new object
                contract_detail_to_create.append(
                    LegalUserContractTypeDetail(
                        user_contract_type_master=contract,
                        field_name=fname,
                        field_id=fid,
                        current_prompt=cid,
                        original_prompt=oid,
                        field_full_clause=ffc if ffc is not None else False

                    )
                )
                
                # Add to catalog update list
                catalog_update_ids.append(fid)
                catalog_current_prompts[fid] = cid
                catalog_full_clauses[fid] = ffc


        # Bulk create new objects
        if contract_detail_to_create:
            LegalUserContractTypeDetail.objects.bulk_create(contract_detail_to_create)

        # Update existing objects
        if contract_detail_to_update:
            LegalUserContractTypeDetail.objects.bulk_update(contract_detail_to_update, ['current_prompt', 'field_full_clause'])
            
            
        # Update catalog table current_prompt values
        if catalog_update_ids:
            catalog_records = LegalCatalogTable.objects.filter(field_id__in=catalog_update_ids)
            for catalog in catalog_records:
                if catalog.field_id in catalog_current_prompts:
                    catalog.current_prompt = catalog_current_prompts[catalog.field_id]
                
                if catalog.field_id in catalog_full_clauses:
                    catalog.field_full_clause = catalog_full_clauses[catalog.field_id]
            LegalCatalogTable.objects.bulk_update(catalog_records, ['current_prompt', 'field_full_clause'])
        # contract_detail = [
        #     UserContractTypeDetail
        #     (user_contract_type_master = contract,
        #      field_name = fname, 
        #      field_id = fid) if not exist(fid) else None for fname, fid in zip(field_names, field_ids)]
        # contract_detail = list(filter(lambda con_type: con_type != None, contract_detail))
        # UserContractTypeDetail.objects.bulk_create(contract_detail)
        contract.save()
        return LegalUpdateContract(update_contract = contract)



############Projects section####################################
class LegalCreationCases(graphene.Mutation):
    projects=graphene.Field(LegalCasesType)

    class Arguments:
        input = LegalCaseInput(required=True)

    def mutate(self, info, input):
        user = info.context.user.id
        print("user_value", user)
        vals = input.assign_user
        id = input.service_id
        print("id", id)
        current_tenant = connect.tenant
        schema_name = connect.schema_name
        print('current schema name ',current_tenant)
        print('schema name ',schema_name)
        # _, raw_pk = Node.from_global_id(id)
        pro = LegalCases.objects.create(project_name = input.project_name, 
                                      description = input.description,
                                      date_format = input.date_format, 
                                      active=input.active, 
                                      ocr=input.ocr,
                                      repository_active=input.repository_active,
                                      catalog_file_id=input.classification_file_id,
                                      default_contract_type_id=input.default_contract_type_id,
                                      created_by_id=user,
                                      modified_by_id=user)
        
       
        pro.save()

        
        name = pro.project_name
        print("project_name", name)
        directory1 = os.getcwd()
        print(directory1)
        basepath=directory1.replace(os.sep, posixpath.sep)
        print(basepath)
        newpath = LEGAL_FRONTEND_LOCATION.replace(os.sep, posixpath.sep)
        print(newpath)
        os.makedirs(os.path.join(newpath, schema_name, name))
        print("project_value", pro)
        data = pro.id
        print("project_id", data)
        pro.project_id = data
        pro.total_files = 0
        pro.save()
        user_ids = [Node.from_global_id(user_id.get("user_id"))[1] for user_id in vals]
        users = ExtendUser.objects.filter(id__in=user_ids)
        pro_user = [UserLegalCases(user = user, project = pro) for user in users]
        UserLegalCases.objects.bulk_create(pro_user)
        return LegalCreationCases(projects=pro)
    
class DeactiveCases(graphene.Mutation):
    ok = graphene.Boolean()

    class Arguments:
        id = graphene.String(required=True)
        folder = graphene.String(required=True)

    @classmethod
    def mutate(cls, root, info, **kwargs):
        id = kwargs["id"]
        print("id", id)
        _, raw_pk = Node.from_global_id(id)
        obj = LegalCases.objects.get(id= raw_pk)
        if kwargs["folder"] == "Delete":
            print("Delete folder")
            conn_string = 'postgresql://postgres:postgres@127.0.0.1:5433/legaldb'
            db = create_engine(conn_string)
            conn = db.connect()
            drop_trigger_sql = """
            DROP TRIGGER IF EXISTS instead_of_delete_trigger ON barchart_project;
            """
            create_trigger_sql = """
            CREATE OR REPLACE FUNCTION instead_of_delete_trigger_func()
            RETURNS TRIGGER AS $$
            BEGIN
                DELETE FROM barchart_project WHERE project_id = OLD.id;
                RETURN NULL;
            END;
            $$ LANGUAGE plpgsql;

            CREATE TRIGGER instead_of_delete_trigger
            INSTEAD OF DELETE ON barchart_project
            FOR EACH ROW
            EXECUTE FUNCTION instead_of_delete_trigger_func();
            """
            with connection.cursor() as cursor:
                cursor.execute(drop_trigger_sql)
                cursor.execute(create_trigger_sql)
            conn.commit()
            conn.close()
            name = obj.project_name
            newpath = LEGAL_FRONTEND_LOCATION.replace(os.sep, posixpath.sep)
            if os.path.exists(os.path.join(newpath, name)):
                os.rmdir(os.path.join(newpath, name))
            obj.delete()
            return cls(ok=True)
        if kwargs["folder"] == "Deactive":
            obj.active= False
            obj.save()
            return cls(ok=True)
        

class UpdateCases(graphene.Mutation):
    projects=graphene.Field(LegalCasesType)

    class Arguments:
        input = UpdateCaseUserInput(required=True)
        
    def mutate(self, info, input):
        pro = LegalCases.objects.get(project_name=input.project_name)
        # pro.project_name = input.project_name
        pro.description = input.description
        pro.active = input.active
        vals = input.assign_user
        user_emails = [user_email.get("user_email") for user_email in vals]
        users = ExtendUser.objects.filter(email__in=user_emails)
        removed_users = UserLegalCases.objects.filter(project=pro).exclude(user__in = users)
        existing_users = UserLegalCases.objects.filter(user__in = users, project=pro).all()
        def exist(user):
            return len(list(filter(lambda userproject: userproject.user.email == user.email, existing_users))) > 0
        if removed_users.count() > 0:
            removed_users.delete()

        proj_users = [UserLegalCases(user=user, project=pro) if not exist(user) else None for user in users]
        proj_users = list(filter(lambda proj_user: proj_user != None, proj_users))
        UserLegalCases.objects.bulk_create(proj_users)
        pro.save()
        return UpdateCases(projects = pro)

class UpdateCase(graphene.Mutation):
    projects=graphene.Field(LegalCasesType)

    class Arguments:
        input = UpdateCaseUserInput1(required=True)
        
    def mutate(self, info, input):
        pro = LegalCases.objects.get(project_name=input.project_name)
        pro.description = input.description
        pro.active = input.active
        pro.ocr = input.ocr
        pro.catalog_file_id = input.classification_file_id
        pro.default_contract_type_id=input.default_contract_type_id
        # id = input.service_id
        # _, raw_pk = Node.from_global_id(id)
        # pro.service_id = raw_pk
        vals = input.assign_user
        user_ids = [Node.from_global_id(user_id.get("user_id"))[1] for user_id in vals]
        users = ExtendUser.objects.filter(id__in=user_ids)
        removed_users = UserLegalCases.objects.filter(project=pro).exclude(user__in = users)
        existing_users = UserLegalCases.objects.filter(user__in = users, project=pro).all()
        def exist(user):
            return len(list(filter(lambda userproject: userproject.user.id == user.id, existing_users))) > 0
        if removed_users.count() > 0:
            removed_users.delete()

        proj_users = [UserLegalCases(user=user, project=pro) if not exist(user) else None for user in users]
        proj_users = list(filter(lambda proj_user: proj_user != None, proj_users))
        UserLegalCases.objects.bulk_create(proj_users)
        pro.save()
        return UpdateCases(projects = pro)

        
############################## Legal Files section #################################

class LegalDeleteFile(graphene.Mutation):
    ok = graphene.Boolean()
   
    class Arguments:
        ids = graphene.List(graphene.String, required=True)
       
    @classmethod
    def mutate(cls, root, info, **kwargs):
        ids = kwargs["ids"]
        print("IDS", ids)
        for id in ids:
            print("ID", id)
            _, raw_pk = Node.from_global_id(id)
            # _, raw_pk = Node.from_global_id(kwargs["id"])
            obj = LegalFile.objects.get(id=raw_pk)
            fileStatus = obj.file_status
            if fileStatus not in ["To be Processed", "Being Processed", "error in process"]:
                raise Exception("Cannot delete processed file.")
            project = obj.project
            files_count = obj.project.total_files
            pro = LegalCases.objects.get(id=project.id)
            project_name = pro.project_name
            pro.total_files = files_count - 1
            pro.save()
            file_name = obj.file_name
            path = obj.file_path.path
            json_path = path.replace('.PDF', '.json').replace('.pdf', '.json')
            zip_path = path.replace('.PDF', '.zip').replace('.pdf', '.zip')
            imageFolder, extension = os.path.splitext(path)
            directory_path = os.path.dirname(imageFolder)
            viewer_json_path = directory_path + '/json/' + file_name + '.json'
            frontendpath = LEGAL_FRONTEND_LOCATION.replace(os.sep, posixpath.sep)

            frontend_pdf_file = os.path.join(frontendpath, project_name) + '/' + file_name + '.pdf'
            frontend_json_file = os.path.join(frontendpath, project_name) + '/' + file_name + '.json'
            print(frontend_pdf_file, frontend_json_file)
            if os.path.exists(path):
                os.remove(path)
            if os.path.exists(json_path):
                os.remove(json_path)
            if os.path.exists(zip_path):
                os.remove(zip_path)  
            if os.path.exists(imageFolder):
                shutil.rmtree(imageFolder)
            if os.path.exists(viewer_json_path):
                os.remove(viewer_json_path)
            if os.path.exists(frontend_pdf_file):
                os.remove(frontend_pdf_file)
            if os.path.exists(frontend_json_file):
                os.remove(frontend_json_file)
            obj.delete()
            return cls(ok=True)

##########################################################################
################################################################
class LegalFileMutations:
    LegalFileDelete=LegaFileDelete.Field()
    LegalCreateContract=LegalCreateContract.Field()
    LegalDeleteUserContract=LegalDeleteUserContract.Field()
    LegalUpdateContract=LegalUpdateContract.Field()
    LegalCreationCases=LegalCreationCases.Field()
    DeactiveCases=DeactiveCases.Field()
    LegalDeleteFile=LegalDeleteFile.Field()
    UpdateCases=UpdateCases.Field()
    UpdateCase=UpdateCase.Field()