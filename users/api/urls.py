from .views import ProfilePictureViewSet
from django.urls import path

urlpatterns = [
    # path('', include(router.urls)),
    path('profile/<str:pk>/update/', ProfilePictureViewSet.as_view({'put': 'update'}), name='profile-update'),
    path('profile/<str:pk>/remove/', ProfilePictureViewSet.as_view({'delete': 'delete'}), name='profile-delete'),
]
