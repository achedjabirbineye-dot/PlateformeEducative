from django.urls import path
from . import views

urlpatterns = [
    path('', views.accueil, name='accueil'),
    path('inscription/', views.inscription, name='inscription'),
    path('ajouter/', views.ajouter_ressource, name='ajouter_ressource'),
    path('mes-ressources/', views.mes_ressources, name='mes_ressources'),
    path('modifier/<int:ressource_id>/', views.modifier_ressource, name='modifier_ressource'),
    path('supprimer/<int:ressource_id>/', views.supprimer_ressource, name='supprimer_ressource'),
    path('mes-favoris/', views.mes_favoris, name='mes_favoris'),
    path('favori/<int:ressource_id>/', views.ajouter_favori, name='ajouter_favori'),
    path('mes-favoris/', views.mes_favoris, name='mes_favoris'),
    path('assistant/', views.assistant_ia, name='assistant'),
    path('forum/', views.forum, name='forum'),
    path('forum/repondre/<int:question_id>/', views.repondre_forum, name='repondre_forum'),
    path('forum/modifier/<int:question_id>/', views.modifier_question, name='modifier_question'),
    path('forum/supprimer/<int:question_id>/', views.supprimer_question, name='supprimer_question'),
    path('groupes/', views.liste_groupes, name='liste_groupes'),
    path('groupes/rejoindre/', views.rejoindre_groupe, name='rejoindre_groupe'),
    path('groupes/<int:groupe_id>/', views.detail_groupe, name='detail_groupe'),
    path('groupes/supprimer/<int:groupe_id>/', views.supprimer_groupe, name='supprimer_groupe'),
    path('groupes/message/modifier/<int:message_id>/', views.modifier_message_groupe, name='modifier_message_groupe'),
    path('groupes/message/supprimer/<int:message_id>/', views.supprimer_message_groupe, name='supprimer_message_groupe'),
    path('visio/<str:nom_salle>/', views.salle_visio, name='salle_visio'),
    path('groupes/visio/<int:groupe_id>/', views.lancer_visio_groupe, name='lancer_visio_groupe'),
]