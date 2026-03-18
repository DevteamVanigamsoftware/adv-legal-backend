from rest_framework import serializers
from files.models import ProjectFile, UserContractTypeMaster
from projects.models import Projects


class ProjectFileSerializer(serializers.ModelSerializer):
    # project = serializers.PrimaryKeyRelatedField(many=True, queryset=Projects.objects.all())
    project = serializers.SlugRelatedField(
    slug_field='project_name',
    queryset=Projects.objects.all()
    )
    contract_type = serializers.SlugRelatedField(
    slug_field='contract_type_name',
    queryset=UserContractTypeMaster.objects.all(),
    required=False
    )
    user_contract_type = serializers.SlugRelatedField(
    slug_field='contract_type_name',
    queryset=UserContractTypeMaster.objects.all(),
    required=False
    )
    class Meta:
        model = ProjectFile
        fields = ("project", "file_path", "file_status", "file_name", "file_type", "viewer_path", "contract_type", "user_contract_type")
