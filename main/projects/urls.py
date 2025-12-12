# projects/urls.py

from django.urls import path
from . import views
from .views import ProjectDetailView

urlpatterns = [
    path('project/<int:project_id>/proposal/pdf/', views.generate_proposal_pdf, name='project_proposal_pdf'),
    path('project/<int:project_id>/equipments/generate/', views.generate_optimized_equipments, name='project_generate_optimized_equipments'),
    path('<int:pk>/', ProjectDetailView.as_view(), name='project_detail'),
]