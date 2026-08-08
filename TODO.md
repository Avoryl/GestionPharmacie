# TODO - GestionPharmacie (blackboxai)

## Tâche : Faire fonctionner le bouton "Finaliser" + moyens de paiement (FedaPay, KKPay)

- [x] Connexion DB et exécution Django (runserver + vérification /login)
- [x] Analyse du flux de vente et de la cause du bouton "Finaliser" non fonctionnel
- [ ] 1. Modèle Vente : ajouter moyen_paiement, reference_paiement, statut_paiement
- [ ] 2. Configurer les clés API FedaPay/KKPay (placeholders) dans settings.py
- [ ] 3. Créer le service de paiement GestionVentes/payments.py (FedaPay + KKPay)
- [ ] 4. Modifier la vue finalize_sale + ajouter vues initier_paiement / confirmer_paiement
- [ ] 5. Ajouter les URLs de paiement
- [ ] 6. Corriger base_vente.html (CDN jQuery/Bootstrap) + pos/index.html (fetch + sélecteur paiement)
- [ ] 7. Mettre à jour la liste des ventes et le détail (affichage moyen paiement)
- [ ] 8. Créer et appliquer les migrations
- [ ] 9. Tester le flux de vente avec moyens de paiement

## Rappel (tâches précédentes)
- [x] Ajouter le rôle `vendeur` (base Utilisateur)
- [x] Permettre que POS/ventes soient accessibles à `gestionnaire_ventes` ET `vendeur`
- [x] Modifier le login : saisie `identifiant` peut être username OU email OU téléphone
