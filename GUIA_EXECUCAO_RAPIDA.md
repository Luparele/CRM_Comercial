# 🚀 GUIA DE EXECUÇÃO RÁPIDA - MODO AGENTE

## ⚠️ LIMITAÇÃO TÉCNICA ENCONTRADA

Infelizmente, o sistema de arquivos MCP não consegue acessar diretamente:
```
C:\Users\Segurança\Documents\CRM Comercial
```

O problema é o caractere especial "ç" no caminho. O MCP trabalha melhor com caminhos Unix-style.

---

## ✅ SOLUÇÃO: EXECUÇÃO MANUAL ASSISTIDA

Criei um **script Python automatizado** que fará TUDO por você!

### PASSO 1: Baixar os Arquivos

Baixe todos os arquivos que criei para o seu computador:
- ✅ `aplicar_gerente_regional.py` (script principal)
- ✅ `GUIA_IMPLEMENTACAO_GERENTE_REGIONAL.md`
- ✅ `criar_gerentes_regionais.py`
- ✅ `dashboard_gerente_regional.html`

### PASSO 2: Copiar Script para o Projeto

1. Copie o arquivo `aplicar_gerente_regional.py` para:
   ```
   C:\Users\Segurança\Documents\CRM Comercial\
   ```

2. Abra o PowerShell no diretório do projeto:
   ```powershell
   cd "C:\Users\Segurança\Documents\CRM Comercial"
   ```

3. Ative o ambiente virtual:
   ```powershell
   .\venv\Scripts\activate
   ```

### PASSO 3: Executar Script Automatizado

Execute o script que fará TODAS as alterações:

```powershell
python aplicar_gerente_regional.py
```

**O script fará automaticamente:**
- ✅ Backup completo do projeto
- ✅ Atualização do `app/models.py`
- ✅ Criação da migração `0008_adiciona_gerente_regional.py`
- ✅ Criação do template `dashboard_gerente_regional.html`
- ✅ Criação do script `criar_gerentes_regionais.py`

### PASSO 4: Executar Migração

```powershell
python manage.py migrate
```

### PASSO 5: Alterações Manuais Restantes

O script avisa quais arquivos precisam de edição manual. Use os exemplos do guia:

#### A) `app/views.py`
No INÍCIO do arquivo (após imports), adicione:

```python
# ============================================================================
# MIXINS DE CONTROLE DE ACESSO - GERENTE REGIONAL
# ============================================================================

class GerenteRegionalRequiredMixin(UserPassesTestMixin):
    """ Permite acesso para Gerentes Regionais, Comercial, Admin e Staff """
    def test_func(self):
        u = self.request.user
        return u.is_active and (
            u.is_staff or 
            u.profile.tem_acesso_gestao or 
            u.profile.is_gerente_regional
        )

def filtrar_clientes_por_perfil(user):
    """Retorna queryset de clientes baseado no perfil"""
    if user.profile.is_representante:
        return Cliente.objects.filter(cadastrado_por=user)
    elif user.profile.is_gerente_regional:
        return Cliente.objects.filter(filial=user.profile.filial_gerente)
    else:
        return Cliente.objects.all()

def filtrar_servicos_por_perfil(user):
    """Retorna queryset de serviços baseado no perfil"""
    if user.profile.is_representante:
        return Servico.objects.filter(fechado_por=user)
    elif user.profile.is_gerente_regional:
        return Servico.objects.filter(cliente__filial=user.profile.filial_gerente)
    else:
        return Servico.objects.all()

def filtrar_metas_por_perfil(user):
    """Retorna queryset de metas baseado no perfil"""
    if user.profile.is_representante:
        return Meta.objects.filter(cliente__cadastrado_por=user)
    elif user.profile.is_gerente_regional:
        return Meta.objects.filter(cliente__filial=user.profile.filial_gerente)
    else:
        return Meta.objects.all()
```

Depois, atualize a função `home_page`:

```python
@login_required
def home_page(request):
    user = request.user
    profile = user.profile
    
    # Gerentes Regionais veem dashboard específico
    if profile.is_gerente_regional:
        return render(request, 'app/dashboard_gerente_regional.html', {
            'filial': profile.get_filial_gerente_display()
        })
    
    # Representantes veem apenas seus dados
    if profile.is_representante:
        return render(request, 'app/dashboard_representante.html')
    
    # Comercial/Admin/Financeiro veem visão geral
    return render(request, 'app/dashboard_admin.html')
```

E atualize as views de lista (exemplo ClienteListView):

```python
class ClienteListView(LoginRequiredMixin, GerenteRegionalRequiredMixin, ListView):
    # ... código existente ...
    
    def get_queryset(self):
        qs = filtrar_clientes_por_perfil(self.request.user)
        qs = qs.order_by('razao_social')
        
        # Filtro de busca
        busca = self.request.GET.get('busca')
        if busca:
            qs = qs.filter(Q(razao_social__icontains=busca) | Q(cnpj__icontains=busca))
        
        return qs
```

*Replique para ServicoListView e MetaListView*

#### B) `app/forms.py`

Atualize `ProfileForm`:

```python
class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ('telefone', 'setor', 'filial_gerente', 'status')  # ← Adicionar filial_gerente
        widgets = {
            'setor': forms.Select(attrs={'class': 'form-select'}),
            'filial_gerente': forms.Select(attrs={'class': 'form-select'}),  # ← Novo
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
```

Atualize `ClienteForm.__init__`:

```python
def __init__(self, *args, **kwargs):
    self.user = kwargs.pop('user', None)
    super().__init__(*args, **kwargs)
    
    self.fields['cadastrado_por'].queryset = User.objects.filter(
        is_active=True, 
        profile__setor='REPRESENTANTE'
    ).order_by('username')
    
    if self.user:
        # NOVO: Gerente Regional
        if self.user.profile.is_gerente_regional:
            self.fields['filial'].initial = self.user.profile.filial_gerente
            self.fields['filial'].widget = forms.HiddenInput()
            self.fields['filial'].disabled = True
        
        elif self.user.profile.is_representante:
            del self.fields['cadastrado_por']
        else:
            self.fields['cadastrado_por'].required = True
```

#### C) `app/admin.py`

Atualize o `ProfileAdmin`:

```python
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'setor', 'filial_gerente', 'telefone', 'status')  # ← Adicionar
    list_filter = ('setor', 'filial_gerente', 'status')  # ← Adicionar
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    
    fieldsets = (
        ('Informações do Usuário', {
            'fields': ('user', 'telefone', 'status')
        }),
        ('Setor e Permissões', {
            'fields': ('setor', 'filial_gerente', 'eh_representante'),  # ← Adicionar
            'description': 'A filial é obrigatória apenas para Gerentes Regionais.'
        }),
    )
```

#### D) `templates/app/partials/_navbar.html`

Adicione verificações nos menus:

```django
<!-- Menu Agenda - Ocultar para Gerentes -->
{% if not user.profile.is_gerente_regional and not user.profile.is_financeiro %}
<li class="nav-item">
    <a class="nav-link" href="{% url 'app:agenda' %}">
        <i class="bi bi-calendar-check"></i> Agenda
    </a>
</li>
{% endif %}

<!-- Menu Prospecção - Ocultar para Gerentes -->
{% if not user.profile.is_gerente_regional and not user.profile.is_financeiro %}
<li class="nav-item">
    <a class="nav-link" href="{% url 'app:prospeccao' %}">
        <i class="bi bi-funnel"></i> Prospecção
    </a>
</li>
{% endif %}
```

### PASSO 6: Criar Gerentes de Teste

```powershell
python manage.py shell < criar_gerentes_regionais.py
```

Isso criará 3 gerentes:
- **gerente.sp** (Matriz SP)
- **gerente.pb** (Filial PB)
- **gerente.go** (Filial GO)

Senha: `senha123`

### PASSO 7: Testar

```powershell
python manage.py runserver
```

Acesse: http://127.0.0.1:8000

Login: `gerente.sp` / Senha: `senha123`

**Verifique:**
- ✅ Dashboard específico aparece
- ✅ Apenas dados da Matriz SP
- ✅ Menu Agenda NÃO aparece
- ✅ Menu Prospecção NÃO aparece

---

## 📊 RESUMO DO QUE O SCRIPT FAZ

### Automaticamente:
1. ✅ Backup completo
2. ✅ Atualiza `models.py` completamente
3. ✅ Cria migração
4. ✅ Cria template dashboard
5. ✅ Cria script de gerentes

### Manualmente (com exemplos acima):
6. ⚠️ Atualizar `views.py` (mixins, helpers, home_page, listas)
7. ⚠️ Atualizar `forms.py` (ProfileForm, ClienteForm)
8. ⚠️ Atualizar `admin.py` (ProfileAdmin)
9. ⚠️ Atualizar `_navbar.html` (ocultar menus)

---

## 🎯 TEMPO ESTIMADO

- **Execução do script**: 1 minuto
- **Alterações manuais**: 30-45 minutos
- **Testes**: 15 minutos

**TOTAL: ~1 hora**

---

## 📞 SUPORTE

Se encontrar problemas:

1. Consulte `GUIA_IMPLEMENTACAO_GERENTE_REGIONAL.md` (detalhado)
2. Restaure do backup se necessário
3. Verifique os logs do Django

---

## ✅ CHECKLIST DE VALIDAÇÃO

Após executar tudo, verifique:

- [ ] Backup criado em `backups/`
- [ ] `models.py` tem campo `filial_gerente`
- [ ] Migração executada sem erros
- [ ] Template `dashboard_gerente_regional.html` existe
- [ ] Gerentes criados via script
- [ ] Login como gerente funciona
- [ ] Dashboard mostra apenas dados da filial
- [ ] Menus Agenda e Prospecção ocultos
- [ ] Clientes filtrados por filial
- [ ] Serviços filtrados por filial
- [ ] Metas filtradas por filial

---

**Boa implementação! 🚀**
