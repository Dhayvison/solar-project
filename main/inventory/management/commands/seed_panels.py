from django.core.management.base import BaseCommand
from django.core.exceptions import ObjectDoesNotExist
from decimal import Decimal
from inventory.models import Panel 


# --- Dados de Seed Estruturados (Os mesmos valores realistas) ---

PANEL_SEED_DATA = [
    {
        'model': 'TSM-NEG19.20',
        'brand': 'Trina Solar',
        'cost': Decimal('950.00'),
        'peak_power_w': 600,
        'voc': Decimal('49.90'),
        'isc': Decimal('15.20'),
        'vmp': Decimal('41.50'),
        'imp': Decimal('14.46'),
        'width_mm': Decimal('1303'),
        'height_mm': Decimal('2176'),
        'is_active': True,
    },
    {
        'model': 'Tiger Pro 72HC4',
        'brand': 'Jinko Solar',
        'cost': Decimal('880.00'),
        'peak_power_w': 550,
        'voc': Decimal('49.65'),
        'isc': Decimal('13.92'),
        'vmp': Decimal('41.76'),
        'imp': Decimal('13.18'),
        'width_mm': Decimal('1134'),
        'height_mm': Decimal('2274'),
        'is_active': True,
    },
    {
        'model': 'LR4-72HIH-450M',
        'brand': 'Longi',
        'cost': Decimal('700.00'),
        'peak_power_w': 450,
        'voc': Decimal('49.30'),
        'isc': Decimal('11.52'),
        'vmp': Decimal('41.30'),
        'imp': Decimal('10.89'),
        'width_mm': Decimal('1048'),
        'height_mm': Decimal('2094'),
        'is_active': True,
    },
    {
        'model': 'HiKu6 Mono',
        'brand': 'Canadian Solar',
        'cost': Decimal('620.00'),
        'peak_power_w': 400,
        'voc': Decimal('41.60'),
        'isc': Decimal('12.91'),
        'vmp': Decimal('34.60'),
        'imp': Decimal('11.56'),
        'width_mm': Decimal('1048'),
        'height_mm': Decimal('1722'),
        'is_active': True,
    },
    {
        'model': 'RSM144-7-340P',
        'brand': 'Risen Energy',
        'cost': Decimal('480.00'),
        'peak_power_w': 340,
        'voc': Decimal('45.40'),
        'isc': Decimal('9.75'),
        'vmp': Decimal('37.60'),
        'imp': Decimal('9.05'),
        'width_mm': Decimal('992'),
        'height_mm': Decimal('2000'),
        'is_active': True,
    },
]

class Command(BaseCommand):
    help = 'Popula o banco de dados com dados de módulos fotovoltaicos (painéis) para testes.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("--- Iniciando Seed de Módulos Fotovoltaicos ---"))
        
        count_created = 0
        count_skipped = 0
        
        for data in PANEL_SEED_DATA:
            try:
                # Verifica se o painel já existe usando a chave unique_together (brand e model)
                Panel.objects.get(brand=data['brand'], model=data['model'])
                
                self.stdout.write(
                    self.style.NOTICE(f"-> Pulando: Painel {data['brand']} {data['model']} já existe.")
                )
                count_skipped += 1
                
            except ObjectDoesNotExist:
                # O painel não existe, então crie-o
                Panel.objects.create(**data)
                self.stdout.write(
                    self.style.SUCCESS(f"-> CRIADO: {data['brand']} {data['model']} ({data['peak_power_w']} Wp)")
                )
                count_created += 1
            
            except Exception as e:
                # Tratamento de erro geral (ex: erro de validação)
                self.stdout.write(
                    self.style.ERROR(f"ERRO ao criar painel {data['brand']} {data['model']}: {e}")
                )

        self.stdout.write("-" * 50)
        self.stdout.write(
            self.style.SUCCESS(f"Processo concluído: {count_created} criados, {count_skipped} pulados.")
        )
        self.stdout.write("---------------------------------------------")