from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import ProjectFileViewSet

router = DefaultRouter()
router.register(r'files', ProjectFileViewSet)

urlpatterns = [
    path('', include(router.urls)),
]