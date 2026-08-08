from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.contrib import messages
from django.views.decorators.http import require_http_methods

from .models import Utilisateur
from .forms_parametrage import GestionnaireForm


@login_required
def parametrage_home(request):
    if not request.user.is_superuser:
        # Restriction demandée: seulement superuser
        messages.error(request, "Accès refusé.")
        return redirect('login')

    gestionnaires_stocks = Utilisateur.objects.filter(role='gestionnaire_stocks')
    gestionnaires_ventes = Utilisateur.objects.filter(role='gestionnaire_ventes')
    vendeurs = Utilisateur.objects.filter(role='vendeur')

    return render(
        request,
        'parametrage/home.html',
        {
            'gestionnaires_stocks': gestionnaires_stocks,
            'gestionnaires_ventes': gestionnaires_ventes,
            'vendeurs': vendeurs,
        },
    )


@login_required
def parametrage_add_stock_manager(request):
    if not request.user.is_superuser:
        messages.error(request, "Accès refusé.")
        return redirect('login')

    if request.method == 'POST':
        form = GestionnaireForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.role = 'gestionnaire_stocks'
            user.save()
            messages.success(request, "Gestionnaire stocks ajouté avec succès.")
            return redirect('parametrage_home')
    else:
        form = GestionnaireForm(initial={'role': 'gestionnaire_stocks'})

    return render(request, 'parametrage/add_manager.html', {'form': form, 'role': 'gestionnaire_stocks'})


@login_required
def parametrage_add_sales_manager(request):

    if not request.user.is_superuser:
        messages.error(request, "Accès refusé.")
        return redirect('login')

    if request.method == 'POST':
        form = GestionnaireForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.role = 'gestionnaire_ventes'
            user.save()
            messages.success(request, "Gestionnaire ventes ajouté avec succès.")
            return redirect('parametrage_home')
    else:
        form = GestionnaireForm(initial={'role': 'gestionnaire_ventes'})

    return render(request, 'parametrage/add_manager.html', {'form': form, 'role': 'gestionnaire_ventes'})


@login_required
def parametrage_add_vendeur(request):
    if not request.user.is_superuser:
        messages.error(request, "Accès refusé.")
        return redirect('login')

    if request.method == 'POST':
        form = GestionnaireForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.role = 'vendeur'
            user.save()
            messages.success(request, "Vendeur ajouté avec succès.")
            return redirect('parametrage_home')
    else:
        form = GestionnaireForm(initial={'role': 'vendeur'})

    return render(request, 'parametrage/add_manager.html', {'form': form, 'role': 'vendeur'})


@login_required
def parametrage_delete_user(request, user_id: int):
    if not request.user.is_superuser:
        messages.error(request, "Accès refusé.")
        return redirect('login')

    try:
        u = Utilisateur.objects.get(id=user_id)
    except Utilisateur.DoesNotExist:
        raise Http404

    # On n'empêche pas de supprimer un superuser, mais ça peut être dangereux.
    if u.id == request.user.id:
        messages.error(request, "Impossible de supprimer le compte actuellement connecté.")
        return redirect('parametrage_home')

    u.delete()
    messages.success(request, "Compte supprimé.")
    return redirect('parametrage_home')

