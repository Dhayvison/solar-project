from django.core.management.base import BaseCommand
from django.core.exceptions import ObjectDoesNotExist
from decimal import Decimal
from inventory.models import Inverter 


# --- Dados de Seed Estruturados para Inversores ---

INVERTER_SEED_DATA = [
    # 1. Inversor Residencial Monofásico (3 kW)
    {
        'model': 'S5-GR3K',
        'brand': 'Growatt',
        'cost': Decimal('3200.00'), # OK
        'power_rating_w': 3000,     # IntegerField, OK
        'max_dc_voltage': Decimal('550.00'),
        'mppt_voltage_min': Decimal('80.00'), 
        'mppt_voltage_max': Decimal('500.00'),
        'max_input_current': Decimal('12.50'), # OK
        'is_active': True,
    },
    # 2. Inversor Residencial/Comercial Pequeno (8 kW)
    {
        'model': 'SUN2000-8KTL-M1',
        'brand': 'Huawei',
        'cost': Decimal('6500.00'),
        'power_rating_w': 8000,
        'max_dc_voltage': Decimal('1000.00'),
        'mppt_voltage_min': Decimal('160.00'),
        'mppt_voltage_max': Decimal('950.00'),
        'max_input_current': Decimal('18.00'),
        'is_active': True,
    },
    # 3. Inversor Comercial Padrão (25 kW)
    {
        'model': 'SMA STP 25-50',
        'brand': 'SMA',
        'cost': Decimal('14000.00'),
        'power_rating_w': 25000,
        'max_dc_voltage': Decimal('1000.00'),
        'mppt_voltage_min': Decimal('320.00'),
        'mppt_voltage_max': Decimal('800.00'),
        'max_input_current': Decimal('33.00'),
        'is_active': True,
    },
    # 4. Inversor Comercial Grande (50 kW)
    {
        'model': 'SOLARMAX 50K',
        'brand': 'GoodWe',
        'cost': Decimal('25000.00'),
        'power_rating_w': 50000,
        'max_dc_voltage': Decimal('1100.00'),
        'mppt_voltage_min': Decimal('380.00'),
        'mppt_voltage_max': Decimal('1000.00'),
        'max_input_current': Decimal('60.00'),
        'is_active': True,
    },
]

class Command(BaseCommand):
    help = 'Popula o banco de dados com dados de inversores fotovoltaicos.'

    def handle(self, *args, **options):

        self.stdout.write(self.style.SUCCESS("--- Iniciando Seed de Inversores Fotovoltaicos ---"))
        
        count_created = 0
        count_skipped = 0
        
        for data in INVERTER_SEED_DATA:
            try:
                # Verifica se o inversor já existe pela marca e modelo
                Inverter.objects.get(brand=data['brand'], model=data['model'])
                
                self.stdout.write(
                    self.style.NOTICE(f"-> Pulando: Inversor {data['brand']} {data['model']} já existe.")
                )
                count_skipped += 1
                
            except ObjectDoesNotExist:
                # Cria o inversor
                Inverter.objects.create(**data)
                self.stdout.write(
                    self.style.SUCCESS(f"-> CRIADO: {data['brand']} {data['model']} ({data['power_rating_w']} W)")
                )
                count_created += 1
            
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"ERRO ao criar inversor {data['brand']} {data['model']}: {e}")
                )

        self.stdout.write("-" * 50)
        self.stdout.write(
            self.style.SUCCESS(f"Processo concluído: {count_created} criados, {count_skipped} pulados.")
        )
        self.stdout.write("---------------------------------------------")