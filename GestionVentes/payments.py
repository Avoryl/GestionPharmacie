"""
Service de paiement pour GestionPharmacie.

Intégrations :
- FedaPay  : https://docs.fedapay.com
- KKPay    : API configurable (endpoint/marche modifiable)

En mode "sandbox" (PAYMENT_SANDBOX_MODE=True, défaut en développement),
les appels API réels sont simulés afin de ne pas nécessiter de clés réelles.
Pour passer en production, définissez PAYMENT_SANDBOX_MODE=False et
renseignez vos clés API dans les variables d'environnement / settings.py.

Ce module n'utilise QUE la bibliothèque standard (urllib) pour éviter toute
dépendance externe.
"""

import json
import logging
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import urljoin

from django.conf import settings

logger = logging.getLogger(__name__)


def _http_request_json(url, method='GET', payload=None, headers=None, timeout=30):
    """
    Effectue une requête HTTP(S) et retourne le JSON de la réponse.
    Retourne un tuple (success, data_or_error).
    """
    data = None
    if payload is not None:
        data = json.dumps(payload).encode('utf-8')

    req = Request(url, data=data, method=method, headers=headers or {})
    try:
        with urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode('utf-8')
            if not body:
                return True, {}
            return True, json.loads(body)
    except HTTPError as e:
        body = e.read().decode('utf-8', errors='ignore')
        logger.error(f"HTTPError {e.code} sur {url}: {body}")
        return False, {'error': body or str(e), 'status_code': e.code}
    except (URLError, ValueError, OSError) as e:
        logger.error(f"Erreur réseau sur {url}: {e}")
        return False, {'error': str(e)}


def _get_headers(api_key=None, extra=None):
    """Construit les en-têtes HTTP de base pour les API de paiement."""
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'User-Agent': 'GestionPharmacie/1.0',
    }
    if api_key:
        headers['Authorization'] = f'Bearer {api_key}'
    if extra:
        headers.update(extra)
    return headers


class FedaPayService:
    """Intégration du paiement via FedaPay."""

    def __init__(self):
        self.secret_key = getattr(settings, 'FEDAPAY_SECRET_KEY', None)
        self.public_key = getattr(settings, 'FEDAPAY_PUBLIC_KEY', None)
        self.api_url = getattr(settings, 'FEDAPAY_API_URL', 'https://api.fedapay.com')
        self.sandbox = getattr(settings, 'PAYMENT_SANDBOX_MODE', True)

    def initier_paiement(self, montant, description, telephone=None, customer_email=None, currency=None):
        """
        Initialise une transaction FedaPay.

        Retourne un dict avec le token/payment_url ou une erreur.
        """
        currency = currency or getattr(settings, 'PAYMENT_CURRENCY', 'XOF')

        if self.sandbox:
            # Simulation en mode développement
            token = f"fdp_sandbox_{uuid.uuid4().hex[:16]}"
            return {
                'success': True,
                'sandbox': True,
                'token': token,
                'payment_url': f"{self.api_url}/checkout/{token}",
                'id_transaction': token,
                'message': 'Paiement FedaPay simulé (mode sandbox).',
            }

        payload = {
            'amount': str(montant),
            'currency': {'iso': currency},
            'description': description[:255],
            'callback_url': getattr(settings, 'PAYMENT_CALLBACK_URL', ''),
        }
        if customer_email:
            payload['customer'] = {'email': customer_email}
        if telephone:
            payload['phone_number'] = telephone

        ok, data = _http_request_json(
            urljoin(self.api_url, '/v1/transactions'),
            method='POST',
            payload=payload,
            headers=_get_headers(self.secret_key),
        )
        if not ok:
            return {'success': False, 'message': f"Erreur FedaPay : {data.get('error', 'inconnue')}"}

        transaction = data.get('transaction', data)
        return {
            'success': True,
            'token': transaction.get('token'),
            'payment_url': transaction.get('payment_url'),
            'id_transaction': transaction.get('id'),
            'message': 'Transaction FedaPay initialisée.',
        }

    def verifier_paiement(self, transaction_id):
        """
        Vérifie le statut d'une transaction FedaPay.
        Retourne un dict avec 'status' (paye / echec / en_attente / inconnu).
        """
        if self.sandbox:
            # En sandbox, on considère le paiement comme payé après vérification.
            return {'success': True, 'status': 'paye', 'sandbox': True}

        ok, data = _http_request_json(
            urljoin(self.api_url, f'/v1/transactions/{transaction_id}'),
            method='GET',
            headers=_get_headers(self.secret_key),
        )
        if not ok:
            return {'success': False, 'status': 'inconnu', 'message': data.get('error', 'inconnue')}

        transaction = data.get('transaction', data)
        status = str(transaction.get('status', '')).lower()
        mapping = {
            'approved': 'paye',
            'success': 'paye',
            'failed': 'echec',
            'cancelled': 'annule',
            'pending': 'en_attente',
        }
        return {'success': True, 'status': mapping.get(status, 'en_attente'), 'raw_status': status}


class KKPayService:
    """Intégration du paiement via KKPay (API configurable)."""

    def __init__(self):
        self.api_url = getattr(settings, 'KKPAY_API_URL', 'https://api.kkpay.com')
        self.api_key = getattr(settings, 'KKPAY_API_KEY', None)
        self.merchant_id = getattr(settings, 'KKPAY_MERCHANT_ID', None)
        self.sandbox = getattr(settings, 'PAYMENT_SANDBOX_MODE', True)

    def initier_paiement(self, montant, description, telephone, currency=None):
        """
        Initialise une transaction KKPay (Mobile Money / carte).
        Le endpoint exact peut être adapté selon la doc fournisseur.
        """
        currency = currency or getattr(settings, 'PAYMENT_CURRENCY', 'XOF')

        if self.sandbox:
            token = f"kkp_sandbox_{uuid.uuid4().hex[:16]}"
            return {
                'success': True,
                'sandbox': True,
                'token': token,
                'payment_url': f"{self.api_url}/checkout/{token}",
                'id_transaction': token,
                'message': 'Paiement KKPay simulé (mode sandbox).',
            }

        payload = {
            'merchant_id': self.merchant_id,
            'amount': str(montant),
            'currency': currency,
            'phone': telephone,
            'description': description[:255],
            'callback_url': getattr(settings, 'PAYMENT_CALLBACK_URL', ''),
        }

        # Endpoint par défaut : /api/v1/payments/initiate
        # Adaptez cette URL à la documentation réelle de KKPay.
        endpoint = urljoin(self.api_url, '/api/v1/payments/initiate')

        ok, data = _http_request_json(
            endpoint,
            method='POST',
            payload=payload,
            headers=_get_headers(self.api_key),
        )
        if not ok:
            return {'success': False, 'message': f"Erreur KKPay : {data.get('error', 'inconnue')}"}

        return {
            'success': True,
            'token': data.get('token') or data.get('reference'),
            'payment_url': data.get('payment_url'),
            'id_transaction': data.get('id') or data.get('transaction_id'),
            'message': 'Transaction KKPay initialisée.',
        }

    def verifier_paiement(self, transaction_id):
        """
        Vérifie le statut d'une transaction KKPay.
        """
        if self.sandbox:
            return {'success': True, 'status': 'paye', 'sandbox': True}

        endpoint = urljoin(self.api_url, f'/api/v1/payments/status/{transaction_id}')
        ok, data = _http_request_json(endpoint, method='GET', headers=_get_headers(self.api_key))
        if not ok:
            return {'success': False, 'status': 'inconnu', 'message': data.get('error', 'inconnue')}

        status = str(data.get('status', '')).lower()
        mapping = {
            'success': 'paye',
            'approved': 'paye',
            'paid': 'paye',
            'failed': 'echec',
            'cancelled': 'annule',
            'pending': 'en_attente',
        }
        return {'success': True, 'status': mapping.get(status, 'en_attente'), 'raw_status': status}


def initier_paiement(moyen_paiement, montant, description, telephone=None, email=None):
    """
    Point d'entrée unifié pour initier un paiement selon le moyen choisi.

    Retourne un dict :
    {
        'success': bool,
        'moyen_paiement': str,
        'reference': str|None,
        'payment_url': str|None,
        'message': str,
    }
    """
    if moyen_paiement == 'fedapay':
        service = FedaPayService()
        result = service.initier_paiement(montant, description, telephone=telephone, customer_email=email)
    elif moyen_paiement == 'kkpay':
        service = KKPayService()
        result = service.initier_paiement(montant, description, telephone=telephone or '')
    else:
        # Espèces / Mobile Money direct / Carte bancaire direct / Autre :
        # pas de passerelle externe, la vente est finalisée immédiatement.
        return {
            'success': True,
            'moyen_paiement': moyen_paiement,
            'reference': f"direct_{uuid.uuid4().hex[:12]}",
            'payment_url': None,
            'message': 'Paiement direct (sans passerelle).',
        }

    result['moyen_paiement'] = moyen_paiement
    return result


def verifier_paiement(moyen_paiement, transaction_id):
    """Vérifie le statut d'une transaction selon le moyen de paiement."""
    if moyen_paiement == 'fedapay':
        return FedaPayService().verifier_paiement(transaction_id)
    if moyen_paiement == 'kkpay':
        return KKPayService().verifier_paiement(transaction_id)
    return {'success': True, 'status': 'paye'}
