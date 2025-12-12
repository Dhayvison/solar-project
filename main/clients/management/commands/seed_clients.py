# clients/management/commands/seed_clients.py

from django.core.management.base import BaseCommand
# Certifique-se de que o import do seu modelo está correto
from clients.models import Client 

# --- Dados de Seed Estruturados para Clientes (CHAVE 'tax_id' CORRIGIDA) ---

CLIENT_SEED_DATA = [
    {
        'tax_id': '123.456.789-01', # Ajustado de 'cpf' para 'tax_id'
        'name': 'Ana Silva',
        'email': 'ana.silva@email.com',
        'phone': '(11) 98765-4321',
    },
    {
        'tax_id': '987.654.321-02', # Ajustado de 'cpf' para 'tax_id'
        'name': 'Bruno Santos',
        'email': 'bruno.santos@email.com',
        'phone': '(21) 99887-7665',
    },
    {
        'tax_id': '456.789.012-03', # Ajustado de 'cpf' para 'tax_id'
        'name': 'Carla Mendes',
        'email': 'carla.mendes@email.com',
        'phone': '(31) 97654-3210',
    },
    {
        'tax_id': '789.012.345-04', # CNPJ fictício (se necessário)
        'name': 'Daniel Oliveira Ltda',
        'email': 'daniel.o.ltda@email.com',
        'phone': '(85) 3456-7890',
    },
    {
        'tax_id': '012.345.678-05', # Ajustado de 'cpf' para 'tax_id'
        'name': 'Eduarda Rocha',
        'email': 'eduarda.r@email.com',
        'phone': '(61) 95432-1098',
    },
]

class Command(BaseCommand):
    help = 'Popula o banco de dados com dados de clientes.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("--- Iniciando Seed de Clientes ---"))
        
        count_created = 0
        count_skipped = 0
        
        for data in CLIENT_SEED_DATA:
            try:
                # Tenta encontrar o cliente pelo tax_id (CPF/CNPJ)
                obj, created = Client.objects.get_or_create(
                    tax_id=data['tax_id'],
                    defaults={
                        'name': data['name'],
                        'email': data['email'],
                        'phone': data['phone'],
                        # Adicione outros campos, se houver, exceto created_at (auto_now_add)
                    }
                )
            
                if created:
                    self.stdout.write(
                        self.style.SUCCESS(f"-> CRIADO: Cliente {data['name']} ({data['tax_id']})")
                    )
                    count_created += 1
                else:
                    self.stdout.write(
                        self.style.NOTICE(f"-> PULADO: Cliente {data['name']} ({data['tax_id']}) já existe.")
                    )
                    count_skipped += 1
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"ERRO ao criar cliente {data['name']} ({data['tax_id']}): {e}")
                )
                
        self.stdout.write("-" * 50)
        self.stdout.write(
            self.style.SUCCESS(f"Processo concluído: {count_created} criados, {count_skipped} pulados.")
        )
        self.stdout.write("---------------------------------------------")