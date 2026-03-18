from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import RepositoryFileMoveViewset, RepositoryFileUploadViewset,FileBaedSearch,NLPPhraseSearch

router = DefaultRouter()
router.register(r'repository',RepositoryFileUploadViewset,basename='repository')
urlpatterns =[
    path('', include(router.urls)),
    path('repository/project/file', RepositoryFileMoveViewset.as_view(), name='repository-move'),
    path('repository/semantic',NLPPhraseSearch.as_view(),name='semantic_search'),
    path('repository/filebasedsearch',FileBaedSearch.as_view(),name='filebasedsearch')
]