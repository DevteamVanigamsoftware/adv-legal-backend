from collections import defaultdict
import json
import os
import shutil
from django.shortcuts import render
import numpy as np
import pandas as pd
import requests
from sqlalchemy import create_engine
from projects.models import DocData, Projects, UserProject
from users.models import ExtendUser
from django.db.models import Q

from files.databasetozuva import Zuvaallpdfcatalog, Zuvaallpdfuser, datefmtspacy
# from files.imgtoparse import imagetoparse
# from files.parsejson import parsejson
from .models import CatalogTable, ProjectFile, CatalogFile, CatalogDetail, UserContractTypeDetail, UserContractTypeMaster
from django.http import HttpResponse, JsonResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from datetime import datetime
from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer
from graphene.relay.node import Node

from transformers import pipeline
# from sentence_transformers import SentenceTransformer

# PDF Parser
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfinterp import resolve1
from aavanam.settings import FILE_BAR, MEDIA_ROOT, CHANGE_DIR
from django.core.management import call_command
from django.core.management.commands.inspectdb import Command
from django.conf import settings
import spacy
from django.core import serializers
import chardet

#Langchain

# from langchain.embeddings import HuggingFaceEmbeddings
# from langchain.vectorstores import FAISS
# from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter

from datasets import Dataset
from django_tenants.utils import connection
import re
from aavanam.settings import MODEL_PATH
nlp = spacy.load("en_core_web_sm")

def import_field_from_excel_file(request):
        data = pd.read_excel('Upload_file/Excel/fieldsWithcontract_with_prompts_updated.xlsx')
        lenth = len(data)
        print("Lenth", lenth)
        data_val = data.values
        print("data_val", data_val)
        for r in range(lenth):
            field_name = data_val[r][1]
            field_id = data_val[r][0]
            field_group = data_val[r][2]
            original_prompt = data_val[r][3]
            current_prompt = data_val[r][4]
            field_full_clause = data_val[r][5]
            print("FieldName", field_name)
            print("FieldId", field_id)
            print("field_Group", field_group)
            # fields = field_group.split(';')
            contract = str(field_group)[1:-1]
            res = contract.replace("'","")
            fields = [group.strip() for group in res.split(',')]
            # fields = res.split(',')
            for group in fields:
                print("Group", group)
                try:
                    field, created = CatalogTable.objects.get_or_create(
                        field_name=field_name,
                        field_id=field_id,
                        contract_type=group,
                        original_prompt = original_prompt,
                        current_prompt = current_prompt,
                        field_full_clause = field_full_clause
                    )
                    if created:
                        field.save()
                        display_format = "\nField, {}, has been saved."
                        print(display_format.format(field))
                except Exception as ex:
                    print(str(ex))
                    msg = "\n\nSomething went wrong saving this field: {}\n{}".format(field_name, str(ex))
                    print(msg)
                    
        return HttpResponse("ok")

def import_from_excel_file():
    data = pd.read_csv('Upload_file/Excel/fields.csv')
    # data = pd.read_excel('/mnt/d/fields_output.xlsx')
    lenth = len(data)
    print("Lenth", lenth)
    data_val = data.values
    print("data_val", data_val)
    for r in range(lenth):
        field_id = data_val[r][0]
        field_name = data_val[r][1]
        classifications = data_val[r][2]
        print("FieldName", field_name)
        print("FieldId", field_id)
        print("classifications", classifications)
        # fields = classifications.split(';')
        contract = str(classifications)[1:-1]
        res = contract.replace("'","")
        fields = [group.strip() for group in res.split(',')]
        # fields = res.split(',')
        print("fields", fields)
        for group in fields:
            print("Group", group)
            try:
                field, created = CatalogTable.objects.get_or_create(
                    field_name=field_name,
                    field_id=field_id,
                    contract_type=group
                )
                if created:
                    field.save()
                    display_format = "\nField, {}, has been saved."
                    print(display_format.format(field))
            except Exception as ex:
                print(str(ex))
                msg = "\n\nSomething went wrong saving this field: {}\n{}".format(field_name, str(ex))
                print(msg)

def get_zuva_fields(request):
    url = "https://us.app.zuva.ai/api/v2/fields"
    headers = {
        'Accept': 'application/json',
        'Authorization': 'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJvcmdfaWQiOiJvcmdfajRQRjVRMkRsVHFXVTQ1MCIsInRvayI6ImNnOGx1bGZxbnNlcjNtYWFmamQwIiwidSI6ImF1dGgwfDYzMjFhODE3YWJkZTU1NDAxYmIxNTY1MyJ9.d8N6On6iLdvHtSLZcNRCYsi70xBQQXObDysBwWUK0q0'
    }

    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        with open('Upload_file/Json/getzuvafields.json', 'wb') as f:
            f.write(response.content)
        print("Request successful.")
        with open('Upload_file/Json/getzuvafields.json', 'r') as file:
            data = json.load(file)

        # Initialize empty lists for field_id, name, and classifications
        field_ids = []
        names = []
        classifications_list = []

        # Iterate over each JSON object in the data list
        for obj in data:
            # Extract field_id and name
            field_id = obj['field_id']
            name = obj['name']

            # Extract unique classifications if document_types is not None and not empty
            document_types = obj['document_types']
            if document_types:
                classifications = list(set(classification for doc_type in document_types if doc_type.get('classifications') is not None for classification in doc_type['classifications']))
            else:
                classifications = []

            # Append values to respective lists
            field_ids.append(field_id)
            names.append(name)
            classifications_list.append(classifications)

        # Create a DataFrame from the extracted values
        df = pd.DataFrame({'field_id': field_ids, 'name': names, 'classifications': classifications_list})

        # Print the resulting DataFrame
        print(df)

        df.to_csv('Upload_file/Excel/fields.csv', index=False)
        import_from_excel_file()

    else:
        print(f"Request failed with status code: {response.status_code}")
        print(response.text)
    return HttpResponse("ok")

def import_field(request, projectid):
    print("projectid zuva all process", projectid)
    _, raw_pk = Node.from_global_id(projectid)
    folder = ProjectFile.objects.filter(project=raw_pk, file_status = "To be Processed")
    path = folder.values_list("file_path","project","user_contract_type", flat=False)
    folder_name = [] 
    for value in path:
        folder_name.append(value)
    print("FolderName", folder_name)
    CFileId = None
    DefaultCType = None
    for val in folder_name:
        print("val", val)
        print("Project_Name", val[1])
        userCtype = val[2]
        print("user contract type", userCtype)
        dateFormat = Projects.objects.get(id=val[1]).date_format
        ocr = Projects.objects.get(id=val[1]).ocr
        print("project date format and ocr", dateFormat, ocr)
        if userCtype is None:
            # pro = Projects.objects.get(project_name=val[1]).classification_file
            catalog = Projects.objects.get(id=val[1]).catalog_file
            ctype = Projects.objects.get(id=val[1]).default_contract_type
            service = Projects.objects.get(id=val[1]).service
            service_url = service.service_api_url
            print("serviceUrl", service_url)
            service_token = service.service_api_key
            print("serviceId, token", service.id, service_token)
            print("catalogId", catalog.id)
            print("DefaultContractTypeId", ctype.id)
            CFileId = catalog.id
            DefaultCType = ctype.id
            ref_path = val[0]
            filepath1 = os.path.join(MEDIA_ROOT, ref_path)
            if os.path.exists(filepath1):
                page_count = 0
                # count = count + 1
                with open(filepath1, 'rb')as fd:
                    print("FD", fd.name)
                    parser = PDFParser(fd)
                    document = PDFDocument(parser)
                    page_count = resolve1(document.catalog['Pages'])['Count']
                    print("final_page_count", page_count)
                    v = ProjectFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            Zuvaallpdfcatalog(val, DefaultCType, service_url, service_token, dateFormat, ocr)
        else:
            print("Not Null", userCtype)
            ref_path = val[0]
            service = Projects.objects.get(id=val[1]).service
            service_url = service.service_api_url
            print("serviceUrl", service_url)
            service_token = service.service_api_key
            filepath1 = os.path.join(MEDIA_ROOT, ref_path)
            if os.path.exists(filepath1):
                page_count = 0
                # count = count + 1
                with open(filepath1, 'rb')as fd:
                    print("FD", fd.name)
                    parser = PDFParser(fd)
                    document = PDFDocument(parser)
                    page_count = resolve1(document.catalog['Pages'])['Count']
                    print("final_page_count", page_count)
                    v = ProjectFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            Zuvaallpdfuser(val, userCtype, service_url, service_token, dateFormat, ocr)
    return HttpResponse(folder_name)

def import_fieldId(request, pk):
    print("frontEnd file Id", pk)
    _, raw_pk = Node.from_global_id(pk)
    print("Raw_pk", raw_pk)
    folder = ProjectFile.objects.filter(id=raw_pk)
    path = folder.values_list("file_path","project","user_contract_type", flat=False)
    folder_name = [] 
    for value in path:
        folder_name.append(value)
    print(folder_name)
    CFileId = None
    DefaultCType = None
    for val in folder_name:
        print("Project_Name", val[1])
        userCtype = val[2]
        print("user contract type", userCtype)
        dateFormat = Projects.objects.get(id=val[1]).date_format
        ocr = Projects.objects.get(id=val[1]).ocr
        print("project date format and ocr", dateFormat, ocr)
        if userCtype is None:
            # pro = Projects.objects.get(project_name=val[1]).classification_file
            catalog = Projects.objects.get(id=val[1]).catalog_file
            ctype = Projects.objects.get(id=val[1]).default_contract_type
            service = Projects.objects.get(id=val[1]).service
            service_url = service.service_api_url
            print("serviceUrl", service_url)
            service_token = service.service_api_key
            service_name = service.service.service_name.lower() if service.service.service_name else ""
            print("catalogId", catalog.id)
            print("DefaultContractTypeId", ctype.id)
            CFileId = catalog.id
            DefaultCType = ctype.id
            ref_path = val[0]
            filepath1 = os.path.join(MEDIA_ROOT, ref_path)
            print("filePath", filepath1)
            if os.path.exists(filepath1):
                page_count = 0
                # count = count + 1
                with open(filepath1, 'rb')as fd:
                    print("FD", fd.name)
                    parser = PDFParser(fd)
                    document = PDFDocument(parser)
                    page_count = resolve1(document.catalog['Pages'])['Count']
                    print("final_page_count", page_count)
                    v = ProjectFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            # Zuvaallpdfcatalog(val, DefaultCType, service_url, service_token, dateFormat, ocr)
            # Call appropriate LLM function based on service name
            if "zuvadocai" in service_name:
                Zuvaallpdfcatalog(val, DefaultCType, service_url, service_token, dateFormat, ocr)
            elif "aavanam ai" in service_name:
                llm_extraction(val)
            elif "table extraction ai" in ' '.join(service_name.lower().split()):
                nanollm_extraction(val)
            else:
                print("Unknown service name:", service_name)
        else:
            print("Not Null", userCtype)
            ref_path = val[0]
            service = Projects.objects.get(id=val[1]).service
            service_url = service.service_api_url
            service_name = service.service.service_name.lower() if service.service.service_name else ""
            print("serviceUrl", service_url)
            service_token = service.service_api_key
            filepath1 = os.path.join(MEDIA_ROOT, ref_path)
            if os.path.exists(filepath1):
                page_count = 0
                # count = count + 1
                with open(filepath1, 'rb')as fd:
                    print("FD", fd.name)
                    parser = PDFParser(fd)
                    document = PDFDocument(parser)
                    page_count = resolve1(document.catalog['Pages'])['Count']
                    print("final_page_count", page_count)
                    v = ProjectFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            # Zuvaallpdfuser(val, userCtype, service_url, service_token, dateFormat, ocr)
            # Call appropriate LLM function based on service name
            if "zuvadocai" in service_name:
                Zuvaallpdfuser(val, userCtype, service_url, service_token, dateFormat, ocr)
            elif "aavanam ai" in service_name:
                llm_extraction(val)
            elif "table extraction ai" in ' '.join(service_name.lower().split()):
                nanollm_extraction(val)
            else:
                print("Unknown service name:", service_name)
    return HttpResponse(folder_name)



@api_view(['GET'])
@renderer_classes([JSONRenderer])
def sorting(request, foldername, filename, value, format=None):
    print("FolderName", foldername)
    print("FILE_NAME", filename)
    print("MEDIA ROOT", MEDIA_ROOT)
    json_path =  foldername + '/TBProcessed/json/'
    schema_name = connection.schema_name
    root_path = os.path.join(MEDIA_ROOT, schema_name, json_path)
    # root_path = os.path.join(MEDIA_ROOT, json_path)
    print("ROOT PATH", root_path)
    json_name = filename + '.json'
    print("json_name", json_name)
    file_path = os.path.join(root_path, json_name)
    print("file_path", file_path)
    # updated_data = []
    with open(file_path, 'r', encoding='utf-16') as jsonfile:
        json_data = json.load(jsonfile)    
    if value == 'FieldName':
        data = sorted(json_data, key=lambda i: i["comment"]["text"])
    else: 
        data = sorted(json_data, key=lambda i: i["position"]["pageNumber"])
    # print("sort data", data)
    return Response(data)

class JSONView(APIView):
    def post(self, request, format=None):
        # print("catalog name", name)
        print("request_post", request)
        data = json.loads(request.body)
        print("Json_Data", data)
        # json_data = data.get("classfile")
        name = data.get("catalogName")
        active_status = data.get("isChecked")
        contract_type_ids = data.get("contractId")
        # print("Values", json_data)
        print("active", active_status)
        print("contract_type_ids", contract_type_ids)
        contract_type_id = [cId.get("cId") for cId in contract_type_ids]
        print("zuva_contract_types", contract_type_id)
        catalog = CatalogFile.objects.create(catalog_name = name, active = active_status)
        catalog.save()
        contract_ids = UserContractTypeMaster.objects.filter(id__in=contract_type_id)
        catalog_detail = [CatalogDetail(catalog_file = catalog, user_contract_type_master = cid) for cid in contract_ids]
        CatalogDetail.objects.bulk_create(catalog_detail)
        return Response("ok")
    
    def put(self, request, pk, format=None):
        print("catalog id", pk)
        print("request_post", request)
        data = json.loads(request.body)
        print("Json_Data", data)
        # json_data = data.get("classfile")
        catalog_name = data.get("catalogName")
        active_status = data.get("isChecked")
        contract_type_ids = data.get("contractId")
        # print("Values", json_data)
        print("active", active_status, catalog_name)
        print("contract_type_ids", contract_type_ids)
        contract_type_id = [cId.get("cId") for cId in contract_type_ids]
        print("zuva_contract_types", contract_type_id)
        types = UserContractTypeMaster.objects.filter(id__in= contract_type_id)
        print("types", types)
        catalog = CatalogFile.objects.get(id=pk)
        catalog.catalog_name = catalog_name
        catalog.active = active_status
        removed_values = CatalogDetail.objects.filter(catalog_file = catalog).exclude(user_contract_type_master_id__in= contract_type_id)
        existing_values = CatalogDetail.objects.filter(catalog_file = catalog).all()
        print("exist value", existing_values)
        print("removed value", removed_values)
        
        def exist(cid):
            print("cid", cid)
            print("len", len(list(filter(lambda detail: detail.user_contract_type_master.id == cid.id, existing_values))))
            return len(list(filter(lambda detail: detail.user_contract_type_master.id == cid.id, existing_values))) > 0
        if removed_values.count() > 0:
            removed_values.delete()

        catalog_detail = [CatalogDetail(catalog_file = catalog, user_contract_type_master = cid) if not exist(cid) else None for cid in types]
        catalog_detail = [detail for detail in catalog_detail if detail is not None]
        print("catalog_detail", catalog_detail)
        CatalogDetail.objects.bulk_create(catalog_detail)
        catalog.save()
        return Response("ok")
    
def create_form_components(ent_type, field_name, field_value, date_format):
    formio_formats = {
            'MM/DD/YYYY': 'MM/dd/yyyy',
            'DD/MM/YYYY': 'dd/MM/yyyy',
            'YYYY/MM/DD': 'yyyy/MM/dd',
            'Month DD, YYYY': 'MMMM dd, yyyy',
            'DD Month, YYYY': 'dd MMMM, yyyy',
            'YYYY-MM-DD': 'yyyy-MM-dd',
            'MM-DD-YYYY': 'MM-dd-yyyy',
        }
    if ent_type == 'DATE':
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'datetime',
            'label': field_name,
            'enableTime': False,
            'format': formio_formats[date_format],
            'defaultValue': datefmtspacy(field_value.lower().replace(',', ' '))
        }
    elif ent_type == 'BOOLEAN':
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'checkbox',
            'label': field_name,
            'defaultValue': field_value.lower() == 'true'
        }
    elif ent_type == 'STRING' and len(field_value.split()) > 1:
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'textfield',
            'label': field_name,
            'defaultValue': field_value
        }
    else:
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'textarea',
            'label': field_name,
            'defaultValue': field_value
        }
    return component

class JSONFileView(APIView):

    def detect_encoding(self, file_path):
        with open(file_path, 'rb') as file:
            raw_data = file.read()
            result = chardet.detect(raw_data)
            return result['encoding']
       
    def read_json_file(self, file_path, encoding):
        with open(file_path, 'r', encoding=encoding) as jsonfile:
            json_data = json.load(jsonfile)
        return json_data


    def write_json_file(self, file_path, data, encoding):
        with open(file_path, 'w', encoding=encoding) as f:
            json.dump(data, f, default=str)

    def get(self, request, foldername, filename):
        user_id = request.GET.get('user_id', None)
        print("request", user_id)
        _, raw_pk = Node.from_global_id(user_id)
        user = ExtendUser.objects.get(id=raw_pk)
        project = Projects.objects.get(project_name = foldername)
        print("FolderName", foldername)
        print("FILE_NAME", filename)
        file = ProjectFile.objects.get(project__project_name=foldername, file_name=filename)
        existing_assignment = UserProject.objects.filter(project=project, file=file).first()
        # print("existing_assignment", existing_assignment, existing_assignment.user)

        if existing_assignment is None or existing_assignment.user is None:
            user_project = UserProject(user=user, project=project, file=file)
            user_project.save()
        # user_project, created = UserProject.objects.get_or_create(
        #             user_id=user.id,
        #             project=project,
        #             file=file
        #         )
        # if created:
        #     user_project.save()
        file_path = file.file_path.name
        print("file path from table", file_path)
        folder_path = os.path.dirname(file_path)
        print("Folder path:", folder_path)
        json_path =  folder_path + '/json/'
        root_path = os.path.join(MEDIA_ROOT, json_path)
        print("root path", root_path)
        json_name = filename + '.json'
        print("json_name", json_name)
        file_path = os.path.join(root_path, json_name)
        print("file_path", file_path)
        detected_encoding = self.detect_encoding(file_path)
        print("detected_encoding", detected_encoding)
        json_data = self.read_json_file(file_path, detected_encoding)
        data = sorted(json_data, key=lambda i: i["position"]["pageNumber"])
        return Response(data)

    def post(self, request, foldername, filename, format=None):
        data = json.loads(request.body)
        date_format = Projects.objects.get(project_name=foldername).date_format
        content = data['content']
        format_mapping = {
            'MM/DD/YYYY': '%m/%d/%Y',
            'DD/MM/YYYY': '%d/%m/%Y',
            'YYYY/MM/DD': '%Y/%m/%d',
            'Month DD, YYYY': '%B %d, %Y',
            'DD Month, YYYY': '%d %B, %Y',
            'YYYY-MM-DD': '%Y-%m-%d',
            'MM-DD-YYYY': '%m-%d-%Y',
        }
        if content.get("modified_by") is None:
            data['content']['modified_by'] = "Zuva"
            data['content']['text_audit'] = []
            data['position']['form'] = {}
            data['position']['form']['display'] = "form"
            print("Display form", data['position']['form'])
            field_name = data['comment']['text']
            field_value = data['content']['text']
            components = []

            doc = nlp(field_value)
            ent_type = doc.ents[0].label_ if doc.ents else 'string'
            if ent_type == 'DATE':
                date = datefmtspacy(field_value.lower().replace(',', ' '))
                print("converted date", date)
                if date_format not in format_mapping:
                    print("Invalid format choice.")
                else:
                    # Convert the original date to a datetime object
                    parsed_date = datetime.strptime(date, "%Y-%m-%d")

                    # Convert the datetime object to the user-chosen format
                    formatted_date = parsed_date.strftime(format_mapping[date_format])
                    print("formatted_date",formatted_date)
                    data['content']['text'] = formatted_date
            
            # Add a field to the form based on the data type
            component = create_form_components(ent_type, field_name, field_value, date_format)
            components.append(component)
            data['position']['form']['components'] = components

        json_path =  foldername + '/TBProcessed/json/'
        schema_name = connection.schema_name
        root_path = os.path.join(MEDIA_ROOT, schema_name, json_path)
        # root_path = os.path.join(MEDIA_ROOT, json_path)
        json_name = filename + '.json'
        print("json_name", json_name)
        file_path = os.path.join(root_path, json_name)
        print("file_path", file_path)
        detected_encoding = self.detect_encoding(file_path)
        json_data = self.read_json_file(file_path, detected_encoding)
        print(json_data)
        json_data.append(data)
        self.write_json_file(file_path, json_data, detected_encoding)
        data = sorted(json_data, key=lambda i: i["position"]["pageNumber"])
        return Response(data)

    def delete(self, request, pk, foldername, filename, format=None):
        print("FolderName_delete", foldername)
        print("FILE_NAME_delete", filename)
        print("Delete Id", pk)
        json_path =  foldername + '/TBProcessed/json/'
        schema_name = connection.schema_name
        root_path = os.path.join(MEDIA_ROOT, schema_name, json_path)
        print('root path for delete',root_path)
        # root_path = os.path.join(MEDIA_ROOT, json_path)
        json_name = filename + '.json'
        print("json_name", json_name)
        
        file_path = os.path.join(root_path, json_name)
        print("file_path", file_path)
        detected_encoding = self.detect_encoding(file_path)
        json_data = self.read_json_file(file_path, detected_encoding)
        for idx, dictionary in enumerate(json_data):
            if dictionary['id'] == pk:
                json_data.pop(idx)
                break
        self.write_json_file(file_path, json_data, detected_encoding)
        data = sorted(json_data, key=lambda i: i["position"]["pageNumber"])
        return JsonResponse(data, safe=False)

    def put(self, request, pk, foldername, filename, format=None):
        data = request.body
        data_text = data.decode("utf-8")
        val1 = eval(data_text)
        user = val1.get("user")
        edit_text = val1.get("text")
        date_format = Projects.objects.get(project_name=foldername).date_format
        print("post date format", date_format)
        defaultValue = None
        text = None
        format_mapping = {
            'MM/DD/YYYY': '%m/%d/%Y',
            'DD/MM/YYYY': '%d/%m/%Y',
            'YYYY/MM/DD': '%Y/%m/%d',
            'Month DD, YYYY': '%B %d, %Y',
            'DD Month, YYYY': '%d %B, %Y',
            'YYYY-MM-DD': '%Y-%m-%d',
            'MM-DD-YYYY': '%m-%d-%Y',
        }
        try:
            datetime_obj = datetime.strptime(edit_text, "%Y-%m-%dT%H:%M:%S%z")
            defaultValue = datetime_obj.date()
            text = defaultValue.strftime(format_mapping[date_format])
        except Exception as ex :
            print(ex)
            text = edit_text
            defaultValue = edit_text
        print("user, text ->", user, text)
        json_path =  foldername + '/TBProcessed/json/'
        schema_name = connection.schema_name
        root_path = os.path.join(MEDIA_ROOT, schema_name, json_path)
        # root_path = os.path.join(MEDIA_ROOT, json_path)
        json_name = filename + '.json'
        print("json_name", json_name)
        file_path = os.path.join(root_path, json_name)
        print("file_path", file_path)
        updated_data = []
        detected_encoding = self.detect_encoding(file_path)
        json_data = self.read_json_file(file_path, detected_encoding)
        for idx, dictionary in enumerate(json_data):
            print("DICTIONARY", dictionary)
            if dictionary['id'] == pk:
                Dict = dict([("text", dictionary['content']['text']),
                ("modified_by", dictionary['content']['modified_by'])])                
                dictionary['content']['text_audit'].append(Dict)
                print("->", dictionary['content']['text_audit'])
                dictionary['content']['text'] = text
                dictionary['content']['modified_by'] = user                    
                dictionary['position']['form']['components'][0]['defaultValue'] = defaultValue
                print("Form_Component ", dictionary['position']['form']['components'][0]['defaultValue'])
            updated_data.append(dictionary)
        self.write_json_file(file_path, json_data, detected_encoding)
        # with open(file_path, 'w', encoding='utf-16') as f:
        #     json.dump(updated_data, f, default = str)
        data = sorted(updated_data, key=lambda i: i["position"]["pageNumber"])
        return Response(data)
    
@api_view(['GET'])
@renderer_classes([JSONRenderer])   
def file_by_status(request, pk, format=None):
    print("pk", pk)
    _, file_pk = Node.from_global_id(pk)
    print(file_pk)
    qs1 = ProjectFile.objects.get(id= file_pk)
    json_path =  qs1.project_name + '/TBProcessed/json/'
    root_path = os.path.join(MEDIA_ROOT, json_path)
    json_name = qs1.file_name + '.json'
    print("json_name", json_name)
    file_path = os.path.join(root_path, json_name)
    print("file_path", file_path)
    with open(file_path, 'r', encoding='utf-16') as jsonfile:
        json_data = json.load(jsonfile)
        # print("JsonData", json_data)
    return Response(json_data)


def proxy_file_download(request):
    url = request.GET.get('url')
    if not url:
        return HttpResponse("Missing 'url' parameter", status=400)

    try:
        resp = requests.get(url, stream=True)
        resp.raise_for_status()
    except requests.RequestException:
        return HttpResponse("Failed to fetch file", status=500)

    content_type = resp.headers.get("Content-Type", "application/pdf")
    return HttpResponse(resp.content, content_type=content_type)

### NanoLLM Table Extraction

###########################################################################################################

# import fitz
# import os
# from docstrange import DocumentExtractor

# def normalize_docstrange_output_for_bbox(content):
#     """
#     Converts DocStrange extracted output into:
#     [
#         { field_name: [text1, text2, ...] }
#     ]
#     """

#     normalized = []

#     def extract_strings(prefix, value):
#         """Recursively flatten nested structures into strings"""
#         results = []

#         if isinstance(value, str):
#             if value.strip():
#                 results.append(value.strip())

#         elif isinstance(value, dict):
#             for k, v in value.items():
#                 results.extend(extract_strings(f"{prefix}.{k}", v))

#         elif isinstance(value, list):
#             for item in value:
#                 results.extend(extract_strings(prefix, item))

#         return results

#     for field_name, field_value in content.items():
#         extracted_strings = extract_strings(field_name, field_value)

#         if extracted_strings:
#             normalized.append({
#                 field_name: extracted_strings
#             })

#     return normalized

# def DocuqueryDataExtraction(pdf_path, fields):
#     """Extract data from PDF using DocStrange"""
#     print("PDF path for DocStrange:", pdf_path)

#     extractor = DocumentExtractor()
#     extracted_text = extractor.extract(pdf_path)

#     fields_data = extracted_text.extract_data(specified_fields=fields)

#     content = fields_data.get("extracted_fields").get("content")
#     print("DocStrange extracted values:", content)

#     # 🔥 NEW: normalize for bbox extraction
#     bbox_ready_output = normalize_docstrange_output_for_bbox(content)

#     return bbox_ready_output


# from collections import defaultdict


import os
import json
import requests
import fitz
from collections import defaultdict


NANONETS_API_KEY = os.environ.get("NANONETS_API_KEY", "e4dc1cc2-0706-11f1-bd98-0ecb8e6c4415")
NANONETS_EXTRACT_URL = "https://extraction-api.nanonets.com/api/v1/extract/sync"


# ─────────────────────────────────────────────────────────────────
# Step 1: Call Nanonets API — get values + bboxes in one shot
# ─────────────────────────────────────────────────────────────────

def nanonets_extract(pdf_path, field_prompts):
    """
    Calls the Nanonets /api/v1/extract/sync endpoint.

    field_prompts: list of strings like:
        ["Line Item Description: product or service...", "Invoice Number: unique id..."]

    Returns the full API response dict, or None on failure.
    """
    # Extract just the field names (before the colon) for json_options
    field_names = []
    for prompt in field_prompts:
        name = prompt.split(":")[0].strip()
        field_names.append(name)

    print(f"[nanonets] sending {len(field_names)} fields: {field_names}")

    with open(pdf_path, "rb") as f:
        files   = {"file": (os.path.basename(pdf_path), f, "application/pdf")}
        data    = {
            "output_format":    "json",
            "json_options":     json.dumps(field_names),
            "include_metadata": "confidence_score,bounding_boxes",
        }
        headers = {"Authorization": f"Bearer {NANONETS_API_KEY}"}

        try:
            response = requests.post(
                NANONETS_EXTRACT_URL,
                headers=headers,
                files=files,
                data=data,
                timeout=120,
            )
            response.raise_for_status()
            result = response.json()
            print(f"[nanonets] API call success — status {response.status_code}")
            return result

        except requests.exceptions.Timeout:
            print("[nanonets] ERROR: Request timed out (120s)")
        except requests.exceptions.HTTPError as e:
            print(f"[nanonets] HTTP ERROR: {e.response.status_code} — {e.response.text[:300]}")
        except requests.exceptions.RequestException as e:
            print(f"[nanonets] REQUEST ERROR: {e}")
        except ValueError:
            print(f"[nanonets] ERROR: Could not parse JSON response")

    return None


# def parse_nanonets_output(resp_json):
#     results = []

#     json_data = resp_json.get("result", {}).get("json", {})
#     content = json_data.get("content", {})
#     metadata = json_data.get("metadata", {})
#     bounding_boxes = metadata.get("bounding_boxes", {})

#     # --------------------------------
#     # HANDLE SCALAR FIELDS
#     # --------------------------------
#     for field_name, field_value in content.items():

#         if field_name == "table":
#             continue

#         bbox_data = bounding_boxes.get(field_name)
#         if not bbox_data:
#             continue

#         x = bbox_data.get("x")
#         y = bbox_data.get("y")
#         width = bbox_data.get("width")
#         height = bbox_data.get("height")

#         if None in (x, y, width, height):
#             continue

#         page = bbox_data.get("page")
#         single_rect = {
#             "x1": x,
#             "y1": y,
#             "x2": x + width,
#             "y2": y + height,
#             "width": 1,
#             "height": 1,
#             "pageNumber": page,
#         }

#         results.append({
#             "field": field_name,
#             "type": "scalar",
#             "text": str(field_value) if field_value is not None else "",
#             "page": page,
#             "bbox": single_rect,
#             # Scalars have a single rect — matches existing BoundstoRect behaviour
#             "rects": [single_rect],
#             "confidence": bbox_data.get("confidence")
#         })

#     # ----------------------------------------------------------------
#     # HANDLE TABLE — ONE result per ROW
#     # Each row gets:
#     #   bbox  → merged rect spanning all cells   (used as boundingRect)
#     #   rects → list of every cell's bbox        (used for multi-highlight)
#     # This matches the manually-fixed JSON pattern for row "12345"
#     # ----------------------------------------------------------------
#     line_items = content.get("table", [])
#     line_item_boxes = bounding_boxes.get("table", {})

#     for item in line_items:

#         ref = item.get("_ref")
#         if not ref:
#             continue

#         row_boxes = line_item_boxes.get(ref)
#         if not row_boxes:
#             continue

#         cell_rects = []          # individual cell bboxes → goes into position.rects
#         all_x1, all_y1 = [], []
#         all_x2, all_y2 = [], []
#         row_page = None
#         all_confidences = []
#         row_text_parts = []

#         for column_name, column_value in item.items():

#             if column_name == "_ref":
#                 continue

#             column_bbox = row_boxes.get(column_name)
#             if not column_bbox:
#                 continue

#             x = column_bbox.get("x")
#             y = column_bbox.get("y")
#             w = column_bbox.get("width")
#             h = column_bbox.get("height")

#             if None not in (x, y, w, h):
#                 page = column_bbox.get("page")
#                 cell_rect = {
#                     "x1": x,
#                     "y1": y,
#                     "x2": x + w,
#                     "y2": y + h,
#                     "width": 1,
#                     "height": 1,
#                     "pageNumber": page,
#                 }
#                 cell_rects.append(cell_rect)

#                 all_x1.append(x)
#                 all_y1.append(y)
#                 all_x2.append(x + w)
#                 all_y2.append(y + h)

#                 conf = column_bbox.get("confidence")
#                 if conf is not None:
#                     all_confidences.append(conf)

#                 if row_page is None:
#                     row_page = page

#             if column_value is not None:
#                 row_text_parts.append(f"{column_name}: {column_value}")

#         # Skip rows where every cell was missing coordinates
#         if not all_x1:
#             continue

#         # Merged bbox — tightly wraps all cells in the row
#         merged_bbox = {
#             "x1": min(all_x1),
#             "y1": min(all_y1),
#             "x2": max(all_x2),
#             "y2": max(all_y2),
#             "width": 1,
#             "height": 1,
#             "pageNumber": row_page,
#         }

#         avg_confidence = (
#             sum(all_confidences) / len(all_confidences) if all_confidences else None
#         )

#         results.append({
#             "field": "table",
#             "type": "table",
#             # Human-readable row summary shown in the sidebar
#             "text": " | ".join(row_text_parts),
#             "page": row_page,
#             # boundingRect in the final JSON
#             "bbox": merged_bbox,
#             # Each cell becomes its own rect — viewer highlights every cell individually
#             "rects": cell_rects,
#             "confidence": avg_confidence,
#         })

#     return results


# def parse_nanonets_output(resp_json):
#     results = []

#     json_data = resp_json.get("result", {}).get("json", {})
#     content = json_data.get("content", {})
#     metadata = json_data.get("metadata", {})
#     bounding_boxes = metadata.get("bounding_boxes", {})

#     # --------------------------------
#     # HANDLE SCALAR FIELDS
#     # --------------------------------
#     for field_name, field_value in content.items():

#         if field_name == "table":
#             continue

#         bbox_data = bounding_boxes.get(field_name)
#         if not bbox_data:
#             continue

#         x = bbox_data.get("x")
#         y = bbox_data.get("y")
#         width = bbox_data.get("width")
#         height = bbox_data.get("height")

#         if None in (x, y, width, height):
#             continue

#         page = bbox_data.get("page")
#         single_rect = {
#             "x1": x,
#             "y1": y,
#             "x2": x + width,
#             "y2": y + height,
#             "width": 1,
#             "height": 1,
#             "pageNumber": page,
#         }

#         results.append({
#             "field": field_name,
#             "type": "scalar",
#             "text": str(field_value) if field_value is not None else "",
#             "page": page,
#             "bbox": single_rect,
#             "rects": [single_rect],
#             "confidence": bbox_data.get("confidence")
#         })

#     # ----------------------------------------------------------------
#     # HANDLE TABLE — ONE result for the ENTIRE TABLE
#     #
#     # bbox  → single merged rect spanning every cell in every row
#     # rects → every individual cell rect across all rows
#     #
#     # Result: one sidebar entry, every cell highlighted simultaneously
#     # ----------------------------------------------------------------
#     line_items = content.get("table", [])
#     line_item_boxes = bounding_boxes.get("table", {})

#     # Accumulate across ALL rows
#     all_cell_rects = []
#     all_x1, all_y1, all_x2, all_y2 = [], [], [], []
#     all_confidences = []
#     all_row_texts = []
#     table_page = None

#     for item in line_items:

#         ref = item.get("_ref")
#         if not ref:
#             continue

#         row_boxes = line_item_boxes.get(ref)
#         if not row_boxes:
#             continue

#         row_text_parts = []

#         for column_name, column_value in item.items():

#             if column_name == "_ref":
#                 continue

#             column_bbox = row_boxes.get(column_name)
#             if not column_bbox:
#                 continue

#             x = column_bbox.get("x")
#             y = column_bbox.get("y")
#             w = column_bbox.get("width")
#             h = column_bbox.get("height")

#             if None not in (x, y, w, h):
#                 page = column_bbox.get("page")

#                 cell_rect = {
#                     "x1": x,
#                     "y1": y,
#                     "x2": x + w,
#                     "y2": y + h,
#                     "width": 1,
#                     "height": 1,
#                     "pageNumber": page,
#                 }

#                 all_cell_rects.append(cell_rect)

#                 all_x1.append(x)
#                 all_y1.append(y)
#                 all_x2.append(x + w)
#                 all_y2.append(y + h)

#                 conf = column_bbox.get("confidence")
#                 if conf is not None:
#                     all_confidences.append(conf)

#                 if table_page is None:
#                     table_page = page

#             if column_value is not None:
#                 row_text_parts.append(f"{column_name}: {column_value}")

#         if row_text_parts:
#             all_row_texts.append(" | ".join(row_text_parts))

#     # Only emit a table result if we found at least one valid cell
#     if all_cell_rects:
#         merged_bbox = {
#             "x1": min(all_x1),
#             "y1": min(all_y1),
#             "x2": max(all_x2),
#             "y2": max(all_y2),
#             "width": 1,
#             "height": 1,
#             "pageNumber": table_page,
#         }

#         avg_confidence = (
#             sum(all_confidences) / len(all_confidences) if all_confidences else None
#         )

#         results.append({
#             "field": "table",
#             "type": "table",
#             # Full table text — one row per line, shown in sidebar
#             "text": "\n".join(all_row_texts),
#             "page": table_page,
#             # boundingRect wraps the entire table
#             "bbox": merged_bbox,
#             # Every cell rect across all rows — viewer highlights each cell
#             "rects": all_cell_rects,
#             "confidence": avg_confidence,
#         })

#     return results

# def parse_nanonets_output(resp_json):
#     results = []

#     json_data = resp_json.get("result", {}).get("json", {})
#     content = json_data.get("content", {})
#     metadata = json_data.get("metadata", {})
#     bounding_boxes = metadata.get("bounding_boxes", {})

#     # --------------------------------
#     # HANDLE SCALAR FIELDS
#     # --------------------------------
#     for field_name, field_value in content.items():

#         if field_name == "table":
#             continue

#         bbox_data = bounding_boxes.get(field_name)
#         if not bbox_data:
#             continue

#         x = bbox_data.get("x")
#         y = bbox_data.get("y")
#         width = bbox_data.get("width")
#         height = bbox_data.get("height")

#         if None in (x, y, width, height):
#             continue

#         page = bbox_data.get("page")
#         single_rect = {
#             "x1": x,
#             "y1": y,
#             "x2": x + width,
#             "y2": y + height,
#             "width": 1,
#             "height": 1,
#             "pageNumber": page,
#         }

#         results.append({
#             "field": field_name,
#             "type": "scalar",
#             "text": str(field_value) if field_value is not None else "",
#             "page": page,
#             "bbox": single_rect,
#             "rects": [single_rect],
#             "confidence": bbox_data.get("confidence")
#         })

#     # ----------------------------------------------------------------
#     # HANDLE TABLE — supports multi-page tables
#     #
#     # Strategy:
#     #   1. Collect all valid cell rects, grouped by page number
#     #   2. For each page that has cells, compute its own merged boundingRect
#     #   3. Emit ONE result per page — each has:
#     #        bbox   → merged rect for that page only  (correct coords per page)
#     #        rects  → all cell rects on that page
#     #   4. All page-results share field="table" so the sidebar groups them
#     #
#     # This avoids mixing y-coordinates from different pages in one boundingRect.
#     # ----------------------------------------------------------------
#     line_items = content.get("table", [])
#     line_item_boxes = bounding_boxes.get("table", {})

#     # page_number → { "rects": [...], "x1": [], "y1": [], "x2": [], "y2": [], "confidences": [] }
#     pages_data = {}
#     all_row_texts = []

#     for item in line_items:

#         ref = item.get("_ref")
#         if not ref:
#             continue

#         row_boxes = line_item_boxes.get(ref)
#         if not row_boxes:
#             continue

#         row_text_parts = []

#         for column_name, column_value in item.items():

#             if column_name == "_ref":
#                 continue

#             column_bbox = row_boxes.get(column_name)
#             if not column_bbox:
#                 continue

#             x = column_bbox.get("x")
#             y = column_bbox.get("y")
#             w = column_bbox.get("width")
#             h = column_bbox.get("height")
#             page = column_bbox.get("page")

#             if None not in (x, y, w, h, page):
#                 # Initialise bucket for this page if needed
#                 if page not in pages_data:
#                     pages_data[page] = {
#                         "rects": [],
#                         "x1": [], "y1": [], "x2": [], "y2": [],
#                         "confidences": [],
#                     }

#                 cell_rect = {
#                     "x1": x,
#                     "y1": y,
#                     "x2": x + w,
#                     "y2": y + h,
#                     "width": 1,
#                     "height": 1,
#                     "pageNumber": page,
#                 }

#                 pd = pages_data[page]
#                 pd["rects"].append(cell_rect)
#                 pd["x1"].append(x)
#                 pd["y1"].append(y)
#                 pd["x2"].append(x + w)
#                 pd["y2"].append(y + h)

#                 conf = column_bbox.get("confidence")
#                 if conf is not None:
#                     pd["confidences"].append(conf)

#             if column_value is not None:
#                 row_text_parts.append(f"{column_name}: {column_value}")

#         if row_text_parts:
#             all_row_texts.append(" | ".join(row_text_parts))

#     # Full table text — shared across all page results
#     full_text = "\n".join(all_row_texts)

#     # Emit one result per page, sorted by page number
#     for page_num in sorted(pages_data.keys()):
#         pd = pages_data[page_num]

#         merged_bbox = {
#             "x1": min(pd["x1"]),
#             "y1": min(pd["y1"]),
#             "x2": max(pd["x2"]),
#             "y2": max(pd["y2"]),
#             "width": 1,
#             "height": 1,
#             "pageNumber": page_num,          # ← coords belong to this page only
#         }

#         avg_confidence = (
#             sum(pd["confidences"]) / len(pd["confidences"])
#             if pd["confidences"] else None
#         )

#         results.append({
#             "field": "table",
#             "type": "table",
#             "text": full_text,               # same full text on every page result
#             "page": page_num,
#             "bbox": merged_bbox,             # correct coords for this page
#             "rects": pd["rects"],            # only this page's cell rects
#             "confidence": avg_confidence,
#         })

#     return results

def parse_nanonets_output(resp_json):
    results = []

    # Guard against None / failed API response
    if not resp_json or not isinstance(resp_json, dict):
        print("[parse_nanonets_output] WARNING: received empty or None response, skipping.")
        return results

    json_data = resp_json.get("result", {}).get("json", {})

    if not json_data:
        print("[parse_nanonets_output] WARNING: no json data in response, skipping.")
        return results

    content = json_data.get("content", {})
    metadata = json_data.get("metadata", {})
    bounding_boxes = metadata.get("bounding_boxes", {})

    # --------------------------------
    # HANDLE SCALAR FIELDS
    # --------------------------------
    for field_name, field_value in content.items():

        if field_name == "table":
            continue

        bbox_data = bounding_boxes.get(field_name)
        if not bbox_data:
            continue

        x = bbox_data.get("x")
        y = bbox_data.get("y")
        width = bbox_data.get("width")
        height = bbox_data.get("height")

        if None in (x, y, width, height):
            continue

        page = bbox_data.get("page")
        single_rect = {
            "x1": x,
            "y1": y,
            "x2": x + width,
            "y2": y + height,
            "width": 1,
            "height": 1,
            "pageNumber": page,
        }

        results.append({
            "field": field_name,
            "type": "scalar",
            "text": str(field_value) if field_value is not None else "",
            "page": page,
            "bbox": single_rect,
            "rects": [single_rect],
            "confidence": bbox_data.get("confidence")
        })

    # ----------------------------------------------------------------
    # HANDLE TABLE — ONE sidebar instance, multi-page aware
    #
    # Key insight:
    #   - Group cells by page so boundingRect coords are never mixed
    #   - Collect ALL cell rects across ALL pages into one flat list
    #     (each rect carries its own pageNumber — viewer renders on correct page)
    #   - Use the FIRST page's merged bbox as the master boundingRect
    #   - Emit exactly ONE result → one sidebar entry for the whole table
    # ----------------------------------------------------------------
    line_items = content.get("table", [])
    line_item_boxes = bounding_boxes.get("table", {})

    # page_number → { x1, y1, x2, y2, confidences }  — for per-page merged bbox
    pages_data = {}

    all_cell_rects = []   # flat list of every cell rect across ALL pages
    all_confidences = []
    all_row_texts = []

    for item in line_items:

        ref = item.get("_ref")
        if not ref:
            continue

        row_boxes = line_item_boxes.get(ref)
        if not row_boxes:
            continue

        row_text_parts = []

        for column_name, column_value in item.items():

            if column_name == "_ref":
                continue

            column_bbox = row_boxes.get(column_name)
            if not column_bbox:
                continue

            x = column_bbox.get("x")
            y = column_bbox.get("y")
            w = column_bbox.get("width")
            h = column_bbox.get("height")
            page = column_bbox.get("page")

            if None not in (x, y, w, h, page):

                cell_rect = {
                    "x1": x,
                    "y1": y,
                    "x2": x + w,
                    "y2": y + h,
                    "width": 1,
                    "height": 1,
                    "pageNumber": page,   # ← viewer uses this per-rect
                }

                # Flat list for rects[] — all pages combined
                all_cell_rects.append(cell_rect)

                # Per-page buckets — only used to compute correct boundingRect
                if page not in pages_data:
                    pages_data[page] = {
                        "x1": [], "y1": [], "x2": [], "y2": []
                    }
                pages_data[page]["x1"].append(x)
                pages_data[page]["y1"].append(y)
                pages_data[page]["x2"].append(x + w)
                pages_data[page]["y2"].append(y + h)

                conf = column_bbox.get("confidence")
                if conf is not None:
                    all_confidences.append(conf)

            if column_value is not None:
                row_text_parts.append(f"{column_name}: {column_value}")

        if row_text_parts:
            all_row_texts.append(" | ".join(row_text_parts))

    # Only emit if we found at least one valid cell
    if all_cell_rects:

        # boundingRect = merged bbox of the FIRST page only
        # (avoids mixing coordinate spaces from different pages)
        first_page = min(pages_data.keys())
        fp = pages_data[first_page]

        master_bbox = {
            "x1": min(fp["x1"]),
            "y1": min(fp["y1"]),
            "x2": max(fp["x2"]),
            "y2": max(fp["y2"]),
            "width": 1,
            "height": 1,
            "pageNumber": first_page,
        }

        avg_confidence = (
            sum(all_confidences) / len(all_confidences)
            if all_confidences else None
        )

        results.append({
            "field": "table",
            "type": "table",
            "text": "\n".join(all_row_texts),
            "page": first_page,
            # ONE boundingRect anchored to the first page
            "bbox": master_bbox,
            # ALL cell rects from every page — viewer highlights each on its own page
            "rects": all_cell_rects,
            "confidence": avg_confidence,
        })

    return results


def nanollm_extraction(val):
    userCtype = val[2]
    pdf_path = val[0]
    filepath1 = os.path.join(MEDIA_ROOT, pdf_path)
    dateFormat = Projects.objects.get(id=val[1]).date_format
    field_name=[]
    field_arr = []
    fields_with_prompts =[]
    if userCtype is None:
        ctype = Projects.objects.get(id=val[1]).default_contract_type
        DefaultCType = ctype.id
        print("Default contract type", DefaultCType)
        contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master= DefaultCType)
        data = contract_type.values_list("field_name" , flat=True)
        data_with_prompts = contract_type.values_list("field_name","original_prompt","current_prompt",flat=False)
        print('data with prompts',data_with_prompts)
        FieldId = contract_type.values_list("field_name","field_id", "field_full_clause", flat=False)
        for item in data:
            field_name.append(item)
        print(field_name)
        for i in FieldId:
            field_arr.append(i)
        print(field_arr)

        for name, original_prompt,current_prompt in data_with_prompts:
            fields_with_prompts.append({name: [current_prompt if current_prompt else original_prompt]})

            
    else: 
        print("User contract type", userCtype)
        contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master= userCtype)
        data = contract_type.values_list("field_name" , flat=True)
        FieldId = contract_type.values_list("field_name","field_id", "field_full_clause", flat=False)
        data_with_prompts = contract_type.values_list("field_name","original_prompt","current_prompt",flat=False)

        for item in data:
            field_name.append(item)
        print(field_name)
        for i in FieldId:
            field_arr.append(i)
        print(field_arr)

        for name, original_prompt,current_prompt in data_with_prompts:
            fields_with_prompts.append({name: [current_prompt if current_prompt else original_prompt]})
        print('data with prompts',data_with_prompts)
        
#-----------------------------------------------------------------------------

    fields = [

    "Invoice Number",
    "Title",
    "Invoiced To",
    "Invoice Address",
    "Terms of Payment",
    "Total Amount",
    "table"
    ]

    
    fields_with_clause = [field_name for field_name, _, is_true in field_arr if is_true]
    print("fields_with_clause --->", fields_with_clause)

    extracted_text = nanonets_extract(filepath1,fields)
    # Find bounding boxes for the exact LLM response in the PDF text
    print("extracted data",extracted_text)
    filtered_data = parse_nanonets_output(extracted_text)
    # print("LLM Output json------>", filtered_data)
    parseJsonFiles(filtered_data, pdf_path, dateFormat, field_arr)
    # return HttpResponse(folder_name)
    # print('type of extracted text',type(extracted_text))
    file=ProjectFile.objects.get(file_path=pdf_path)
    file.clauses_text=extracted_text
    all_answers = []
    # for field_dict in extracted_text:
    #     for field, answers in field_dict.items():
    #         # answers is a list of strings
    #         all_answers.extend([ans for ans in answers if ans])  # ignore None or empty answers

    # clause_embeddings = []

    # for field_dict, answer_text, embedding in zip(extracted_text, all_answers, generate_embeddings(all_answers)):
    #     for field, value in field_dict.items():
    #         clause_embeddings.append({
    #             "field": field,
    #             "text": value,
    #             "embedding": embedding.tolist()
    #         })

    # file.embeddings_json = clause_embeddings
    
    file.save()


###################################################################################################

### LLM Process 
# current working function
from transformers import DPRContextEncoder, DPRContextEncoderTokenizer,AutoModel,AutoTokenizer
import torch
import faiss
# from sentence_transformers import util
# embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
#----------------------------------------

def find_extracted_field_bbox(pdf_path, extracted_text):
    # Open the PDF document
    doc = fitz.open(pdf_path)
    
    matched_fields = []  # To store matched fields and their bounding boxes

    # Function to find bounding boxes for each sentence/phrase in extracted text
    def find_multiple_text_bboxes(pdf_path, target_texts):
        matched_bboxes = []  # To store bounding boxes for each occurrence of target text

        doc = fitz.open(pdf_path)  # Reopen the document for each search

        for target_text in target_texts:
            print(f"Searching for text: '{target_text}'")
            
            # Loop through all pages to find each occurrence of the target text
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                
                # Search for the target text (case-sensitive)
                text_instances = page.search_for(target_text)

                if text_instances:
                    # For each occurrence, collect the bounding box for the full sentence/phrase
                    for inst in text_instances:
                        print('instance ',text_instances)
                        print(f"Found '{target_text}' at bbox {inst}")  # Print the bbox for debugging
                        x0, y0, x1, y1 = inst
                        matched_bboxes.append({
                            "page": page_num + 1,  # Page number (1-indexed)
                            "text": target_text,   # The matching text
                            "bbox": {
                                "x1": x0,  # Left coordinate of the bounding box
                                "y1": y0,  # Top coordinate of the bounding box
                                "x2": x1,  # Right coordinate of the bounding box
                                "y2": y1,   # Bottom coordinate of the bounding box
                                "width": page.rect.width,
                                "height": page.rect.height,
                                "pageNumber": page_num + 1
                            }
                        })
        return matched_bboxes

    # Loop through the extracted text (list of dictionaries)
    for field in extracted_text:
        for field_name, field_value in field.items():
            field_value_clean = field_value.strip()  # Clean the text (remove extra spaces)

            target_texts = [field_value_clean]  # List containing the field value to search
            matched_bboxes = find_multiple_text_bboxes(pdf_path, target_texts)

            # Iterate through the matched bounding boxes to append the results
            for match in matched_bboxes:
                matched_fields.append({
                    "field": field_name,
                    "text": match["text"],
                    "bbox": match["bbox"],
                    "page": match["page"]
                })
    
    return matched_fields

def extract_text_with_bbox(pdf_path):
    """Extracts text from a PDF along with bounding box coordinates."""
    doc = fitz.open(pdf_path)
    extracted_data = []
    text_index = {}  # Dictionary for quick text lookup

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        blocks = page.get_text("blocks")

        page_width = page.rect.width
        page_height = page.rect.height

        print('page height',page_width,page_height)

        for block in blocks:
            bbox = block[:4]
            text = block[4].strip()

            # Store each text block with its bounding box and page number
            extracted_data.append({"text": text, "bbox": bbox, "page": page_num})

            # Index for quick lookup
            text_lower = text.lower()
            if text_lower not in text_index:
                text_index[text_lower] = []
            text_index[text_lower].append({"bbox": bbox, "page": page_num})

    return extracted_data, text_index

def extract_paragraphs_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    all_paragraphs = []

    for page in doc:
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            if "lines" in block:
                paragraph_lines = []
                last_line_y1 = None

                for line in block["lines"]:
                    # Concatenate spans within the line
                    line_text = "".join(span["text"] for span in line["spans"]).strip()
                    if not line_text:
                        continue

                    line_y0 = line["bbox"][1]  # top Y position of line
                    if last_line_y1 is not None:
                        # Heuristic: if there's a big vertical gap, treat it as a new paragraph
                        gap = line_y0 - last_line_y1
                        if gap > 5:  # you can fine-tune this threshold
                            all_paragraphs.append(" ".join(paragraph_lines).strip())
                            paragraph_lines = []

                    paragraph_lines.append(line_text)
                    last_line_y1 = line["bbox"][3]  # bottom Y position of line

                # Add any remaining paragraph
                if paragraph_lines:
                    all_paragraphs.append(" ".join(paragraph_lines).strip())

    return all_paragraphs

# embedder = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

pipe = pipeline(
"question-answering",
model=MODEL_PATH,
tokenizer=MODEL_PATH,
max_answer_length=2000
)

def extract_text_with_layoutlm(data, fields_of_interest,pdfpath, fields_with_clause): 
    """Extracts relevant text for specific fields using a LayoutLM model."""
    document_text = " ".join([item["text"] for item in data]).strip()
    
    extracted_data = []

    for field_dict in fields_of_interest:
            for field, explanations in field_dict.items():
                print(f"Extracting for field: {field}")

                for explanation in explanations:
                    # Prepare the question for the current field
                    # retrived_context = retrive_best_context(f'find the passage related to {field}',index_document_text)

                    question = f"{explanation}"
                    
                    
                    # Get the response from the model using the document text as context
                    response = pipe(question=question, context=document_text)

                    print('Response:', response)
                    
                    # Check if a valid answer exists and append it to the extracted data
                    if response and "answer" in response and response["answer"] != '.' and response['answer'] !='ck':
                        print('Answer:', response["answer"])
                        extracted_data.append({field: response["answer"]})
                        if field in fields_with_clause:
                            # all_chunks = []
                            # pages = for_chunks_etraction(pdfpath)
                            # for page in pages:
                            #     all_chunks.extend(divide_into_para_chunks(page))
                            all_chunks = extract_paragraphs_from_pdf(pdfpath)
                            # top_chunks = get_top_k_chunks(all_chunks,question)
                            # print('top chunks',top_chunks)
                            for chunk_text in all_chunks:
                                if response["answer"].lower() in chunk_text.lower():
                                    # print('full chunk passage', chunk_text)

                                    extracted_data.append({field: chunk_text})
                                    print('chunk text',chunk_text)
                                    
                                else:
                                    pass
                    else:
                        extracted_data.append({field: "No answer found"})

    return extracted_data


def split_text(text,chuknsize = 1000,overlap=20):
    splitter = RecursiveCharacterTextSplitter(chunk_size = chuknsize,chunk_overlap= overlap)

    splitted_text = splitter.split_text(text)

    return splitted_text


def index_embeddings(text):
    if text:
        global vector_store
        vector_store = FAISS.from_texts(text,embeddings)
        print(len(text))

        return vector_store

    else:
        print('failed to indexing')

#---------------------------------------------------------

def retrive_best_context(question,vector_store):
    docs = vector_store.similarity_search(question,k=3)
    combined_text = "".join([doc.page_content for doc in docs])
    # print('combined text',combined_text)

    return combined_text

def retrive_best_context_after(question, vector_store):
    docs = vector_store.similarity_search(question, k=3)  # Fetch top 3 similar results
    extracted_texts = [doc.page_content.strip() for doc in docs if doc.page_content.strip()]
    
    return extracted_texts


#Non searchable pdf's to searchable pdfs.

import fitz  # PyMuPDF
import io
import pytesseract
from pdf2image import convert_from_path
from PyPDF2 import PdfWriter, PdfReader




def convert_non_searchable_to_searchable(input_pdf_path, output_pdf_path):
    images = convert_from_path(input_pdf_path, dpi=300)

    pdf_writer = PdfWriter()
    for i, image in enumerate(images):
        image_text = pytesseract.image_to_pdf_or_hocr(image, lang='eng', config='--psm 1')
        stream = io.BytesIO(image_text)
        pdf_reader = PdfReader(stream)
        page = pdf_reader.pages[0]
        pdf_writer.add_page(page)

    with open(output_pdf_path, 'wb') as output_file:
        pdf_writer.write(output_file)


def is_searchable_page(page):
    text = page.get_text()
    return bool(text.strip())  # Check if extracted text is non-empty


def is_searchable_pdf(pdf_path, threshold=1):
    try:
        doc = fitz.open(pdf_path)
        searchable_count = 0
        total_pages = doc.page_count


        for page_num in range(total_pages):
            page = doc[page_num]
            if is_searchable_page(page):
                searchable_count += 1


        searchability_percentage = searchable_count / total_pages
        return searchability_percentage >= threshold


    except Exception as e:
        print(f"Error: {e}")
        return False


#########

embedding_model_name = "thenlper/gte-base"
embedding_tokenizer = AutoTokenizer.from_pretrained(embedding_model_name)
embedding_model = AutoModel.from_pretrained(embedding_model_name)

def llm_extraction(val):
    userCtype = val[2]
    pdf_path = val[0]
    filepath1 = os.path.join(MEDIA_ROOT, pdf_path)
    dateFormat = Projects.objects.get(id=val[1]).date_format
    field_name=[]
    field_arr = []
    fields_with_prompts =[]
    if userCtype is None:
        ctype = Projects.objects.get(id=val[1]).default_contract_type
        DefaultCType = ctype.id
        print("Default contract type", DefaultCType)
        contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master= DefaultCType)
        data = contract_type.values_list("field_name" , flat=True)
        data_with_prompts = contract_type.values_list("field_name","original_prompt","current_prompt",flat=False)
        print('data with prompts',data_with_prompts)
        FieldId = contract_type.values_list("field_name","field_id", "field_full_clause", flat=False)
        for item in data:
            field_name.append(item)
        print(field_name)
        for i in FieldId:
            field_arr.append(i)
        print(field_arr)

        for name, original_prompt,current_prompt in data_with_prompts:
            fields_with_prompts.append({name: [current_prompt if current_prompt else original_prompt]})

            
    else: 
        print("User contract type", userCtype)
        contract_type = UserContractTypeDetail.objects.filter(user_contract_type_master= userCtype)
        data = contract_type.values_list("field_name" , flat=True)
        FieldId = contract_type.values_list("field_name","field_id", "field_full_clause", flat=False)
        data_with_prompts = contract_type.values_list("field_name","original_prompt","current_prompt",flat=False)

        for item in data:
            field_name.append(item)
        print(field_name)
        for i in FieldId:
            field_arr.append(i)
        print(field_arr)

        for name, original_prompt,current_prompt in data_with_prompts:
            fields_with_prompts.append({name: [current_prompt if current_prompt else original_prompt]})
        print('data with prompts',data_with_prompts)
        
#-----------------------------------------------------------------------------

    trained_fields = [
            {'Effective Date':["What is the effective date?.The output should be interms of date."]},
            {"Document Name":["Highlight the parts (if any) of this contract related to \"Document Name\" that should be reviewed by a lawyer. Details: The name of the contract"]},
            {"Parties":["Highlight the parts (if any) of this contract related to \"Parties\" that should be reviewed by a lawyer. Details: The two or more parties who signed the contract"]}
        ]
    
    # if is_searchable_pdf(filepath1):
    #     print("The most portion of the pdf is searchable")

    # else:
    #     print("the most of the pdf portion is non searchable need ocr")
    #     convert_non_searchable_to_searchable(filepath1,filepath1)

    data_with_bbox, text_index = extract_text_with_bbox(filepath1)
    # print("data_with_bbox", data_with_bbox)
    # Extract relevant text for the fields of interest using LLM
    # extracted_text = extract_text_with_layoutlm(data_with_bbox,trained_fields)
    
    fields_with_clause = [field_name for field_name, _, is_true in field_arr if is_true]
    print("fields_with_clause --->", fields_with_clause)

    extracted_text = extract_text_with_layoutlm(data_with_bbox, fields_with_prompts, filepath1, fields_with_clause)

    # with open('Extracted.json','w') as extracted:
    #     json.dump(extracted_text,extracted,indent=4)
    # print('extracted text',extracted_text)
    # Find bounding boxes for the exact LLM response in the PDF text
    filtered_data = find_extracted_field_bbox(filepath1,extracted_text)
    # print("LLM Output json------>", filtered_data)
    parseJsonFiles(filtered_data, pdf_path, dateFormat, field_arr)



    file=ProjectFile.objects.get(file_path=pdf_path)
    file.clauses_text=extracted_text
    all_answers = []
    for field_dict in extracted_text:
        for field, answers in field_dict.items():
            # answers is a list of strings
            all_answers.extend([ans for ans in answers if ans])  # ignore None or empty answers

    clause_embeddings = []

    for field_dict, answer_text, embedding in zip(extracted_text, all_answers, generate_embeddings(all_answers)):
        for field, value in field_dict.items():
            clause_embeddings.append({
                "field": field,
                "text": value,
                "embedding": embedding.tolist()
            })

    file.embeddings_json = clause_embeddings

    file.save()



def generate_embeddings(texts): 
    if isinstance(texts, str):
        texts = [texts]
    inputs = embedding_tokenizer(texts, return_tensors="pt", truncation=True, padding=True)
    with torch.no_grad():
        model_output = embedding_model(**inputs)
    embeddings = model_output.last_hidden_state[:, 0]
    return embeddings.numpy()

def BoundstoRect(bbox):
    rect_list = []
    # rect =dict(x1=left, y1=top, x2=right, y2=bottom, width=width, height=height, pageNumber=page)
    rect_list.append(bbox)
        
    return rect_list   

def datefmt_spacy(input_date_str):
    # input string date
    print("input_date_str:", input_date_str)
    
    # Process the input date string with spaCy
    doc = nlp(input_date_str)
    
    # Initialize variables to hold the day, month, and year
    day = None
    month = None
    year = None

    # Iterate over the tokens in the spaCy document
    for token in doc:
        # Check if the token is a digit
        if token.is_digit:
            # Check if the digit represents a year
            if len(token.text) == 4:
                year = token.text
            # Otherwise, assume the digit represents a day
            else:
                day = token.text
        # Check if the token is a month name
        elif token.ent_type_ == "DATE" and len(token.text.split()) == 1:
            month = token.text
    
    # If day is still None, try to find it in the original string
    if day is None:
        for token in doc:
            if token.text.endswith("th") or token.text.endswith("st") or token.text.endswith("nd") or token.text.endswith("rd"):
                day = token.text[:-2]
                break

    # If we haven't found the day yet, assume it's the first day of the month
    if day is None:
        day = "1"
    
    # Convert the month name to a number
    if month is not None:
        try:
            # Attempt to convert the full month name to a number
            month = datetime.strptime(month, "%B").month
        except ValueError:
            try:
                # Attempt to convert the abbreviated month name to a number
                month = datetime.strptime(month, "%b").month
            except ValueError:
                print(f"Unable to parse the month '{month}'.")
    
    # Handle case where month is still None after processing
    if month is None:
        month = 1  # Default to January if no valid month is found

    # Construct the date string in the desired format (YYYY-MM-DD)
    date_str1 = f"{year}-{month}-{day}"

    # Print the output date string
    print("date:", date_str1) 
    return date_str1

def create_form_component(ent_type, field_name, field_value):
    if ent_type == 'DATE':
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'datetime',
            'label': field_name,
            'enableTime': False,
            'defaultValue': datefmt_spacy(field_value.lower().replace(',', ' '))
        }
    elif ent_type == 'BOOLEAN':
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'checkbox',
            'label': field_name,
            'defaultValue': field_value.lower() == 'true'
        }
    elif ent_type == 'STRING' and len(field_value.split()) > 1:
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'textfield',
            'label': field_name,
            'defaultValue': field_value
        }
    else:
        component = {
            'key': field_name.lower().replace(' ', '_'),
            'type': 'textarea',
            'label': field_name,
            'defaultValue': field_value
        }
    return component    
 


def extract_converted_data(data, date_format, fieldarr):

    field_dict = {
        field_name.lower().strip(): (field_id, field_full_clause)
        for field_name, field_id, field_full_clause in fieldarr
    }
    print("field_dict", field_dict)
    converted_list = []

    for index, extracted_data in enumerate(data, start=0):

        converted_data = {}
        converted_list.append(converted_data)

        field_name = extracted_data.get("field")
        normalized_field = field_name.lower().strip()
        field_id = field_dict.get(normalized_field, (1, False))[0]
        converted_data["id"] = f"{field_id}-{index}"

        # Both scalar and table rows store their display text in "text"
        text_value = extracted_data.get("text", "")

        converted_data["content"] = {
            "text": text_value,
            "modified_by": "Zuva",
            "text_audit": []
        }

        page = extracted_data.get("page")
        converted_data["startpage"] = page
        converted_data["endpage"] = page
        comment_text = field_name
        bbox = extracted_data.get("bbox")
        boundingRect = bbox

        field_value = converted_data['content']['text']
        components = []

        if not isinstance(field_value, str):
            continue

        doc = nlp(field_value)
        ent_type = doc.ents[0].label_ if doc.ents else 'string'

        component = create_form_component(ent_type, field_name, field_value)
        components.append(component)

        form = {
            "display": "form",
            "components": components
        }

        # ----------------------------------------------------------------
        # KEY FIX: use pre-built rects list from parse_nanonets_output
        #   • scalar fields  → rects = [single bbox]   (same as before)
        #   • table rows     → rects = [cell1, cell2, … cellN]
        #                       so every cell gets its own highlight rect
        # ----------------------------------------------------------------
        prebuilt_rects = extracted_data.get("rects")
        rects = prebuilt_rects if prebuilt_rects else BoundstoRect(bbox)

        converted_data["position"] = {
            "pageNumber": page,
            "boundingRect": boundingRect,
            "rects": rects,
            "form": form
        }

        converted_data["comment"] = {
            "text": comment_text,
            "emoji": "✔️"
        }

    return converted_list

def merge_duplicate_text_blocks_by_field(data_list, field_flags):
    from collections import defaultdict

    grouped = defaultdict(list)
    for item in data_list:
        label = item.get("comment", {}).get("text")
        if label:
            grouped[label].append(item)
    
    merged_data = []

    for label, items in grouped.items():
        if field_flags.get(label, False):  # merge only if field flag is True
            seen_texts = {}
            for item in items:
                text = item.get("content", {}).get("text")
                if text in seen_texts:
                    existing = seen_texts[text]
                    existing["position"]["rects"].extend(item["position"]["rects"])
                    existing["position"]["boundingRect"] = merge_bounding_boxes(
                        existing["position"]["boundingRect"],
                        item["position"]["boundingRect"]
                    )
                else:
                    seen_texts[text] = item
            merged_data.extend(seen_texts.values())
        else:
            merged_data.extend(items)
            
    # print(json.dumps(merged_data, indent=4))
    
    return merged_data

def merge_bounding_boxes(box1, box2):
    return {
        "x1": min(box1["x1"], box2["x1"]),
        "y1": min(box1["y1"], box2["y1"]),
        "x2": max(box1["x2"], box2["x2"]),
        "y2": max(box1["y2"], box2["y2"]),
        "width": box1["width"],
        "height": box1["height"],
        "pageNumber": box1["pageNumber"]
    }
        

from repository.models import Repository,ProjectFile,Projects

def parseJsonFiles(jsonData, name, date_format, fieldArr):
    print("name", name)
    path=os.path.join(MEDIA_ROOT, name)
    print("path", path)
    source = path
    
    f = ProjectFile.objects.get(file_path=name)
    dest = f.viewer_path
    pdf_name = f.file_name
    
    # destination_folder = os.path.join(CHANGE_DIR, dest)
    destination_folder=dest
    
    file_name = os.path.basename(source)

    # Replace .PDF with .pdf in the file name
    new_file_name = file_name.replace('.PDF', '.pdf').replace('.pdf', '.pdf')

    schema_name = connection.schema_name
    print('schema name ',schema_name)
    destination_folder = destination_folder.rstrip("/")
    base_folder, project_name = os.path.split(destination_folder)
    print("base_folder, project_name", base_folder, project_name)
    # Create the destination path with the new file name
    destination = os.path.join(base_folder, project_name, new_file_name)
    print("destination", destination, source)
    des = shutil.copy(source, destination)
    print("Destination path_pdf:", destination)
    
    # Convert fieldArr to a dictionary with field name -> boolean
    field_flags = {field_name: field_full_clause for field_name, _, field_full_clause in fieldArr}
    
    print('json data from the data --<>',jsonData)
    converted_list = extract_converted_data(jsonData, date_format, fieldArr)
    
    # print("converted_list --->", converted_list)
    
    # merged_data = merge_duplicate_text_blocks(converted_list)
    
    processed_data = merge_duplicate_text_blocks_by_field(converted_list, field_flags)
    
    # Apply merging only if Title field is True
    # if any(field_flags.values()):
    #     print("Merging duplicate text blocks because Field is True")
    #     processed_data = merge_duplicate_text_blocks(converted_list)
    # else:
    #     print("Skipping merge because Field is False")
    #     processed_data = converted_list
    
    folder = os.path.dirname(name)
    print("json path", folder)
    json_path = os.path.join(folder, "json")
    dest_dir = os.path.join(MEDIA_ROOT, json_path)
    print("dest_dir", dest_dir)
    if not os.path.exists(dest_dir):
        os.mkdir(dest_dir)

    f.file_status = "Data Extracted"
    f.save()
    destination = os.path.join(CHANGE_DIR, dest)
    destination = destination.rstrip("/")
    base_folder, project_name = os.path.split(destination)
    print("base_folder, project_name", base_folder, project_name)
    # Create the destination path with the new file name
    
    json_name = pdf_name +'.json'
    final_destination = os.path.join(base_folder, project_name, json_name)
    print("des, json name", final_destination, json_name)
    with open( os.path.join(dest_dir, json_name), "w", encoding="utf-16") as output_file:
        print("OUTPUT_FILE", output_file.name)
        src = output_file.name
        json.dump(processed_data, output_file)
    des = shutil.copy(src, final_destination)
    print("Destination path_pdf:", des)


