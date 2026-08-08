from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string  # Importer render_to_string
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Vente, DetailVente
from GestionStocks.models import Medicament, CategorieMedicament, Stock, Notification  # Importez depuis GestionStocks
from .forms import VenteForm, DetailVenteForm
from Utilisateurs.decorators import role_required
from django.db.models import Sum, DecimalField, IntegerField
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q
import json
import logging
from django.db import transaction
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.mail import send_mail, EmailMessage
from .payments import initier_paiement, verifier_paiement
from .receipt import generer_recu_pdf

logger = logging.getLogger(__name__)

@login_required
@role_required('gestionnaire_ventes')
def pos_index(request):
    username = request.user.username
    categories = CategorieMedicament.afficheLesCategories()
    medicaments = Medicament.Medicament_disponible()
    return render(request, 'pos/index.html', {'categories': categories, 'medicaments': medicaments, 'username': username})

@login_required
@role_required('gestionnaire_ventes')
def sales_dashboard(request):
    username = request.user.username
    today = timezone.now().date()
    ventes = Vente.objects.filter(dateVente__date=today)
    total_revenue = ventes.aggregate(
        total=Coalesce(Sum('totalVente', output_field=DecimalField()), Decimal('0.00'))
    )['total']

    top_medicament = (
        DetailVente.objects.values('id_Medicaments__nom')
        .annotate(total_quantity=Sum('quantiteVendu', output_field=IntegerField()))
        .order_by('-total_quantity')
        .first()
    )

    medicament_stats = (
        DetailVente.objects.values('id_Medicaments__nom')
        .annotate(total_quantity=Sum('quantiteVendu', output_field=IntegerField()))
        .order_by('-total_quantity')[:5]
    )

    top_sale = ventes.order_by('-totalVente').first()

    top_sales = ventes.values('dateVente', 'totalVente').order_by('dateVente')

    # Sérialiser les données en JSON
    top_sales_json = json.dumps(list(top_sales), default=str)
    medicament_stats_json = json.dumps(list(medicament_stats), default=str)

    return render(request, 'sales_dashboard.html', {
        'ventes': ventes,
        'total_revenue': total_revenue,
        'top_medicament': top_medicament,
        'medicament_stats': medicament_stats_json,  # Passer les données sérialisées
        'top_sales': top_sales_json,  # Passer les données sérialisées
        'top_sale': top_sale,
        'username': username,
    })


@login_required
@role_required('gestionnaire_ventes')
def ventes_index(request):
    username = request.user.username
    today = timezone.now().date()
    ventes = Vente.objects.filter(dateVente__date=today)
    return render(request, 'ventes/index.html', {'ventes': ventes, 'username': username})


@login_required
@role_required('gestionnaire_ventes')
def search_ventes(request):
    if request.method == 'POST':
        query = request.POST.get('query')
        ventes = Vente.objects.filter(
            Q(id_User__username__icontains=query) |
            Q(dateVente__icontains=query) |
            Q(totalVente__icontains=query)
        ).values('id_Vente', 'id_User__username', 'dateVente', 'totalVente')
        return JsonResponse({'ventes': list(ventes)})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@role_required('gestionnaire_ventes')
def vente_detail(request, id):
    try:
        vente = Vente.objects.get(id_Vente=id)
        details = DetailVente.objects.filter(id_Vente=vente).select_related('id_Medicaments')

        details_list = []
        total_html = 0
        for detail in details:
            prix_unitaire = float(detail.sousTotal) / detail.quantiteVendu if detail.quantiteVendu > 0 else 0
            details_list.append({
                'medicament': detail.id_Medicaments.nom,
                'quantite': detail.quantiteVendu,
                'prix_unitaire': prix_unitaire,
                'total': float(detail.sousTotal)
            })
            total_html += float(detail.sousTotal)

        moyen_paiement = dict(Vente.MOYEN_PAIEMENT_CHOICES).get(vente.moyen_paiement, vente.moyen_paiement)
        statut_paiement = dict(Vente.STATUT_PAIEMENT_CHOICES).get(vente.statut_paiement, vente.statut_paiement)

        modal_content = f"""
        <div class="container">
            <div class="row mb-3">
                <div class="col">
                    <strong>Numéro de vente:</strong> {vente.id_Vente}
                </div>
                <div class="col">
                    <strong>Date:</strong> {vente.dateVente.strftime("%d/%m/%Y %H:%M")}
                </div>
            </div>
            <div class="row mb-3">
                <div class="col">
                    <strong>Moyen de paiement:</strong> {moyen_paiement}
                </div>
                <div class="col">
                    <strong>Statut paiement:</strong> {statut_paiement}
                </div>
            </div>
            <div class="row mb-3">
                <div class="col">
                    <strong>Référence paiement:</strong> {vente.reference_paiement or 'N/A'}
                </div>
            </div>
            <table class="table">
                <thead>
                    <tr>
                        <th>Médicament</th>
                        <th>Quantité</th>
                        <th>Prix unitaire</th>
                        <th>Total</th>
                    </tr>
                </thead>
                <tbody>
        """

        for detail in details_list:
            modal_content += f"""
                    <tr>
                        <td>{detail['medicament']}</td>
                        <td>{detail['quantite']}</td>
                        <td>{detail['prix_unitaire']:.2f}</td>
                        <td>{detail['total']:.2f}</td>
                    </tr>
            """

        modal_content += f"""
                </tbody>
                <tfoot>
                    <tr>
                        <td colspan="3" class="text-right"><strong>Total</strong></td>
                        <td><strong>{total_html:.2f}</strong></td>
                    </tr>
                </tfoot>
            </table>
        </div>
        """

        return JsonResponse({
            'modal_content': modal_content,
            'vente_id': vente.id_Vente,
            'date_vente': vente.dateVente.strftime("%Y-%m-%d %H:%M:%S"),
            'total_vente': float(vente.totalVente),
            'moyen_paiement': moyen_paiement,
            'statut_paiement': statut_paiement,
            'reference_paiement': vente.reference_paiement,
            'details': details_list
        })
    except Vente.DoesNotExist:
        return JsonResponse({
            'error': 'Vente non trouvée'
        }, status=404)
    except Exception as e:
        logger.error(f"Erreur dans la vue vente_detail : {e}")
        return JsonResponse({
            'error': 'Une erreur est survenue lors de la récupération des détails de la vente.'
        }, status=500)


@login_required
@role_required('gestionnaire_ventes')
def filter_by_category(request):
    if request.method == 'POST':
        category_id = request.POST.get('category_id')
        medicaments = Medicament.objects.filter(
            id_Categorie=category_id,
            stock__quantite__gt=0,
            est_cachee=False
        ).distinct().values('id_Medicament', 'nom', 'description', 'prixUnitaire', 'image')
        return JsonResponse({'medicaments': list(medicaments)})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@role_required('gestionnaire_ventes')
def search_medicaments(request):
    if request.method == 'POST':
        query = request.POST.get('query')
        medicaments = Medicament.objects.filter(
            nom__icontains=query,
            stock__quantite__gt=0,
            est_cachee=False
        ).distinct().values('id_Medicament', 'nom', 'description', 'prixUnitaire', 'image')
        return JsonResponse({'medicaments': list(medicaments)})
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@role_required('gestionnaire_ventes')
def add_to_cart(request):
    if request.method == 'POST':
        medicament_id = request.POST.get('medicament_id')
        medicament = get_object_or_404(Medicament, id_Medicament=medicament_id)
        return JsonResponse({'status': 'success', 'name': medicament.nom, 'price': str(medicament.prixUnitaire)})
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})


@login_required
@role_required('gestionnaire_ventes')
def check_stock(request):
    if request.method == 'POST':
        medicament_id = request.POST.get('medicament_id')
        quantite = int(request.POST.get('quantite', 0))

        try:
            stock = Stock.objects.get(medicament_id=medicament_id)
            if stock.quantite >= quantite:
                return JsonResponse({
                    'status': 'success',
                    'available': True,
                    'stock': stock.quantite,
                    'can_sell': quantite
                })
            elif stock.quantite > 0:
                return JsonResponse({
                    'status': 'warning',
                    'available': True,
                    'message': f'Stock insuffisant. Seuls {stock.quantite} unités sont disponibles. Voulez-vous continuer avec cette quantité ?',
                    'stock': stock.quantite,
                    'can_sell': stock.quantite
                })
            else:
                return JsonResponse({
                    'status': 'error',
                    'available': False,
                    'message': 'Stock épuisé pour ce médicament',
                    'stock': 0,
                    'can_sell': 0
                })
        except Stock.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'available': False,
                'message': 'Aucun stock disponible pour ce médicament',
                'stock': 0,
                'can_sell': 0
            })
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})


@login_required
@role_required('gestionnaire_ventes')
def finalize_sale(request):
    """
    Finalise une vente.

    Moyens directs (espèces, mobile_money, carte_bancaire, autre) :
    la vente est enregistrée immédiatement avec un statut 'paye'.

    FedaPay / KKPay : une transaction est initiée via la passerelle.
    La vente est créée en 'en_attente' avec une référence ; le paiement
    est confirmé via 'confirmer_paiement' (webhook/callback).
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Méthode non autorisée'})

    try:
        cart_data = json.loads(request.POST.get('cart', '[]'))
        client_email = (request.POST.get('client_email') or '').strip()
        moyen_paiement = (request.POST.get('moyen_paiement') or 'especes').strip()
        telephone = (request.POST.get('telephone') or '').strip()

        if not cart_data:
            return JsonResponse({'status': 'error', 'message': 'Le panier est vide'})

        moyens_directs = {'especes', 'mobile_money', 'carte_bancaire', 'autre'}
        est_direct = moyen_paiement in moyens_directs

        with transaction.atomic():
            total_vente = Decimal('0.00')
            vente = Vente.objects.create(
                totalVente=total_vente,
                dateVente=timezone.now(),
                id_User=request.user,
                moyen_paiement=moyen_paiement,
                statut_paiement='paye' if est_direct else 'en_attente',
            )

            for item in cart_data:
                medicament = Medicament.objects.select_for_update().get(id_Medicament=item['id'])
                stock = Stock.objects.select_for_update().get(medicament=medicament)

                if stock.quantite < item['quantity']:
                    raise ValidationError(f"Stock insuffisant pour {medicament.nom}")

                sous_total = Decimal(str(item['quantity'])) * Decimal(str(item['price']))

                DetailVente.objects.create(
                    id_Vente=vente,
                    id_Medicaments=medicament,
                    quantiteVendu=item['quantity'],
                    sousTotal=sous_total
                )

                total_vente += sous_total

                # Déduire le stock immédiatement pour les moyens directs.
                # Pour les passerelles, le stock est déduit à la confirmation.
                if est_direct:
                    stock.quantite -= item['quantity']
                    stock.save()

                    if stock.quantite <= stock.seuil_alerte:
                        if stock.quantite == 0:
                            medicament.est_vendu = False
                            medicament.save()
                        Notification.objects.create(
                            message=f"Stock bas pour {medicament.nom}: {stock.quantite} restants",
                            type_notification="alerte_stock"
                        )

            vente.totalVente = total_vente
            vente.save()

        # Pour FedaPay / KKPay : initier le paiement après création de la vente
        if not est_direct:
            result = initier_paiement(
                moyen_paiement=moyen_paiement,
                montant=float(total_vente),
                description=f"Vente #{vente.id_Vente} - GestionPharmacie",
                telephone=telephone,
                email=client_email,
            )
            if not result.get('success'):
                vente.statut_paiement = 'echoue'
                vente.save()
                return JsonResponse({
                    'status': 'error',
                    'message': result.get('message', "Impossible d'initier le paiement.")
                })

            reference = result.get('reference') or result.get('token') or result.get('id_transaction')
            payment_url = result.get('payment_url')
            vente.reference_paiement = reference
            vente.save()

            # Mode sandbox : considérer le paiement comme confirmé immédiatement
            if result.get('sandbox'):
                _confirmer_vente(vente)
                return JsonResponse({
                    'status': 'success',
                    'message': 'Vente finalisée avec succès (paiement simulé)',
                    'vente_id': vente.id_Vente,
                    'total': float(total_vente),
                    'moyen_paiement': moyen_paiement,
                    'reference': reference,
                    'payment_url': payment_url,
                })

            return JsonResponse({
                'status': 'pending',
                'message': 'Paiement en attente de confirmation.',
                'vente_id': vente.id_Vente,
                'total': float(total_vente),
                'moyen_paiement': moyen_paiement,
                'reference': reference,
                'payment_url': payment_url,
            })

        # Envoi email au client (moyens directs, après transaction)
        if client_email:
            _envoyer_receipt_email(vente, client_email)

        return JsonResponse({
            'status': 'success',
            'message': 'Vente finalisée avec succès',
            'vente_id': vente.id_Vente,
            'total': float(total_vente),
            'moyen_paiement': moyen_paiement,
            'reference': vente.reference_paiement,
        })

    except ValidationError as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        })
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Format de panier invalide'
        })
    except Exception as e:
        logger.error(f"Erreur lors de la finalisation de la vente: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': 'Une erreur est survenue lors de la finalisation de la vente'
        })


def _confirmer_vente(vente):
    """
    Déduit le stock pour une vente "en_attente" et la marque comme payée.
    Appelée après confirmation du paiement (webhook/callback/sandbox).
    """
    with transaction.atomic():
        vente = Vente.objects.select_for_update().get(id_Vente=vente.id_Vente)
        if vente.statut_paiement == 'paye':
            return

        details = DetailVente.objects.select_for_update().filter(id_Vente=vente).select_related('id_Medicaments')
        for detail in details:
            medicament = detail.id_Medicaments
            stock = Stock.objects.select_for_update().get(medicament=medicament)
            stock.quantite -= detail.quantiteVendu
            stock.save()

            if stock.quantite <= stock.seuil_alerte:
                if stock.quantite == 0:
                    medicament.est_vendu = False
                    medicament.save()
                Notification.objects.create(
                    message=f"Stock bas pour {medicament.nom}: {stock.quantite} restants",
                    type_notification="alerte_stock"
                )

        vente.statut_paiement = 'paye'
        vente.save()
        logger.info(f"Vente {vente.id_Vente} confirmée comme payée.")


def _envoyer_receipt_email(vente, client_email):
    """Envoie un reçu PDF par email au client après une vente confirmée."""
    try:
        details = DetailVente.objects.filter(id_Vente=vente).select_related('id_Medicaments')
        lines = []
        pdf_details = []
        for d in details:
            prix_unitaire = float(d.sousTotal) / d.quantiteVendu if d.quantiteVendu > 0 else 0
            lines.append(f"- {d.id_Medicaments.nom} | Qté: {d.quantiteVendu} | Total: {d.sousTotal}")
            pdf_details.append({
                'medicament': d.id_Medicaments.nom,
                'quantite': d.quantiteVendu,
                'prix_unitaire': prix_unitaire,
                'total': float(d.sousTotal),
            })

        moyen_paiement = dict(Vente.MOYEN_PAIEMENT_CHOICES).get(vente.moyen_paiement, vente.moyen_paiement)
        subject = f"Reçu de vente - Vente #{vente.id_Vente}"
        message = (
            f"Bonjour,\n\n"
            f"Votre vente a été enregistrée avec succès.\n"
            f"Numéro de vente : {vente.id_Vente}\n"
            f"Date : {vente.dateVente.strftime('%d/%m/%Y %H:%M')}\n"
            f"Moyen de paiement : {moyen_paiement}\n"
            f"Référence paiement : {vente.reference_paiement or 'N/A'}\n"
            f"\nDétails :\n" + "\n".join(lines) +
            f"\n\nTotal payé : {vente.totalVente}\n\n"
f"Votre reçu détaillé est joint en pièce jointe (PDF).\n\n"
            f"Merci pour votre confiance."
        )

# Générer le reçu PDF
        pdf_bytes = generer_recu_pdf(vente, pdf_details, client_email=client_email)
        pdf_filename = f"recu_vente_{vente.id_Vente}.pdf"

        email = EmailMessage(
            subject=subject,
            body=message,
            from_email=None,
            to=[client_email],
        )
        email.attach(pdf_filename, pdf_bytes, 'application/pdf')
        email.send(fail_silently=True)
    except Exception as e:
        logger.error(f"Erreur envoi email reçu: {e}")


@login_required
@role_required('gestionnaire_ventes')
def payer_vente(request):
    """
    Initie le paiement pour une vente déjà créée (statut en_attente).
    Retourne le JSON avec l'URL de paiement.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Méthode non autorisée'})

    try:
        vente_id = request.POST.get('vente_id')
        telephone = (request.POST.get('telephone') or '').strip()
        vente = Vente.objects.get(id_Vente=vente_id)

        if vente.statut_paiement == 'paye':
            return JsonResponse({'status': 'error', 'message': 'Cette vente est déjà payée.'})

        result = initier_paiement(
            moyen_paiement=vente.moyen_paiement,
            montant=float(vente.totalVente),
            description=f"Vente #{vente.id_Vente} - GestionPharmacie",
            telephone=telephone,
        )

        if not result.get('success'):
            return JsonResponse({'status': 'error', 'message': result.get('message', "Erreur paiement")})

        reference = result.get('reference') or result.get('token') or result.get('id_transaction')
        vente.reference_paiement = reference
        vente.save()

        if result.get('sandbox'):
            _confirmer_vente(vente)
            return JsonResponse({
                'status': 'success',
                'message': 'Paiement confirmé (simulation).',
                'vente_id': vente.id_Vente,
            })

        return JsonResponse({
            'status': 'pending',
            'message': 'Paiement en attente.',
            'vente_id': vente.id_Vente,
            'payment_url': result.get('payment_url'),
            'reference': reference,
        })
    except Vente.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Vente introuvable'})
    except Exception as e:
        logger.error(f"Erreur payer_vente: {e}")
        return JsonResponse({'status': 'error', 'message': 'Erreur lors de l\'initiation du paiement'})


def confirmer_paiement(request):
    """
    Callback/webhook appelé par FedaPay / KKPay pour confirmer un paiement.
    En mode sandbox, il peut être appelé manuellement pour simuler la confirmation.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Méthode non autorisée'})

    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body.decode('utf-8'))
        else:
            data = request.POST

        vente_id = data.get('vente_id') or data.get('reference') or data.get('transaction_id')
        transaction_id = data.get('transaction_id') or data.get('token') or data.get('reference')

        vente = None
        if str(vente_id).isdigit():
            vente = Vente.objects.filter(id_Vente=vente_id).first()
        if vente is None and transaction_id:
            vente = Vente.objects.filter(reference_paiement=transaction_id).first()

        if vente is None:
            return JsonResponse({'status': 'error', 'message': 'Vente introuvable'}, status=404)

        result = verifier_paiement(vente.moyen_paiement, transaction_id or vente.reference_paiement)

        if not result.get('success'):
            return JsonResponse({'status': 'error', 'message': result.get('message', 'Erreur de vérification')}, status=502)

        status = result.get('status')
        if status == 'paye':
            _confirmer_vente(vente)
            return JsonResponse({'status': 'success', 'message': 'Paiement confirmé', 'vente_id': vente.id_Vente})
        elif status == 'echoue':
            vente.statut_paiement = 'echoue'
            vente.save()
            return JsonResponse({'status': 'error', 'message': 'Paiement échoué', 'vente_id': vente.id_Vente}, status=400)
        elif status == 'annule':
            vente.statut_paiement = 'annule'
            vente.save()
            return JsonResponse({'status': 'error', 'message': 'Paiement annulé', 'vente_id': vente.id_Vente}, status=400)
        else:
            return JsonResponse({'status': 'pending', 'message': 'Paiement toujours en attente', 'vente_id': vente.id_Vente})

    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'JSON invalide'}, status=400)
    except Exception as e:
        logger.error(f"Erreur confirmer_paiement: {e}")
        return JsonResponse({'status': 'error', 'message': 'Erreur interne'}, status=500)


@login_required
def export_sales_stats(request):
    # Exporte les statistiques des ventes du jour en CSV
    if not request.user.is_authenticated:
        # le projet exige login via decorators ailleurs, mais on sécurise
        return render(request, 'login.html')

    today = timezone.now().date()
    ventes = Vente.objects.filter(dateVente__date=today).order_by('dateVente')

    # Agrégation par médicament
    medicament_stats = (
        DetailVente.objects.filter(id_Vente__in=ventes)
        .values('id_Medicaments__nom')
        .annotate(total_quantity=Sum('quantiteVendu', output_field=IntegerField()))
        .order_by('-total_quantity')
    )

    # CSV en réponse
    import csv
    from django.http import HttpResponse

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="ventes_stats_{today}.csv"'

    writer = csv.writer(response)
    writer.writerow(['date', str(today)])
    writer.writerow([])
    writer.writerow(['vente_id', 'user', 'date_vente', 'total', 'moyen_paiement', 'statut_paiement'])

    for v in ventes:
        writer.writerow([
            v.id_Vente,
            getattr(v.id_User, 'username', ''),
            v.dateVente.strftime('%Y-%m-%d %H:%M:%S'),
            v.totalVente,
            v.get_moyen_paiement_display() if hasattr(v, 'get_moyen_paiement_display') else v.moyen_paiement,
            v.get_statut_paiement_display() if hasattr(v, 'get_statut_paiement_display') else v.statut_paiement,
        ])

    writer.writerow([])
    writer.writerow(['medicament', 'quantite_vendue_totale'])
    for row in medicament_stats:
        writer.writerow([row['id_Medicaments__nom'], row['total_quantity']])

    return response


def check_auth(request):
    return JsonResponse({
        'authenticated': request.user.is_authenticated,
        'username': request.user.username if request.user.is_authenticated else None
    })
