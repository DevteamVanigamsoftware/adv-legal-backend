from setting.models import SiteSettings
from .serializers import SiteSettingSerializer
from rest_framework.viewsets import ModelViewSet
from rest_framework.response import Response

class SiteSettingViewSet(ModelViewSet):
    queryset = SiteSettings.objects.all()
    serializer_class = SiteSettingSerializer

    def create(self, request, *args, **kwargs):
        print("post data--->", request.data)
        existing_settings = SiteSettings.objects.first()
        if existing_settings:
            # Update the image/logo file
            existing_settings.company_name = request.data.get('company_name', existing_settings.company_name)
            existing_settings.company_logo = request.data.get('company_logo', existing_settings.company_logo)
            existing_settings.save()
        else:
            # Create a new site setting
            return super().create(request, *args, **kwargs)
        return Response({'message': 'Site settings updated successfully.'})

