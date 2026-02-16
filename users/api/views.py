import os
from rest_framework import status
from rest_framework.response import Response
from users.models import ExtendUser
from graphene.relay.node import Node
from rest_framework.decorators import action
from .serializers import ProfilePictureSerializer
from rest_framework.viewsets import ModelViewSet
from django_tenants.utils import schema_context, connection
class ProfilePictureViewSet(ModelViewSet):
    queryset = ExtendUser.objects.all()
    serializer_class = ProfilePictureSerializer


    def update(self, request, *args, **kwargs):
        print("put id", kwargs, request, request.user)
        user_id = kwargs.get('pk')  # Get the user ID from the URL parameter
        print("user_id str", user_id)
        _, raw_pk = Node.from_global_id(user_id)
        print("user_id", raw_pk)
        schema_name=connection.schema_name
        print("profile schema_name",schema_name)
        try:
            user = ExtendUser.objects.get(pk=raw_pk)
            print("user", user,user.tenant)
            with schema_context(schema_name):

                serializer = ProfilePictureSerializer(user, data=request.data)
                if serializer.is_valid():
                    serializer.save()
                    return Response({'message': 'Profile picture updated successfully'}, status=status.HTTP_200_OK)
                else:
                    return Response({'message': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        except ExtendUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)


    @action(detail=True, methods=['DELETE'])
    def delete(self, request, pk=None):
        print("pk", pk)
        _, raw_pk = Node.from_global_id(pk)
        try:
            user = ExtendUser.objects.get(pk=raw_pk)
            print("user", user)
            path = user.profile_picture.path
            print("path", path)
            # directory = os.path.dirname(path)
            schema_name=connection.schema_name
            with schema_context(schema_name):

                if os.path.exists(path):
                    os.remove(path)
                user.profile_picture.delete()  # Delete the profile picture file
                user.save()
            
                return Response({'message': 'Profile picture deleted successfully'}, status=status.HTTP_200_OK)
        except ExtendUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
