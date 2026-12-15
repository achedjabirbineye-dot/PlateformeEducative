from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid


# 1. Le modèle Utilisateur personnalisé
class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('eleve', 'Élève'),
        ('prof', 'Professeur'),
    ]
    SERIE_CHOICES = [
        ('A4', 'Série A4'),
        ('C', 'Série C'),
        ('D', 'Série D'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='eleve')
    serie = models.CharField(max_length=2, choices=SERIE_CHOICES, blank=True, null=True)
    langue = models.CharField(max_length=2, choices=[('fr', 'Français'), ('ar', 'Arabe')], default='fr')

    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"

# 2. Le modèle Matière
class Matiere(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    fichier_cours = models.CharField(max_length=100, blank=True, null=True)
    
    def __str__(self):
        return self.nom

# 3. Le modèle Ressource
class Ressource(models.Model):
    TYPE_CHOICES = [
        ('annale', 'Annale du Bac'),
        ('exercice', 'Exercice corrigé'),
        ('fiche', 'Fiche de révision'),
    ] # <--- Le crochet ferme la liste ICI

    LANGUE_CHOICES = [
        ('fr', 'Français'),
        ('ar', 'Arabe'),
    ]

    titre = models.CharField(max_length=200)
    fichier = models.FileField(upload_to='ressources/')
    matiere = models.ForeignKey(Matiere, on_delete=models.CASCADE)
    type_ressource = models.CharField(max_length=20, choices=TYPE_CHOICES, default='annale')
    langue = models.CharField(max_length=2, choices=LANGUE_CHOICES, default='fr')
    date_ajout = models.DateTimeField(auto_now_add=True)
    
    # L'auteur de la ressource (bien en dehors de la liste TYPE_CHOICES)
    auteur = models.ForeignKey(CustomUser, on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self):
        return self.titre

# 4. Le modèle Favori
class Favori(models.Model):
    utilisateur = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    ressource = models.ForeignKey(Ressource, on_delete=models.CASCADE)
    date_ajout = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('utilisateur', 'ressource')

    def __str__(self):
        return f"{self.utilisateur.username} - {self.ressource.titre}"

class QuestionForum(models.Model):
    auteur = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    titre = models.CharField(max_length=200)
    contenu = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)
    matiere = models.ForeignKey(Matiere, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.titre

class ReponseForum(models.Model):
    question = models.ForeignKey(QuestionForum, on_delete=models.CASCADE, related_name='reponses')
    auteur = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    contenu = models.TextField()
    fichier = models.FileField(upload_to='forum_fichiers/', null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Réponse de {self.auteur.username} à {self.question.titre}"

class Groupe(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    createur = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='groupes_crees')
    membres = models.ManyToManyField(CustomUser, related_name='groupes_rejoints', blank=True)
    code_invitation = models.CharField(max_length=10, unique=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Génère un code unique de 6 caractères à la création
        if not self.code_invitation:
            self.code_invitation = str(uuid.uuid4())[:6].upper()
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.nom

class MessageGroupe(models.Model):
    groupe = models.ForeignKey(Groupe, on_delete=models.CASCADE, related_name='messages')
    auteur = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    contenu = models.TextField(blank=True)
    fichier = models.FileField(upload_to='chat_fichiers/', null=True, blank=True)
    date_envoi = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.auteur.username} dans {self.groupe.nom}"
        
class ConversationIA(models.Model):
    utilisateur = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    question = models.TextField()
    reponse = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_creation'] # Les plus récentes en premier

    def __str__(self):
        return f"{self.utilisateur.username} - {self.question[:50]}"                        