from django import forms
from django.contrib import admin
from .models import Client
from projects.models import Project

class ProjectInline(admin.TabularInline):
    model = Project
    extra = 0
    fields = ('name', 'status', 'connection_type', 'monthly_consumption_kwh')
    readonly_fields = ('name', 'connection_type', 'monthly_consumption_kwh')
    can_delete = False
    verbose_name_plural = 'Projetos do Cliente'
    show_change_link = True

class ClientAdminForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = '__all__'
        widgets = {
            'tax_id': forms.TextInput(attrs={'class': 'dynamic-tax-id-mask'}),
            'phone': forms.TextInput(attrs={'data-mask': '(00) 00000-0000'}),
        }

class ClientAdmin(admin.ModelAdmin):
    form = ClientAdminForm
    list_display = ('name', 'phone', 'created_at' )
    search_fields = ('name', 'tax_id', 'email')
    list_filter = ['created_at']
    fieldsets = (
        ('Dados pessoais', {
            'fields': ('name', 'tax_id'),
        }),
        ('Contato', {
            'fields': ('phone', 'email'),
        }),
    )

    class Media:
        js = (
            # 1. Carrega a biblioteca de máscara via CDN
            '//cdnjs.cloudflare.com/ajax/libs/jquery.mask/1.14.16/jquery.mask.min.js',
            # 2. Carrega nosso arquivo de inicialização (que você criará)
            'clients/js/admin_masks.js', 
            'clients/js/admin_dynamic_masks.js', 
        )

admin.site.register(Client, ClientAdmin)
