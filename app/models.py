from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.exceptions import ValidationError

class TipoServico(models.Model):
    nome = models.CharField(max_length=100, unique=True, verbose_name="Nome do Serviço")

    def __str__(self):
        return self.nome

class Profile(models.Model):
    STATUS_CHOICES = [
        ('ATIVO', 'Ativo'),
        ('INATIVO', 'Inativo'),
    ]
    
    # --- NOVA LÓGICA DE SETORES ---
    SETOR_CHOICES = [
        ('REPRESENTANTE', 'Representante Comercial'),
        ('GERENTE_REGIONAL', 'Gerente Regional'),
        ('FINANCEIRO', 'Financeiro'),
        ('COMERCIAL', 'Diretoria Comercial'),
        ('ADMIN', 'Administrativo'),
    ]
    
    # --- CHOICES PARA FILIAL DO GERENTE ---
    FILIAL_CHOICES = [
        ('MATRIZ_SP', 'BIRDAY MATRIZ E FILIAL SP'),
        ('FILIAL_PB', 'FILIAL PB'),
        ('FILIAL_GO', 'FILIAL GO'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    telefone = models.CharField(max_length=20, blank=True, null=True)
    
    # Mantemos este campo para compatibilidade, mas ele será preenchido automaticamente
    eh_representante = models.BooleanField(
        default=False, 
        verbose_name="É Representante Comercial?"
    )
    
    # Novo Campo de Setor
    setor = models.CharField(
        max_length=20,
        choices=SETOR_CHOICES,
        default='REPRESENTANTE',
        verbose_name="Setor / Função"
    )
    
    
    # --- NOVO CAMPO: Filial do Gerente Regional ---
    filial_gerente = models.CharField(
        max_length=20,
        choices=FILIAL_CHOICES,
        blank=True,
        null=True,
        verbose_name="Filial (apenas para Gerentes Regionais)",
        help_text="Obrigatório apenas para Gerentes Regionais"
    )
    
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='ATIVO'
    )
    
    def __str__(self):
        if self.is_gerente_regional:
            return f"{self.user.username} (Gerente - {self.get_filial_gerente_display()})"
        return f"{self.user.username} ({self.get_setor_display()})"
    
    # Helper properties para facilitar verificação nas views/templates
    @property
    def is_representante(self):
        return self.setor == 'REPRESENTANTE'
    
    @property
    def is_gerente_regional(self):
        """Verifica se é Gerente Regional"""
        return self.setor == 'GERENTE_REGIONAL'
    
    @property
    def is_financeiro(self):
        return self.setor == 'FINANCEIRO'

    @property
    def is_comercial(self):
        return self.setor == 'COMERCIAL'
    
    @property
    def is_admin_sistema(self):
        return self.setor == 'ADMIN'
        
    @property
    def tem_acesso_gestao(self):
        """ Retorna True se for Comercial ou Admin """
        return self.setor in ['COMERCIAL', 'ADMIN']

    
    def tem_acesso_filial(self, filial_cliente):
        """Verifica se o usuário tem acesso a dados de determinada filial"""
        if self.is_gerente_regional:
            return self.filial_gerente == filial_cliente
        return True
    
    def clean(self):
        """Valida que Gerentes Regionais devem ter uma filial definida"""
        if self.setor == 'GERENTE_REGIONAL' and not self.filial_gerente:
            raise ValidationError({
                'filial_gerente': 'Gerentes Regionais devem ter uma filial definida.'
            })
        if self.setor != 'GERENTE_REGIONAL':
            self.filial_gerente = None
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class Cliente(models.Model):
    FILIAL_CHOICES = [
        ('MATRIZ_SP', 'BIRDAY MATRIZ E FILIAL SP'),
        ('FILIAL_PB', 'FILIAL PB'),
        ('FILIAL_GO', 'FILIAL GO'),
    ]
    
    cnpj = models.CharField(max_length=18, verbose_name="CNPJ") 
    razao_social = models.CharField(max_length=255, verbose_name="Razão Social")
    
    filial = models.CharField(
        max_length=20, 
        choices=FILIAL_CHOICES, 
        verbose_name="Filial Transbirday",
        default='MATRIZ_SP' 
    )
    endereco = models.CharField(max_length=255, verbose_name="Endereço")
    nome_contato = models.CharField(max_length=100, verbose_name="Nome do Contato")
    telefone_contato = models.CharField(max_length=20, verbose_name="Telefone do Contato")
    
    cadastrado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='clientes_cadastrados',
        verbose_name="Cadastrado Por"
    )
    data_cadastro = models.DateTimeField(auto_now_add=True, verbose_name="Data de Cadastro")
    ativo = models.BooleanField(default=True, verbose_name="Ativo")
    
    def __str__(self):
        return f"{self.razao_social} ({self.get_filial_display()})"

class ClienteProspect(models.Model):
    cnpj = models.CharField(max_length=18, verbose_name="CNPJ", blank=True, null=True)
    razao_social = models.CharField(max_length=255, verbose_name="Razão Social / Nome")
    nome_contato = models.CharField(max_length=100, verbose_name="Nome do Contato")
    telefone_contato = models.CharField(max_length=20, verbose_name="Telefone do Contato")
    email_contato = models.EmailField(max_length=100, verbose_name="E-mail", blank=True, null=True)
    
    cadastrado_por = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='prospects_cadastrados',
        verbose_name="Cadastrado Por"
    )
    data_cadastro = models.DateTimeField(auto_now_add=True, verbose_name="Data de Cadastro")

    def __str__(self):
        return f"{self.razao_social} (Prospect)"

class Servico(models.Model):
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name='servicos',
        verbose_name="Cliente"
    )
    fechado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='servicos_fechados',
        verbose_name="Fechado Por"
    )
    data_servico = models.DateField(verbose_name="Data do Serviço")
    quantidade = models.PositiveIntegerField(default=1, verbose_name="Quantidade de Viagens")
    valor = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Valor Total")
    
    tipo_servico = models.ForeignKey(
        'TipoServico',
        on_delete=models.PROTECT,
        verbose_name="Tipo de Serviço",
        null=True,
        blank=True
    )
    
    data_registro = models.DateTimeField(auto_now_add=True, verbose_name="Data de Registro")

    def __str__(self):
        tipo_servico_nome = self.tipo_servico.nome if self.tipo_servico else "Sem tipo"
        return f"{tipo_servico_nome} para {self.cliente.razao_social}"

class Feriado(models.Model):
    nome = models.CharField(max_length=100, verbose_name="Nome do Feriado")
    data = models.DateField(verbose_name="Data do Feriado")

    class Meta:
        ordering = ['data']
        unique_together = ['data']

    def __str__(self):
        return f"{self.data.strftime('%d/%m/%Y')} - {self.nome}"

class Meta(models.Model):
    cliente = models.ForeignKey(
        Cliente, 
        on_delete=models.CASCADE, 
        related_name='metas',
        verbose_name="Cliente"
    )
    
    mes = models.PositiveSmallIntegerField(verbose_name="Mês Base")
    ano = models.PositiveIntegerField(verbose_name="Ano Base")
    valor = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Meta a ser alcançada (R$)")

    class Meta:
        ordering = ['-ano', '-mes', 'cliente']

    def __str__(self):
        return f"{self.cliente} ({self.mes}/{self.ano})"

class Tarefa(models.Model):
    STATUS_CHOICES = [
        ('NAO_INICIADA', 'Não Iniciada'),
        ('INICIADA', 'Iniciada'),
        ('FINALIZADA', 'Finalizada'),
    ]
    titulo = models.CharField(max_length=200, verbose_name="Título")
    descricao = models.TextField(verbose_name="Descrição")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NAO_INICIADA')
    
    criado_por = models.ForeignKey(User, related_name='tarefas_criadas', on_delete=models.PROTECT, verbose_name="Criado por")
    data_criacao = models.DateTimeField(default=timezone.now, verbose_name="Data de Criação")
    
    iniciado_por = models.ForeignKey(User, related_name='tarefas_iniciadas', on_delete=models.PROTECT, null=True, blank=True, verbose_name="Iniciado por")
    data_inicio = models.DateTimeField(null=True, blank=True, verbose_name="Data de Início")
    
    finalizado_por = models.ForeignKey(User, related_name='tarefas_finalizadas', on_delete=models.PROTECT, null=True, blank=True, verbose_name="Finalizado por")
    data_finalizacao = models.DateTimeField(null=True, blank=True, verbose_name="Data de Finalização")

    def __str__(self):
        return self.titulo

class AcaoTarefa(models.Model):
    tarefa = models.ForeignKey(Tarefa, related_name='acoes', on_delete=models.CASCADE, verbose_name="Tarefa")
    descricao = models.TextField(verbose_name="Descrição da Ação")
    
    arquivo = models.FileField(
        upload_to='uploads/tarefas/%Y/%m/', 
        null=True, 
        blank=True, 
        verbose_name="Arquivo Anexo"
    )
    
    registrado_por = models.ForeignKey(User, on_delete=models.PROTECT, verbose_name="Registrado por")
    data_registro = models.DateTimeField(default=timezone.now, verbose_name="Data de Registro")

    class Meta:
        ordering = ['data_registro']

    def __str__(self):
        return f'Ação em "{self.tarefa.titulo}" por {self.registrado_por.username}'

class Prospeccao(models.Model):
    STATUS_CHOICES = [
        ('NOVA', 'Nova'),
        ('NEGOCIANDO', 'Em Negociação'),
        ('FECHADO', 'Serviço Fechado'),
        ('DESISTENCIA', 'Desistência do Cliente'),
        ('PERDIDA', 'Negociação Perdida'),
    ]
    
    TIPO_PROPOSTA_CHOICES = [
        ('FRACIONADO', 'Fracionado'),
        ('DEDICADO', 'Dedicado'),
        ('ARMAZENAGEM', 'Armazenagem'),
    ]

    cliente = models.ForeignKey(ClienteProspect, on_delete=models.CASCADE, related_name='prospeccoes')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NOVA')
    
    tipo_proposta = models.CharField(max_length=20, choices=TIPO_PROPOSTA_CHOICES, verbose_name="Tipo de Proposta")
    duracao_meses = models.PositiveIntegerField(verbose_name="Duração em Meses (Aprox.)")
    viagens_aproximadas = models.PositiveIntegerField(verbose_name="Nº de Viagens (Aprox.)")
    valor_medio_viagem = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Valor Médio por Viagem")
    valor_total = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Valor Total Estimado")

    criado_por = models.ForeignKey(User, related_name='prospeccoes_criadas', on_delete=models.PROTECT)
    data_criacao = models.DateTimeField(default=timezone.now)
    
    delegado_a = models.ForeignKey(
        User, 
        related_name='prospeccoes_delegadas', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        verbose_name="Delegado a (Representante)"
    )
    
    iniciado_por = models.ForeignKey(User, related_name='prospeccoes_iniciadas', on_delete=models.PROTECT, null=True, blank=True)
    data_inicio_negociacao = models.DateTimeField(null=True, blank=True)
    
    finalizado_por = models.ForeignKey(User, related_name='prospeccoes_finalizadas', on_delete=models.PROTECT, null=True, blank=True)
    data_finalizacao = models.DateTimeField(null=True, blank=True)

    @property
    def dias_na_etapa(self):
        hoje = timezone.now().date()
        if self.status == 'NOVA':
            delta = hoje - self.data_criacao.date()
            return delta.days
        elif self.status == 'NEGOCIANDO' and self.data_inicio_negociacao:
            delta = hoje - self.data_inicio_negociacao.date()
            return delta.days
        return None

    @property
    def dias_desde_criacao(self):
        hoje = timezone.now().date()
        delta = hoje - self.data_criacao.date()
        return delta.days

    @property
    def dias_desde_ultima_acao(self):
        ultima_acao = self.acoes.order_by('-data_registro').first()
        if ultima_acao:
            hoje = timezone.now().date()
            delta = hoje - ultima_acao.data_registro.date()
            return delta.days
        return self.dias_desde_criacao

    def __str__(self):
        return f"Prospecção para {self.cliente.razao_social} ({self.get_status_display()})"

class AcaoProspeccao(models.Model):
    prospeccao = models.ForeignKey(Prospeccao, related_name='acoes', on_delete=models.CASCADE)
    descricao = models.TextField(verbose_name="Descrição da Ação")
    
    arquivo = models.FileField(
        upload_to='uploads/prospeccao/%Y/%m/', 
        null=True, 
        blank=True, 
        verbose_name="Arquivo Anexo"
    )
    
    registrado_por = models.ForeignKey(User, on_delete=models.PROTECT)
    data_registro = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['data_registro']

    def __str__(self):
        return f'Ação em "{self.prospeccao.cliente.razao_social}" por {self.registrado_por.username}'

@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
    else:
        try:
            instance.profile.save()
        except Profile.DoesNotExist:
            Profile.objects.create(user=instance)