from rest_framework import serializers
from setting.models import SiteSettings


class SiteSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteSettings
        fields = ("company_name", "company_logo")
