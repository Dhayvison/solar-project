from django.contrib import admin
from .models import Project, ProjectAddress, InstallationArea, ProjectEquipment
from django import forms
from django.urls import reverse
from django.utils.html import format_html # Importe format_html
from .models import Project

class ProjectAddressForm(forms.ModelForm):
    class Meta:
        model = ProjectAddress
        fields = '__all__'
        widgets = {
            'zip_code': forms.TextInput(attrs={'data-mask': '00000-000'}),
        }

class ProjectAddressInline(admin.StackedInline):
    model = ProjectAddress
    form = ProjectAddressForm
    can_delete = False
    verbose_name = 'Endereço de Instalação (Localização)'

class InstallationAreaInline(admin.TabularInline):
    model = InstallationArea
    verbose_name_plural = 'Áreas de Instalação e Design'
    fields = ('name', 'width_m', 'length_m', 'tilt_angle', 'azimuth', 'system_loss_factor', 'shading_factor')

    def get_extra(self, request, obj=None, **kwargs):
        # Se obj tem uma chave primária (PK), estamos editando um objeto existente.
        if obj and obj.pk:
            return 0
        
        # Caso contrário, estamos criando um novo objeto
        return 1

class ProjectEquipmentInline(admin.TabularInline):
    model = ProjectEquipment
    extra = 1
    fields = ('panel', 'inverter', 'quantity')

    def get_extra(self, request, obj=None, **kwargs):
        # Se obj tem uma chave primária (PK), estamos editando um objeto existente.
        if obj and obj.pk:
            return 0
        
        # Caso contrário, estamos criando um novo objeto
        return 1


class ProjectAdminForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['name', 'client', 'monthly_consumption_kwh', 'connection_type']

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    form = ProjectAdminForm
    list_display = (
        'name', 
        'client', 
        'status',
        'monthly_consumption_kwh',
        'project_link'
    )
    # list_display_links = None
    list_filter = ('status', 'connection_type', 'created_at')
    search_fields = ('name', 'client__name', 'client__tax_id')
    
    fieldsets = (
        ('Informações Básicas e Responsável', {
            'fields': ('name', 'client'),
        }),
        ('Dados de Consumo e Elétricos', {
            'fields': ('monthly_consumption_kwh', 'connection_type'),
        }),
    )

    def save_model(self, request, obj, form, change):
        if not obj.pk: # Se o objeto está sendo criado (não é uma edição)
            obj.user = request.user # Define o usuário logado como responsável
        
        if not obj.status:
            obj.status = 'DRAFT' 

        super().save_model(request, obj, form, change)

    def project_link(self, obj):
        """
        Cria um link HTML para a visualização detalhada do projeto
        e adiciona um ícone de edição.
        """
        
        detail_url = reverse('project_detail', args=[obj.pk])
        
        print_url = reverse('project_proposal_pdf', args=[obj.pk])

        generate_equipaments_url = reverse('project_generate_optimized_equipments', args=[obj.pk])

        # Cria o HTML: Link do nome para a visualização + link de edição com ícone
        return format_html(
            '<a href="{}" title="Visualizar proposta">🗒️</a> <a href="{}" title="Gerar PDF">🖨️</a> <a href="{}" title="Gerar Equipamentos Otimizados">⚙️</a>',
            detail_url,
            print_url,
            generate_equipaments_url
        )

    project_link.short_description = 'Ações' # Rótulo da coluna
    project_link.admin_order_field = 'name' # Permite ordenar por nome, embora o campo seja customizado

    class Media:
        js = (
            '//cdnjs.cloudflare.com/ajax/libs/jquery.mask/1.14.16/jquery.mask.min.js',
            'projects/js/admin_masks.js',
            'projects/js/admin_cep_autocomplete.js',
            '//unpkg.com/leaflet@1.7.1/dist/leaflet.js',
            
            'projects/js/admin_map_selector.js',
        )
        css = {
            'all': [
                # NOVO: INTEGRAÇÃO COM MAPA LEAFLET
                # 6. CDN: Leaflet CSS
                '//unpkg.com/leaflet@1.7.1/dist/leaflet.css',
                # 7. CSS: Estilos personalizados
                'projects/css/admin_map_style.css', # <-- NOVO ARQUIVO DE ESTILO
            ]
        }
    
    inlines = [
        ProjectAddressInline,
        InstallationAreaInline,
        ProjectEquipmentInline,
    ]