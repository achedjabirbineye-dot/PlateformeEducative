from django.shortcuts import render
from django.utils.translation import gettext as _
from django.utils import translation
from .models import Ressource, Matiere, Favori 
from django.shortcuts import render, redirect
from .forms import InscriptionForm
from django.contrib.auth.decorators import login_required, user_passes_test
from .forms import RessourceForm
from django.shortcuts import get_object_or_404 
import os
from google import genai 
from django.conf import settings
from .models import Ressource, Matiere, Favori, QuestionForum, ReponseForum
from .models import Ressource, Matiere, Favori, QuestionForum, ReponseForum, Groupe, MessageGroupe, ConversationIA
import tempfile
from google.genai import types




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
    # On récupère tout l'historique de l'utilisateur connecté
    historique = ConversationIA.objects.filter(utilisateur=request.user)
    matieres = Matiere.objects.all()

    if request.method == 'POST':
        question_eleve = request.POST.get('question', '')
        action = request.POST.get('action', 'question')
        matiere_id = request.POST.get('matiere')
        fichier = request.FILES.get('fichier')

        client = genai.Client(api_key=settings.GEMINI_API_KEY)

        if action == 'question':
            try:
                matiere = Matiere.objects.get(id=matiere_id) 
                nom_fichier = matiere.fichier_cours

            except (Matiere.DoesNotExist, ValueError):
                nom_fichier = None

            if not nom_fichier:
                return render(request, 'core/assistant.html', {
                    'historique': historique,
                    'matieres': matieres,
                    'erreur': "Aucun fichier de cours n'est configuré pour cette matière."
                })

            chemin_fichier = os.path.join(settings.BASE_DIR, 'data', nom_fichier)

            try:
               with open(chemin_fichier, 'r', encoding='utf-8') as f:
                   contexte = f.read()

            except FileNotFoundError:
                return render(request, 'core/assistant.html', {
                    'historique': historique,
                    'matieres': matieres,
                    'erreur': f"Le fichier {nom_fichier} est introuvable."
                })

            prompt = f"""
            Tu es un assistant pédagogique pour des élèves de Terminale au Tchad.
            Réponds à la question en te basant UNIQUEMENT sur le texte ci-dessous.
            Si la réponse n'y est pas, dis poliment que tu ne sais pas.
            Utilise la syntaxe LaTeX pour les mathématiques.
            
            Texte de référence :
            {contexte}
            
            Question de l'élève : {question_eleve}
            """
            contents = [prompt]

        elif action == 'resume':
            prompt = "Résume ce document clairement pour un élève de Terminale. Utilise des titres et des listes."
            contents = [prompt]
            if fichier: contents.append(fichier)

        elif action == 'qcm':
            prompt = "Génère un QCM de 5 questions à partir de ce document. Pour chaque question, donne 4 choix (A, B, C, D) et indique la bonne réponse à la fin."
            contents = [prompt]
            if fichier: contents.append(fichier)

        elif action == 'expliquer':
            prompt = f"Explique la notion suivante à partir du document : {question_eleve}. Sois clair et pédagogique."
            contents = [prompt]
            if fichier: contents.append(fichier)

        reponse_ia = None
        try:
            if fichier:
                with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{fichier.name}") as tmp:
                    for chunk in fichier.chunks():
                        tmp.write(chunk)
                    tmp_path = tmp.name
                uploaded = client.files.upload(file=tmp_path)
                contents = [prompt, uploaded]

            response = client.models.generate_content(
                model='gemini-3.6-flash',
                contents=contents
            )
            reponse_ia = response.text
        except Exception as e:
            reponse_ia = f"Erreur de l'IA : {str(e)}"

        # ON SAUVEGARDE LA CONVERSATION DANS LA BASE DE DONNÉES
        if reponse_ia:
            ConversationIA.objects.create(
                utilisateur=request.user,
                question=question_eleve if question_eleve else f"Action : {action}",
                reponse=reponse_ia
            )

        # On redirige vers la page pour éviter que le navigateur ne renvoie la même requête si on actualise
        return redirect('assistant')

    return render(request, 'core/assistant.html', {
        'historique': historique,
        'matieres': matieres,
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
    if request.method == 'POST':
        # Si on crée un groupe
        nom = request.POST.get('nom')
        description = request.POST.get('description')
        if nom:
            nouveau_groupe = Groupe.objects.create(
                nom=nom, 
                description=description, 
                createur=request.user
            )
            # On ajoute le créateur comme membre du groupe
            nouveau_groupe.membres.add(request.user)
            return redirect('liste_groupes')
            
    # On récupère TOUS les groupes pour voir ce qui se passe
    tous_les_groupes = Groupe.objects.all().order_by('-date_creation')
    
    # On sépare ceux où je suis membre et les autres
    mes_groupes = []
    autres_groupes = []
    
    for g in tous_les_groupes:
        if request.user in g.membres.all():
            mes_groupes.append(g)
        else:
            autres_groupes.append(g)
            
    return render(request, 'core/liste_groupes.html', {
        'mes_groupes': mes_groupes, 
        'autres_groupes': autres_groupes
    })


@login_required
def rejoindre_groupe(request):
    if request.method == 'POST':
        code = request.POST.get('code_invitation')
        try:
            # On cherche le groupe avec ce code
            groupe = Groupe.objects.get(code_invitation=code)
            groupe.membres.add(request.user)
            return redirect('detail_groupe', groupe_id=groupe.id)
        except Groupe.DoesNotExist:
            # Si le code est faux, on affiche une erreur
            return render(request, 'core/liste_groupes.html', {'erreur_code': True})
            
    return redirect('liste_groupes')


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

@login_required
def supprimer_groupe(request, groupe_id):
    groupe = get_object_or_404(Groupe, id=groupe_id)
    
    # SÉCURITÉ : Seul le créateur du groupe peut le supprimer
    if groupe.createur == request.user:
        groupe.delete()
        
    return redirect('liste_groupes')

@login_required
def modifier_message_groupe(request, message_id):
    message = get_object_or_404(MessageGroupe, id=message_id)
    
    # Sécurité : Seul l'auteur peut modifier (ou le créateur du groupe)
    if message.auteur != request.user and message.groupe.createur != request.user:
        return redirect('detail_groupe', groupe_id=message.groupe.id)
        
    if request.method == 'POST':
        nouveau_contenu = request.POST.get('contenu')
        if nouveau_contenu:
            message.contenu = nouveau_contenu
            message.save()
            return redirect('detail_groupe', groupe_id=message.groupe.id)
            
    return render(request, 'core/modifier_message_groupe.html', {'message': message})

@login_required
def supprimer_message_groupe(request, message_id):
    message = get_object_or_404(MessageGroupe, id=message_id)
    groupe_id = message.groupe.id
    
    # Sécurité : Seul l'auteur peut supprimer (ou le créateur du groupe)
    if message.auteur == request.user or message.groupe.createur == request.user:
        message.delete()
        
    return redirect('detail_groupe', groupe_id=groupe_id)

@login_required
def salle_visio(request, nom_salle):
    # On génère l'URL Jitsi à partir du nom de la salle
    url_jitsi = f"https://meet.jit.si/PlateformeEducative-{nom_salle}"
    
    return render(request, 'core/salle_visio.html', {
        'nom_salle': nom_salle,
        'url_jitsi': url_jitsi
    })

@login_required
def lancer_visio_groupe(request, groupe_id):
    groupe = get_object_or_404(Groupe, id=groupe_id)
    
    # Sécurité : Seuls les membres du groupe peuvent lancer la visio
    if request.user not in groupe.membres.all():
        return redirect('liste_groupes')
    
    # On crée un nom de salle unique basé sur le nom du groupe
    nom_salle = f"Groupe-{groupe.id}-{groupe.code_invitation}"
    
    return redirect('salle_visio', nom_salle=nom_salle)        