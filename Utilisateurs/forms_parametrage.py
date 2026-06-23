from django import forms
from django.contrib.auth.password_validation import validate_password
from .models import Utilisateur


class GestionnaireForm(forms.ModelForm):
    """Formulaire pour créer un utilisateur gestionnaire (stocks ou ventes)."""

    password = forms.CharField(widget=forms.PasswordInput, label='Mot de passe')
    password_confirm = forms.CharField(widget=forms.PasswordInput, label='Confirmer le mot de passe')

    class Meta:
        model = Utilisateur
        fields = [
            'username',
            'email',
            'phone',
            'role',
            'password',
            'password_confirm',
        ]

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password')
        p2 = cleaned.get('password_confirm')

        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")

        # validate_password peut lever ValidationError
        if p1:
            validate_password(p1)

        return cleaned

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if Utilisateur.objects.filter(username=username).exists():
            raise forms.ValidationError("Ce nom d'utilisateur existe déjà.")
        return username

