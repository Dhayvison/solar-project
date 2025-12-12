from decimal import Decimal
from django.db import models
from math import ceil
from clients.models import Client
from inventory.models import Panel, Inverter
from django.contrib import admin
from django.conf import settings
from .utils import calculate_min_peak_power, calculate_monthly_production_kwh_per_area, get_h_sol_from_nasa_nsrdb, calculate_average_daily_consumption, generate_optimized_panel_list

class Project(models.Model):
    STATUS_CHOICES = (
        ('DRAFT', 'Rascunho'),
        ('PENDING', 'Em Análise'),
        ('APPROVED', 'Aprovado'),
        ('REJECTED', 'Rejeitado'),
        ('IN_PROGRESS', 'Em Progresso'),
        ('COMPLETED', 'Concluído'),
    )

    CONNECTION_CHOICES = (
        ('MONO', 'Monofásico (F+N+T)'),
        ('BI', 'Bifásico (F+F+T)'),
        ('TRI', 'Trifásico (F+F+F+T)'),
    )
    
    name = models.CharField(max_length=255, verbose_name="Nome do Projeto")
    client = models.ForeignKey(Client, on_delete=models.CASCADE, verbose_name="Cliente")
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, verbose_name="Responsável")

    monthly_consumption_kwh = models.IntegerField(
        null=True, 
        blank=True, 
        verbose_name="Consumo Médio Mensal (kWh/mês)",
        help_text="Média do consumo dos últimos 12 meses."
    )
    
    status = models.CharField(max_length=11, choices=STATUS_CHOICES, default='DRAFT')

    start_date = models.DateField(null=True, blank=True, verbose_name="Data de Início")
    end_date = models.DateField(null=True, blank=True, verbose_name="Data de Término")

    connection_type = models.CharField(
        max_length=4, 
        choices=CONNECTION_CHOICES, 
        default='MONO',
        verbose_name="Tipo de Ligação Elétrica"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Projeto"
        verbose_name_plural = "Projetos"
        
    def __str__(self):
        return f"{self.name} ({self.client.name})"

    @admin.display(description='Potência Pico Mínima (kWp)')
    def calculated_peak_power_kwp(self):
        address = self.projectaddress 
        latitude = address.latitude
        longitude = address.longitude
        first_area = self.installationarea_set.first()
        pr_for_kwp_calc = first_area.system_loss_factor if first_area and first_area.system_loss_factor else Decimal('0.80')

        if self.monthly_consumption_kwh and latitude and longitude:
            return calculate_min_peak_power(
                consumption_kwh=self.monthly_consumption_kwh,
                latitude=latitude,
                longitude=longitude,
                performance_ratio=pr_for_kwp_calc 
            )
        else:
            return None
    
    def calculated_average_daily_consumption(self):
        if self.monthly_consumption_kwh:
            return calculate_average_daily_consumption(self.monthly_consumption_kwh)
        return None

    def calculated_monthly_production_kwh(self):
        address = self.projectaddress 
        latitude = address.latitude
        longitude = address.longitude
        first_area = self.installationarea_set.first()

        # Agregação da Potência Instalada total REAL (Wp) do ProjectEquipment
        total_installed_power_wp = Decimal(0)
        equipment_items = self.projectequipment_set.filter(panel__isnull=False)
        
        for item in equipment_items:
            if item.panel and item.quantity:
                total_installed_power_wp += Decimal(item.panel.peak_power_w) * Decimal(item.quantity)

        if total_installed_power_wp > 0 and latitude and longitude and first_area:
            production_per_area = calculate_monthly_production_kwh_per_area(
                installed_power_wp=total_installed_power_wp,
                latitude=latitude,
                longitude=longitude,
                system_loss_factor=first_area.system_loss_factor,
                tilt_angle=first_area.tilt_angle,
                azimuth=first_area.azimuth,
                shading_factor=first_area.shading_factor,
            )
            return production_per_area
        else:
            return None
    
    @admin.display(boolean=True, description='Consumo Atendido?')
    def calculated_consumption_is_met(self):
        consumption = self.monthly_consumption_kwh
        production = self.calculated_monthly_production_kwh()
        
        if consumption and production:
            return (production >= Decimal(str(consumption)))
        else:
            return False
    
    def calculated_total_available_area_sqm(self):
        total_area = Decimal(0)
        for area in self.installationarea_set.all():
            if area.width_m and area.length_m:
                total_area += Decimal(area.width_m) * Decimal(area.length_m)
        return total_area

    def calculated_cost_equipments(self):
        total_cost = Decimal(0)
        for item in self.projectequipment_set.all():
            if item.panel and item.quantity:
                total_cost += Decimal(item.panel.cost) * Decimal(item.quantity)
            if item.inverter and item.quantity:
                total_cost += Decimal(item.inverter.cost) * Decimal(item.quantity)
        return total_cost

    def calculated_cost_per_installed_kwp(self):
        cost_per_kwp = Decimal(getattr(settings, 'COST_PER_INSTALLED_KWP', 5000))
        return cost_per_kwp * Decimal(str(self.calculated_peak_power_kwp() or 1))

    def calculated_total_system_cost(self):
        total_cost = self.calculated_cost_per_installed_kwp()
        FIXED_PROJECT_COST = Decimal(getattr(settings, 'FIXED_PROJECT_COST', 1500))
        return total_cost + FIXED_PROJECT_COST
    
    def calculated_generation_economy_per_month(self):
        VALUE_KWH = Decimal(getattr(settings, 'VALUE_KWH', 0.90))
        production = self.calculated_monthly_production_kwh()
        if production:
            return production * VALUE_KWH
        return None

    def calculated_generation_economy_per_year(self):
        monthly_economy = self.calculated_generation_economy_per_month()
        if monthly_economy:
            return monthly_economy * Decimal(12)
        return None

    def calculated_payback_years(self):
        total_system_cost = self.calculated_total_system_cost()
        production = self.calculated_monthly_production_kwh()
        
        if production and production > 0:
            economia_anual_reais = self.calculated_generation_economy_per_year()
            
            if economia_anual_reais > 0:
                payback_years = total_system_cost / economia_anual_reais
                return payback_years.quantize(Decimal('0.01'))
            else:
                return None
        else:
            return None

    def calculated_required_area_sqm(self):
        equipment_items = self.projectequipment_set.filter(panel__isnull=False)
        panel_model = equipment_items.first().panel if equipment_items else None # Usa o primeiro painel para dimensões

        if self.calculated_peak_power_kwp() and panel_model:
            # Assumimos que o cálculo de Módulos é baseado no kWp mínimo e não na quantidade real instalada.
            module_power_wp = panel_model.peak_power_w
            
            if module_power_wp and module_power_wp > 0:
                # Módulos Necessários (Baseado no kWp Mínimo)
                required_wp = Decimal(str(self.calculated_peak_power_kwp())) * Decimal(1000)
                module_count = ceil(float(required_wp) / module_power_wp)

                # Cálculo da Área Necessária (m²)
                panel_width_m = panel_model.width_mm / Decimal(1000)
                panel_height_m = panel_model.height_mm / Decimal(1000)
                module_area_sqm = panel_width_m * panel_height_m
                area_bruta = module_area_sqm * module_count
                
                FACTOR_ESPACAMENTO = Decimal('1.15') 
                required_area = area_bruta * FACTOR_ESPACAMENTO
                
                return required_area.quantize(Decimal('0.01'))
        return None
    
    def generate_optimized_equipments(self):
        REQUIRED_POWER_KWp = float(self.calculated_peak_power_kwp() or 0)
        AVAILABLE_AREA_SQM = float(self.calculated_total_available_area_sqm())
        panels = Panel.objects.filter(is_active=True)

        results = generate_optimized_panel_list(
            REQUIRED_POWER_KWp, 
            AVAILABLE_AREA_SQM,
            panels
        )

        total_panel_power_w = 0
        if results['equipment_list']:
            ProjectEquipment.objects.filter(project=self).delete()
            for panel_pk, equipment_data in results['equipment_list'].items():
                panel = Panel.objects.get(pk=equipment_data['panel_pk'])
                total_panel_power_w += panel.peak_power_w * equipment_data['quantity']
                ProjectEquipment.objects.update_or_create(
                    project=self,
                    panel=panel,
                    defaults={'quantity': equipment_data['quantity']}
                )

        min_ac_rating = int(total_panel_power_w * 0.80)
        max_ac_rating = int(total_panel_power_w * 0.95)

        try:
            best_inverter = Inverter.objects.filter(
                is_active=True,
                power_rating_w__gte=min_ac_rating, # Potência nominal (AC) é maior que 80% do DC
                power_rating_w__lte=max_ac_rating  # Potência nominal (AC) é menor que 95% do DC
            ).order_by('-power_rating_w', 'cost').first() # Prioriza a maior potência e, em caso de empate, o menor custo.
            
            if best_inverter is None:
                # Se não encontrar na faixa ideal, busca o mais próximo acima
                best_inverter = Inverter.objects.filter(
                    is_active=True,
                    power_rating_w__gte=total_panel_power_w * 1.0 # Máximo 100% da potência DC
                ).order_by('power_rating_w', 'cost').first()
                
            if best_inverter:
                self.inverter = best_inverter
                self.save()

                ProjectEquipment.objects.update_or_create(
                    project=self,
                    inverter=best_inverter,
                    defaults={'quantity': 1}
                )
                
                print(f"-> Inversor selecionado: {best_inverter.brand} {best_inverter.model} ({best_inverter.power_rating_w} W)")
                print(f"-> Sobredimensionamento DC/AC: {total_panel_power_w / best_inverter.power_rating_w:.2f}")

                # 
                
            else:
                print("-> ERRO: Nenhum inversor compatível encontrado no inventário.")
                self.inverter = None
                self.save()
                return False

        except Exception as e:
            print(f"Ocorreu um erro na busca do inversor: {e}")
            self.inverter = None
            self.save()
            return False

        # 3. Lógica de Escolha do Painel (Próxima etapa)
        # ... (O código para escolher o painel virá aqui)
        
        print("\nOtimização de Equipamentos Concluída.")
        return True

    
    def save(self, *args, **kwargs):
        # # ----------------------------------------------------------------------
        # # 0. PRÉ-REQUISITOS (Lat/Lon)
        # # ----------------------------------------------------------------------
        # # 0. PRÉ-REQUISITOS (Lat/Lon) - MELHORADO
        # latitude = None
        # longitude = None
        
        # try:
        #     # Acesso direto para OneToOneField
        #     address = self.projectaddress 
        #     latitude = address.latitude
        #     longitude = address.longitude
        # except ProjectAddress.DoesNotExist:
        #     pass # Continua com latitude/longitude como None se não houver endereço
        
        # ----------------------------------------------------------------------
        # 1. CÁLCULO DA POTÊNCIA MÍNIMA (kWp)
        # ----------------------------------------------------------------------
        # NOTA: O Fator de Perda (PR) é assumido a partir do campo 'system_loss_factor' 
        # da primeira InstallationArea para este cálculo inicial.
        # first_area = self.installationarea_set.first()
        # pr_for_kwp_calc = first_area.system_loss_factor if first_area and first_area.system_loss_factor else Decimal('0.80')

        # if self.monthly_consumption_kwh and latitude and longitude:
        #     self.calculated_peak_power_kwp = calculate_min_peak_power(
        #         consumption_kwh=self.monthly_consumption_kwh,
        #         latitude=latitude,
        #         longitude=longitude,
        #         performance_ratio=pr_for_kwp_calc 
        #     )
        # else:
        #     self.calculated_peak_power_kwp = None

        # ----------------------------------------------------------------------
        # 2. CÁLCULO DE MÓDULOS E ÁREA NECESSÁRIA
        # ----------------------------------------------------------------------
        # Agregação da Potência e Quantidade Instalada
        # total_installed_power_wp = Decimal(0)
        # module_count = 0
        
        # equipment_items = self.projectequipment_set.filter(panel__isnull=False)
        # panel_model = equipment_items.first().panel if equipment_items else None # Usa o primeiro painel para dimensões

        # if self.calculated_peak_power_kwp and panel_model:
        #     # Assumimos que o cálculo de Módulos é baseado no kWp mínimo e não na quantidade real instalada.
        #     module_power_wp = panel_model.peak_power_w
            
        #     if module_power_wp and module_power_wp > 0:
        #         # Módulos Necessários (Baseado no kWp Mínimo)
        #         required_wp = Decimal(str(self.calculated_peak_power_kwp)) * Decimal(1000)
        #         module_count = ceil(float(required_wp) / module_power_wp)
        #         self.calculated_module_count = module_count

        #         # Cálculo da Área Necessária (m²)
        #         panel_width_m = panel_model.width_mm / Decimal(1000)
        #         panel_height_m = panel_model.height_mm / Decimal(1000)
        #         module_area_sqm = panel_width_m * panel_height_m
        #         area_bruta = module_area_sqm * module_count
                
        #         FACTOR_ESPACAMENTO = Decimal('1.15') 
        #         required_area = area_bruta * FACTOR_ESPACAMENTO
                
        #         self.calculated_required_area_sqm = required_area.quantize(Decimal('0.01'))
        #     else:
        #         self.calculated_module_count = None
        #         self.calculated_required_area_sqm = None
        # else:
        #     self.calculated_module_count = None
        #     self.calculated_required_area_sqm = None

        # ----------------------------------------------------------------------
        # 3. CÁLCULO DE PRODUÇÃO TOTAL (kWh/mês)
        # ----------------------------------------------------------------------
        
        # A. Agregação da Potência Instalada total REAL (Wp) do ProjectEquipment
        # for item in equipment_items:
        #     if item.panel and item.quantity:
        #         total_installed_power_wp += Decimal(item.panel.peak_power_w) * Decimal(item.quantity)

        # # B. Cálculo da Produção usando a Potência Instalada REAL e a 1ª Área
        # if total_installed_power_wp > 0 and latitude and longitude and first_area:
            
        #     production_per_area = calculate_monthly_production_kwh_per_area(
        #         installed_power_wp=total_installed_power_wp,
        #         latitude=latitude,
        #         longitude=longitude,
        #         system_loss_factor=first_area.system_loss_factor,
        #         tilt_angle=first_area.tilt_angle,
        #         azimuth=first_area.azimuth,
        #         shading_factor=first_area.shading_factor,
        #     )
        #     self.calculated_monthly_production_kwh = production_per_area
        # else:
        #     self.calculated_monthly_production_kwh = None


        # ----------------------------------------------------------------------
        # 4. CÁLCULO: PAYBACK (Viabilidade Financeira)
        # ----------------------------------------------------------------------
        
        # total_system_cost = Decimal(0)
        # # Soma o custo de todos os painéis instalados
        # for item in self.projectequipment_set.all():
        #     if item.panel and item.quantity:
        #         total_system_cost += Decimal(item.panel.cost) * Decimal(item.quantity)
        #     # Adicione aqui a lógica de custo do Inversor se aplicável
        
        # # Constantes de Simulação (ADJUSTAR NA REALIDADE)
        # COSTO_FIXO_PROJETO = Decimal('5000.00')
        # VALOR_KWH_MEDIO = Decimal('0.80') 

        # total_system_cost += COSTO_FIXO_PROJETO
        
        # production = self.calculated_monthly_production_kwh
        # if production and production > 0:
        #     economia_anual_reais = production * VALOR_KWH_MEDIO * Decimal(12)
            
        #     if economia_anual_reais > 0:
        #         payback_years = total_system_cost / economia_anual_reais
        #         self.calculated_payback_years = payback_years.quantize(Decimal('0.01'))
        #     else:
        #         self.calculated_payback_years = None
        # else:
        #     self.calculated_payback_years = None

        # ----------------------------------------------------------------------
        # 5. CHECAGEM DE VIABILIDADE
        # ----------------------------------------------------------------------
        
        # A. Checagem de Atendimento ao Consumo
        # consumption = self.monthly_consumption_kwh
        
        # if consumption and production:
        #     self.calculated_consumption_is_met = (production >= Decimal(str(consumption)))
        # else:
        #     self.calculated_consumption_is_met = False

        # B. Checagem de Área
        # area_needed = self.calculated_required_area_sqm
        # total_installed_area = Decimal(0)
        
        # Soma a área total disponível nas InstallationAreas
        # for area in self.installationarea_set.all():
        #     if area.width_m and area.length_m:
        #         total_installed_area += Decimal(area.width_m) * Decimal(area.length_m)

        # if area_needed and total_installed_area > 0:
        #     self.calculated_area_is_sufficient = (total_installed_area >= area_needed)
        # else:
        #     self.calculated_area_is_sufficient = False
            
        super().save(*args, **kwargs)

class InstallationArea(models.Model):
    project = models.ForeignKey(
        Project, 
        on_delete=models.CASCADE, 
        verbose_name="Projeto Relacionado"
    )
    
    name = models.CharField(max_length=100, verbose_name="Nome da Área (Ex: Telhado Sul, Garagem)", null=True, blank=True)
    
    width_m = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True,
        verbose_name="Largura (m)",
        help_text="Dimensão da largura da área de instalação em metros."
    )
    
    length_m = models.DecimalField(
        max_digits=6, decimal_places=2, null=True, blank=True,
        verbose_name="Comprimento (m)",
        help_text="Dimensão do comprimento da área de instalação em metros."
    )

    system_loss_factor = models.DecimalField(
        max_digits=4, decimal_places=2, default=0.80, 
        verbose_name="Fator de Perdas",
        help_text="Perdas aplicáveis a esta área de instalação (0.80 = 20% de perdas)."
    )

    tilt_angle = models.IntegerField(
        verbose_name="Ângulo de Inclinação (Graus)",
        help_text="Ângulo de instalação dos painéis nesta área."
    )

    azimuth = models.IntegerField(
        verbose_name="Azimute (Graus)",
        help_text="Direção de apontamento dos painéis nesta área."
    )

    shading_factor = models.DecimalField(
        max_digits=4, decimal_places=2, default=1.00,
        verbose_name="Fator de Sombreamento",
        help_text="Fator de correção devido à incidência de sombras (1.00 = Sem Sombreamento)."
    )

    class Meta:
        verbose_name = "Área de Instalação"
        verbose_name_plural = "Áreas de Instalação"
        unique_together = ('project', 'name')
        
    def __str__(self):
        return f"{self.name} ({self.project.name})"
    
    def area_sqm(self):
        if self.width_m and self.length_m:
            return Decimal(self.width_m) * Decimal(self.length_m)
        return Decimal(0)
    
class ProjectEquipment(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, verbose_name="Projeto")
    
    panel = models.ForeignKey(Panel, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Painel")
    inverter = models.ForeignKey(Inverter, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Inversor")
    
    quantity = models.PositiveIntegerField(default=1, verbose_name="Quantidade")
    
    class Meta:
        verbose_name = "Equipamento do Projeto"
        verbose_name_plural = "Equipamentos do Projeto"
        
    def __str__(self):
        if self.panel:
            return f"{self.quantity}x {self.panel.model} em {self.project.name}"
        if self.inverter:
            return f"{self.quantity}x {self.inverter.model} em {self.project.name}"
        return f"Item órfão em {self.project.name}"
    
class ProjectAddress(models.Model):
    project = models.OneToOneField(
        Project, 
        on_delete=models.CASCADE, 
        primary_key=True,
        verbose_name="Projeto Relacionado"
    )

    zip_code = models.CharField(max_length=15, verbose_name="CEP")
    address = models.CharField(max_length=255, verbose_name="Logradouro")
    number = models.CharField(max_length=10, blank=True, null=True, verbose_name="Número")
    complement = models.CharField(max_length=100, blank=True, null=True, verbose_name="Complemento")
    city = models.CharField(max_length=100, verbose_name="Cidade")
    state = models.CharField(max_length=100, verbose_name="Estado")
    
    latitude = models.DecimalField(max_digits=9, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=7, null=True, blank=True)

    class Meta:
        verbose_name = "Endereço do Projeto"
        verbose_name_plural = "Endereços do Projeto"
        
    def __str__(self):
        return f"{self.address}, {self.number} {self.complement} - {self.city}/{self.state}"
    
    def solar_hours_per_day(self):
        return get_h_sol_from_nasa_nsrdb(self.latitude, self.longitude)