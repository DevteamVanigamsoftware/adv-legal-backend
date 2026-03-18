from django.urls import include,path
from rest_framework.routers import DefaultRouter
from legal.api.views import LegalOfficeFileUpload
router=DefaultRouter()
router.register(r'legalOffice',LegalOfficeFileUpload,basename='legaloffice')

urlpatterns=[
    path('',include(router.urls))
]