"""aavanam URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf.urls.static import static
from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.decorators.csrf import csrf_exempt
from graphene_django.views import GraphQLView
from files import views
# from files import imgfromzuva, documentjson
from files.views import JSONFileView, JSONView
from projects.views import verify_email
from legal import views as legalViews
from legal.views import LegalJsonFileView,LegalJSONView,ChatBot,Chronology,FactualChronology




urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include("files.api.urls")),
    path('api/',include("repository.api.urls")),
    path('api/', include("users.api.urls")),
    path('api/',include('legal.api.urls')),
    path('api1/', include("projects.api.urls")),
    path('api/site/', include("setting.api.urls")),
    path('api/jsonfile/<foldername>/<filename>/', JSONFileView.as_view(), name='file_retrieve'),
    path('api/jsonfile/<foldername>/<filename>/<str:pk>/', JSONFileView.as_view(), name='delete_event'),
    path('api/jsonfilesort/<foldername>/<filename>/<value>/', views.sorting),
    path('api/zuvaprocess/<str:pk>/', views.import_fieldId),
    path('api/zuvaprocessall/<projectid>/', views.import_field),
    path('api/getfields/', legalViews.import_field_from_excel_file),
    # path('api/getfields/', views.get_zuva_fields),
    # path('api/imgtoparsejson/', views.get_image),
    # path('api/parsejson/', views.get_parse),
    # path('api/dataview/', views.dataview),
    # path('api/getimg/', imgfromzuva.getimages),
    # path('api/getdocument/', documentjson.document),
    path('api/filestatus/<str:pk>/', views.file_by_status),
    path('api/catalog/', JSONView.as_view(), name='file_save'),
    path('api/catalog/<str:pk>/', JSONView.as_view(), name='file_edit'),
    path('api/verifyemail/<email>/', verify_email),
    path('api/graphql/', csrf_exempt(GraphQLView.as_view(graphiql=True))),
    path('api/proxy-download/', views.proxy_file_download),
    path('api/legaljsonfile/<foldername>/<filename>/', LegalJsonFileView.as_view(), name='file_retrieve'),
    path('api/legalchat/<str:pk>/<str:model>',ChatBot.as_view(),name='legalchat'),
    path('api/chronology/<str:pk>/<str:model>',Chronology.as_view(),name='chronology'),
    path('api/factualchronology/<str:pk>/<str:model>',FactualChronology.as_view(),name='FactualChronology'),
    path('api/legalprocess/<str:pk>/',legalViews.import_fieldId),
    path('api/legalcatalog/', LegalJSONView.as_view(), name='file_save'),
]

if settings.DEBUG:
    urlpatterns +=static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
