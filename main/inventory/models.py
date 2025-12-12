from django.db import models

class Panel(models.Model):
    model = models.CharField(max_length=100, unique=True, verbose_name="Modelo")
    brand = models.CharField(max_length=100, verbose_name="Marca")

    cost = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Custo Unitário (R$)")
    
    peak_power_w = models.IntegerField(verbose_name="Potência de Pico (Wp)") 
    voc = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Voltagem em Circuito Aberto (Voc)")
    isc = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Corrente de Curto-Circuito (Isc)")
    vmp = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Voltagem na Potência Máxima (Vmp)")
    imp = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Corrente na Potência Máxima (Imp)")
    
    width_mm = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Largura (mm)")
    height_mm = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Altura (mm)")
    
    is_active = models.BooleanField(default=True, verbose_name="Ativo")

    class Meta:
        verbose_name = "Módulo Fotovoltaico (Painel)"
        verbose_name_plural = "Módulos Fotovoltaicos (Painéis)"
        unique_together = ('brand', 'model')
        
    def __str__(self):
        return f"{self.brand} {self.model} ({self.peak_power_w} Wp)"
    
class Inverter(models.Model):
    model = models.CharField(max_length=100, unique=True, verbose_name="Modelo")
    brand = models.CharField(max_length=100, verbose_name="Marca")

    cost = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Custo Unitário (R$)")
    
    power_rating_w = models.IntegerField(verbose_name="Potência Nominal (W)")
    max_dc_voltage = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Tensão Máxima em Corrente Contínua (V)")
    mppt_voltage_min = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Tensão Mínima do MPPT (V)")
    mppt_voltage_max = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Tensão Máxima do MPPT (V)")
    max_input_current = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="Corrente Máxima de Entrada (A)")
    
    is_active = models.BooleanField(default=True, verbose_name="Ativo")

    class Meta:
        verbose_name = "Inversor"
        verbose_name_plural = "Inversores"
        unique_together = ('brand', 'model')
        
    def __str__(self):
        return f"{self.brand} {self.model} ({self.power_rating_w} W)"