import shutil
import uuid
from users.models import ExtendUser
from files.models import ProjectFile, UserContractTypeMaster
from projects.models import Projects, UserProject
from .serializers import ProjectFileSerializer
from rest_framework.viewsets import ModelViewSet
import os
import zipfile
from django.core.files import File
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from aavanam.settings import MEDIA_ROOT
from graphene.relay.node import Node
from django.db import connection

class ProjectFileViewSet(ModelViewSet):
    queryset = ProjectFile.objects.all()
    serializer_class = ProjectFileSerializer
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
            project_slug = request.data.get('project')
            contract_type_slug = request.data.get('contract_type')
            user_contract_type_slug = request.data.get('user_contract_type')
            print('requested user',request.user)
            print("project slug", project_slug)
            current_tenant = connection.tenant
            schema_name = connection.schema_name
            print('current schema name ',current_tenant)
            print('schema name ',schema_name)
            project_instance = Projects.objects.get(project_name=project_slug)
            if not (contract_type_slug or "").strip():
                contract_type_instance = None
            else:
                # Otherwise, retrieve the UserContractTypeMaster instance
                contract_type_instance = UserContractTypeMaster.objects.get(
                    contract_type_name=contract_type_slug
                )
            if not (user_contract_type_slug or "").strip():
                user_contract_type_instance = None
            else:
                # Otherwise, retrieve the UserContractTypeMaster instance
                user_contract_type_instance = UserContractTypeMaster.objects.get(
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
                            if os.path.isfile(target_path):
                                relative_path = os.path.relpath(target_path, start=MEDIA_ROOT)
                                print("Relative file path:", relative_path, target_path, os.path.splitext(os.path.basename(target_path))[0])
                                project_file = ProjectFile(
                                    project=project_instance,
                                    file_path=relative_path,
                                    file_name=os.path.splitext(os.path.basename(target_path))[0],
                                    file_status=request.data.get('file_status'),
                                    file_type=request.data.get('file_type'),
                                    viewer_path=request.data.get('viewer_path'),
                                    contract_type=contract_type_instance,
                                    user_contract_type=user_contract_type_instance,
                                )
                                print("projectfile", project_file)
                                project_file.save()
                                file_instance = ProjectFile.objects.get(id=project_file.id)
                                print("file_instance", file_instance)
                                user_project, created = UserProject.objects.get_or_create(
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
                # Handle the case where a single PDF file is uploaded
                # project_file = ProjectFile(
                #     project=project_instance,
                #     file_path=file,
                #     file_name=request.data.get('file_name'),
                #     file_status=request.data.get('file_status'),
                #     file_type=request.data.get('file_type'),
                #     viewer_path=request.data.get('viewer_path'),
                #     contract_type=contract_type_instance,
                #     user_contract_type=user_contract_type_instance,
                # )
                # project_file.save()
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

                # Save to ProjectFile model
                project_file = ProjectFile(
                    project=project_instance,
                    file_path=relative_path,
                    file_name=os.path.splitext(final_filename)[0],  # without extension
                    file_status=request.data.get('file_status'),
                    file_type=request.data.get('file_type'),
                    viewer_path=request.data.get('viewer_path'),
                    contract_type=contract_type_instance,
                    user_contract_type=user_contract_type_instance,
                )
                project_file.save()
                file_instance = ProjectFile.objects.get(id=project_file.id)
                print("file_instance", file_instance)

                user_project, created = UserProject.objects.get_or_create(
                    user_id=user_id,
                    project=project_instance,
                    file=file_instance
                )
                # user_project.file_id = project_file.id
                if created:
                    user_project.save()
                
                return Response({'detail': 'PDF file uploaded successfully.'}, status=status.HTTP_201_CREATED)

        return Response({'detail': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)