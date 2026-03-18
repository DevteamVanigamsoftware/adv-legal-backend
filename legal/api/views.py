import os
import zipfile
import shutil
import uuid
import json
import fitz
import nltk
from legal.models import LegalOffice
from rest_framework import serializers,status
from rest_framework.viewsets import ModelViewSet
from django.db import connection
from aavanam.settings import MEDIA_ROOT
from rest_framework.response import Response
from transformers import BartForConditionalGeneration, BartTokenizer, pipeline
from rest_framework.parsers import MultiPartParser, FormParser
from users.models import ExtendUser
from legal.models import UserLegalCases,LegalUserContractTypeMaster,LegalCases,LegalFile
from graphene.relay.node import Node

class LegalOfficeSerializer(serializers.ModelSerializer):
    class Meta:
        model=LegalOffice
        fields='__all__'

class LegalOfficeFileUpload(ModelViewSet):
    queryset=LegalOffice.objects.all()
    serializer_class = LegalOfficeSerializer
    parser_classes = (MultiPartParser, FormParser)
    
    def create(self, request, *args, **kwargs):
        # Check if the request contains a file
        file = request.data.get('file_path')
        print('file path ---->',file)
        id = request.data.get('assign_user')
        print("id", id)
        # _, raw_pk = Node.from_global_id(id)
        # print("Raw_pk", raw_pk)
        _, raw_pk = Node.from_global_id(id) if id else (None, None)  # Handle undefined id
        print("Raw_pk", raw_pk)
        if id:
            email_get = ExtendUser.objects.get(id=raw_pk)
            user_id = email_get.id
            print("user_id", user_id)
        else:
            user_id = None  # Set user_id to None when id is undefined
        # email_get = ExtendUser.objects.get(id=raw_pk)
        # user_id = email_get.id
        # print("user_id", user_id)
        print("file upload", request.data , file, file.name)
        
        if file:
            # Check if the file is a ZIP archive
            print('request data printing in file uploading',request.data)
            project_slug = request.data.get('project')
            print('request data printing in file uploading',project_slug)
            contract_type_slug = request.data.get('contract_type')
            user_contract_type_slug = request.data.get('user_contract_type')
            print('requested user',request.user)
            print("project slug", project_slug)
            current_tenant = connection.tenant
            schema_name = connection.schema_name
            print('current schema name ',current_tenant)
            print('schema name ',schema_name)
            project_instance = LegalCases.objects.get(project_name=project_slug)
            if not (contract_type_slug or "").strip():
                contract_type_instance = None
            else:
                # Otherwise, retrieve the UserContractTypeMaster instance
                contract_type_instance = LegalUserContractTypeMaster.objects.get(
                    contract_type_name=contract_type_slug
                )
            if not (user_contract_type_slug or "").strip():
                user_contract_type_instance = None
            else:
                # Otherwise, retrieve the UserContractTypeMaster instance
                user_contract_type_instance = LegalUserContractTypeMaster.objects.get(
                    contract_type_name=user_contract_type_slug
                )

            if file.name.endswith('.zip'):
                print("zip file upload process")
                try:
                    # Create a temporary directory to extract files
                    json_path =  str(schema_name) +'/' + project_slug + '/TBProcessed/'
                    print('requested user',request.user)
                    directory = os.path.join(MEDIA_ROOT, json_path)
                    print("ROOT PATH", directory)
                    os.makedirs(directory, exist_ok=True)

                    # Extract the ZIP file
                    with zipfile.ZipFile(file, 'r') as zip_ref:
                        # List the files in the ZIP archive
                        zip_members = zip_ref.namelist()

                        # Loop through the ZIP archive and extract each file to the target directory
                        for member in zip_members:
                            # Extract the file without the subdirectory structure
                            target_path = os.path.join(directory, os.path.basename(member))
                            counter = 1
                            while os.path.exists(target_path):
                                # If a file with the same name already exists, generate a unique identifier (UUID) and append it to the filename
                                unique_id = str(uuid.uuid4())[:8]  # Use the first 8 characters of the UUID
                                base_filename, file_extension = os.path.splitext(os.path.basename(member))
                                unique_filename = f"{base_filename}_{unique_id}{file_extension}"
                                target_path = os.path.join(directory, unique_filename)
                                counter += 1
                            with zip_ref.open(member) as source, open(target_path, 'wb') as target:
                                shutil.copyfileobj(source, target)

                            # Check if the extracted item is a file (not a directory)

                            # summerized_text=summarize_text(target_path)


                            if os.path.isfile(target_path):
                                relative_path = os.path.relpath(target_path, start=MEDIA_ROOT)
                                print("Relative file path:", relative_path, target_path, os.path.splitext(os.path.basename(target_path))[0])
                                project_file = LegalFile(
                                    project=project_instance,
                                    file_path=relative_path,
                                    file_name=os.path.splitext(os.path.basename(target_path))[0],
                                    file_status=request.data.get('file_status'),
                                    file_type=request.data.get('file_type'),
                                    viewer_path=request.data.get('viewer_path'),
                                    contract_type=contract_type_instance,
                                    user_contract_type=user_contract_type_instance,
                                    summarizationText='none'
                                )
                                print("projectfile", project_file)
                                project_file.save()
                                file_instance = LegalFile.objects.get(id=project_file.id)
                                print("file_instance", file_instance)
                                user_project, created = UserLegalCases.objects.get_or_create(
                                user_id=user_id,
                                project=project_instance,
                                file=file_instance
                                )
                                # user_project.file_id = project_file.id
                                if created:
                                    user_project.save()

                    # Clean up: Remove the temporary directory
                    # os.rmdir(temp_dir)

                    return Response({'detail': 'Files uploaded and extracted successfully.'}, status=status.HTTP_201_CREATED)

                except Exception as e:
                    return Response({'detail': 'Error while extracting and saving files.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            else:

                uploaded_file = request.FILES['file_path']
                uploaded_file_name = uploaded_file.name  # e.g., 'LLMextractionProcess (1).pdf'
                original_base, original_ext = os.path.splitext(uploaded_file_name)  # '.pdf'

                # Get user-provided name or fallback to original
                file_name_from_user = request.data.get('file_name') or original_base
                base_filename, user_ext = os.path.splitext(file_name_from_user)

                # If user-provided name lacks extension, add it from the uploaded file
                if not user_ext:
                    file_extension = original_ext
                else:
                    file_extension = user_ext  # Use what user provided, if any

                final_filename = f"{base_filename}{file_extension}"  # e.g., 'LLMextractionProcess (1).pdf'

                # Now handle directory + saving as usual
                json_path = f"{schema_name}/{project_slug}/TBProcessed/"
                directory = os.path.join(MEDIA_ROOT, json_path)
                os.makedirs(directory, exist_ok=True)

                target_path = os.path.join(directory, final_filename)

                # Avoid duplicate names
                while os.path.exists(target_path):
                    unique_id = str(uuid.uuid4())[:8]
                    final_filename = f"{base_filename}_{unique_id}{file_extension}"
                    target_path = os.path.join(directory, final_filename)

                # Save file
                with open(target_path, 'wb+') as destination:
                    shutil.copyfileobj(uploaded_file, destination)

                # Relative path for DB
                relative_path = os.path.relpath(target_path, start=MEDIA_ROOT)

                # summerized_text=summarize_text(target_path)
                # Save to ProjectFile model
                project_file = LegalFile(
                    project=project_instance,
                    file_path=relative_path,
                    file_name=os.path.splitext(final_filename)[0],  # without extension
                    file_status=request.data.get('file_status'),
                    file_type=request.data.get('file_type'),
                    viewer_path=request.data.get('viewer_path'),
                    contract_type=contract_type_instance,
                    user_contract_type=user_contract_type_instance,
                    summarizationText=""
                )
                project_file.save()
                file_instance = LegalFile.objects.get(id=project_file.id)
                print("file_instance", file_instance)

                user_project, created = UserLegalCases.objects.get_or_create(
                    user_id=user_id,
                    project=project_instance,
                    file=file_instance
                )
                # user_project.file_id = project_file.id
                if created:
                    user_project.save()
                
                return Response({'detail': 'PDF file uploaded successfully.'}, status=status.HTTP_201_CREATED)

        return Response({'detail': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)



def extract_text_from_pdf(file_path):
    """Extract text from a PDF file using PyMuPDF (fitz)."""
    try:
        text = ""
        with fitz.open(file_path) as doc:
            for page in doc:
                page_text = page.get_text()
                if page_text:
                    text += page_text + " "
        return text.strip()
    except Exception as e:
        raise Exception(f"Error extracting text from PDF: {str(e)}")

summarizer_model_name = "facebook/bart-large-cnn"
summarizer_tokenizer = BartTokenizer.from_pretrained(summarizer_model_name)
summarizer_model = BartForConditionalGeneration.from_pretrained(summarizer_model_name).to('cpu') 

def split_into_chunks(text,max_tokens=1000):
    sentences= nltk.sent_tokenize(text)
    chunks=[]
    current_chunk=""
    current_tokens=0

    for sentence in sentences:
        sentence_tokens = len(summarizer_tokenizer.encode(sentence,add_special_token = False))
        if current_tokens + sentence_tokens > max_tokens:
            chunks.append(current_chunk.strip())
            current_chunk = sentence
            current_tokens = sentence_tokens
        else:
            current_chunk += " " + sentence
            current_tokens += sentence_tokens

    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks

def summarize_chunk(chunk,section_type="general"):
    prompt = f"Summarize the following legal text focusing on {section_type}. Provide a concise summary: {chunk}"
    inputs = summarizer_tokenizer(prompt, max_length=1024, return_tensors="pt", truncation=True)
    summary_ids = summarizer_model.generate(
        inputs['input_ids'],
        max_length=150,
        min_length=40,
        length_penalty=2.0,
        num_beams=4,
        early_stopping=True
    )
    return summarizer_tokenizer.decode(summary_ids[0], skip_special_tokens=True)



def summarize_text(pdf_path,structure=None):
    text = extract_text_from_pdf(pdf_path)

    if structure is None:
        structure = ["Background", "Key Arguments", "Judgment"]

    chunks = split_into_chunks(text)
    summaries = []
    for i,chunk in enumerate(chunks):
        section = structure[min(i, len(structure)-1)]
        summary = summarize_chunk(chunk, section)
        summaries.append(f"**{section}**: {summary}")
    
    combined_summary = "\n\n".join(summaries)
    if len(summarizer_tokenizer.encode(combined_summary)) > 1000:
        combined_summary = summarize_chunk(combined_summary, "overall summary")

    print('document summary for legal office',combined_summary)
    return combined_summary

