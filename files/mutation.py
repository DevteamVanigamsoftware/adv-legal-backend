import shutil
import graphene 
import os
import pandas as pd
from sqlalchemy import create_engine
from django.db import connection
from aavanam.settings import MEDIA_ROOT
import json
from django.db.models import Q
from projects.models import (
    Projects, 
    DocData, 
    DocDataAudit,
    UserProject,
)
from .models import CatalogFile, CatalogTable, ProjectFile, UserContractTypeMaster, UserContractTypeDetail
from .types import ProjectFileType, UserContractTypeMasterType
from graphene.relay.node import Node
from aavanam.settings import FRONTEND_LOCATION
import posixpath
from users.models import ExtendUser
from projects.types import UserProjectType
from legal.models import LegalFile, UserLegalCases

class FilesInput(graphene.InputObjectType):
    fileId = graphene.String(required=True)
   
class UserContractInput(graphene.InputObjectType):
    files = graphene.List(FilesInput, required=True)
    user_contract_type = graphene.Int()

class FieldsInput(graphene.InputObjectType):
    field_id = graphene.String(required=True)
    field_name = graphene.String(required=True)
    current_prompt = graphene.String()
    original_prompt = graphene.String()
    field_full_clause = graphene.Boolean()
    # zuva_contract_type = graphene.String(required=True) 

class ContractInput(graphene.InputObjectType):
    assign_field = graphene.List(FieldsInput, required=True)
    zuva_type = graphene.String()  
    contract_type = graphene.String()

class UpdateContractInput(graphene.InputObjectType):
    assign_field = graphene.List(FieldsInput, required=True)  
    contract_id = graphene.Int()
    contract_type = graphene.String()
    zuva_type = graphene.String() 
  
class AssignUserInput(graphene.InputObjectType):
    files = graphene.List(FilesInput, required=True)
    user_assign = graphene.String()
  

class UnlockFileMutation(graphene.Mutation):
    files = graphene.Field(ProjectFileType)
    class Arguments:
        fileId = graphene.String()

    def mutate(self, info, fileId):

        if fileId:
            _, raw_pk = Node.from_global_id(fileId)
            dtype = ProjectFile.objects.get(Q(id=raw_pk))
            # print(dtype.query)
            lockfile = ProjectFile.objects.get(Q(id=raw_pk))
            print("lockfile", lockfile)
            lockfile.lock = False
            lockfile.locked_by = None
            lockfile.save() 
        
        return UnlockFileMutation(files=dtype)
    
def retrieve_file_data(fileId):
    _, raw_pk = Node.from_global_id(fileId)
    dtype = ProjectFile.objects.get(Q(id=raw_pk))
    return dtype

def update_file_status(file):
    file.file_status = "Review Completed"
    file.save()
    # user_project = UserProject.objects.filter(file=file)
    # user_project.delete()

def process_json_data(file_path, file, project):
    with open(file_path, 'r', encoding='utf-16') as jsonfile:
        json_data = json.load(jsonfile)
        for val in json_data:
            doc_id = val.get('id')
            doc_com = val.get('comment').get('text')
            doc_con = val.get('content').get('text')
            doc_con_text = val.get('content').get('text_audit')
            try:
                field, created = DocData.objects.update_or_create(
                    file=file,
                    project=project,
                    field_name=doc_com,
                    field_id=doc_id,
                    defaults={"field_value": doc_con}
                )
                if created:
                    field.save()
                    display_format = "\nField, {}, has been saved."
                    print(display_format.format(field))
                    print("EXTRACT -> ", field)
                    print("EXTRACT_ID", field.id)
                    for val1 in doc_con_text:
                        # print("val1", val1)
                        doc_text = val1.get('text')
                        print("doc_text", doc_text)
                        audit, created = DocDataAudit.objects.get_or_create(
                            extract_field =  field,
                            file = file,
                            project = project,
                            field_name=doc_com,
                            field_id=doc_id,
                            field_value = doc_text,
                        )
                        if created:
                            audit.save()
                            print("FIELD", field)
                else:
                    print('updated:', field)
                    for val1 in doc_con_text:
                        # print("val1", val1)
                        doc_text = val1.get('text')
                        print("doc_text", doc_text)
                        audit, created = DocDataAudit.objects.get_or_create(
                            extract_field =  field,
                            file = file,
                            project = project,
                            field_name=doc_com,
                            field_id=doc_id,
                            field_value = doc_text,
                        )
                        if created:
                            audit.save()
                            print("FIELD", field)
            except Exception as ex:
                print(str(ex))
                msg = "\n\nSomething went wrong saving this field: {}\n{}".format(
                    doc_com, str(ex))
                print(msg)
            # Extract and process fields and values
            # Create or update DocData and DocDataAudit objects


def prepare_dataframe(filestatus, user):
    fields = ["Title", "Effective Date", "Expiration Date", "Parties",
              "Governing Law", "Venue", "Payment Due Dates", "Payment Method"]
    data = DocData.objects.filter(file=filestatus, field_name__in=fields)
    df = pd.DataFrame(list(data.values('id', 'file_id', 'field_name', 'field_value')))
    table = pd.pivot_table(df, values='field_value', index=['file_id'], columns=['field_name'], aggfunc='first')
    table.columns = table.columns.str.lower()
    table.columns = table.columns.str.replace(' ', '_')
    val = ['file_id', 'title', 'effective_date', 'expiration_date',
           'parties', 'governing_law', 'venue', 'payment_due_dates', 'payment_method',
           'created_by_id', 'modified_by_id']
    for col_name in val:
        if col_name not in table.columns:
            if col_name == 'file_id':
                table[col_name] = filestatus.id
            elif col_name == 'created_by_id':
                table[col_name] = user
            elif col_name == 'modified_by_id':
                table[col_name] = user
            else:
                table[col_name] = ''
    return table


def append_data_to_postgres(table):
    conn_string = 'postgresql://postgres:postgres@127.0.0.1:5432/aavanam2'
    db = create_engine(conn_string)
    conn = db.connect()
    query = """INSERT INTO projects_dataview(file_id, title, effective_date, expiration_date, parties,
               governing_law, venue, payment_due_dates, payment_method, created_by_id, modified_by_id)
               VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (file_id) DO UPDATE SET
               title=EXCLUDED.title, effective_date=EXCLUDED.effective_date,
               expiration_date=EXCLUDED.expiration_date, parties=EXCLUDED.parties,
               governing_law=EXCLUDED.governing_law, venue=EXCLUDED.venue,
               payment_due_dates=EXCLUDED.payment_due_dates,
               payment_method=EXCLUDED.payment_method, created_by_id=EXCLUDED.created_by_id,
               modified_by_id=EXCLUDED.modified_by_id"""

    args = [
        (
            row.file_id, row.title, row.effective_date, row.expiration_date,
            row.parties, row.governing_law, row.venue, row.payment_due_dates,
            row.payment_method, row.created_by_id, row.modified_by_id
        )
        for _, row in table.iterrows()
    ]

    with connection.cursor() as cursor:
        cursor.executemany(query, args)

    conn.commit()
    conn.close()

class FileStatusMutation(graphene.Mutation):
    file = graphene.Field(ProjectFileType)
   
    class Arguments:
        fileId = graphene.String()

    def mutate(self, info, fileId):
        user = info.context.user.id
        if fileId:
            file = retrieve_file_data(fileId)
            projectId = file.project.id
            project = Projects.objects.get(id=projectId)
            foldername = project.project_name
            filename = file.file_name
            json_path = foldername + '/TBProcessed/json/'
            schema_name = connection.schema_name
            root_path = os.path.join(MEDIA_ROOT, schema_name, json_path)
            # root_path = os.path.join(MEDIA_ROOT, json_path)
            json_name = filename + '.json'
            file_path = os.path.join(root_path, json_name)
            process_json_data(file_path, file, project)
            # dataframe = prepare_dataframe(file, user)
            # append_data_to_postgres(dataframe)
            update_file_status(file)
        return FileStatusMutation(file=file)
    
class CreateContract(graphene.Mutation):
    contract = graphene.Field(UserContractTypeMasterType)

    class Arguments:
        input = ContractInput(required=True)

    def mutate(self, info, input):
        vals = input.assign_field
        print("Value", vals)
        ctype = UserContractTypeMaster.objects.create(contract_type_name= input.contract_type, contract_zuva_type = input.zuva_type)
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
                UserContractTypeDetail(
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
        # ctype_detail = [UserContractTypeDetail(user_contract_type_master = ctype, field_name = fname, field_id = fid) for fname, fid in zip(field_names, field_ids)]
        # UserContractTypeDetail.objects.bulk_create(ctype_detail)
        # Bulk create new objects
        if contract_detail_to_create:
            UserContractTypeDetail.objects.bulk_create(contract_detail_to_create)
            
        # Update catalog table current_prompt values
        if catalog_update_ids:
            catalog_records = CatalogTable.objects.filter(field_id__in=catalog_update_ids)
            for catalog in catalog_records:
                if catalog.field_id in catalog_current_prompts:
                    catalog.current_prompt = catalog_current_prompts[catalog.field_id]
                
                if catalog.field_id in catalog_full_clauses:
                    catalog.field_full_clause = catalog_full_clauses[catalog.field_id]
            CatalogTable.objects.bulk_update(catalog_records, ['current_prompt', 'field_full_clause'])
            
        return CreateContract(contract=ctype)
    
class UserContract(graphene.Mutation):
    user_contract = graphene.List(ProjectFileType)

    class Arguments:
        input = UserContractInput(required=True)

    def mutate(self, info, input):
        ucont_vals = input
        files= ucont_vals.files
        file_ids = [file_id.get("fileId") for file_id in files]
        user_cont = ucont_vals.user_contract_type
        fileids = []
        for file_id in file_ids:
            _, raw_pk = Node.from_global_id(file_id)
            files1 = ProjectFile.objects.filter(Q(id__in = raw_pk))
            fileids.append(raw_pk)
        user_contract = UserContractTypeMaster.objects.get(pk=user_cont)
        ProjectFile.objects.bulk_update([ProjectFile(id = fileid, user_contract_type = user_contract) for fileid in fileids], ["user_contract_type"])
        print("Updated successfully")
        return UserContract(user_contract=files1)
    
class DeleteUserContract(graphene.Mutation):
    ok = graphene.Boolean()

    class Arguments:
        id = graphene.Int(required=True)
       
    @classmethod
    def mutate(cls, root, info, **kwargs ):
        obj = UserContractTypeMaster.objects.get(id=kwargs["id"])
        print("obj", obj)
        # Find related ProjectFiles through project_id and contract_type_id
        from files.models import ProjectFile
        from projects.models import UserProject

        # Find related ProjectFiles based on contract_type_id (adjust if necessary)
        related_files = ProjectFile.objects.filter(contract_type_id=obj.id)

        # Step 1: Unlink the files by setting them to NULL in UserProject
        UserProject.objects.filter(file__in=related_files).update(file=None)

        # Step 2: Delete the related ProjectFiles
        related_files.delete()
        
        obj.delete()
        return cls(ok=True)

class DeleteCatalog(graphene.Mutation):
    ok = graphene.Boolean()
   
    class Arguments:
        id = graphene.Int(required=True)
       
    @classmethod
    def mutate(cls, root, info, **kwargs):
        obj = CatalogFile.objects.get(id=kwargs["id"])
        print("delete catalog file", obj)
        obj.delete()
        return cls(ok=True)

class UpdateContract(graphene.Mutation):
    update_contract = graphene.Field(UserContractTypeMasterType)

    class Arguments:
        input = UpdateContractInput(required=True)

    def mutate(self, info, input):
        vals = input.assign_field
        print("Value", vals)
        contract = UserContractTypeMaster.objects.get(id= input.contract_id)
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
        removed_values = UserContractTypeDetail.objects.filter(user_contract_type_master=contract).exclude(Q(field_id__in=field_ids))
        existing_values = UserContractTypeDetail.objects.filter(user_contract_type_master=contract).all()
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
                    UserContractTypeDetail(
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
            UserContractTypeDetail.objects.bulk_create(contract_detail_to_create)

        # Update existing objects
        if contract_detail_to_update:
            UserContractTypeDetail.objects.bulk_update(contract_detail_to_update, ['current_prompt', 'field_full_clause'])
            
            
        # Update catalog table current_prompt values
        if catalog_update_ids:
            catalog_records = CatalogTable.objects.filter(field_id__in=catalog_update_ids)
            for catalog in catalog_records:
                if catalog.field_id in catalog_current_prompts:
                    catalog.current_prompt = catalog_current_prompts[catalog.field_id]
                
                if catalog.field_id in catalog_full_clauses:
                    catalog.field_full_clause = catalog_full_clauses[catalog.field_id]
            CatalogTable.objects.bulk_update(catalog_records, ['current_prompt', 'field_full_clause'])
        # contract_detail = [
        #     UserContractTypeDetail
        #     (user_contract_type_master = contract,
        #      field_name = fname, 
        #      field_id = fid) if not exist(fid) else None for fname, fid in zip(field_names, field_ids)]
        # contract_detail = list(filter(lambda con_type: con_type != None, contract_detail))
        # UserContractTypeDetail.objects.bulk_create(contract_detail)
        contract.save()
        return UpdateContract(update_contract = contract)
    
class DeleteFile(graphene.Mutation):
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
            obj = ProjectFile.objects.get(id=raw_pk)
            fileStatus = obj.file_status
            if fileStatus not in ["To be Processed", "Being Processed", "error in process"]:
                raise Exception("Cannot delete processed file.")
            project = obj.project
            files_count = obj.project.total_files
            pro = Projects.objects.get(id=project.id)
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
            frontendpath = FRONTEND_LOCATION.replace(os.sep, posixpath.sep)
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

class UserAssignedMutation(graphene.Mutation):
    user_assign = graphene.List(UserProjectType)

    class Arguments:
        input = AssignUserInput(required=True)

    def mutate(self, info, input):
        files = input.files
        print("files ", files)
        file_ids = [file_id.get("fileId") for file_id in files]
        print("file_ids", file_ids)
        a_user_id = input.user_assign
        print("a_user_id", a_user_id)
        fileids = []
        _, pk = Node.from_global_id(a_user_id)
        a_user = ExtendUser.objects.get(pk=pk)
        for file_id in file_ids:
            _, raw_pk = Node.from_global_id(file_id)
            project_file = LegalFile.objects.get(pk=raw_pk)
            print("project_file", project_file)
            project_id = project_file.project

            user_project, created = UserLegalCases.objects.get_or_create(file=project_file, project=project_id)
            if not created:
                # Update the user
                user_project.user = a_user
                user_project.save()
                fileids.append(user_project)
            else:
                # If it's a new entry, set the user and save it
                user_project.user = a_user
                user_project.save()
                fileids.append(user_project)
               
        print("fileids", fileids)
        print("Update successfully")
        return UserAssignedMutation(user_assign = fileids)