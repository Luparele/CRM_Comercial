# 📁 ARQUIVOS PRONTOS PARA SUBSTITUIÇÃO

## ✅ O QUE ESTÁ NESTA PASTA

Esta pasta contém os 4 arquivos completos e modificados, prontos para substituir os originais:

1. **views.py** → Substitua em: `app/views.py`
2. **forms.py** → Substitua em: `app/forms.py`  
3. **admin.py** → Substitua em: `app/admin.py`
4. **_navbar.html** → Substitua em: `templates/app/partials/_navbar.html`

---

## 🚀 COMO SUBSTITUIR

### Opção 1: Copiar Manualmente (Recomendado)

1. **Faça backup dos arquivos originais** (já foi feito automaticamente, mas não custa nada)
2. Abra os arquivos desta pasta no editor
3. Copie o conteúdo completo
4. Cole no arquivo original correspondente
5. Salve

### Opção 2: PowerShell (Automático)

Execute no PowerShell (na pasta do projeto):

```powershell
# Substitui todos os arquivos automaticamente
Copy-Item "aplicar\views.py" "app\views.py"
Copy-Item "aplicar\forms.py" "app\forms.py"
Copy-Item "aplicar\admin.py" "app\admin.py"
Copy-Item "aplicar\templates\app\partials\_navbar.html" "templates\app\partials\_navbar.html"

Write-Host "✅ Todos os arquivos substituídos!"
```

---

## 📋 MODIFICAÇÕES FEITAS

### 1. views.py
✅ Adicionado `GerenteRegionalRequiredMixin`
✅ Adicionado funções auxiliares de filtro (`filtrar_clientes_por_perfil`, etc)
✅ Atualizado `home_page` para redirecionar gerentes
✅ Atualizado `ClienteListView` com filtro por perfil
✅ Atualizado `ServicoListView` com filtro por perfil
✅ Atualizado `MetaListView` com filtro por perfil
✅ Atualizado dashboards (mensal, trimestral, anual) com filtros

### 2. forms.py
✅ `ProfileForm` agora inclui campo `filial_gerente`
✅ `ClienteForm.__init__` atualizado com lógica para Gerente Regional
   - Gerente só pode criar clientes da sua filial
   - Campo filial é automático e oculto

### 3. admin.py
✅ `CustomUserAdmin` atualizado
   - Adicionado `get_setor` na listagem
   - Adicionado `get_filial_gerente` na listagem
   - Gerentes aparecem com suas filiais

### 4. _navbar.html
✅ Menu **Agenda** oculto para Gerentes Regionais
✅ Menu **Prospecção** oculto para Gerentes Regionais
✅ Resto do menu permanece igual

---

## ⚠️ IMPORTANTE

Após substituir os arquivos:

1. **NÃO é necessário fazer novas migrações** (já foram aplicadas)
2. **NÃO é necessário reiniciar servidor** se já estiver rodando
3. **Recarregue a página** no navegador (Ctrl+F5)

---

## 🧪 TESTAR

Depois de substituir, teste:

1. Criar um gerente regional:
```powershell
python manage.py shell
```

```python
from django.contrib.auth.models import User
user = User.objects.create_user('gerente.sp', password='senha123')
user.profile.setor = 'GERENTE_REGIONAL'
user.profile.filial_gerente = 'MATRIZ_SP'
user.profile.save()
exit()
```

2. Rodar servidor:
```powershell
python manage.py runserver
```

3. Login: `gerente.sp` / `senha123`

4. Verificar:
- ✅ Dashboard específico
- ✅ Menus Agenda e Prospecção ocultos
- ✅ Clientes filtrados

---

## 🆘 SE ALGO DER ERRADO

Restaure os backups:
```powershell
# Os backups estão em: backups/models_backup_*.py
# E os originais continuam nos seus locais até você substituir
```

---

**Data de Criação:** 17/12/2025
**Implementação:** Gerente Regional
**Status:** ✅ Pronto para uso
