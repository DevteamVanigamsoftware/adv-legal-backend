from collections import defaultdict
import json
import os
import shutil
from django.shortcuts import render
import numpy as np
import pandas as pd
import requests
from sqlalchemy import create_engine
from users.models import ExtendUser
from django.db.models import Q
from legal.models import LegalCases,LegalFile,UserLegalCases,LegalUserContractTypeMaster,LegalUserContractTypeDetail,LegalCatalogTable,LegalCatalogFile,LegalCatalogDetail,ChatHistory
from files.databasetozuva import Zuvaallpdfcatalog, Zuvaallpdfuser, datefmtspacy
from django.http import HttpResponse, JsonResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from datetime import datetime
from rest_framework.decorators import api_view, renderer_classes
from rest_framework.renderers import JSONRenderer
from graphene.relay.node import Node

from transformers import pipeline
from legal.api.views import summarize_text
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
from aavanam.settings import MODEL_PATH
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from datasets import Dataset
from django_tenants.utils import connection
import re
from transformers import AutoTokenizer,AutoModelForCausalLM,pipeline
import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from nltk.tokenize import sent_tokenize
import fitz
import json
import requests
from rest_framework.response import Response
from rest_framework.views import APIView
nlp = spacy.load("en_core_web_sm")

def import_field_from_excel_file(request):
        data = pd.read_excel('Upload_file/Excel/LegalOfficeFields.xlsx')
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
                    field, created = LegalCatalogTable.objects.get_or_create(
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
                field, created = LegalCatalogTable.objects.get_or_create(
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
    folder = LegalFile.objects.filter(project=raw_pk, file_status = "To be Processed")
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
        dateFormat = LegalCases.objects.get(id=val[1]).date_format
        ocr = LegalCases.objects.get(id=val[1]).ocr
        print("project date format and ocr", dateFormat, ocr)
        if userCtype is None:
            # pro = LegalCases.objects.get(project_name=val[1]).classification_file
            catalog = LegalCases.objects.get(id=val[1]).catalog_file
            ctype = LegalCases.objects.get(id=val[1]).default_contract_type
            service = LegalCases.objects.get(id=val[1]).service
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
                    v = LegalFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            Zuvaallpdfcatalog(val, DefaultCType, service_url, service_token, dateFormat, ocr)
        else:
            print("Not Null", userCtype)
            ref_path = val[0]
            service = LegalCases.objects.get(id=val[1]).service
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
                    v = LegalFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            Zuvaallpdfuser(val, userCtype, service_url, service_token, dateFormat, ocr)
    return HttpResponse(folder_name)

def import_fieldId(request, pk):
    print("frontEnd file Id", pk)
    _, raw_pk = Node.from_global_id(pk)
    print("Raw_pk", raw_pk)
    folder = LegalFile.objects.filter(id=raw_pk)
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
        dateFormat = LegalCases.objects.get(id=val[1]).date_format
        ocr = LegalCases.objects.get(id=val[1]).ocr
        print("project date format and ocr", dateFormat, ocr)
        if userCtype is None:
            # pro = LegalCases.objects.get(project_name=val[1]).classification_file
            catalog = LegalCases.objects.get(id=val[1]).catalog_file
            ctype = LegalCases.objects.get(id=val[1]).default_contract_type
            print('default contract type',ctype)
            # service = LegalCases.objects.get(id=val[1]).service
            # service_url = service.service_api_url
            # print("serviceUrl", service_url)
            # service_token = service.service_api_key
            # service_name = service.service.service_name.lower() if service.service.service_name else ""
            print("catalogId", catalog.id)
            # print("DefaultContractTypeId", ctype.id)
            CFileId = catalog.id
            DefaultCType = ctype.id
            print('default contract type',DefaultCType)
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
                    v = LegalFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            # Zuvaallpdfcatalog(val, DefaultCType, service_url, service_token, dateFormat, ocr)
            # Call appropriate LLM function based on service name
            service_name='aavanam ai'
            if "zuvadocai" in service_name:
                Zuvaallpdfcatalog(val, DefaultCType, service_url, service_token, dateFormat, ocr)
            elif "aavanam ai" in service_name:
                llm_extraction(val)
            # elif "table extraction ai" in ' '.join(service_name.lower().split()):
            #     nanollm_extraction(val)
            else:
                print("Unknown service name:", service_name)
        else:
            print("Not Null", userCtype)
            ref_path = val[0]
            service = LegalCases.objects.get(id=val[1]).service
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
                    v = LegalFile.objects.get(file_path=val[0])
                    v.pages = page_count
                    v.save()
            # Zuvaallpdfuser(val, userCtype, service_url, service_token, dateFormat, ocr)
            # Call appropriate LLM function based on service name
            if "zuvadocai" in service_name:
                Zuvaallpdfuser(val, userCtype, service_url, service_token, dateFormat, ocr)
            elif "aavanam ai" in service_name:
                llm_extraction(val)
            # elif "table extraction ai" in ' '.join(service_name.lower().split()):
            #     nanollm_extraction(val)
            else:
                print("Unknown service name:", service_name)
    return HttpResponse(folder_name)

def get_image(request):
    folder = LegalFile.objects.filter(file_status="To be Processed")
    path = folder.values_list("file_path","project_name", flat=False)
    folder_name = []
    
    for value in path:
        folder_name.append(value)
    print(folder_name)
    for val in folder_name:
        print("Project_Name", val[1])
        pro = LegalCases.objects.get(project_name=val[1]).classification_file
        print("ProjectName", pro.id)
        ref_path = val[0]
        filepath1 = os.path.join(MEDIA_ROOT, ref_path)
        if os.path.exists(filepath1):
            page_count = 0
            with open(filepath1, 'rb')as fd:
                print("FD", fd.name)
                parser = PDFParser(fd)
                document = PDFDocument(parser)
                page_count = resolve1(document.catalog['Pages'])['Count']
                print("final_page_count", page_count)
                v = LegalFile.objects.get(file_path=val[0])
                v.pages = page_count
                v.save()
    imagetoparse(folder_name)
    return HttpResponse(folder_name)

def get_parse(request):
    folder = LegalFile.objects.filter(file_status="To be Processed")
    path = folder.values_list("file_path","project_name", flat=False)
    folder_name = []
    
    for value in path:
        folder_name.append(value)
    print(folder_name)
    for val in folder_name:
        print("Project_Name", val[1])
        pro = LegalCases.objects.get(project_name=val[1]).classification_file
        print("ProjectName", pro.id)
        ref_path = val[0]
        filepath1 = os.path.join(MEDIA_ROOT, ref_path)
        if os.path.exists(filepath1):
            page_count = 0
            with open(filepath1, 'rb')as fd:
                print("FD", fd.name)
                parser = PDFParser(fd)
                document = PDFDocument(parser)
                page_count = resolve1(document.catalog['Pages'])['Count']
                print("final_page_count", page_count)
                v = LegalFile.objects.get(file_path=val[0])
                v.pages = page_count
                v.save()
    parsejson(folder_name)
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

@api_view(['GET'])
@renderer_classes([JSONRenderer])   
def file_by_status(request, pk, format=None):
    print("pk", pk)
    _, file_pk = Node.from_global_id(pk)
    print(file_pk)
    qs1 = LegalFile.objects.get(id= file_pk)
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


def dataview(request, format=None):
    fields = ["Title", "Effective Date", "Expiration Date","Parties","Governing Law", "Venue", "Payment Due Dates", "Payment Method"]
    data = DocData.objects.filter(file_id = 179, field_name__in = fields)
    print("Data", data)
    # fields = ["title", "eff_date", "exp_date","parties","governing_law", "venue", "payment_due_date", "payment_terms"]
    df = pd.DataFrame(list(DocData.objects.filter(file_id = 179, field_name__in = fields).values('id', 'file', 'field_name', 'field_value')))
    # print("DF", df)
    table = pd.pivot_table(df, values='field_value', index=['file'], columns=['field_name'], aggfunc='first')
    table.columns = table.columns.str.lower()
    # print("lowercase with underscore", table.columns.str.replace(' ', '_'))
    table.columns = table.columns.str.replace(' ', '_')
    print("Final Column", table.columns)
    val = ['file_id', 'title', 'effective_date', 'expiration_date','parties','governing_law', 'venue', 'payment_due_dates', 'payment_method', 'created_by_id', 'modified_by_id' ]
    for col_name in val:
        if col_name not in table.columns:
            print("col_name", col_name)
            if col_name == 'file_id':
                print("if condition")
                table[col_name] = 179
            elif col_name == 'created_by_id':
                table[col_name] = 2
            elif col_name == 'modified_by_id':
                table[col_name] = 2
            else :
                table[col_name] = ''       
    # print("table2", table)
    conn_string = 'postgresql://postgres:postgres@127.0.0.1:5433/aavanam1'
    db = create_engine(conn_string)
    conn = db.connect()   

    table.to_sql('projects_dataviewdetail', con=conn, if_exists='append', index=False)
    conn.commit()
    conn.close()
    # print("table T", table.T)
    # print("Index1", table.columns[0])
    return HttpResponse(data)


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
import torch
from transformers import AutoTokenizer, AutoModelForQuestionAnswering
from pdf2image import convert_from_path
from PIL import Image

# from docquery import document, pipeline

# def DocuqueryDataExtraction(pdf_path, fields):
#     print("pdf path for docquery", pdf_path)
#     doc = document.load_document(pdf_path)  # This returns a Document object
#     p = pipeline("document-question-answering")

#     extracted_text = []

#     # Loop through each field in the fields structure
#     for field_dict in fields:
#         for field, explanations in field_dict.items():
#             print(f'Field ID in nanonet: {field}')
            
#             # Initialize an empty list to store answers for this field
#             field_answers = []
            
#             # Extract image of the first page (you can adjust this for multi-page documents if needed)
#             page_image = doc.context["image"]

#             # Loop over all questions (explanations) for the field
#             for question in explanations:
#                 result = p(question=question, image=page_image)
                
#                 # Get the answer (if available)
#                 answer = result[0]["answer"] if result else None
#                 field_answers.append(answer)  # Store only the answer (not a dict)
#                 print(f'Answer for "{field}" (Question: "{question}"): {answer}')
            
#             # Store the field and its list of answers in the final structure
#             extracted_text.append({field: field_answers})

#     print('Final Extracted Text:', extracted_text)
#     return extracted_text


def find_extracted_field_bbox_Nanonet(pdf_path, extracted_text):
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
                        print('instance ', text_instances)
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
            # Iterate over each string in the list and apply .strip() if needed
            field_value_clean = [value.strip() for value in field_value]  # Clean each string in the list

            target_texts = field_value_clean  # List containing the field value(s) to search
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


###########################################################################################################

# def nanollm_extraction(val):
#     userCtype = val[2]
#     pdf_path = val[0]
#     filepath1 = os.path.join(MEDIA_ROOT, pdf_path)
#     dateFormat = LegalCases.objects.get(id=val[1]).date_format
#     field_name=[]
#     field_arr = []
#     fields_with_prompts =[]
#     if userCtype is None:
#         ctype = LegalCases.objects.get(id=val[1]).default_contract_type
#         DefaultCType = ctype.id
#         print("Default contract type", DefaultCType)
#         contract_type = LegalUserContractTypeDetail.objects.filter(user_contract_type_master= DefaultCType)
#         data = contract_type.values_list("field_name" , flat=True)
#         data_with_prompts = contract_type.values_list("field_name","original_prompt","current_prompt",flat=False)
#         print('data with prompts',data_with_prompts)
#         FieldId = contract_type.values_list("field_name","field_id", "field_full_clause", flat=False)
#         for item in data:
#             field_name.append(item)
#         print(field_name)
#         for i in FieldId:
#             field_arr.append(i)
#         print(field_arr)

#         for name, original_prompt,current_prompt in data_with_prompts:
#             fields_with_prompts.append({name: [current_prompt if current_prompt else original_prompt]})

            
#     else: 
#         print("User contract type", userCtype)
#         contract_type = LegalUserContractTypeDetail.objects.filter(user_contract_type_master= userCtype)
#         data = contract_type.values_list("field_name" , flat=True)
#         FieldId = contract_type.values_list("field_name","field_id", "field_full_clause", flat=False)
#         data_with_prompts = contract_type.values_list("field_name","original_prompt","current_prompt",flat=False)

#         for item in data:
#             field_name.append(item)
#         print(field_name)
#         for i in FieldId:
#             field_arr.append(i)
#         print(field_arr)

#         for name, original_prompt,current_prompt in data_with_prompts:
#             fields_with_prompts.append({name: [current_prompt if current_prompt else original_prompt]})
#         print('data with prompts',data_with_prompts)
        
# #-----------------------------------------------------------------------------

#     fields =[
#             {"Invoice number":["What is the invoice number?"]},
#             {"Terms of Payment":["what is the terms of payment"]},
#             {"Period":["What is the due period ?"]},
#             {"Total Amount":["What is the Invoice total amount"]},
#             {"Description":["What is the description of invoice?"]},
#             {"Shipping Details":["What is the shipping method?"]},
#             {"Invoiced To":["To whom invoice made?"]},
#             {"Title":["What is the company name?"]},
#             {"Invoice address":["What is the invoice address?"]}
#         ]
    
#     # if is_searchable_pdf(filepath1):
#     #     print("The most portion of the pdf is searchable")

#     # else:
#     #     print("the most of the pdf portion is non searchable need ocr")
#     #     convert_non_searchable_to_searchable(filepath1,filepath1)

    
#     fields_with_clause = [field_name for field_name, _, is_true in field_arr if is_true]
#     print("fields_with_clause --->", fields_with_clause)

#     extracted_text = DocuqueryDataExtraction(filepath1,fields)
#     # Find bounding boxes for the exact LLM response in the PDF text
#     filtered_data = find_extracted_field_bbox_Nanonet(filepath1,extracted_text)
#     # print("LLM Output json------>", filtered_data)
#     parseJsonFiles(filtered_data, pdf_path, dateFormat, field_arr)
#     # return HttpResponse(folder_name)
#     print('type of extracted text',type(extracted_text))
#     file=LegalFile.objects.get(file_path=pdf_path)
#     file.clauses_text=extracted_text
#     all_answers = []
#     for field_dict in extracted_text:
#         for field, answers in field_dict.items():
#             # answers is a list of strings
#             all_answers.extend([ans for ans in answers if ans])  # ignore None or empty answers

#     clause_embeddings = []

#     for field_dict, answer_text, embedding in zip(extracted_text, all_answers, generate_embeddings(all_answers)):
#         for field, value in field_dict.items():
#             clause_embeddings.append({
#                 "field": field,
#                 "text": value,
#                 "embedding": embedding.tolist()
#             })

#     file.embeddings_json = clause_embeddings
    
#     file.save()

### LLM Process 
# current working function
from transformers import DPRContextEncoder, DPRContextEncoderTokenizer,AutoModel,AutoTokenizer
import torch
import faiss
# from sentence_transformers import util
# embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
#----------------------------------------

def find_extracted_field_bbox(pdf_path, extracted_text,summary):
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
            if matched_bboxes:

                for match in matched_bboxes:
                    matched_fields.append({
                        "field": field_name,
                        "text": match["text"],
                        "bbox": match["bbox"],
                        "page": match["page"]
                    })
            else:
                matched_fields.append({
                    "field":"summary",
                    "text":summary,
                    "bbox": {
                        "x1": 0,
                        "y1": 0,
                        "x2": 0,
                        "y2": 0,
                        "width": 0,
                        "height": 0,
                        "pageNumber": 1  # <- Default page number to avoid None
                    },
                    "page": 1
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

def extract_text_with_layoutlm(data, fields_of_interest,pdfpath, fields_with_clause): 
    """Extracts relevant text for specific fields using a LayoutLM model."""
    document_text = " ".join([item["text"] for item in data]).strip()
    
    # splited_text = split_text(document_text)
    # print('splitted text',splited_text)
    # index_document_text = index_embeddings(splited_text)

    model_path=MODEL_PATH
    # model = AutoModelForQuestionAnswering.from_pretrained(model_path)
    # tokenizer = AutoTokenizer.from_pretrained(model_path)
    # pipe = pipeline("question-answering", model="deepset/roberta-large-squad2")

    # pipe = pipeline("question-answering",model=model, tokenizer=tokenizer,max_answer_length=2000)

    pipe = pipeline(
    "question-answering",
    model=MODEL_PATH,
    tokenizer=MODEL_PATH,
    max_answer_length=2000
)
    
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

    summary=summarize_text(pdfpath)

    extracted_data.append({'summarizedText':summary})

    return extracted_data,summary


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
    dateFormat = LegalCases.objects.get(id=val[1]).date_format
    field_name=[]
    field_arr = []
    fields_with_prompts =[]
    if userCtype is None:
        ctype = LegalCases.objects.get(id=val[1]).default_contract_type
        DefaultCType = ctype.id
        print("Default contract type", DefaultCType)
        contract_type = LegalUserContractTypeDetail.objects.filter(user_contract_type_master= DefaultCType)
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
        contract_type = LegalUserContractTypeDetail.objects.filter(user_contract_type_master= userCtype)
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

    extracted_text,summary = extract_text_with_layoutlm(data_with_bbox, fields_with_prompts, filepath1, fields_with_clause)

    # with open('Extracted.json','w') as extracted:
    #     json.dump(extracted_text,extracted,indent=4)
    # print('extracted text',extracted_text)
    # Find bounding boxes for the exact LLM response in the PDF text
    filtered_data = find_extracted_field_bbox(filepath1,extracted_text,summary)
    # print("LLM Output json------>", filtered_data)
    parseJsonFiles(filtered_data, pdf_path, dateFormat, field_arr)



    file=LegalFile.objects.get(file_path=pdf_path)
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
    
    # Convert field_arr to a dictionary for quick lookup
    # field_dict = {field_name: field_id for field_name, field_id, field_full_clause in fieldarr}
    field_dict = {field_name: (field_id, field_full_clause) for field_name, field_id, field_full_clause in fieldarr}
    print("field_dict", field_dict)
    converted_list = []
    
    for index, extracted_data in enumerate(data, start=0):
        
        # print("extracted_data", extracted_data)
        
        converted_data = {}
        converted_list.append(converted_data)
        field_name = extracted_data.get("field")
        # field_id = field_dict.get(field_name, 1)
        field_id = field_dict.get(field_name, (1, False))[0]
        converted_data["id"] = f"{field_id}-{index}"
        converted_data["content"] = {
            "text": extracted_data.get("text") or "",
            "modified_by": "Zuva",
            "text_audit": []
        }
        page =  extracted_data.get("page")
        converted_data["startpage"] = page
        converted_data["endpage"] = page
        comment_text = field_name
        bbox = extracted_data.get("bbox")
        brbox = extracted_data.get("bbox")
        boundingRect = brbox
        field_value = converted_data['content']['text']
        components = []
        doc = nlp(field_value)
        ent_type = doc.ents[0].label_ if doc.ents else 'string'

        # Add a field to the form based on the data type
        component = create_form_component(ent_type, field_name, field_value)
        components.append(component)

        form = {
            "display": "form",
            "components": components
        }
        # Output the form as JSON
        # print("formio", json.dumps(form))

        converted_data["position"] = {
            "pageNumber": page,
            "boundingRect": boundingRect,
            "rects": BoundstoRect(bbox),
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

def parseJsonFiles(jsonData, name, date_format, fieldArr):
    print("name", name)
    path=os.path.join(MEDIA_ROOT, name)
    print("path", path)
    source = path
    
    f = LegalFile.objects.get(file_path=name)
    dest = f.viewer_path
    pdf_name = f.file_name
    
    destination_folder = os.path.join(CHANGE_DIR, dest)
    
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



class LegalJsonFileView(APIView):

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
        project = LegalCases.objects.get(project_name = foldername)
        print("FolderName", foldername)
        print("FILE_NAME", filename)
        file = LegalFile.objects.get(project__project_name=foldername, file_name=filename)
        existing_assignment = UserLegalCases.objects.filter(project=project, file=file).first()
        # print("existing_assignment", existing_assignment, existing_assignment.user)

        if existing_assignment is None or existing_assignment.user is None:
            user_project = UserLegalCases(user=user, project=project, file=file)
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
        date_format = LegalCases.objects.get(project_name=foldername).date_format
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
        date_format = LegalCases.objects.get(project_name=foldername).date_format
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
    


class LegalJSONView(APIView):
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
        catalog = LegalCatalogFile.objects.create(catalog_name = name, active = active_status)
        catalog.save()
        contract_ids = LegalUserContractTypeMaster.objects.filter(id__in=contract_type_id)
        catalog_detail = [LegalCatalogDetail(catalog_file = catalog, user_contract_type_master = cid) for cid in contract_ids]
        LegalCatalogDetail.objects.bulk_create(catalog_detail)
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
        types = LegalUserContractTypeMaster.objects.filter(id__in= contract_type_id)
        print("types", types)
        catalog = LegalCatalogFile.objects.get(id=pk)
        catalog.catalog_name = catalog_name
        catalog.active = active_status
        removed_values = LegalCatalogDetail.objects.filter(catalog_file = catalog).exclude(user_contract_type_master_id__in= contract_type_id)
        existing_values = LegalCatalogDetail.objects.filter(catalog_file = catalog).all()
        print("exist value", existing_values)
        print("removed value", removed_values)
        
        def exist(cid):
            print("cid", cid)
            print("len", len(list(filter(lambda detail: detail.user_contract_type_master.id == cid.id, existing_values))))
            return len(list(filter(lambda detail: detail.user_contract_type_master.id == cid.id, existing_values))) > 0
        if removed_values.count() > 0:
            removed_values.delete()

        catalog_detail = [LegalCatalogDetail(catalog_file = catalog, user_contract_type_master = cid) if not exist(cid) else None for cid in types]
        catalog_detail = [detail for detail in catalog_detail if detail is not None]
        print("catalog_detail", catalog_detail)
        LegalCatalogDetail.objects.bulk_create(catalog_detail)
        catalog.save()
        return Response("ok")





OLLAMA_API_URL = "http://localhost:11434/api/generate"

# Store FAISS index and vectorizer per case in memory
faiss_index_cache = {}
chunk_text_cache = {}  # case_id: [chunks]
vectorizer_cache = {}  # case_id: TfidfVectorizer


def extract_text_from_pdf(pdf_path):
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        return text
    except Exception as e:
        print(f"Error reading {pdf_path}: {e}")
        return ""


def split_text_into_chunks(text, chunk_size=300, overlap=50):
    sentences = sent_tokenize(text)
    chunks = []
    current_chunk = []
    current_length = 0

    for sentence in sentences:
        sentence_length = len(sentence.split())
        if current_length + sentence_length > chunk_size:
            chunks.append(" ".join(current_chunk))
            current_chunk = current_chunk[-overlap:]
            current_length = sum(len(s.split()) for s in current_chunk)

        current_chunk.append(sentence)
        current_length += sentence_length

    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks


class ChatBot(APIView):
    def post(self, request, pk,model, format=None):
        data = json.loads(request.body)
        # user_question = data.get("question")
        user_question = f"""
            You are a legal text analysis assistant trained to read Indian property-related documents. Your task is to generate a comprehensive narrative summary that tells the story of the property across all available documents.
            ________________________________________
            Your Task
            1.	Analyze all property-related documents provided (Sale Deeds, Parent Documents, Partition Deeds, Settlement Deeds, Gift Deeds, Power of Attorney, Encumbrance Certificates, Patta records, Court orders, etc.).
            2.	Write a continuous narrative that explains:
            o	The origin/parent ownership of the property.
            o	The sequence of transfers or settlements (including sales, gifts, inheritances, partitions, bifurcations).
            o	Any splits in survey numbers or changes in extent/boundaries.
            o	Any settlements among family members (parents to children, between siblings, etc.).
            o	Any encumbrances, mortgages, liens, or disputes that affected the property.
            o	The current ownership status and how it evolved.
            3.	Integrate dates and document IDs/numbers into the narrative wherever relevant.
            4.	Ensure the narrative is clear, factual, and chronological but told like a summary report/story, not just a list.
            5.	At the end, provide a Confidence Score/Completeness Flag:
            o	High → Documents clearly establish chain of title and encumbrances.
            o	Medium → Some gaps in information, but ownership can be reasonably inferred.
            o	Low → Major gaps or contradictions.
            ________________________________________
            Output Format
            1. Narrative Summary
            Produce a single flowing narrative like this (example):
            Example Output:
            The property originally belonged to Mr. A under Survey No. 24/2, measuring 1.5 acres in Village X, as recorded in Parent Document No. 100/1990. In 2005 (Doc No. 456/2005, SRO Chennai), Mr. A executed a Settlement Deed in favor of his two children, Mr. B and Mr. C, dividing the land equally. Subsequently, in 2008 (Sale Deed Doc No. 1234/2008), Mr. B sold his portion to Mr. D. Meanwhile, Mr. C retained his half, which later became subject to a Mortgage in 2010 (Doc No. 5678/2010) with Bank Y.
            In 2015 (Partition Deed Doc No. 9012/2015), Mr. C’s heirs further split their portion into two smaller survey numbers (24/2A and 24/2B). As per the latest Sale Deed dated 10-01-2022 (Doc No. 7890/2022), Mr. D consolidated his rights and became the current owner of 1.5 acres.
            Presently, the property stands in the name of Mr. D, subject to an Equitable Mortgage dated 15-02-2023 (Doc No. 4567/2023) with Bank Z.
            Confidence Score: High
            ________________________________________
            Notes
            •	Write the output as a narrative report, not bullet points.
            •	Preserve chronological clarity.
            •	Highlight ownership transitions and document IDs for easy legal traceability.
        """

        if not user_question:
            return Response({"error": "No question provided"}, status=400)

        try:
            legal_case = LegalCases.objects.get(id=pk)
        except LegalCases.DoesNotExist:
            return Response({"error": "Case not found"}, status=404)

        case_id = legal_case.id

        # Load or build FAISS index
        if case_id not in faiss_index_cache:
            # Build index for first time
            print(' i am here doing the chunking again')
            legal_files = legal_case.legalfile.all()
            all_chunks = []

            for file in legal_files:
                file_path = file.file_path.path
                file_text = extract_text_from_pdf(file_path)
                chunks = split_text_into_chunks(file_text)
                all_chunks.extend(chunks)

            if not all_chunks:
                return Response({"error": "No text extracted from files"}, status=500)

            # Vectorize and index
            vectorizer = TfidfVectorizer()
            vectors = vectorizer.fit_transform(all_chunks).toarray().astype("float32")

            index = faiss.IndexFlatL2(vectors.shape[1])
            index.add(vectors)

            # Cache for reuse
            faiss_index_cache[case_id] = index
            chunk_text_cache[case_id] = all_chunks
            vectorizer_cache[case_id] = vectorizer

        # Reuse index and vectorizer
        index = faiss_index_cache[case_id]
        all_chunks = chunk_text_cache[case_id]
        vectorizer = vectorizer_cache[case_id]

        # Embed the question
        question_vector = vectorizer.transform([user_question]).toarray().astype("float32")

        # Search top K
        top_k = 5
        distances, indices = index.search(question_vector, top_k)
        top_chunks = [all_chunks[i] for i in indices[0]]

        # Get chat history
        history_entries = ChatHistory.objects.filter(legal_case=legal_case).order_by("-created_at")[:5]
        history_context = "\n".join(
            [f"Q: {entry.question}\nA: {entry.answer}" for entry in reversed(history_entries)]
        )

        context = "\n\n".join(top_chunks)
        full_context = f"{context}\n\n" 

        # Prompt
        prompt = f"""You are a legal assistant. Based only on the following context from legal documents, answer the user's question.

Context:
{full_context}

Question: {user_question}
Answer:"""

        # Call Ollama
        if model=="ollama":

            response = requests.post(
                OLLAMA_API_URL,
                json={
                    "model": "mistral",
                    "prompt": prompt,
                    "stream": False
                }
            )
            text_output = response.json().get("response", "").strip()
        elif model == "gemini":
            api_key = "AIzaSyATEZfJSyZbHpFjp7_rrMhr9CxnwddEh2s"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
            body = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 1000
                }
            }
            response = requests.post(url, headers={"Content-Type": "application/json"}, json=body)
            if response.status_code != 200:
                return Response({"error": f"Gemini failed: {response.text}"}, status=500)
            gemini_resp = response.json()
            text_output = gemini_resp["candidates"][0]["content"]["parts"][0]["text"]

        elif model == "groq":
            api_key = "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"
            url = "https://api.groq.com/openai/v1/chat/completions"
            body = {
                "model": "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": "You are a helpful legal case analyst."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 1000
            }
            response = requests.post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json=body)
            if response.status_code != 200:
                return Response({"error": f"Groq API failed: {response.text}"}, status=500)
            groq_resp = response.json()
            text_output = groq_resp["choices"][0]["message"]["content"]
            time.sleep(30)  # delay for free tier

        else:
            return Response({"error": f"Unknown model: {model}"}, status=400)

        # if response.status_code != 200:
        #     return Response({"error": "Failed to get response from model"}, status=500)

        # model_response = response.json().get("response", "").strip()
        model_response=text_output

        # Save to ChatHistory
        # ChatHistory.objects.create(
        #     legal_case=legal_case,
        #     question=user_question,
        #     answer=model_response,
        #     created_by=request.user if request.user and not isinstance(request.user, AnonymousUser) else None,
        #     created_at=timezone.now()
        # )

        return Response({"answer": model_response})





import json
import re
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import LegalCases  # Assuming your models import

# class Chronology(APIView):
#     def post(self, request, pk, format=None):
#         # Make the query more dynamic if possible, but keeping it as-is for now
#         user_question = """legal procedural events FIR remand bail arrest chargesheet hearing judgment appeal magistrate court police station witness examination filing"""

#         try:
#             legal_case = LegalCases.objects.get(id=pk)
#         except LegalCases.DoesNotExist:
#             return Response({"error": "Case not found"}, status=404)

#         case_id = legal_case.id
#         legal_files = legal_case.legalfile.all()
#         all_chunks = []

#         if legal_case.chronology == None:

#             for file in legal_files:
#                 file_path = file.file_path.path
#                 if is_searchable_pdf(file_path):
#                     print("The most portion of the pdf is searchable")

#                 else:
#                     print("the most of the pdf portion is non searchable need ocr")
#                     convert_non_searchable_to_searchable(file_path,file_path)
#                 file_text = extract_text_from_pdf(file_path)
#                 file_text = clean_text(file_text)
#                 chunks = split_text_into_chunks(file_text)
#                 all_chunks.extend(chunks)

#             if not all_chunks:
#                 return Response({"error": "No text extracted from files"}, status=500)

#             vectorizer = TfidfVectorizer()
#             vectors = vectorizer.fit_transform(all_chunks).toarray().astype("float32")
#             index = faiss.IndexFlatL2(vectors.shape[1])
#             index.add(vectors)

#             question_vector = vectorizer.transform([user_question]).toarray().astype("float32")
#             distances, indices = index.search(question_vector, 5)  # Consider increasing to 10 for more context if needed
#             top_chunks = [all_chunks[i] for i in indices[0]]
#             context = "\n\n".join(top_chunks)
#             print('context after retrival',context)
#             prompt = f"""
#                 You are an expert legal case analyst specializing in Indian law. 
#                 Read the following case documents and extract only **legal or procedural milestones**.

#                 ### Task
#                 - Output NOTHING but a valid JSON array of objects.
#                 - If no events, output [].

#                 ### Rules
#                 1. Include only official legal/procedural actions:
#                 FIR, complaint filing, investigation steps, chargesheet, hearings, interim orders, remand, bail, framing of charges, witness examination, submissions, judgments, appeals, etc.
#                 2. Ignore factual narrative (e.g., threats, visits, incidents).
#                 3. Sort strictly by date (ascending). If date missing, keep document order.
#                 4. Each event object must follow exactly this structure:
#                 {{
#                     "date": "YYYY-MM-DD" or "[Unknown]",
#                     "event": "Short event name (e.g., FIR Filed, Bail Granted, Chargesheet Filed)",
#                     "authority": "Authority involved (e.g., Police Station, Magistrate Court, Sessions Court) or [Unknown]",
#                     "description": "Brief description or [Description Unknown]"
#                 }}

#                 ### Examples
#                 Input: "FIR filed on 2023-01-15 at XYZ Police Station. Bail granted by Magistrate on 2023-02-20."
#                 Output: 
#                 <json>
#                 [
#                 {{
#                     "date": "2023-01-15",
#                     "event": "FIR Filed",
#                     "authority": "XYZ Police Station",
#                     "description": "FIR registered for the case."
#                 }},
#                 {{
#                     "date": "2023-02-20",
#                     "event": "Bail Granted",
#                     "authority": "Magistrate Court",
#                     "description": "Accused granted bail."
#                 }}
#                 ]
#                 </json>
#                 Input: "No procedural events mentioned."
#                 Output: []

#                 ### Now extract from this document:
#                 <<START OF DOCUMENT>>
#                 {context}
#                 <<END OF DOCUMENT>>
#                 """

#             response = requests.post(
#                 "http://localhost:11434/api/generate",
#                 json={
#                     "model": "gemma3:1b",
#                     "prompt": prompt,
#                     "stream": False
#                 }
#             )

#             # api_key="AIzaSyATEZfJSyZbHpFjp7_rrMhr9CxnwddEh2s"
#             # model_name="gemini-2.0-flash"
#             # url=f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
#             # headers = {
#             #     "Content-Type": "application/json",
#             # # possibly other headers if required
#             # }
#             # body={
#             #     "contents":[
#             #         {
#             #             "parts":[
#             #                 {"text":prompt}
#             #             ]
#             #         }
#             #     ],
#             #     "generationConfig": {
#             #         "temperature": 0.7,
#             #         "maxOutputTokens": 1000
#             #     }
#             # }

#             # response=requests.post(
#             #     url,
#             #     headers=headers,
#             #     json=body,
#             # )
#             # print("response from gemini",response.text)

#             if response.status_code != 200:
#                 return Response({"error": "Failed to get response from LLM"}, status=500)

#             model_response = response.json().get("response", "").strip()

#             # gemini_json = response.json()
#             # try:
#             #     model_response = gemini_json["candidates"][0]["content"]["parts"][0]["text"]
#             # except (KeyError, IndexError) as e:
#             #     return Response({"error": "Unexpected response format from Gemini", "details": str(e)}, status=500)
            
#             # if model_response.startswith("```json"):
#             #     model_response = model_response[7:]
#             # if model_response.endswith("```"):
#             #     model_response = model_response[:-3]
#             # model_response = model_response.strip()
#             # legal_case.chronology=model_response
#             # legal_case.save()

#         else:
#             model_response=legal_case.chronology
#             print('model response',model_response)
#         print('model response',model_response)
#         # Try to parse as JSON
#         try:
#             structured_data = json.loads(model_response)
#             if not isinstance(structured_data, list):
#                 raise ValueError("Not a list")
#             return Response({"chronology": structured_data})
#         except (json.JSONDecodeError, ValueError):
#             return Response({"error": "Failed to parse structured chronology"}, status=500)


def clean_text(text: str) -> str:
    text = re.sub(r'\s+', ' ', text)  # collapse whitespace
    text = re.sub(r'[^a-zA-Z0-9.,:/-]', ' ', text)  # strip OCR junk
    return text.strip()


# ---------- Chunking ----------
def split_text_into_chunks2(text, max_words=500):
    words = text.split()
    chunks = []
    for i in range(0, len(words), max_words):
        chunk = " ".join(words[i:i + max_words])
        chunks.append(chunk)
    return chunks

import time

# class Chronology(APIView):
#     def post(self, request, pk,model, format=None):
#         user_question = """legal procedural events FIR remand bail arrest chargesheet hearing judgment appeal magistrate court police station witness examination filing"""
#         print('model name from frontend',model)
#         try:
#             legal_case = LegalCases.objects.get(id=pk)
#         except LegalCases.DoesNotExist:
#             return Response({"error": "Case not found"}, status=404)

#         legal_files = legal_case.legalfile.all()
#         all_chunks = []

#         if legal_case.chronology is None:

#             # ---- Extract text from files ----
#             for file in legal_files:
#                 file_path = file.file_path.path
#                 if is_searchable_pdf(file_path):
#                     print("PDF is already searchable")
#                 else:
#                     print("PDF is non-searchable → running OCR")
#                     convert_non_searchable_to_searchable(file_path, file_path)

#                 file_text = extract_text_from_pdf(file_path)
#                 file_text = clean_text(file_text)
#                 chunks = split_text_into_chunks2(file_text, max_words=500)
#                 all_chunks.extend(chunks)

#             if not all_chunks:
#                 return Response({"error": "No text extracted from files"}, status=500)

#             # ---- Vectorize with TF-IDF ----
#             vectorizer = TfidfVectorizer()
#             vectors = vectorizer.fit_transform(all_chunks).toarray().astype("float32")

#             index = faiss.IndexFlatL2(vectors.shape[1])
#             index.add(vectors)

#             question_vector = vectorizer.transform([user_question]).toarray().astype("float32")
#             distances, indices = index.search(question_vector, 30)  # get top 30 chunks
#             top_chunks = [all_chunks[i] for i in indices[0]]

#             # ---- Break into batches for Mistral ----
#             BATCH_SIZE = 3
#             batches = [top_chunks[i:i + BATCH_SIZE] for i in range(0, len(top_chunks), BATCH_SIZE)]

#             all_events = []

#             for batch in batches:
#                 context = "\n\n".join(batch)

#                 prompt = f"""
#                 You are an expert legal case analyst specializing in Indian law. 
#                 Read the following case documents and extract only **legal or procedural milestones**.

#                 ### Task
#                 - Output NOTHING but a valid JSON array of objects.
#                 - If no events, output [].
#                 - Wrap your output between <json> and </json> tags.

#                 ### Rules
#                 1. Include only official legal/procedural actions:
#                 FIR, complaint filing, investigation steps, chargesheet, hearings, interim orders, remand, bail, framing of charges, witness examination, submissions, judgments, appeals, etc.
#                 2. Ignore factual narrative (e.g., threats, visits, incidents).
#                 3. Sort strictly by date (ascending). If date missing, keep document order.
#                 4. Each event object must follow exactly this structure:
#                 {{
#                     "date": "YYYY-MM-DD" or "[Unknown]",
#                     "event": "Short event name (e.g., FIR Filed, Bail Granted, Chargesheet Filed)",
#                     "authority": "Authority involved (e.g., Police Station, Magistrate Court, Sessions Court) or [Unknown]",
#                     "description": "Brief description or [Description Unknown]"
#                 }}

#                 ### Example
#                 Input: "FIR filed on 2023-01-15 at XYZ Police Station. Bail granted by Magistrate on 2023-02-20."
#                 Output:
#                 [
#                   {{
#                     "date": "2023-01-15",
#                     "event": "FIR Filed",
#                     "authority": "XYZ Police Station",
#                     "description": "FIR registered for the case."
#                   }},
#                   {{
#                     "date": "2023-02-20",
#                     "event": "Bail Granted",
#                     "authority": "Magistrate Court",
#                     "description": "Accused granted bail."
#                   }}
#                 ]

#                 ### Now extract from this document:
#                 <<START OF DOCUMENT>>
#                 {context}
#                 <<END OF DOCUMENT>>
#                 """
#             if model=="ollama":
#                 response = requests.post(
#                     "http://localhost:11434/api/generate",
#                     json={
#                         "model": "mistral",
#                         "prompt": prompt,
#                         "stream": False
#                     }
#                 )
#         elif model=="gemini":
                

#                     api_key="AIzaSyATEZfJSyZbHpFjp7_rrMhr9CxnwddEh2s"
#                     model_name="gemini-2.0-flash"
#                     url=f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
#                     headers = {
#                         "Content-Type": "application/json",
#                     # possibly other headers if required
#                     }
#                     body={
#                         "contents":[
#                             {
#                                 "parts":[
#                                     {"text":prompt}
#                                 ]
#                             }
#                         ],
#                         "generationConfig": {
#                             "temperature": 0.7,
#                             "maxOutputTokens": 1000
#                         }
#                     }

#                     response=requests.post(
#                         url,
#                         headers=headers,
#                         json=body,
#                     )
#                     print("response from gemini",response.text)
#                     if response.status_code != 200:
#                         return Response({"error": f"Failed to get response from LLM {response.text}"}, status=500)

#                     try:
#                         gemini_response = response.json()
#                         text_output = gemini_response["candidates"][0]["content"]["parts"][0]["text"]
#                     except (KeyError, IndexError, json.JSONDecodeError) as e:
#                         return Response({"error": f"Failed to parse Gemini response: {e}"}, status=500)

#                     def extract_json_from_text(text):
#                         json_match = re.search(r"<json>(.*?)</json>", text, re.S)
#                         if json_match:
#                             return json_match.group(1).strip()

#                         code_block_match = re.search(r"```(?:json)?\s*(\[\s*{.*?}\s*\])\s*```", text, re.S)
#                         if code_block_match:
#                             return code_block_match.group(1).strip()

#                         return None
                    
#                     json_str = extract_json_from_text(text_output)

#                     if not json_str:
#                         print("No JSON block found, skipping batch")
#                         continue

#                     # ---- Parse with retry ----
#                     try:
#                         events = json.loads(json_str)
#                         if isinstance(events, list):
#                             all_events.extend(events)
#                         else:
#                             print("Parsed JSON is not a list, skipping batch")
#                     except json.JSONDecodeError:
#                         print("Invalid JSON, skipping batch")

#                     # ---- Deduplicate & Sort ----
#                     def parse_date(event):
#                         try:
#                             return event.get("date") if event.get("date") != "[Unknown]" else "9999-12-31"
#                         except:
#                             return "9999-12-31"

#                     all_events = sorted(all_events, key=parse_date)

#                     structured_data = all_events

#         # ---- Call Groq API (Llama-3.1-8B) ----
#         else:
#                 api_key = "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"
#                 url = "https://api.groq.com/openai/v1/chat/completions"
#                 headers = {
#                     "Authorization": f"Bearer {api_key}",
#                     "Content-Type": "application/json",
#                 }
#                 body = {
#                     "model": "llama-3.1-8b-instant",
#                     "messages": [
#                         {"role": "system", "content": "You are a helpful legal case analyst."},
#                         {"role": "user", "content": prompt},
#                     ],
#                     "temperature": 0.3,
#                     "max_tokens": 1000,
#                 }

#                 response = requests.post(url, headers=headers, json=body)
#                 print('reponse from model',response.text)
#                 if response.status_code != 200:
#                     return Response({"error": f"Groq API failed: {response.text}"}, status=500)

#                 try:
#                     groq_resp = response.json()
#                     text_output = groq_resp["choices"][0]["message"]["content"]
#                 except (KeyError, IndexError, json.JSONDecodeError) as e:
#                     return Response({"error": f"Failed to parse Groq response: {e}"}, status=500)

#                 # ---- Extract JSON ----
#                 def extract_json_from_text(text):
#                     json_match = re.search(r"(\[.*\])", text, re.S)
#                     return json_match.group(1).strip() if json_match else None

#                 json_str = extract_json_from_text(text_output)
#                 if not json_str:
#                     print("No JSON block found, skipping batch")
#                     continue

#                 try:
#                     events = json.loads(json_str)
#                     if isinstance(events, list):
#                         all_events.extend(events)
#                 except json.JSONDecodeError:
#                     print("Invalid JSON, skipping batch")

#                 time.sleep(30)

#             # ---- Sort ----
#             def parse_date(event):
#                 try:
#                     return event.get("date") if event.get("date") != "[Unknown]" else "9999-12-31"
#                 except:
#                     return "9999-12-31"

#             all_events = sorted(all_events, key=parse_date)

#             structured_data = all_events
#             # legal_case.chronology = json.dumps(structured_data, ensure_ascii=False)
#             # legal_case.save()

#         else:
#             try:
#                 structured_data = json.loads(legal_case.chronology)
#             except json.JSONDecodeError:
#                 return Response({"error": "Stored chronology is invalid JSON"}, status=500)

#         return Response({"chronology": structured_data})

class Chronology(APIView):
    def post(self, request, pk, model, format=None):
        user_question = """legal procedural events FIR remand bail arrest chargesheet hearing judgment appeal magistrate court police station witness examination filing"""
        print('model name from frontend:', model)

        try:
            legal_case = LegalCases.objects.get(id=pk)
        except LegalCases.DoesNotExist:
            return Response({"error": "Case not found"}, status=404)

        legal_files = legal_case.legalfile.all()
        all_chunks = []

        if legal_case.chronology is None:
            # ---- Extract text from files ----
            for file in legal_files:
                file_path = file.file_path.path
                if is_searchable_pdf(file_path):
                    print("PDF is already searchable")
                else:
                    print("PDF is non-searchable → running OCR")
                    convert_non_searchable_to_searchable(file_path, file_path)

                file_text = extract_text_from_pdf(file_path)
                file_text = clean_text(file_text)
                chunks = split_text_into_chunks2(file_text, max_words=500)
                all_chunks.extend(chunks)

            if not all_chunks:
                return Response({"error": "No text extracted from files"}, status=500)

            # ---- Vectorize with TF-IDF ----
            vectorizer = TfidfVectorizer()
            vectors = vectorizer.fit_transform(all_chunks).toarray().astype("float32")

            index = faiss.IndexFlatL2(vectors.shape[1])
            index.add(vectors)

            question_vector = vectorizer.transform([user_question]).toarray().astype("float32")
            distances, indices = index.search(question_vector, 30)  # get top 30 chunks
            top_chunks = [all_chunks[i] for i in indices[0]]

            # ---- Break into batches ----
            BATCH_SIZE = 3
            batches = [top_chunks[i:i + BATCH_SIZE] for i in range(0, len(top_chunks), BATCH_SIZE)]

            all_events = []

            for batch in batches:
                context = "\n\n".join(batch)

                prompt = f"""
                You are an expert legal case analyst specializing in Indian law. 
                Read the following case documents and extract only **legal or procedural milestones**.

                ### Task
                - Output NOTHING but a valid JSON array of objects.
                - If no events, output [].
                - Wrap your output between <json> and </json> tags.

                ### Rules
                1. Include only official legal/procedural actions:
                FIR, complaint filing, investigation steps, chargesheet, hearings, interim orders, remand, bail, framing of charges, witness examination, submissions, judgments, appeals, etc.
                2. Ignore factual narrative (e.g., threats, visits, incidents).
                3. Sort strictly by date (ascending). If date missing, keep document order.
                4. Each event object must follow exactly this structure:
                {{
                    "date": "YYYY-MM-DD" or "[Unknown]",
                    "event": "Short event name (e.g., FIR Filed, Bail Granted, Chargesheet Filed)",
                    "authority": "Authority involved (e.g., Police Station, Magistrate Court, Sessions Court) or [Unknown]",
                    "description": "Brief description or [Description Unknown]"
                }}

                ### Now extract from this document:
                <<START OF DOCUMENT>>
                {context}
                <<END OF DOCUMENT>>
                """

                # ---- Model selection ----
                if model == "ollama":
                    response = requests.post(
                        "http://localhost:11434/api/generate",
                        json={
                            "model": "mistral",
                            "prompt": prompt,
                            "stream": False
                        }
                    )
                    text_output = response.json().get("response", "")

                elif model == "gemini":
                    api_key = "AIzaSyATEZfJSyZbHpFjp7_rrMhr9CxnwddEh2s"
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
                    body = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": 0.7,
                            "maxOutputTokens": 1000
                        }
                    }
                    response = requests.post(url, headers={"Content-Type": "application/json"}, json=body)
                    if response.status_code != 200:
                        return Response({"error": f"Gemini failed: {response.text}"}, status=500)
                    gemini_resp = response.json()
                    text_output = gemini_resp["candidates"][0]["content"]["parts"][0]["text"]

                elif model == "groq":
                    api_key = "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"
                    url = "https://api.groq.com/openai/v1/chat/completions"
                    body = {
                        "model": "llama-3.1-8b-instant",
                        "messages": [
                            {"role": "system", "content": "You are a helpful legal case analyst."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1000
                    }
                    response = requests.post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json=body)
                    if response.status_code != 200:
                        return Response({"error": f"Groq API failed: {response.text}"}, status=500)
                    groq_resp = response.json()
                    text_output = groq_resp["choices"][0]["message"]["content"]
                    time.sleep(30)  # delay for free tier

                else:
                    return Response({"error": f"Unknown model: {model}"}, status=400)

                # ---- Extract JSON ----
                def extract_json_from_text(text):
                    json_match = re.search(r"<json>(.*?)</json>", text, re.S)
                    if json_match:
                        return json_match.group(1).strip()
                    code_block_match = re.search(r"```(?:json)?\s*(\[\s*{.*?}\s*\])\s*```", text, re.S)
                    if code_block_match:
                        return code_block_match.group(1).strip()
                    return None

                json_str = extract_json_from_text(text_output)
                if not json_str:
                    print("No JSON block found, skipping batch")
                    continue

                try:
                    events = json.loads(json_str)
                    if isinstance(events, list):
                        all_events.extend(events)
                except json.JSONDecodeError:
                    print("Invalid JSON, skipping batch")

            # ---- Deduplicate & Sort ----
            def parse_date(event):
                try:
                    return event.get("date") if event.get("date") != "[Unknown]" else "9999-12-31"
                except:
                    return "9999-12-31"

            all_events = sorted(all_events, key=parse_date)
            structured_data = all_events

        else:
            try:
                structured_data = json.loads(legal_case.chronology)
            except json.JSONDecodeError:
                return Response({"error": "Stored chronology is invalid JSON"}, status=500)

        return Response({"chronology": structured_data})

# class FactualChronology(APIView):
#     def post(self, request, pk, format=None):
#         # Make the query more dynamic if possible, but keeping it as-is for now
#         user_question = """factual events threat abuse assault visit meeting demand conversation phone call message injury relationship argument presence movement interaction behavior discovery confrontation"""
#         try:
#             legal_case = LegalCases.objects.get(id=pk)
#         except LegalCases.DoesNotExist:
#             return Response({"error": "Case not found"}, status=404)

#         case_id = legal_case.id
#         legal_files = legal_case.legalfile.all()
#         all_chunks = []

#         if legal_case.chronology == None:

#             for file in legal_files:
#                 file_path = file.file_path.path
#                 if is_searchable_pdf(file_path):
#                     print("The most portion of the pdf is searchable")

#                 else:
#                     print("the most of the pdf portion is non searchable need ocr")
#                     convert_non_searchable_to_searchable(file_path,file_path)
#                 file_text = extract_text_from_pdf(file_path)
#                 chunks = split_text_into_chunks(file_text)
#                 all_chunks.extend(chunks)

#             if not all_chunks:
#                 return Response({"error": "No text extracted from files"}, status=500)

#             vectorizer = TfidfVectorizer()
#             vectors = vectorizer.fit_transform(all_chunks).toarray().astype("float32")
#             index = faiss.IndexFlatL2(vectors.shape[1])
#             index.add(vectors)

#             question_vector = vectorizer.transform([user_question]).toarray().astype("float32")
#             distances, indices = index.search(question_vector, 5)  # Consider increasing to 10 for more context if needed
#             top_chunks = [all_chunks[i] for i in indices[0]]
#             context = "\n\n".join(top_chunks)
            # prompt = f"""
            #     You are an expert legal case analyst specializing in Indian law. 
            #     Read the following case-related documents and extract only **real-world factual events** in chronological order.

            #     ### Task
            #     - Output NOTHING but a valid JSON array of objects.
            #     - If no factual events are found, output [].

            #     ### Rules
            #     1. Include only **factual events** that happened in the real world:
            #        - Interactions (e.g., threats, abuse, phone calls, meetings, demands)
            #        - Movements or presence (e.g., visits, following, surveillance)
            #        - Acts (e.g., physical assault, delivery of items, messaging, etc.)
            #        - Contextual facts (e.g., relationship developments, discoveries, confrontations)
            #        - Statements/actions by accused, complainant, or witnesses in the narrative
            #     2. **Exclude** all procedural/legal steps such as:
            #        - Filing of FIR, complaints, chargesheet
            #        - Arrest, remand, bail, hearings, court orders, etc.
            #        (These are handled separately)
            #     3. Sort strictly by **date** (ascending). If exact date is unavailable, use “[Unknown]” and retain document order.
            #     4. Each event object must follow exactly this structure:
            #     {{
            #         "date": "YYYY-MM-DD" or "[Unknown]",
            #         "event": "Short factual event name (e.g., Threat Made, Physical Assault, Phone Call, Visit Occurred)",
            #         "location": "Location name or [Unknown]",
            #         "persons": ["List of people involved (e.g., Accused, Complainant, Witness1)"] or [],
            #         "description": "Brief, factual, and neutral description of what occurred or [Description Unknown]"
            #     }}

            #     ### Examples

            #     Input:
            #     "On 2023-01-10, the accused visited the complainant’s shop in Delhi and demanded money. Two days later, he called her and threatened consequences."

            #     Output:
            #     [
            #     {{
            #         "date": "2023-01-10",
            #         "event": "Visit and Demand for Money",
            #         "location": "Complainant's shop, Delhi",
            #         "persons": ["Accused", "Complainant"],
            #         "description": "Accused visited complainant’s shop and demanded money."
            #     }},
            #     {{
            #         "date": "2023-01-12",
            #         "event": "Threatening Phone Call",
            #         "location": "[Unknown]",
            #         "persons": ["Accused", "Complainant"],
            #         "description": "Accused called the complainant and issued threats."
            #     }}
            #     ]

            #     Input:
            #     "No factual incidents mentioned in the document. Only legal proceedings are described."

            #     Output:
            #     []

            #     ### Additional Notes:
            #     - Eliminate duplicates or OCR errors.
            #     - Use objective language, no legal conclusions or subjective opinions.
            #     - If multiple people are unnamed, you may use generic terms like “Witness1”, “Relative”, “Neighbor”, etc.
            #     - If details are vague or partially missing, reflect that clearly (e.g., “[Unknown]”, “[Description Unknown]”).

            #     ### Now extract from this document:
            #     <<START OF DOCUMENT>>
            #     {context}
            #     <<END OF DOCUMENT>>
            #     """

#             response = requests.post(
#                 "http://localhost:11434/api/generate",
#                 json={
#                     "model": "llama3.2:3b",
#                     "prompt": prompt,
#                     "stream": False
#                 }
#             )

#             if response.status_code != 200:
#                 return Response({"error": "Failed to get response from LLM"}, status=500)

#             model_response = response.json().get("response", "").strip()
#             # legal_case.chronology=model_response
#             # legal_case.save()

#         else:
#             model_response=legal_case.chronology
#             print('model response',model_response)
#         print('model response',model_response)
#         # Try to parse as JSON
#         try:
#             structured_data = json.loads(model_response)
#             if not isinstance(structured_data, list):
#                 raise ValueError("Not a list")
#             return Response({"chronology": structured_data})
#         except (json.JSONDecodeError, ValueError):
#             return Response({"error": "Failed to parse structured chronology"}, status=500)



class FactualChronology(APIView):
    def post(self, request, pk,model, format=None):
        # user_question = """factual events threat abuse assault visit meeting demand conversation phone call message injury relationship argument presence movement interaction behavior discovery confrontation"""
        user_question="""Sale Deed Registration, Gift Deed, Mortgage, Encumbrance, Court Order, Partition, Release Deed, Rectification Deed, FIR, Charge Sheet, Hearing, Judgment, Property Sale Agreement, Transfer of Property, Power of Attorney, Property Valuation, Court Settlements, Eviction Order, Tenancy Agreement, Property Tax Orders, Property Auction"""
        try:
            legal_case = LegalCases.objects.get(id=pk)
        except LegalCases.DoesNotExist:
            return Response({"error": "Case not found"}, status=404)

        legal_files = legal_case.legalfile.all()
        all_chunks = []

        if legal_case.chronology is None:

            # ---- Extract text from files ----
            for file in legal_files:
                file_path = file.file_path.path
                if is_searchable_pdf(file_path):
                    print("PDF is already searchable")
                else:
                    print("PDF is non-searchable → running OCR")
                    convert_non_searchable_to_searchable(file_path, file_path)

                file_text = extract_text_from_pdf(file_path)
                file_text = clean_text(file_text)
                chunks = split_text_into_chunks2(file_text, max_words=500)
                all_chunks.extend(chunks)

            if not all_chunks:
                return Response({"error": "No text extracted from files"}, status=500)

            # ---- Vectorize with TF-IDF ----
            vectorizer = TfidfVectorizer()
            vectors = vectorizer.fit_transform(all_chunks).toarray().astype("float32")

            index = faiss.IndexFlatL2(vectors.shape[1])
            index.add(vectors)

            question_vector = vectorizer.transform([user_question]).toarray().astype("float32")
            distances, indices = index.search(question_vector, 30)  # get top 30 chunks
            top_chunks = [all_chunks[i] for i in indices[0]]

            # ---- Break into batches for Mistral ----
            BATCH_SIZE = 3
            batches = [top_chunks[i:i + BATCH_SIZE] for i in range(0, len(top_chunks), BATCH_SIZE)]

            all_events = []

            for batch in batches:
                context = "\n\n".join(batch)

                # prompt = f"""
                #     You are an expert legal case analyst specializing in Indian law. 
                #     Read the following case-related documents and extract only **real-world factual events** in chronological order.

                #     ### Task
                #     - Output NOTHING but a valid JSON array of objects.
                #     - If no factual events are found, output [].

                #     ### Rules
                #     1. Include only **factual events** that happened in the real world:
                #     - Interactions (e.g., threats, abuse, phone calls, meetings, demands)
                #     - Movements or presence (e.g., visits, following, surveillance)
                #     - Acts (e.g., physical assault, delivery of items, messaging, etc.)
                #     - Contextual facts (e.g., relationship developments, discoveries, confrontations)
                #     - Statements/actions by accused, complainant, or witnesses in the narrative
                #     2. **Exclude** all procedural/legal steps such as:
                #     - Filing of FIR, complaints, chargesheet
                #     - Arrest, remand, bail, hearings, court orders, etc.
                #     (These are handled separately)
                #     3. Sort strictly by **date** (ascending). If exact date is unavailable, use “[Unknown]” and retain document order.
                #     4. Each event object must follow exactly this structure:
                #     {{
                #         "date": "YYYY-MM-DD" or "[Unknown]",
                #         "event": "Short factual event name (e.g., Threat Made, Physical Assault, Phone Call, Visit Occurred)",
                #         "location": "Location name or [Unknown]",
                #         "persons": ["List of people involved (e.g., Accused, Complainant, Witness1)"] or [],
                #         "description": "Brief, factual, and neutral description of what occurred or [Description Unknown]"
                #     }}

                #     ### Examples

                #     Input:
                #     "On 2023-01-10, the accused visited the complainant’s shop in Delhi and demanded money. Two days later, he called her and threatened consequences."

                #     Output:
                #     [
                #     {{
                #         "date": "2023-01-10",
                #         "event": "Visit and Demand for Money",
                #         "location": "Complainant's shop, Delhi",
                #         "persons": ["Accused", "Complainant"],
                #         "description": "Accused visited complainant’s shop and demanded money."
                #     }},
                #     {{
                #         "date": "2023-01-12",
                #         "event": "Threatening Phone Call",
                #         "location": "[Unknown]",
                #         "persons": ["Accused", "Complainant"],
                #         "description": "Accused called the complainant and issued threats."
                #     }}
                #     ]

                #     Input:
                #     "No factual incidents mentioned in the document. Only legal proceedings are described."

                #     Output:
                #     []

                #     ### Additional Notes:
                #     - Eliminate duplicates or OCR errors.
                #     - Use objective language, no legal conclusions or subjective opinions.
                #     - If multiple people are unnamed, you may use generic terms like “Witness1”, “Relative”, “Neighbor”, etc.
                #     - If details are vague or partially missing, reflect that clearly (e.g., “[Unknown]”, “[Description Unknown]”).

                #     ### Now extract from this document:
                #     <<START OF DOCUMENT>>
                #     {context}
                #     <<END OF DOCUMENT>>
                #     """


                prompt = """
                You are a legal text analysis assistant trained to read Indian property documents and produce a strictly chronological sequence of legally relevant events.
                Your Task:
                1. Read the document(s) carefully.
                2. Extract all legally/procedurally relevant events in the order they occurred.
                3. For each event, capture:
                    o Event Type (e.g., Sale Deed Registration, Gift Deed, Mortgage, Encumbrance, Court Order, Partition, Release Deed, Rectification Deed, FIR, Charge Sheet, Hearing, Judgment, etc.)
                    o Date (in dd-mm-yyyy format, or mark as “unclear” if not available)
                    o Parties Involved (Buyer, Seller, Mortgagor, Mortgagee, Beneficiary, Accused, Petitioner, Respondent, etc.)
                    o Property Details (Survey number, extent, boundaries, or description if mentioned)
                    o Document ID/Number (Registration number, court case number, FIR number, etc.)
                    o Remarks/Notes (e.g., conditional clauses, special instructions, dispute references)
                4. At the end of the structured output, provide a Confidence Score/Completeness Flag:
                    o High → All key events, dates, and document IDs are clear and unambiguous.
                    o Medium → Some events or document IDs are partially missing or inferred from context.
                    o Low → Many unclear/missing dates or document IDs; chronology uncertain.
                Output Format:
                Return the result strictly in JSON, as follows:
                {
                "chronology": [
                    {
                    "event_type": "Sale Deed Registration",
                    "date": "15-03-2008",
                    "parties_involved": {
                        "seller": "Mr. A",
                        "buyer": "Mr. B"
                    },
                    "property_details": "Survey No. 24/2, 1.5 acres, Village X",
                    "document_id": "Doc No. 1234/2008, SRO Chennai",
                    "remarks": "Absolute sale with full consideration"
                    },
                    {
                    "event_type": "Mortgage Deed",
                    "date": "20-06-2010",
                    "parties_involved": {
                        "mortgagor": "Mr. B",
                        "mortgagee": "Bank Y"
                    },
                    "property_details": "Same as above",
                    "document_id": "Doc No. 5678/2010, SRO Chennai",
                    "remarks": "Equitable mortgage"
                    }
                ],
                "confidence_score": "High"
                }
                Notes:
                • Never add commentary outside the JSON.
                • Maintain neutrality; do not infer beyond the document text.
                • If multiple properties or parties exist, handle them separately but within the same chronological order.

                <<START OF DOCUMENT>> 
                {context}
                <<END OF DOCUMENT>>
                """

                # Now you can use `prompt.format(context=context)` or an f-string if `context` is available.

                if model == "ollama":
                    response = requests.post(
                        "http://localhost:11434/api/generate",
                        json={
                            "model": "mistral",
                            "prompt": prompt,
                            "stream": False
                        }
                    )
                    text_output = response.json().get("response", "")
                    print('text output',text_output)


                elif model == "gemini":
                    api_key = "AIzaSyATEZfJSyZbHpFjp7_rrMhr9CxnwddEh2s"
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
                    body = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": 0.7,
                            "maxOutputTokens": 1000
                        }
                    }
                    response = requests.post(url, headers={"Content-Type": "application/json"}, json=body)
                    if response.status_code != 200:
                        return Response({"error": f"Gemini failed: {response.text}"}, status=500)
                    gemini_resp = response.json()
                    text_output = gemini_resp["candidates"][0]["content"]["parts"][0]["text"]
                    print('text output',text_output)


                elif model == "groq":
                    api_key = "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"
                    url = "https://api.groq.com/openai/v1/chat/completions"
                    body = {
                        "model": "llama-3.1-8b-instant",
                        "messages": [
                            {"role": "system", "content": "You are a helpful legal case analyst."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1000
                    }
                    response = requests.post(url, headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json=body)
                    if response.status_code != 200:
                        return Response({"error": f"Groq API failed: {response.text}"}, status=500)
                    groq_resp = response.json()
                    text_output = groq_resp["choices"][0]["message"]["content"]
                    print('text output',text_output)

                    time.sleep(30)  # delay for free tier


                else:
                    return Response({"error": f"Unknown model: {model}"}, status=400)

                print('text output',text_output)
                # ---- Extract JSON ----
                def extract_json_from_text(text):
                    json_match = re.search(r"<json>(.*?)</json>", text, re.S)
                    if json_match:
                        return json_match.group(1).strip()
                    code_block_match = re.search(r"```(?:json)?\s*(\[\s*{.*?}\s*\])\s*```", text, re.S)
                    if code_block_match:
                        return code_block_match.group(1).strip()
                    return None

                json_str = extract_json_from_text(text_output)
                if not json_str:
                    print("No JSON block found, skipping batch")
                    continue

                try:
                    events = json.loads(json_str)
                    if isinstance(events, list):
                        all_events.extend(events)
                except json.JSONDecodeError:
                    print("Invalid JSON, skipping batch")

            # ---- Deduplicate & Sort ----
            def parse_date(event):
                try:
                    return event.get("date") if event.get("date") != "[Unknown]" else "9999-12-31"
                except:
                    return "9999-12-31"

            all_events = sorted(all_events, key=parse_date)
            structured_data = all_events

        else:
            try:
                structured_data = json.loads(legal_case.chronology)
            except json.JSONDecodeError:
                return Response({"error": "Stored chronology is invalid JSON"}, status=500)

        return Response({"chronology": structured_data})

