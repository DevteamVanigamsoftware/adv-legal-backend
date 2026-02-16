from users.models import ExtendUser
from rest_framework import serializers

class ProfilePictureSerializer(serializers.ModelSerializer):
    # email = serializers.EmailField(read_only=True)  # Make email field read-only
    profile_picture = serializers.ImageField(allow_null=True, max_length=100, required=False)

    class Meta:
        model = ExtendUser
        fields = ("profile_picture",)