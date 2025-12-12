from datetime import date
from decimal import Decimal
from pvlib.iotools import get_psm3
from pulp import *

# Constantes de engenharia
DAYS_IN_MONTH = Decimal(30) 
DEFAULT_PR = Decimal('0.80') # Fator de Performance padrão (se não for fornecido)
DEFAULT_GHI_BY_REGION = {
    'NORTE': 4.50,         # Regiões mais úmidas e com variação sazonal
    'NORDESTE': 5.20,      # Região de altíssima irradiação
    'CENTRO-OESTE': 5.00,  # Alta irradiação e tempo seco
    'SUDESTE': 4.70,       # Grande variação, valor médio seguro
    'SUL': 4.30,           # Regiões mais frias e com menor irradiação
    'GLOBAL_DEFAULT': 4.00 # Se não cair em nenhuma região do Brasil
}

def _get_brazil_region(latitude, longitude):
    """Classifica a região brasileira com base nas coordenadas."""
    
    # Lógica de fronteiras geográficas aproximadas (pode ser ajustada)
    
    # SUL (-33 a -22)
    if latitude < -22:
        return 'SUL'
    
    # SUDESTE (-24 a -14)
    elif latitude >= -24 and latitude <= -14 and longitude >= -53 and longitude <= -39:
        return 'SUDESTE'
        
    # CENTRO-OESTE (-24 a -7, Leste de -60)
    elif latitude >= -24 and latitude <= -7 and longitude > -60:
        return 'CENTRO-OESTE'
        
    # NORDESTE (Sul de -7, Leste de -48)
    elif latitude >= -18 and longitude > -48:
        return 'NORDESTE'
        
    # NORTE (Aproximadamente o restante)
    elif latitude >= -6 and longitude <= -50:
        return 'NORTE'
    
    # Default para coordenadas fora das regiões brasileiras
    return 'GLOBAL_DEFAULT'

def get_h_sol_from_nasa_nsrdb(latitude, longitude):
    """
    Busca o valor da Irradiação Solar Média Diária Anual (GHI) da NASA/NSRDB
    usando a biblioteca pvlib.

    Retorna o valor em kWh/m²/dia.
    """
    if latitude is None or longitude is None:
        return None

    try:
        # A API da NASA/NSRDB requer autenticação, mas a pvlib oferece um modo
        # simplificado para fins de teste. Para uso em produção, uma API Key
        # é fortemente recomendada.
        # Estamos buscando o PSH (Peak Sun Hours), que é o GHI médio diário.
        
        # 1. Obter dados de irradiação horária do ano inteiro (GHI)
        data, metadata = get_psm3(
            latitude=float(latitude), 
            longitude=float(longitude),
            api_key='GhB0Ap1jlnKgzd5Ll1C2sXefKs1YhfGDGh99U7oA', # Use 'DEMO_KEY' ou sua chave real
            email='dhayvisonbraga@gmail.com', # Email para a requisição
        )
        
        # 2. Calcular o GHI (Irradiação Global Horizontal) médio diário anual
        # O GHI está em W/m². Precisamos converter para kWh/m²/dia
        
        # A coluna 'GHI' é em W/m². Somamos todos os valores (horários) e dividimos
        # pelo número de dias (365) para obter a média diária.
        # A pvlib geralmente retorna dados em W/m² (1 hora de intervalo)
        
        # Somamos GHI (W/m² por hora) para obter Wh/m² no ano
        ghi_annual_wh = data['GHI'].sum()
        
        # Convertemos para kWh/m² no ano
        ghi_annual_kwh = ghi_annual_wh / 1000
        
        # Dividimos por 365 dias para obter a média diária (H_sol)
        h_sol_daily_kwh = ghi_annual_kwh / 365
        
        return Decimal(h_sol_daily_kwh).quantize(Decimal('0.01'))

    except Exception as e:
        # --- LÓGICA DE FALLBACK POR REGIÃO ---
        
        print(f"Erro ao buscar H_Sol via pvlib: {e}")
        
        # Determina a região para obter o valor padrão
        region = _get_brazil_region(latitude, longitude)
        fallback_value = DEFAULT_GHI_BY_REGION[region]
        
        print(f"Falha de API. Usando valor fallback da região {region}: {fallback_value} kWh/m²/dia.")
        
        # Retorna o valor padrão específico da região, formatado como Decimal
        return Decimal(fallback_value).quantize(Decimal('0.01'))


def calculate_min_peak_power(consumption_kwh, latitude, longitude, performance_ratio=DEFAULT_PR):
    """
    Calcula a Potência Mínima do Sistema (kWp) baseada no consumo mensal e dados pvlib.
    Fórmula: P_pico = Consumo Mensal / (H_sol * Dias_no_Mês * PR)
    """
    if not consumption_kwh:
        return Decimal(0)

    # 1. Obter H_sol usando a nova função com pvlib
    h_sol = get_h_sol_from_nasa_nsrdb(latitude, longitude)
    
    if not h_sol or h_sol == 0:
        return Decimal(0)
    
    # Garante que os inputs são decimais para alta precisão
    try:
        consumption_kwh = Decimal(str(consumption_kwh))
        performance_ratio = Decimal(str(performance_ratio))
    except:
        return Decimal(0)

    # 2. Realiza o cálculo
    # Denominador = H_sol (kWh/m²/dia) * 30 dias * PR
    denominator = h_sol * DAYS_IN_MONTH * performance_ratio
    
    if denominator == 0:
        return Decimal(0)
        
    peak_power = consumption_kwh / denominator
    
    # Arredonda para 3 casas decimais (kWp)
    return peak_power.quantize(Decimal('0.001'))

def calculate_monthly_production_kwh_per_area(
    installed_power_wp, latitude, longitude,
    system_loss_factor, tilt_angle, azimuth, shading_factor):
    """
    Calcula a produção mensal (kWh/mês) para um conjunto de painéis 
    instalados em uma área específica, considerando os fatores de perda e geometria.
    
    Para simplicidade inicial, usaremos o fator de perda simples, 
    mas um cálculo avançado real aqui usaria pvlib.pvsystem.PVSystem
    para modelar a perda por Tilt/Azimuth.
    """
    
    if not (installed_power_wp and latitude and longitude and system_loss_factor):
        return Decimal(0)

    # 1. Obter H_sol
    h_sol = get_h_sol_from_nasa_nsrdb(latitude, longitude)
    
    if not h_sol or h_sol == 0:
        return Decimal(0)
    
    # 2. Fator de Perda Total (Combinando System Loss e Shading)
    # PR Total = System_Loss_Factor * Shading_Factor (Exemplo simplificado)
    # Note: O pvlib tem funções específicas para perdas por ângulo/azimute (Irradiance Transposition Model)
    # que seria o caminho ideal para usar tilt_angle e azimuth.
    pr_total = Decimal(str(system_loss_factor)) * Decimal(str(shading_factor))

    # 3. Cálculo da Produção
    # E_gerada (Wh/mês) = P_instalada(Wp) * H_sol * 30 * PR_Total
    total_monthly_production_wh = (
        Decimal(str(installed_power_wp)) * h_sol * DAYS_IN_MONTH * pr_total
    )
    
    # Converte para kWh/mês (divide por 1000)
    production_kwh = (total_monthly_production_wh / Decimal(1000)).quantize(Decimal('0.01'))
    
    return production_kwh

def calculate_average_daily_consumption(monthly_consumption_kwh):
    """
    Calcula o consumo diário médio em kWh a partir do consumo mensal.
    
    :param monthly_consumption_kwh: Consumo mensal em kWh
    :return: Consumo diário médio em kWh
    """
    if monthly_consumption_kwh is None or monthly_consumption_kwh <= 0:
        return Decimal(0)
    
    return Decimal(monthly_consumption_kwh) / DAYS_IN_MONTH

def generate_optimized_panel_list(min_power_kwp, available_area_sqm, panels):
    """
    Gera a lista de placas solares otimizada, buscando os dados
    diretamente do banco de dados (Modelo Panel).
    """
    
    # 1. PREPARAÇÃO DE DADOS: BUSCAR E FORMATAR O CATÁLOGO
    
    if not panels.exists():
        return {
            "status": "Infeasible",
            "message": "Nenhum módulo fotovoltaico ativo encontrado no catálogo.",
            "min_cost": 0,
            "equipment_list": {}
        }

    # Constrói o dicionário de catálogo necessário para o PuLP
    # Usamos o PK (Primary Key) do painel como ID na otimização
    panel_catalog = {}
    
    for panel in panels:
        # Nota: Convertemos milímetros para metros (height_mm / 1000)
        panel_catalog[panel.pk] = {
            'name': f"{panel.brand} {panel.model}",
            'power_wp': panel.peak_power_w,
            'length_m': float(panel.height_mm) / 1000.0,
            'width_m': float(panel.width_mm) / 1000.0,
            'unit_cost': float(panel.cost), # PuLP trabalha melhor com float
        }
    
    # --- Parâmetros de Entrada ---
    P_required_Wp = min_power_kwp * 1000 
    A_available_sqm = available_area_sqm

    # 2. INICIALIZAR E CONSTRUIR O MODELO (PuLP)
    prob = LpProblem("Solar_Panel_Optimization_DB", LpMinimize)
    panel_vars = LpVariable.dicts("NumPanels", panel_catalog.keys(), lowBound=0, cat='Integer')

    # 3. FUNÇÃO OBJETIVO (Minimizar o Custo Total)
    total_cost = []
    for panel_id, dados in panel_catalog.items():
        unit_cost = dados['unit_cost']
        total_cost += [unit_cost * panel_vars[panel_id]]
    prob += lpSum(total_cost), "Total_Purchase_Cost"

    # 4. RESTRIÇÕES

    # 4.1. RESTRIÇÃO DE POTÊNCIA MÍNIMA
    power_generated = []
    for panel_id, dados in panel_catalog.items():
        power_generated += [dados['power_wp'] * panel_vars[panel_id]]
    prob += lpSum(power_generated) >= P_required_Wp, "Minimum_Power"

    # 4.2. RESTRIÇÃO DE ÁREA MÁXIMA
    total_area_used = []
    for panel_id, dados in panel_catalog.items():
        panel_area = dados['width_m'] * dados['length_m']
        total_area_used += [panel_area * panel_vars[panel_id]]
    prob += lpSum(total_area_used) <= A_available_sqm, "Maximum_Area"

    # 5. RESOLVER O MODELO
    prob.solve()

    # 6. FORMATAR RESULTADOS
    
    results = {
        "status": LpStatus[prob.status],
        "min_cost": prob.objective.value(),
        "equipment_list": {}
    }
    
    # Se a solução for encontrada, preenche a lista de equipamentos
    if prob.status == LpStatusOptimal:
        
        # Cria um mapa de PK para o objeto Panel para facilitar a recuperação
        panel_map = {p.pk: p for p in panels}
        
        for v in prob.variables():
            if v.varValue is not None and v.varValue > 0 and 'NumPanels' in v.name:
                panel_pk = int(v.name.split('_')[-1])
                panel_obj = panel_map.get(panel_pk)
                
                if panel_obj:
                    results['equipment_list'][panel_pk] = {
                        "quantity": int(v.varValue),
                        "panel_pk": panel_pk,
                        "model_name": f"{panel_obj.brand} {panel_obj.model}",
                        "power_wp": panel_obj.peak_power_w,
                    }
            
    return results