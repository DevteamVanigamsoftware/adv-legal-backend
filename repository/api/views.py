import json
import os
import shutil
import uuid
import zipfile

from rest_framework.response import Response
from rest_framework import status
from rest_framework.viewsets import ModelViewSet
from django.db import connection
from aavanam.settings import MEDIA_ROOT
from repository.models import Repository
from rest_framework.views import APIView
from rest_framework import serializers
from repository.models import Repository
from transformers import pipeline 
import fitz
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
# from sentence_transformers import SentenceTransformer
import faiss
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
from elasticsearch import Elasticsearch
import json
import faiss
from rest_framework.views import APIView
from rest_framework.response import Response
# from sentence_transformers import SentenceTransformer
from projects.models import ProjectFile,Projects
# from .models import Repository  # Ensure Repository model is correctly imported
from django.contrib.postgres.search import SearchVector,SearchQuery,SearchRank
import numpy as np
from aavanam.settings import MODEL_PATH

class RepositoryFileUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Repository
        fields = '__all__'


class RepositoryFileUploadViewset(ModelViewSet):
    queryset = Repository.objects.all()  # Add this line to define the queryset
    serializer_class = RepositoryFileUploadSerializer  # You can use your own serializer here
    def create(self,request,*args,**kwargs):

        file = request.data.get('file_path')
        print('file_path',file)

        if file:
            schema_name= connection.schema_name
            print('current schema name from repository',schema_name)

            if file.name.endswith('.zip'):
                try:
                    json_path = 'repository/'+str(schema_name)+'/'
                    directory=os.path.join(MEDIA_ROOT,json_path)

                    print("ROOT PATH", directory)
                    os.makedirs(directory,exist_ok=True)

                    with zipfile.ZipFile(file,'r') as zip_ref:
                        zip_members = zip_ref.namelist()

                        for member in zip_members:

                            target_path = os.path.join(directory,os.path.basename(member))
                            counter =1

                            while os.path.exists(target_path):
                                unique_id = str(uuid.uuid4())[:8]
                                base_filename,file_extension = os.path.splitext(os.path.basename(member))
                                unique_filename = f"{base_filename}_{unique_id}{file_extension}"

                                target_path = os.path.join(directory,unique_filename)

                            with zip_ref.open(member) as source,open(target_path,'wb') as target:
                                shutil.copyfileobj(source,target)

                            if os.path.isfile(target_path):
                                relative_path = os.path.realpath(target_path,start=MEDIA_ROOT)

                                RepoFile = Repository(
                                    contract_name=os.path.splitext(os.path.basename(target_path))[0],
                                    file_path = relative_path
                                )

                                RepoFile.save()

                                print('successfully saved file',os.path.splitext(os.path.basename(target_path))[0])

                    return Response({'detail': 'Files uploaded and extracted successfully.'}, status=status.HTTP_201_CREATED)

                except Exception as e:
                    return Response({'detail': 'Error while extracting and saving files.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            else:
                uploaded_file = request.FILES['file_path']
                uploaded_file_name = uploaded_file.name
                original_base, original_ext = os.path.splitext(uploaded_file_name)
                file_name_from_user = request.data.get('file_name') or original_base
                base_filename, user_ext = os.path.splitext(file_name_from_user)

                if not user_ext:
                    file_extension = original_ext
                else:
                    file_extension = user_ext

                final_filename = f"{base_filename}{file_extension}"

                json_path = 'repository/'+str(schema_name)+'/'
                directory = os.path.join(MEDIA_ROOT, json_path)
                os.makedirs(directory, exist_ok=True)
                target_path = os.path.join(directory, final_filename)

                while os.path.exists(target_path):
                    unique_id = str(uuid.uuid4())[:8]
                    final_filename = f"{base_filename}_{unique_id}{file_extension}"
                    target_path = os.path.join(directory, final_filename)

                with open(target_path, 'wb+') as destination:
                    shutil.copyfileobj(uploaded_file, destination)

                trained_fields = [
                    {'Effective Date':["What is the effective date?.The output should be interms of date."]},
                    {"Document Name":["Highlight the parts (if any) of this contract related to \"Document Name\" that should be reviewed by a lawyer. Details: The name of the contract"]},
                    {"Parties":["Highlight the parts (if any) of this contract related to \"Parties\" that should be reviewed by a lawyer. Details: The two or more parties who signed the contract"]},
                    {"Termination Date":["Highlight the parts (if any) of this contract related to \"Expiration Date\" that should be reviewed by a lawyer. Details: On what date will the contract's initial term expire?"]},
                    {"Governing Law":["Highlight the parts (if any) of this contract related to \"Governing Law\" that should be reviewed by a lawyer. Details: Which state/country's law governs the interpretation of the contract?"]}

                ]

                extracted_data, extracted_data_json = llm_data_extraction(target_path,trained_fields)

                if extracted_data:
                    expirydate = extracted_data.get('Termination Date')
                    effective_date=extracted_data.get('Effective Date')
                    parties = extracted_data.get('Parties')
                    documentname = extracted_data.get('Document Name')

                relative_path = os.path.relpath(target_path, start=MEDIA_ROOT)

                RepoFile = Repository(
                    contract_name=os.path.splitext(final_filename)[0],
                    file_path = relative_path,
                    document_name=documentname,
                    Effective_date=effective_date,
                    Expirey_date=expirydate,
                    parties=parties,
                    clauses_text=extracted_data_json
                )

                RepoFile.save()

                indexed = indexDcouments(RepoFile)

                print('successfully indexed the values to elastic search',indexed)

                print('sucessfully saved the file in repository',os.path.splitext(final_filename)[0])

                return Response({'detail': 'PDF file uploaded successfully.'}, status=status.HTTP_201_CREATED)

        return Response({'detail': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)
    
def indexDcouments(document):
    es = Elasticsearch("http://localhost:9200")

    schema_name = connection.schema_name
    print('Schema name:', schema_name)

    index_name = f'contracts_{schema_name}'

    # Use the 'id' of the saved database record as the Elasticsearch id
    raw_clauses = document.clauses_text
    clauses = {}

    if isinstance(raw_clauses, str):
        try:
            clauses = json.loads(raw_clauses)
        except json.JSONDecodeError:
            print('not able to index')
    elif isinstance(raw_clauses, dict):
        clauses = raw_clauses
    else:
        pass
    response = es.index(
        index=index_name,
        id=document.id,  # Use document's database ID as the Elasticsearch ID
        document={
            "contract_name": document.contract_name,
            "file_path": document.file_path,
            "Effective_date": document.Effective_date,
            "Expirey_date": document.Expirey_date,
            "document_name": document.document_name,
            "parties": document.parties,
            "governing_law": clauses.get("Governing Law", ""),
            "clause_text": document.clauses_text
        }
    )

    return response


# class RepositoryFileMoveViewset(ModelViewSet):
#     queryset = Repository.objects.all()  # Add this line to define the queryset
#     serializer_class = RepositoryFileUploadSerializer  # You can use your own serializer here
#     def create(self,request,*args,**kwargs):
#         try:

#             file_path = request.POST.get('filePath')
#             file_name= request.POST.get('fileName')
#             file_extension = request.POST.get('fileType')
#             print('moving file path ',file_path,file_name)

#             schema_name = connection.schema_name

#             root_path = 'repository/'+schema_name +'/'

#             directory = os.path.join(MEDIA_ROOT,root_path)

#             final_filepath = f"{file_name}+{file_extension}"
#             final_destination=os.path.join(directory,final_filepath)
#             print('finale file path',final_filepath)
#             os.makedirs(directory,exist_ok=True)

#             with open(final_destination,'wb') as destination:
#                 shutil.copyfileobj(file_path,destination)
#                 print('successfully copi',destination)

#             trained_fields = [
#                         {'Effective Date':["What is the effective date?.The output should be interms of date."]},
#                         {"Document Name":["Highlight the parts (if any) of this contract related to \"Document Name\" that should be reviewed by a lawyer. Details: The name of the contract"]},
#                         {"Parties":["Highlight the parts (if any) of this contract related to \"Parties\" that should be reviewed by a lawyer. Details: The two or more parties who signed the contract"]},
#                         {"Termination Date":["Highlight the parts (if any) of this contract related to \"Expiration Date\" that should be reviewed by a lawyer. Details: On what date will the contract's initial term expire?"]},

#                     ]
#             extracted_data,extracted_data_json = llm_data_extraction(final_destination,trained_fields)

#             if extracted_data:
#                         expirydate = extracted_data.get('Termination Date')
#                         effective_date=extracted_data.get('Effective Date')
#                         parties = extracted_data.get('Parties')
#                         documentname = extracted_data.get('Document Name')


#             relative_path = os.path.relpath(final_destination, start=MEDIA_ROOT)

#             RepoFile = Repository(
#                         contract_name=file_name,
#                         file_path = relative_path,
#                         document_name=documentname,
#                         Effective_date=effective_date,
#                         Expirey_date=expirydate,
#                         parties=parties,
#                         clauses_text=extracted_data_json
#                     )
            
#             RepoFile.save()

#             print('successfully moved the file to repository file',file_name)

#             return Response({'detail': 'PDF file moved successfully.'}, status=status.HTTP_201_CREATED)
        
#         except:
#             return Response({'detail': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)
        
@method_decorator(csrf_exempt, name='dispatch')
class RepositoryFileMoveViewset(APIView):
    def post(self, request, *args, **kwargs):
        try:
            # Extract relevant data from the request body
            file_path = request.data.get('filePath')  # Get the file path from the request
            file_name = request.data.get('fileName')  # Get the file name
            file_extension = request.data.get('fileType')  # Get the file extension

            # Check if necessary fields are present
            if not file_path or not file_name or not file_extension:
                return Response({'detail': 'Missing required fields (filePath, fileName, or fileType).'}, status=status.HTTP_400_BAD_REQUEST)

            print('Attempting to move file from path:', file_path)

            # Get schema name (assuming multi-tenancy setup or similar)
            schema_name = connection.schema_name

            # Define the root directory and target path
            root_path = f'repository/{schema_name}/'
            directory = os.path.join(MEDIA_ROOT, root_path)

            # Construct final file path
            final_filepath = f"{file_name}+{file_extension}"
            final_destination = os.path.join(directory, final_filepath)

            # Create the directory if it doesn't exist
            os.makedirs(directory, exist_ok=True)

            # Full path to the file on the filesystem
            source_path = os.path.join(MEDIA_ROOT, file_path)

            # Check if the source file exists
            if not os.path.exists(source_path):
                return Response({'detail': f'File not found at {source_path}.'}, status=status.HTTP_404_NOT_FOUND)

            print('Source file exists at:', source_path)

            # Move or copy the file to the target location
            shutil.copy2(source_path, final_destination)  # `copy2` preserves metadata (timestamps)
            print('Successfully copied the file to:', final_destination)

            # Process the file (optional: e.g., extracting data from the file)
            trained_fields = [
                {'Effective Date': ["What is the effective date?.The output should be in terms of date."]},
                {"Document Name": ["Highlight the parts (if any) of this contract related to 'Document Name' that should be reviewed by a lawyer."]},
                {"Parties": ["Highlight the parts (if any) of this contract related to 'Parties' that should be reviewed by a lawyer."]},
                {"Termination Date": ["Highlight the parts (if any) of this contract related to 'Expiration Date' that should be reviewed by a lawyer."]},
            ]

            extracted_data, extracted_data_json = llm_data_extraction(final_destination, trained_fields)

            # Extract the necessary data
            if extracted_data:
                expirydate = extracted_data.get('Termination Date')
                effective_date = extracted_data.get('Effective Date')
                parties = extracted_data.get('Parties')
                documentname = extracted_data.get('Document Name')

            # Save the file metadata to the database
            relative_path = os.path.relpath(final_destination, start=MEDIA_ROOT)

            RepoFile = Repository(
                contract_name=file_name,
                file_path=relative_path,
                document_name=documentname,
                Effective_date=effective_date,
                Expirey_date=expirydate,
                parties=parties,
                clauses_text=extracted_data_json
            )

            RepoFile.save()

            print('File metadata saved successfully.')

            # Return a success response
            return Response({'detail': 'File moved and metadata saved successfully.'}, status=status.HTTP_201_CREATED)

        except Exception as e:
            # Log the exception and return a response
            print(f"Error: {e}")
            return Response({'detail': f'Error: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)


def llm_data_extraction(file_path,fields):
    data = extract_text_with_bbox(file_path)
    document_text = " ".join([item["text"] for item in data]).strip()

    pipe = pipeline(
    "question-answering",
    model=MODEL_PATH,
    tokenizer=MODEL_PATH,
    max_answer_length=2000
    )
    
    extracted_data = {}

    for field_dict in fields:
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
                        extracted_data[field] = response["answer"]
                    else:
                        extracted_data[field] = "No answer found"
    
    extracted_data_json = json.dumps(extracted_data)

    return extracted_data,extracted_data_json


def extract_text_with_bbox(pdf_path):
    """Extracts text from a PDF along with bounding box coordinates."""
    doc = fitz.open(pdf_path)
    extracted_data = []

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
            extracted_data.append({"text": text})
    
    return extracted_data


# Initialize model globally
# MODEL = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')

# class SchematicSearch(APIView):
#     def post(self, request, *args, **kwargs):
#         print('Requested data:', request.data)
#         # Use provided query or default to "the contracts that have aligned with 30DC"
#         searched_value = request.data.get('search_value')
#         search_type = request.data.get('search_type')
#         print('Semantic searched value:', searched_value)

#         extracted_database_values = Repository.objects.all()
#         retrieved_documents = []

#         # Similarity threshold (set high for debugging, adjust later)
#         SIMILARITY_THRESHOLD = 1.0

#         for obj in extracted_database_values:
#             print('Object:', obj, 'Contract name:', obj.contract_name)
#             json_text = obj.clauses_text
#             contractName = obj.contract_name or 'Unknown Contract'  # Handle null contract_name
#             parties=obj.parties
#             documentName=obj.document_name
#             EffectiveDate=obj.Effective_date
#             ExpiryDate=obj.Expirey_date
#             print('clauses_text:', json_text)

#             if json_text is None:
#                 print('clauses_text is None, skipping object')
#                 continue

#             value_data = []
#             value_indices = []  # To track keys for mapping
#             try:
#                 # Parse JSON string since clauses_text is stored as a string
#                 if isinstance(json_text, str):
#                     json_text = json.loads(json_text)
#                 else:
#                     print('clauses_text is not a string, it is:', type(json_text))
#                     continue

#                 # Extract all string values from the dictionary
#                 if isinstance(json_text, dict):
#                     for key, value in json_text.items():
#                         if isinstance(value, str) and value.strip():  # Only include non-empty strings
#                             print('Key:', key, 'Value:', value)
#                             value_data.append(value)
#                             value_indices.append(key)
#                 elif isinstance(json_text, list):
#                     for idx, field_dict in enumerate(json_text):
#                         if isinstance(field_dict, dict):
#                             for key, value in field_dict.items():
#                                 if isinstance(value, str) and value.strip():
#                                     print('Key:', key, 'Value:', value)
#                                     value_data.append(value)
#                                     value_indices.append(f"clause_{idx}_{key}")
#                 else:
#                     print('Parsed clauses_text is neither a dict nor a list, it is:', type(json_text))
#                     continue
#             except json.JSONDecodeError as e:
#                 print(f"Error parsing JSON: {e}")
#                 continue
#             except Exception as e:
#                 print(f"Unexpected error processing clauses_text: {e}")
#                 continue

#             if not value_data:
#                 print("No valid data to encode for this object")
#                 continue

#             try:
#                 # Encode the clause values
#                 print('Encoding values:', value_data)
#                 value_embeddings = MODEL.encode(value_data)
#                 dimension = value_embeddings.shape[1]

#                 # Create FAISS index
#                 index = faiss.IndexFlatL2(dimension)
#                 index.add(value_embeddings)

#                 # Encode the query
#                 query_embedding = MODEL.encode(searched_value)
#                 distances, indices = index.search(query_embedding.reshape(1, -1), 2)

#                 # Log distances for debugging
#                 print('FAISS distances:', distances[0], 'Indices:', indices[0])

#                 # Filter results based on similarity threshold
#                 for idx, distance in zip(indices[0], distances[0]):
#                     if distance < SIMILARITY_THRESHOLD:
#                         matched_content = value_data[idx]
#                         matched_key = value_indices[idx]
#                         retrieved_documents.append({
#                             'contractName': contractName,
#                             'parties':parties,
#                             'documentName':documentName,
#                             'EffectiveDate':EffectiveDate,
#                             'ExpireyDate':ExpiryDate,
#                             'matched_content': matched_content
#                         })
#                         print(f'Matched: contract_name={contractName}, content={matched_content}, distance={distance}')
#                     else:
#                         print(f'Skipped: distance={distance} exceeds threshold={SIMILARITY_THRESHOLD}')
#             except Exception as e:
#                 print(f"Error during embedding or search: {e}")
#                 continue

#         print('Final retrieved documents:', retrieved_documents)
#         return Response({"retrieved": retrieved_documents}, status=200)
    


# class SchematicSearch(APIView):
#     def post(self, request, *args, **kwargs):
#         print('Requested data:', request.data)
#         # Use provided query or default to "the contracts that have aligned with 30DC"
#         searched_value = request.data.get('search_value')
#         search_type = request.data.get('search_type')
#         print('Semantic searched value:', searched_value)

#         extracted_database_values = Repository.objects.select_related('project').all()
#         retrieved_documents = []
#         print('extracred database values',extracted_database_values)
#         # Similarity threshold (set high for debugging, adjust later)
#         SIMILARITY_THRESHOLD = 1.0

#         for obj in extracted_database_values:
#             print('Object:', obj, 'Contract name:', obj.contract_name,'project_id',obj.project)
#             json_text = obj.clauses_text
#             contractName = obj.contract_name or 'Unknown Contract'  # Handle null contract_name
#             parties=obj.parties
#             documentName=obj.document_name
#             EffectiveDate=obj.Effective_date
#             ExpiryDate=obj.Expirey_date
#             print('clauses_text:', json_text)

#             if obj.project:
#                 file = ProjectFile.objects.get(id=obj.project_id)
#                 print('file values from projects',file,file.file_path,file.viewer_path)
#             if json_text is None:
#                 print('clauses_text is None, skipping object')
#                 continue

#             value_data = []
#             value_indices = []  # To track keys for mapping
#             try:
#                 # Parse JSON string since clauses_text is stored as a string
#                 if isinstance(json_text, str):
#                     json_text = json.loads(json_text)
#                 else:
#                     print('clauses_text is not a string, it is:', type(json_text))
#                     continue

#                 # Extract all string values from the dictionary
#                 if isinstance(json_text, dict):
#                     for key, value in json_text.items():
#                         if isinstance(value, str) and value.strip():  # Only include non-empty strings
#                             print('Key:', key, 'Value:', value)
#                             value_data.append(value)
#                             value_indices.append(key)
#                 elif isinstance(json_text, list):
#                     for idx, field_dict in enumerate(json_text):
#                         if isinstance(field_dict, dict):
#                             for key, value in field_dict.items():
#                                 if isinstance(value, str) and value.strip():
#                                     print('Key:', key, 'Value:', value)
#                                     value_data.append(value)
#                                     value_indices.append(f"clause_{idx}_{key}")
#                 else:
#                     print('Parsed clauses_text is neither a dict nor a list, it is:', type(json_text))
#                     continue
#             except json.JSONDecodeError as e:
#                 print(f"Error parsing JSON: {e}")
#                 continue
#             except Exception as e:
#                 print(f"Unexpected error processing clauses_text: {e}")
#                 continue

#             if not value_data:
#                 print("No valid data to encode for this object")
#                 continue

#             try:
#                 # Encode the clause values
#                 print('Encoding values:', value_data)
#                 value_embeddings = MODEL.encode(value_data)
#                 dimension = value_embeddings.shape[1]

#                 # Create FAISS index
#                 index = faiss.IndexFlatL2(dimension)
#                 index.add(value_embeddings)

#                 # Encode the query
#                 query_embedding = MODEL.encode(searched_value)
#                 distances, indices = index.search(query_embedding.reshape(1, -1), 2)

#                 # Log distances for debugging
#                 print('FAISS distances:', distances[0], 'Indices:', indices[0])

#                 # Filter results based on similarity threshold
#                 for idx, distance in zip(indices[0], distances[0]):
#                     if distance < SIMILARITY_THRESHOLD:
#                         matched_content = value_data[idx]
#                         matched_key = value_indices[idx]
#                         retrieved_documents.append({
#                             'contractName': contractName,
#                             'parties':parties,
#                             'documentName':documentName,
#                             'EffectiveDate':EffectiveDate,
#                             'ExpireyDate':ExpiryDate,
#                             'matched_content': matched_content
#                         })
#                         print(f'Matched: contract_name={contractName}, content={matched_content}, distance={distance}')
#                     else:
#                         print(f'Skipped: distance={distance} exceeds threshold={SIMILARITY_THRESHOLD}')
#             except Exception as e:
#                 print(f"Error during embedding or search: {e}")
#                 continue

#         print('Final retrieved documents:', retrieved_documents)
#         return Response({"retrieved": retrieved_documents}, status=200)

# def load_json_file_safely(file_path):
#     encodings_to_try = ['utf-8', 'utf-16', 'iso-8859-1']
#     for encoding in encodings_to_try:
#         try:
#             with open(file_path, 'r', encoding=encoding) as f:
#                 return json.load(f)
#         except UnicodeDecodeError:
#             print(f"UnicodeDecodeError using encoding: {encoding}")
#         except json.JSONDecodeError:
#             print(f"JSONDecodeError using encoding: {encoding}")
#         except Exception as e:
#             print(f"Other error while using encoding {encoding}: {e}")
#     print(f"Failed to decode JSON file with known encodings: {file_path}")
#     return None

# def deduplicate_key_value_pairs(fields):
#     seen = set()
#     unique_fields = []

#     for field in fields:
#         key = field.get("key")
#         value = field.get("value")
#         identifier = (key, value)

#         if identifier not in seen:
#             seen.add(identifier)
#             unique_fields.append(field)

#     return unique_fields

# def extract_value_from_all_fields(all_fields, target_key):
#     for field in all_fields:
#         if field["key"] == target_key:
#             return field["value"]
#     return None

# class SchematicSearch(APIView):
#     def post(self, request, *args, **kwargs):
#         print('Requested data:', request.data)

#         searched_value = request.data.get('search_value', '').strip()
#         print('Searched value:', searched_value)

#         if not searched_value:
#             return Response({"error": "Search value is required."}, status=400)

#         retrieved_documents = []
#         SIMILARITY_THRESHOLD = 1.0

#         try:
#             extracted_database_values = Repository.objects.select_related('project').all()

#             for obj in extracted_database_values:
#                 if not obj.project:
#                     continue

#                 # Get the associated ProjectFile
#                 files = ProjectFile.objects.filter(project=obj.project)
#                 for file in files:
#                     if not file or not file.file_path:
#                         continue

#                     # Build JSON file path
#                     base_dir = os.path.dirname(file.file_path.path)
#                     base_filename = os.path.splitext(os.path.basename(file.file_path.path))[0]
#                     json_file_path = os.path.join(base_dir, 'json', f"{base_filename}.json")

#                     print(f"Processing file: {base_filename}, JSON path: {json_file_path}")

#                     if not os.path.exists(json_file_path):
#                         print(f"File not found: {json_file_path}")
#                         continue

#                     json_data = load_json_file_safely(json_file_path)
#                     if not json_data:
#                         continue 
#                     if not isinstance(json_data, list):
#                         print(f"Invalid JSON format (not a list): {json_file_path}")
#                         continue

#                     # Extract searchable text and metadata
#                     value_data = []
#                     metadata = []
#                     all_fields = []
#                     for item in json_data:
#                         content_text = item.get("content", {}).get("text", "").strip()
#                         if content_text:
#                             value_data.append(content_text)

#                             # Extract associated form metadata (optional)
#                             form_components = item.get("position", {}).get("form", {}).get("components", [])
#                             key_label_pairs = [{
#                                 "key": comp.get("key"),
#                                 "label": comp.get("label"),
#                                 "value": comp.get("defaultValue")
#                             } for comp in form_components if comp.get("defaultValue")]

#                             metadata.append({
#                                 "text": content_text,
#                                 "fields": key_label_pairs
#                             })
#                             seen_keys = set()
#                             unique_fields = []

#                             for comp in form_components:
#                                 key = comp.get("key")
#                                 value = comp.get("defaultValue")

#                                 if key and value and key not in seen_keys:
#                                     unique_fields.append({
#                                         "key": key,
#                                         "label": comp.get("label"),
#                                         "value": value
#                                     })
#                                     seen_keys.add(key)

#                             all_fields.extend(unique_fields)

#                     all_fields= deduplicate_key_value_pairs(all_fields)
#                     if not value_data:
#                         continue

#                     # FAISS embedding + search
#                     value_embeddings = MODEL.encode(value_data)
#                     dimension = value_embeddings.shape[1]
#                     index = faiss.IndexFlatL2(dimension)
#                     index.add(value_embeddings)

#                     query_embedding = MODEL.encode([searched_value])
#                     distances, indices = index.search(query_embedding, 3)

#                     print('FAISS distances:', distances[0])

#                     for idx, distance in zip(indices[0], distances[0]):
#                         if distance < SIMILARITY_THRESHOLD:
#                             matched_info = metadata[idx]
                            # matched_result = {
                            #     "fileName": file.file_name,
                            #     "document_title": extract_value_from_all_fields(all_fields, "document_title"),
                            #     "parties": extract_value_from_all_fields(all_fields, "parties"),
                            #     "effective_date":extract_value_from_all_fields(all_fields,"effective_date"),
                            #     "“maturity_date”/“termination_date”_definition":extract_value_from_all_fields(all_fields,"“maturity_date”/“termination_date”_definition"),
                            #     "matched_content": matched_info["text"],
                            #     "matched_fields": matched_info["fields"],
                            #     "match_score": float(distance),
                            #     "all_fields":all_fields
                            # }
                            # retrieved_documents.append(matched_result)
#                             break
#         except Exception as e:
#             print(f"Error during semantic search: {e}")
#             return Response({"error": "An error occurred during processing."}, status=500)

#         print('Final retrieved documents:', retrieved_documents)
#         return Response({"retrieved": retrieved_documents}, status=200)


class FileBaedSearch(APIView):
    def post(self,request,*args,**kwargs):
        search_value = request.data.get('search_value')
        extracted_database_values = Repository.objects.all()

        for obj in extracted_database_values:
            print('Object:', obj, 'Contract name:', obj.contract_name)
            json_text = obj.clauses_text
            contractName = obj.contract_name or 'Unknown Contract'  # Handle null contract_name
            parties=obj.parties
            documentName=obj.document_name
            EffectiveDate=obj.Effective_date
            ExpiryDate=obj.Expirey_date
            print('clauses_text:', json_text)

            if json_text is None:
                print('clauses_text is None, skipping object')
                continue

            value_data = []
            value_indices = []  # To track keys for mapping
            try:
                # Parse JSON string since clauses_text is stored as a string
                if isinstance(json_text, str):
                    json_text = json.loads(json_text)
                else:
                    print('clauses_text is not a string, it is:', type(json_text))
                    continue

                # Extract all string values from the dictionary
                if isinstance(json_text, dict):
                    for key, value in json_text.items():
                        if isinstance(value, str) and value.strip():  # Only include non-empty strings
                            print('Key:', key, 'Value:', value)
                            value_data.append(value)
                            value_indices.append(key)
                elif isinstance(json_text, list):
                    for idx, field_dict in enumerate(json_text):
                        if isinstance(field_dict, dict):
                            for key, value in field_dict.items():
                                if isinstance(value, str) and value.strip():
                                    print('Key:', key, 'Value:', value)
                                    value_data.append(value)
                                    value_indices.append(f"clause_{idx}_{key}")
                else:
                    print('Parsed clauses_text is neither a dict nor a list, it is:', type(json_text))
                    continue
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON: {e}")
                continue
            except Exception as e:
                print(f"Unexpected error processing clauses_text: {e}")
                continue

            if not value_data:
                print("No valid data to encode for this object")
                continue

        try:
            es = Elasticsearch("http://localhost:9200")  # or your actual ES host
            if not es.ping():
                return Response({"error": "Elasticsearch not available"}, status=500)
        except ConnectionError as e:
            return Response({"error": f"Connection to Elasticsearch failed: {str(e)}"}, status=500)

        # Search query to ES
        try:
            schema_name=connection.schema_name
            print('schema name from elasticsearch',schema_name)
            response = es.search(
                # index=f"contracts_{schema_name}",
                index=f"contracts",
                body={
                    "query": {
                        "multi_match": {
                            "query": search_value,
                            "fields": [
                                "contract_name",
                                "clause_text",
                                "document_name",
                                "parties",
                                "Effective_date",
                                "Expirey_date",
                                "governing_law"
                            ],
                            "fuzziness": "AUTO"
                        }
                    },
                    "highlight": {
                        "fields": {
                            "clause_text": {},
                            "document_name": {},
                            "parties": {},
                            "governing_law":{}
                        }
                    }
                }
            )
        except Exception as e:
            return Response({"error": f"Elasticsearch query failed: {str(e)}"}, status=500)

        results = []
        for hit in response["hits"]["hits"]:
            source = hit["_source"]
            if hit["_score"] <=1 and hit["_score"]>=0.7:            
                results.append({
                    "contractName": source.get("contract_name"),
                    "documentName": source.get("document_name"),
                    "parties": source.get("parties"),
                    "EffectiveDate": source.get("Effective_date"),
                    "ExpireyDate": source.get("Expirey_date"),
                    "file_path": source.get("file_path"),
                    "score": hit["_score"],
                    "highlight": hit.get("highlight", {})
                })
        print('results',results)

        return Response({"results": results})
    

# class NLPPhraseSearch(APIView):
#     def post(self, request, *args, **kwargs):
#         query = request.data.get('search_value', '').strip()
#         vector = SearchVector('file_name') + SearchVector('document_type') + SearchVector('clauses_text')
#         search_query = SearchQuery(query)

#         # Perform the full-text search and annotate the results with rank
#         results = ProjectFile.objects.filter(
#             project__repository_active=True  # Ensuring only files with an active repository are included
#         ).annotate(
#             rank=SearchRank(vector, search_query)
#         ).filter(rank__gte=0.1).order_by('-rank')

#         # Prepare a list to store the matched documents
#         retrieved_documents = []

#         # Iterate over the results (QuerySet)
#         for file in results:
#             clauses_text = file.clauses_text  # This is a list of dictionaries or None

#             # Check if clauses_text is None or an empty list before processing
#             if clauses_text is None:
#                 clauses_text = []  # Set it to an empty list if it's None

#             # Extract specific values from clauses_text (loop through list and extract by key)
#             document_title = self.extract_value_from_clauses(clauses_text, "Document Title")
#             parties = self.extract_value_from_clauses(clauses_text, "Parties")
#             effective_date = self.extract_value_from_clauses(clauses_text, "Effective Date")
#             maturity_date_termination = self.extract_value_from_clauses(clauses_text, "“Maturity Date”/“Termination Date” Definition")
            
#             # Build the matched result
#             matched_result = {
#                 "fileName": file.file_name,
#                 "document_title": document_title,
#                 "parties": parties,
#                 "effective_date": effective_date,
#                 "“maturity_date”/“termination_date”_definition": maturity_date_termination,
#                 "matched_content": clauses_text,  # Full clauses_text or just part of it
#                 "all_fields": clauses_text  # You can choose to return the full clauses text if needed
#             }

#             # Append the result to the list
#             retrieved_documents.append(matched_result)
        
#         print('retrived documents',retrieved_documents)
#         # Return the results wrapped in a Response (you can use Response if you need an API Response)
#         return Response(retrieved_documents)

#     def extract_value_from_clauses(self, clauses_text, field_name):
#         """
#         This function searches the list of dictionaries `clauses_text` for a specific key (field_name).
#         If found, it returns the corresponding value. If not found, it returns an empty string.
#         """
#         for clause in clauses_text:
#             if field_name in clause:
#                 return clause[field_name]
#         return ""  # Return an empty string if the field is not found

from files.views import generate_embeddings


from django.db.models import Func, F, FloatField, Value
# from pgvector.vector import Vector
from pgvector.django import VectorField
from django.db.models.functions import Cast
from django.db.models.expressions import RawSQL
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# class NLPPhraseSearch(APIView):
#     def post(self, request, *args, **kwargs):
#         query = request.data.get('search_value', '').strip()
#         if not query:
#             return Response({"error": "Empty search query"}, status=400)

#         # Generate embedding for the query
#         query_embedding = generate_embeddings([query])[0]
#         query_vector = np.array(query_embedding).reshape(1, -1)

#         # Load all clause embeddings from the current tenant schema
#         files = ProjectFile.objects.exclude(clause_embeddings__isnull=True)

#         embeddings_matrix = []
#         file_refs = []

#         for file in files:
#             emb = np.array(file.clause_embeddings)
#             if emb.shape == (768,):
#                 embeddings_matrix.append(emb)
#                 file_refs.append(file)

#         if not embeddings_matrix:
#             return Response({"error": "No embeddings found in this tenant"}, status=404)

#         matrix = np.vstack(embeddings_matrix)
#         similarities = cosine_similarity(query_vector, matrix)[0]

#         # Sort by similarity (highest first)
#         similarity_threshold = 0.6  # Tune this as needed
#         ranked_files = [
#             (file, score) for file, score in sorted(
#                 zip(file_refs, similarities), key=lambda x: -x[1]
#             )
#             if score >= similarity_threshold
#         ][:20]

#         retrieved_documents = []
#         for file, score in ranked_files:
#             clauses_text = file.clauses_text or []

#             matched_result = {
#                 "fileName": file.file_name,
#                 "document_title": self.extract_value_from_clauses(clauses_text, "Document Title"),
#                 "parties": self.extract_value_from_clauses(clauses_text, "Parties"),
#                 "effective_date": self.extract_value_from_clauses(clauses_text, "Effective Date"),
#                 "maturity_date_termination": self.extract_value_from_clauses(clauses_text, "“Maturity Date”/“Termination Date” Definition"),
#                 "matched_content": clauses_text,
#                 "similarity_score": score,
#             }
#             retrieved_documents.append(matched_result)

#         print('retrieved documents',retrieved_documents)
#         return Response(retrieved_documents)

#     def extract_value_from_clauses(self, clauses_text, field_name):
#         for clause in clauses_text:
#             if field_name in clause:
#                 return clause[field_name]
#         return ""

# class NLPPhraseSearch(APIView):
#     def post(self, request, *args, **kwargs):
#         query = request.data.get('search_value', '').strip()
#         if not query:
#             return Response({"error": "Empty search query"}, status=400)

#         # Step 1: Get query embedding
#         query_embedding = generate_embeddings(query).reshape(1, -1)

#         # Step 2: Get all ProjectFiles with clause_embeddings
#         files = ProjectFile.objects.filter(project__repository_active=True).exclude(embeddings_json__isnull=True)
#         if not files.exists():
#             return Response({"error": "No documents found with embeddings."}, status=404)

#         results = []

#         # Step 3: Compute similarity per clause
#         for file in files:
#             best_match = None
#             best_score = 0.0

#             for clause in file.embeddings_json:
#                 if not clause.get("embedding"): continue

#                 emb = np.array(clause["embedding"]).reshape(1, -1)
#                 score = cosine_similarity(query_embedding, emb)[0][0]

#                 if score > best_score:
#                     best_score = score
#                     best_match = clause

#             if best_score >= 0.6 and best_match:
#                 results.append({
#                     "fileName": file.file_name,
#                     "document_title": self.extract_value_from_clauses(file.clauses_text, "Document Title"),
#                     "parties": self.extract_value_from_clauses(file.clauses_text, "Parties"),
#                     "effective_date": self.extract_value_from_clauses(file.clauses_text, "Effective Date"),
#                     "maturity_date_termination": self.extract_value_from_clauses(file.clauses_text, "“Maturity Date”/“Termination Date” Definition"),
#                     "matched_field": best_match["field"],
#                     "matched_text": best_match["text"],
#                     "similarity_score": round(float(best_score), 4),
#                 })

#         # Step 4: Sort and Return Top-K
#         results = sorted(results, key=lambda x: -x["similarity_score"])[:20]
#         print('results',results)
#         return Response(results)

#     def extract_value_from_clauses(self, clauses_text, field_name):
#         for clause in clauses_text:
#             if field_name in clause:
#                 return clause[field_name]
#         return ""


import faiss
from sklearn.preprocessing import normalize

class NLPPhraseSearch(APIView):
    def post(self, request, *args, **kwargs):
        query = request.data.get('search_value', '').strip()
        if not query:
            return Response({"error": "Empty search query"}, status=400)

        # Step 1: Check if query is in the format 'field: value'
        field, value = self.extract_field_value(query)

        if field and value:
            # Field-specific search: Search only in the specified field for the value
            return self.perform_field_specific_search(field, value)

        # Step 2: Otherwise, proceed with general semantic search (without field-specific matching)
        return self.perform_general_search(query)

    def extract_field_value(self, query):
        """
        Checks if the query is in the form 'field: value' and returns field and value.
        Example: 'parties :30DC' -> ('parties', '30DC')
        """
        # Split query by ':'
        if ":" in query:
            parts = query.split(":", 1)
            field = parts[0].strip().lower()
            value = parts[1].strip().lower()
            return field, value
        return None, None
        

    def perform_field_specific_search(self, field, value):
        """
        Performs a search within a specific field for a given value.
        """
        files = ProjectFile.objects.filter(project__repository_active=True).exclude(embeddings_json__isnull=True)
        if not files.exists():
            return Response({"error": "No documents found with embeddings."}, status=404)

        results = []
        unique_results = {}

        # Check if we're searching for a specific field, e.g., "parties"
        for file in files:
            # Look through each clause in the file
            for clause in file.embeddings_json:
                if field in clause.get("field", "").lower():
                    # Direct string match for the value in the given field
                    if value in str(clause.get("text", "")).lower():
                        similarity_score = self.calculate_similarity_score(clause, value)
                        if similarity_score > 0.7:  # You can adjust the threshold
                            results.append(self.format_result(file, clause, similarity_score))

        return Response(results)

    def perform_general_search(self, query):
        """
        Perform a general semantic search if no field: value format is found.
        """
        query_embedding = generate_embeddings(query).reshape(1, -1).astype("float32")
        query_embedding = normalize(query_embedding)

        # Fetch all files with embeddings
        files = ProjectFile.objects.filter(project__repository_active=True).exclude(embeddings_json__isnull=True)
        if not files.exists():
            return Response({"error": "No documents found with embeddings."}, status=404)

        embedding_matrix = []
        reference_map = []

        for file in files:
            for clause in file.embeddings_json:
                emb = clause.get("embedding")
                if emb and len(emb) == 768:
                    embedding_matrix.append(np.array(emb, dtype="float32"))
                    reference_map.append({
                        "file": file,
                        "clause": clause
                    })

        if not embedding_matrix:
            return Response({"error": "No valid clause embeddings found."}, status=404)

        # Normalize embeddings and create FAISS index
        matrix = normalize(np.vstack(embedding_matrix)).astype("float32")
        index = faiss.IndexFlatIP(768)
        index.add(matrix)

        # Search the query
        D, I = index.search(query_embedding, k=20)

        results = []
        unique_results = {}
        for score, idx in zip(D[0], I[0]):
            if score < 0.7:
                continue

            ref = reference_map[idx]
            file_id = ref["file"].id

            if file_id not in unique_results or unique_results[file_id]["similarity_score"] < score:
                unique_results[file_id] = self.format_result(ref["file"], ref["clause"], score)

        return Response(sorted(unique_results.values(), key=lambda x: -x["similarity_score"])[:20])

    def calculate_similarity_score(self, clause, value):
        """
        Calculate the similarity score for the field-value match (field-specific search).
        """
        # You can use a basic string match or compare the embeddings to calculate similarity
        text = str(clause.get("text", ""))
        # Simple match for the value in the text (you can make it more sophisticated)
        if value in text.lower():
            return 1.0  # Full match
        return 0.0

    def format_result(self, file, clause, score):
        """
        Format the result for the response.
        """
        return {
            "fileName": file.file_name,
            "document_title": self.extract_value_from_clauses(file.clauses_text, "Document Title"),
            "parties": self.extract_value_from_clauses(file.clauses_text, "Parties"),
            "effective_date": self.extract_value_from_clauses(file.clauses_text, "Effective Date"),
            "maturity_date_termination": self.extract_value_from_clauses(file.clauses_text, "Maturity Date/Termination Date"),
            "matched_field": clause.get("field", ""),
            "matched_text": clause.get("text", ""),
            "similarity_score": round(float(score), 4),
        }

    def extract_value_from_clauses(self, clauses_text, field_name):
        """
        Extract specific field values from the clauses text.
        """
        for clause in clauses_text or []:
            if field_name in clause:
                return clause[field_name]
        return ""
