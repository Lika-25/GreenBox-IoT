from django import forms

CATEGORY_CHOICES = [
    ('network_attack', 'Мережева атака'),
    ('data_integrity', 'Цілісність даних'),
    ('unauthorized_access', 'Несанкціонований доступ'),
    ('physical_tampering', 'Фізичне втручання'),
]

PROFILE_CHOICES = [
    ('none', 'Тільки документація (без симулятора)'),
    ('spoofing', 'Підміна даних датчиків (Spoofing)'),
    ('dos', 'DoS-флуд (серія пакетів)'),
    ('auth_fail', 'Невалідний токен (Brute-force)'),
]

class MongoSecurityForm(forms.Form):
    name = forms.CharField(label="Назва загрози", widget=forms.TextInput(attrs={'class': 'form-control'}))
    category = forms.ChoiceField(label="Категорія", choices=CATEGORY_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    attack_profile = forms.ChoiceField(label="Сценарій симуляції", choices=PROFILE_CHOICES, widget=forms.Select(attrs={'class': 'form-select'}))
    severity = forms.ChoiceField(label="Рівень", choices=[
        ('low', 'Низький'), ('medium', 'Середній'), 
        ('high', 'Високий'), ('critical', 'Критичний')
    ], widget=forms.Select(attrs={'class': 'form-select'}))
    vector = forms.CharField(label="Вектор атаки / Опис", widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}))
    target_node = forms.CharField(label="Цільовий вузол", widget=forms.TextInput(attrs={'class': 'form-control'}))
    status = forms.ChoiceField(label="Статус", choices=[
        ('active', 'Активна'), ('neutralized', 'Закрита')
    ], widget=forms.Select(attrs={'class': 'form-select'}))
