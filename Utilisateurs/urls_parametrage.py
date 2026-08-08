from django.urls import path

from .views_parametrage import (
    parametrage_home,
    parametrage_add_stock_manager,
    parametrage_add_sales_manager,
    parametrage_add_vendeur,
    parametrage_delete_user,
)

urlpatterns = [
    path('parametrage/', parametrage_home, name='parametrage_home'),
    path('parametrage/ajouter-stocks/', parametrage_add_stock_manager, name='parametrage_add_stock_manager'),
    path('parametrage/ajouter-ventes/', parametrage_add_sales_manager, name='parametrage_add_sales_manager'),
    path('parametrage/ajouter-vendeurs/', parametrage_add_vendeur, name='parametrage_add_vendeur'),
    path('parametrage/supprimer/<int:user_id>/', parametrage_delete_user, name='parametrage_delete_user'),
]

