from django import forms
from django.contrib.auth.models import User
from .models import Profile, Cliente, ClienteProspect, Servico, Meta, Tarefa, AcaoTarefa, Prospeccao, AcaoProspeccao, Feriado
from django.contrib.auth.forms import AuthenticationForm
from decimal import Decimal
import calendar
from datetime import date


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email')
        help_texts = {
            'username': None,
        }

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        # --- ALTERAÇÃO: Trocamos 'eh_representante' por 'setor' ---
        fields = ('telefone', 'setor', 'filial_gerente', 'status')
        widgets = {
            'setor': forms.Select(attrs={'class': 'form-select'}),
            'filial_gerente': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

class ClienteForm(forms.ModelForm):
    """ Formulário para Clientes ATIVOS (Com serviços) """
    class Meta:
        model = Cliente
        # Adicionamos 'cadastrado_por' à lista de campos
        fields = ['cadastrado_por', 'cnpj', 'razao_social', 'filial', 'endereco', 'nome_contato', 'telefone_contato']
        
        widgets = {
            'filial': forms.Select(attrs={'class': 'form-select'}),
            # O campo de representante será um Select estilizado
            'cadastrado_por': forms.Select(attrs={'class': 'form-select'}),
        }
        labels = {
            'cadastrado_por': 'Representante Responsável (Dono da Carteira)',
        }

    def __init__(self, *args, **kwargs):
        # Captura o usuário passado pela View
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # 1. Configura a lista de Representantes
        # Filtra apenas usuários ativos que pertençam ao setor REPRESENTANTE
        self.fields['cadastrado_por'].queryset = User.objects.filter(
            is_active=True, 
            profile__setor='REPRESENTANTE'
        ).order_by('username')
        
        # 2. Lógica de Visibilidade do Campo
        if self.user:
            # Se for Financeiro, Comercial ou Admin/Staff -> Pode escolher o dono
            pode_escolher_dono = (
                self.user.is_staff or 
                self.user.profile.is_financeiro or 
                self.user.profile.tem_acesso_gestao
            )
            
            if not pode_escolher_dono:
                # Se for um representante comum, remove o campo do formulário.
                # O sistema vai atribuir automaticamente na View.
                del self.fields['cadastrado_por']
            else:
                # Se for Admin criando, o campo é obrigatório
                self.fields['cadastrado_por'].required = True

class ClienteProspectForm(forms.ModelForm):
    """ Formulário para cadastro rápido de Prospects (Funil de Vendas) """
    class Meta:
        model = ClienteProspect
        fields = ['cnpj', 'razao_social', 'nome_contato', 'telefone_contato', 'email_contato']
        widgets = {
            'email_contato': forms.EmailInput(attrs={'placeholder': 'exemplo@email.com'}),
        }

class ServicoForm(forms.ModelForm):
    """
    Formulário para criar/editar um Serviço.
    """
    class Meta:
        model = Servico
        fields = ['cliente', 'tipo_servico', 'data_servico', 'quantidade', 'valor']
        
        widgets = {
            'data_servico': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'tipo_servico': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Serviços só podem ser lançados para clientes da tabela definitiva (Cliente)
        
        # --- ALTERAÇÃO DE REGRA: Financeiro vê tudo, Rep apenas o seu ---
        if user:
            # Se for admin ou Financeiro ou Comercial
            if user.is_staff or user.profile.setor in ['FINANCEIRO', 'COMERCIAL', 'ADMIN']:
                self.fields['cliente'].queryset = Cliente.objects.filter(ativo=True).order_by('razao_social')
            else:
                # Se for Representante
                self.fields['cliente'].queryset = Cliente.objects.filter(cadastrado_por=user, ativo=True).order_by('razao_social')

class FeriadoForm(forms.ModelForm):
    class Meta:
        model = Feriado
        fields = ['nome', 'data']
        widgets = {
            'data': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'class': 'form-control'}),
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nome do Feriado'}),
        }

class MetaForm(forms.ModelForm):
    class Meta:
        model = Meta
        fields = ['cliente', 'mes', 'ano', 'valor']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cliente'].queryset = Cliente.objects.filter(ativo=True).order_by('razao_social')

class CustomAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if hasattr(user, 'profile') and user.profile.status == 'INATIVO':
            raise forms.ValidationError(
                "Usuário INATIVO! Por favor, entre em contato com o administrador para solicitar a reativação.",
                code='inactive_profile'
            )

class TarefaForm(forms.ModelForm):
    class Meta:
        model = Tarefa
        fields = ['titulo', 'descricao']
        widgets = {
            'descricao': forms.Textarea(attrs={'rows': 4}),
        }

class AcaoTarefaForm(forms.ModelForm):
    class Meta:
        model = AcaoTarefa
        fields = ['descricao', 'arquivo']
        labels = {
            'descricao': "Ação a ser Tomada:",
            'arquivo': "Anexar Arquivo (Opcional):"
        }
        widgets = {
            'descricao': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Descreva a ação realizada ou o próximo passo...'}),
            'arquivo': forms.FileInput(attrs={'class': 'form-control form-control-sm'})
        }

# --- Campos Personalizados ---

class ProspectChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.razao_social} ({obj.cnpj or 'S/ CNPJ'})"

class ProspeccaoForm(forms.ModelForm):
    cliente = ProspectChoiceField(
        queryset=ClienteProspect.objects.none(),
        label="Prospect"
    )

    class Meta:
        model = Prospeccao
        fields = [
            'cliente', 'tipo_proposta', 'duracao_meses', 
            'viagens_aproximadas', 'valor_medio_viagem', 'delegado_a'
        ]

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        prospects_queryset = ClienteProspect.objects.order_by('razao_social')

        # Lógica de filtro de Prospeccao: 
        # Representante só vê os dele. Comercial/Admin vê tudo. Financeiro não acessa (bloqueado na view)
        if user:
            if user.is_staff or user.profile.setor in ['COMERCIAL', 'ADMIN']:
                self.fields['cliente'].queryset = prospects_queryset
                # Limita delegado_a para ser apenas representantes ativos
                from django.contrib.auth.models import User
                self.fields['delegado_a'].queryset = User.objects.filter(profile__setor='REPRESENTANTE', is_active=True).order_by('username')
            else:
                self.fields['cliente'].queryset = prospects_queryset.filter(cadastrado_por=user)
                # Remove o campo delegado_a se não for Admin/Comercial
                if 'delegado_a' in self.fields:
                    del self.fields['delegado_a']

    def clean(self):
        cleaned_data = super().clean()
        viagens = cleaned_data.get('viagens_aproximadas')
        valor_medio = cleaned_data.get('valor_medio_viagem')

        if viagens and valor_medio:
            cleaned_data['valor_total'] = Decimal(viagens) * valor_medio
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.valor_total = self.cleaned_data.get('valor_total', 0)
        if commit:
            instance.save()
        return instance

class AcaoProspeccaoForm(forms.ModelForm):
    class Meta:
        model = AcaoProspeccao
        fields = ['descricao', 'arquivo']
        labels = {
            'descricao': "Ação a ser Tomada:",
            'arquivo': "Anexar Arquivo (Opcional):"
        }
        widgets = {
            'descricao': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Descreva a ação realizada ou o próximo passo...'}),
            'arquivo': forms.FileInput(attrs={'class': 'form-control form-control-sm'})
        }

class ProspeccaoEditForm(forms.ModelForm):
    """ Formulário para editar os detalhes de uma prospecção existente. """
    class Meta:
        model = Prospeccao
        fields = [
            'tipo_proposta', 'duracao_meses', 
            'viagens_aproximadas', 'valor_medio_viagem', 'delegado_a'
        ]

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            if user.is_staff or user.profile.setor in ['COMERCIAL', 'ADMIN']:
                from django.contrib.auth.models import User
                self.fields['delegado_a'].queryset = User.objects.filter(profile__setor='REPRESENTANTE', is_active=True).order_by('username')
            else:
                if 'delegado_a' in self.fields:
                    del self.fields['delegado_a']

    def clean(self):
        cleaned_data = super().clean()
        viagens = cleaned_data.get('viagens_aproximadas')
        valor_medio = cleaned_data.get('valor_medio_viagem')

        if viagens and valor_medio:
            cleaned_data['valor_total'] = Decimal(viagens) * valor_medio
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.valor_total = self.cleaned_data.get('valor_total', instance.valor_total)
        if commit:
            instance.save()
        return instance