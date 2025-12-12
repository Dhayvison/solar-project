from django.contrib import admin

from .models import Panel, Inverter
from django import forms

class PanelAdminForm(forms.ModelForm):
    class Meta:
        model = Panel
        fields = '__all__'

class PanelAdmin(admin.ModelAdmin):
    form = PanelAdminForm
    list_display = ['id', 'brand', 'model', 'peak_power_w', 'cost', 'is_active']
    search_fields = ['brand', 'model']
    list_filter = ['is_active', 'brand']

class InverterAdminForm(forms.ModelForm):
    class Meta:
        model = Inverter
        fields = '__all__'

class InverterAdmin(admin.ModelAdmin):
    form = InverterAdminForm
    list_display = ['id', 'brand', 'model', 'power_rating_w', 'cost', 'is_active']
    search_fields = ['brand', 'model']
    list_filter = ['is_active', 'brand']

admin.site.register(Panel, PanelAdmin)
admin.site.register(Inverter, InverterAdmin)