# projects/views.py

from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.http import HttpResponse
from weasyprint import HTML, CSS
# Importe seu modelo Project
from .models import Project
from django.views.generic import DetailView
from django.contrib import messages
from django.shortcuts import redirect


class ProjectDetailView(DetailView):
    model = Project
    template_name = 'projects/proposal_pdf.html'
    context_object_name = 'project'

def generate_optimized_equipments(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    panel_list = project.generate_optimized_equipments()
    print(panel_list)
    # Replace the placeholder with:
    messages.success(request, f"Lista de equipamentos otimizados para o projeto {project.name}")
    return redirect('/admin/projects/project/')

def generate_proposal_pdf(request, project_id):
    """
    Gera a Proposta Técnica completa em formato PDF.
    """
    # 1. Obter o objeto Project
    project = get_object_or_404(Project, pk=project_id)
    
    # 2. Renderizar o template HTML
    html_string = render_to_string('projects/proposal_pdf.html', {'project': project})

    # 3. Criar o objeto HTML com WeasyPrint
    html = HTML(string=html_string, base_url=request.build_absolute_uri())
    
    # 4. Gerar o PDF
    pdf_file = html.write_pdf()

    # 5. Configurar a resposta HTTP
    response = HttpResponse(pdf_file, content_type='application/pdf')
    filename = f"Proposta_{project.name}_{project.client.name}.pdf"
    
    # Define o nome do arquivo para download
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    return response