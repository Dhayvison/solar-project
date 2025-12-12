from django.db import models

class Client(models.Model):
    name = models.CharField(max_length=255, verbose_name="Nome Completo / Razão Social")
    tax_id = models.CharField(max_length=18, unique=True, verbose_name="CPF/CNPJ")
    
    phone = models.CharField(max_length=15, blank=True, null=True, verbose_name="Telefone")
    email = models.EmailField(unique=True, blank=True, null=True, verbose_name="Email")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Registrado em")

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        
    def __str__(self):
        return self.name