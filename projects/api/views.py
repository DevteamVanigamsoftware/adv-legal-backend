from rest_framework import viewsets
from projects.models import Projects
from .serializers import ProjectsSerializer

class ProjectsViewSet(viewsets.ModelViewSet):
    queryset = Projects.objects.all()
    serializer_class = ProjectsSerializer