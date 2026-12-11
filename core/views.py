from django.shortcuts import render
from django.utils.translation import gettext as _
from django.utils import translation
from .models import Ressource, Matiere, Favori # <--- On importe le modèle
from django.shortcuts import render, redirect
from .forms import InscriptionForm
from django.contrib.auth.decorators import login_required, user_passes_test
from .forms import RessourceForm
from django.shortcuts import get_object_or_404 
import os
from google import genai 
from django.conf import settings
from .models import Ressource, Matiere, Favori, QuestionForum, ReponseForum
from .models import Ressource, Matiere, Favori, QuestionForum, ReponseForum, Groupe, MessageGroupe


def accueil(request):
    lang = request.GET.get('lang', 'fr')
    
    with translation.override(lang):
        message_bienvenue = _("Bienvenue sur notre plateforme éducative !")
        
        # On récupère toutes les ressources de la base de données
        ressources = Ressource.objects.all()
        
        return render(request, 'core/accueil.html', {
            'message': message_bienvenue,
            'ressources': ressources # <--- On les envoie au HTML
        })

def inscription(request):
    if request.method == 'POST':
        form = InscriptionForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('accueil') # Redirige vers l'accueil après succès
    else:
        form = InscriptionForm()
    
    return render(request, 'core/inscription.html', {'form': form})

    # Cette petite fonction vérifie si l'utilisateur est un prof
def est_professeur(user):
    return user.is_authenticated and user.role == 'prof'

# @login_required : oblige à être connecté
# @user_passes_test : oblige à être un prof, sinon renvoie vers l'accueil
@login_required
@user_passes_test(est_professeur, login_url='/')
def ajouter_ressource(request):
    if request.method == 'POST':
        form = RessourceForm(request.POST, request.FILES)
        if form.is_valid():
            ressource = form.save(commit=False)  # On ne sauvegarde pas encore pour ajouter l'auteur
            ressource.auteur = request.user  # On assigne l'auteur
            ressource.save()  # On sauvegarde finalement
            return redirect('accueil') # Redirige vers l'accueil après l'ajout
    else:
        form = RessourceForm()
    
    return render(request, 'core/ajouter_ressource.html', {'form': form})

@login_required
@user_passes_test(est_professeur, login_url='/')
def mes_ressources(request):
    # On filtre pour n'afficher que les ressources de ce prof précis
    ressources = Ressource.objects.filter(auteur=request.user).order_by('-date_ajout')
    return render(request, 'core/mes_ressources.html', {'ressources': ressources})


@login_required
@user_passes_test(est_professeur, login_url='/')
def supprimer_ressource(request, ressource_id):
    # On récupère la ressource, ou on affiche une erreur 404 si elle n'existe pas
    ressource = get_object_or_404(Ressource, id=ressource_id)
    
    # Sécurité : on vérifie que c'est bien le prof connecté qui a créé cette ressource
    if ressource.auteur == request.user:
        ressource.delete()
        
    return redirect('mes_ressources')

@login_required
@user_passes_test(est_professeur, login_url='/')
def modifier_ressource(request, ressource_id):
    ressource = get_object_or_404(Ressource, id=ressource_id)
    
    # Sécurité : seul l'auteur peut modifier
    if ressource.auteur != request.user:
        return redirect('mes_ressources')
        
    if request.method == 'POST':
        form = RessourceForm(request.POST, request.FILES, instance=ressource)
        if form.is_valid():
            form.save()
            return redirect('mes_ressources')
    else:
        form = RessourceForm(instance=ressource) # On pré-remplit le formulaire avec les données existantes
        
    return render(request, 'core/modifier_ressource.html', {'form': form, 'ressource': ressource})

@login_required
def ajouter_favori(request, ressource_id):
    ressource = get_object_or_404(Ressource, id=ressource_id)
    Favori.objects.get_or_create(utilisateur=request.user, ressource=ressource)
    return redirect(request.META.get('HTTP_REFERER', 'accueil'))

@login_required
def mes_favoris(request):
    favoris = Favori.objects.filter(utilisateur=request.user).order_by('-date_ajout')
    return render(request, 'core/mes_favoris.html', {'favoris': favoris})

    # On configure l'API avec la clé

@login_required
def assistant_ia(request):
    reponse_ia = None
    question_eleve = None
    matiere_choisie = 'maths' # Valeur par défaut

    if request.method == 'POST':
        question_eleve = request.POST.get('question')
        matiere_choisie = request.POST.get('matiere', 'maths')
        
        # On choisit le fichier en fonction de la matière
        nom_fichier = 'cours_maths.txt' if matiere_choisie == 'maths' else 'cours_physique.txt'
        chemin_fichier = os.path.join(settings.BASE_DIR, 'data', nom_fichier)
        
        # On lit le fichier
        with open(chemin_fichier, 'r', encoding='utf-8') as f:
            contexte = f.read()

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        
        prompt = f"""
        Tu es un assistant pédagogique pour des élèves de Terminale au Tchad. 
        Tu dois répondre aux questions des élèves en te basant UNIQUEMENT sur le texte ci-dessous.
        Si la réponse ne se trouve pas dans le texte, dis poliment que tu ne sais pas.
        
        Texte de référence :
        {contexte}
        
        Question de l'élève : {question_eleve}
        """
        
        try:
            # On utilise le modèle stable
            response = client.models.generate_content(
                model='gemini-3.6-flash',
                contents=prompt
            )
            reponse_ia = response.text
        except Exception as e:
            reponse_ia = f"Erreur de l'IA : {str(e)}"

    return render(request, 'core/assistant.html', {
        'question': question_eleve,
        'reponse': reponse_ia,
        'matiere': matiere_choisie # On renvoie la matière pour garder le bon choix dans le menu
    })

@login_required
def forum(request):
    questions = QuestionForum.objects.all().order_by('-date_creation')
    
    if request.method == 'POST':
        titre = request.POST.get('titre')
        contenu = request.POST.get('contenu')
        matiere_id = request.POST.get('matiere')
        fichier = request.FILES.get('fichier') 
        
        if titre and contenu:
            QuestionForum.objects.create(
                auteur=request.user,
                titre=titre,
                contenu=contenu,
                matiere_id=matiere_id if matiere_id else None,
                fichier=fichier 
            )
            return redirect('forum')
            
    matieres = Matiere.objects.all()
    return render(request, 'core/forum.html', {'questions': questions, 'matieres': matieres})


@login_required
def repondre_forum(request, question_id):
    question = get_object_or_404(QuestionForum, id=question_id)
    
    if request.method == 'POST':
        contenu = request.POST.get('contenu')
        fichier = request.FILES.get('fichier') 
        
        if contenu or fichier: 
            ReponseForum.objects.create(
                question=question,
                auteur=request.user,
                contenu=contenu if contenu else "",
                fichier=fichier 
            )
            return redirect('forum')
            
    return render(request, 'core/repondre_forum.html', {'question': question})
@login_required
def modifier_question(request, question_id):
    question = get_object_or_404(QuestionForum, id=question_id)
    
    # SÉCURITÉ : Seul l'auteur peut modifier son message
    if question.auteur != request.user:
        return redirect('forum')
        
    if request.method == 'POST':
        question.titre = request.POST.get('titre')
        question.contenu = request.POST.get('contenu')
        question.save()
        return redirect('forum')
        
    return render(request, 'core/modifier_question.html', {'question': question})

@login_required
def supprimer_question(request, question_id):
    question = get_object_or_404(QuestionForum, id=question_id)
    
    # SÉCURITÉ : Seul l'auteur peut supprimer son message
    if question.auteur == request.user:
        question.delete()
        
    return redirect('forum')

@login_required
def liste_groupes(request):
    groupes = Groupe.objects.all().order_by('-date_creation')
    
    if request.method == 'POST':
        nom = request.POST.get('nom')
        description = request.POST.get('description')
        if nom:
            # On crée le groupe et on ajoute automatiquement le créateur comme membre
            nouveau_groupe = Groupe.objects.create(nom=nom, description=description, createur=request.user)
            nouveau_groupe.membres.add(request.user)
            return redirect('liste_groupes')
            
    return render(request, 'core/liste_groupes.html', {'groupes': groupes})

@login_required
def rejoindre_groupe(request, groupe_id):
    groupe = get_object_or_404(Groupe, id=groupe_id)
    # On ajoute l'utilisateur à la liste des membres
    groupe.membres.add(request.user)
    return redirect('detail_groupe', groupe_id=groupe.id)

@login_required
def detail_groupe(request, groupe_id):
    groupe = get_object_or_404(Groupe, id=groupe_id)
    
    # Sécurité : Seuls les membres peuvent voir le chat
    if request.user not in groupe.membres.all():
        return redirect('liste_groupes')
        
    if request.method == 'POST':
        contenu = request.POST.get('contenu')
        fichier = request.FILES.get('fichier')
        if contenu or fichier:
            MessageGroupe.objects.create(
                groupe=groupe, 
                auteur=request.user, 
                contenu=contenu if contenu else "", 
                fichier=fichier
            )
            return redirect('detail_groupe', groupe_id=groupe.id)
            
    messages = groupe.messages.all().order_by('date_envoi')
    return render(request, 'core/detail_groupe.html', {'groupe': groupe, 'messages': messages})

