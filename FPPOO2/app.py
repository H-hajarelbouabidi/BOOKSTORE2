from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime
from abc import ABC, abstractmethod
import hashlib

app = Flask(__name__)
app.secret_key = 'votre_cle_secrete_ici_changez_la'


class Personne(ABC):
    _compteur = 1

    def __init__(self, nom, email, mot_de_passe):
        self.id = Personne._compteur
        Personne._compteur += 1
        self.nom = nom
        self.email = email
        self.mot_de_passe = hashlib.sha256(mot_de_passe.encode()).hexdigest()
        self.date_inscription = datetime.now()

    @abstractmethod
    def afficher_profil(self):
        pass

    def connexion(self, mot_de_passe):
        return self.mot_de_passe == hashlib.sha256(mot_de_passe.encode()).hexdigest()


class Utilisateur(Personne):
    def __init__(self, nom, email, mot_de_passe):
        super().__init__(nom, email, mot_de_passe)
        self.panier = []
        self.commandes = []

    def afficher_profil(self):
        return {
            'type': 'Utilisateur',
            'id': self.id,
            'nom': self.nom,
            'email': self.email
        }

    def ajouter_au_panier(self, livre, quantite=1):
        for item in self.panier:
            if item['livre'].id == livre.id:
                item['quantite'] += quantite
                return
        self.panier.append({'livre': livre, 'quantite': quantite})

    def passer_commande(self, info_livraison):
        if not self.panier:
            return None
        commande = Commande(self.id, self.panier.copy(), info_livraison)
        self.commandes.append(commande)
        self.panier = []
        return commande

    def ajouter_commentaire(self, livre, note, commentaire):
        avis = Avis(self.id, self.nom, livre.id, note, commentaire)
        livre.ajouter_avis(avis)
        return avis


class Administrateur(Personne):
    def __init__(self, nom, email, mot_de_passe):
        super().__init__(nom, email, mot_de_passe)

    def afficher_profil(self):
        return {
            'type': 'Administrateur',
            'id': self.id,
            'nom': self.nom,
            'email': self.email
        }

    def ajouter_livre(self, bibliotheque, titre, auteur, genre, prix, stock, image='12.png'):
        livre = Livre(titre, auteur, genre, prix, stock, image)
        bibliotheque.ajouter_livre(livre)
        return livre

    def supprimer_livre(self, bibliotheque, livre_id):
        return bibliotheque.supprimer_livre(livre_id)

    def modifier_livre(self, bibliotheque, livre_id, titre=None, auteur=None, genre=None, prix=None, stock=None, image=None):
        livre = bibliotheque.get_livre(livre_id)
        if livre:
            if titre is not None:
                livre.titre = titre
            if auteur is not None:
                livre.auteur = auteur
            if genre is not None:
                livre.genre = genre
            if prix is not None:
                livre.prix = prix
            if stock is not None:
                livre.stock = stock
            if image is not None:
                livre.image = image
            return True
        return False

    def ajouter_remise(self, bibliotheque, livre_id, discount_percentage):
        livre = bibliotheque.get_livre(livre_id)
        if livre:
            livre.discount_percentage = discount_percentage
            return True
        return False


class Livre:
    _compteur = 1

    def __init__(self, titre, auteur, genre, prix, stock=0, image='12.png', discount_percentage=0):
        self.id = Livre._compteur
        Livre._compteur += 1
        self.titre = titre
        self.auteur = auteur
        self.genre = genre
        self.prix = prix
        self.stock = stock
        self.image = image
        self.discount_percentage = discount_percentage
        self.avis = []

    def verifier_disponibilite(self):
        return self.stock > 0

    def mettre_a_jour_stock(self, quantite):
        self.stock += quantite
        if self.stock < 0:
            self.stock = 0

    def ajouter_avis(self, avis):
        self.avis.append(avis)

    def calculer_note_moyenne(self):
        if not self.avis:
            return 0
        return sum(a.note for a in self.avis) / len(self.avis)

    def prix_avec_remise(self):
        return self.prix * (1 - self.discount_percentage / 100)


class Avis:
    _compteur = 1

    def __init__(self, id_utilisateur, nom_utilisateur, id_livre, note, commentaire):
        self.id = Avis._compteur
        Avis._compteur += 1
        self.id_utilisateur = id_utilisateur
        self.nom_utilisateur = nom_utilisateur
        self.id_livre = id_livre
        self.note = note
        self.commentaire = commentaire
        self.date = datetime.now()


class Commande:
    _compteur = 1

    def __init__(self, id_utilisateur, panier, info_livraison):
        self.id = Commande._compteur
        Commande._compteur += 1
        self.id_utilisateur = id_utilisateur
        self.liste_livres = panier
        self.info_livraison = info_livraison
        self.date_commande = datetime.now()
        self.montant_total = self.calculer_total()
        self.statut = 'validee'

    def calculer_total(self):
        total = 0
        for item in self.liste_livres:
            total += item['livre'].prix_avec_remise() * item['quantite']
        return total

    def valider_commande(self):
        for item in self.liste_livres:
            item['livre'].mettre_a_jour_stock(-item['quantite'])
        return True


class Bibliotheque:
    def __init__(self, nom):
        self.nom = nom
        self.livres = {}
        self.utilisateurs = {}
        self.administrateurs = {}

    def ajouter_livre(self, livre):
        self.livres[livre.id] = livre

    def supprimer_livre(self, livre_id):
        if livre_id in self.livres:
            del self.livres[livre_id]
            return True
        return False

    def get_livre(self, livre_id):
        return self.livres.get(livre_id)

    def inscrire_utilisateur(self, utilisateur):
        self.utilisateurs[utilisateur.id] = utilisateur

    def inscrire_admin(self, admin):
        self.administrateurs[admin.id] = admin

    def get_utilisateur(self, user_id):
        return self.utilisateurs.get(user_id)

    def get_admin(self, admin_id):
        return self.administrateurs.get(admin_id)


# Initialisation de la bibliothèque
biblio = Bibliotheque("Ma Bibliothèque")

# Création du compte administrateur
admin = Administrateur("Admin", "admin@library.com", "admin123")
biblio.inscrire_admin(admin)

# Ajout des livres initiaux avec différentes images
admin.ajouter_livre(biblio, "The Mountain Is You", "Brianna Wiest", "Personal Development", 15.99, 10, "12.png")
admin.ajouter_livre(biblio, "Rich Dad Poor Dad", "Robert Kiyosaki", "Business", 14.99, 8, "11.png")
admin.ajouter_livre(biblio, "Atomic Habits", "James Clear", "Psychology", 16.00, 12, "21.png")
admin.ajouter_livre(biblio, "The 48 Laws of Power", "Robert Greene", "Strategy", 20.00, 5, "16.png")
admin.ajouter_livre(biblio, "The Psychology of Money", "Morgan Housel", "Personal Finance", 15.00, 15, "20.png")
admin.ajouter_livre(biblio, "Stop Overthinking", "Nick Trenton", "Psychology", 16.99, 10, "6.png")
admin.ajouter_livre(biblio, "How to talk to anyone", "Leil Lowndes", "Communication", 14.99, 8, "30.png")
admin.ajouter_livre(biblio, "You Are Not Alone", "Greer Hendricks and Sarah Pekkanen", "Fiction", 16.00, 12, "5.png")
admin.ajouter_livre(biblio, "Good Vibes, Good Life", "Vex King", "Motivation", 20.00, 5, "70.png")
admin.ajouter_livre(biblio, "Ego is the Enemy", "Ryan Clark", "Self-help", 15.00, 15, "73.png")


# ==================== ROUTES ====================

@app.route('/')
def index():
    """Page d'accueil avec tous les livres"""
    livres = list(biblio.livres.values())
    return render_template('index.html', livres=livres)


@app.route('/inscription', methods=['GET', 'POST'])
def inscription():
    """Inscription d'un nouveau utilisateur"""
    if request.method == 'POST':
        nom = request.form['nom']
        email = request.form['email']
        mot_de_passe = request.form['mot_de_passe']

        user = Utilisateur(nom, email, mot_de_passe)
        biblio.inscrire_utilisateur(user)

        flash('Inscription réussie! Vous pouvez maintenant vous connecter.', 'success')
        return redirect(url_for('connexion'))

    return render_template('inscription.html')


@app.route('/connexion', methods=['GET', 'POST'])
def connexion():
    """Connexion utilisateur ou administrateur"""
    if request.method == 'POST':
        email = request.form['email']
        mot_de_passe = request.form['mot_de_passe']

        # Vérification pour les utilisateurs
        for user in biblio.utilisateurs.values():
            if user.email == email and user.connexion(mot_de_passe):
                session['user_id'] = user.id
                session['user_type'] = 'utilisateur'
                flash(f'Bienvenue {user.nom}!', 'success')
                return redirect(url_for('index'))

        # Vérification pour les administrateurs
        for admin_user in biblio.administrateurs.values():
            if admin_user.email == email and admin_user.connexion(mot_de_passe):
                session['user_id'] = admin_user.id
                session['user_type'] = 'admin'
                flash(f'Bienvenue Admin {admin_user.nom}!', 'success')
                return redirect(url_for('admin_dashboard'))

        flash('Email ou mot de passe incorrect', 'error')

    return render_template('connexion.html')


@app.route('/deconnexion')
def deconnexion():
    """Déconnexion de l'utilisateur"""
    session.clear()
    flash('Vous êtes déconnecté', 'info')
    return redirect(url_for('index'))


@app.route('/recherche')
def recherche():
    """Recherche de livres par titre ou auteur"""
    terme = request.args.get('q', '')
    resultats = []

    if terme:
        resultats = [livre for livre in biblio.livres.values()
                     if terme.lower() in livre.titre.lower() or
                     terme.lower() in livre.auteur.lower()]

    return render_template('recherche.html', resultats=resultats, terme=terme)


@app.route('/livre/<int:livre_id>')
def detail_livre(livre_id):
    """Page détaillée d'un livre avec avis"""
    livre = biblio.get_livre(livre_id)
    if not livre:
        flash('Livre non trouvé', 'error')
        return redirect(url_for('index'))

    return render_template('details_livre.html', livre=livre)


@app.route('/ajouter_avis/<int:livre_id>', methods=['POST'])
def ajouter_avis(livre_id):
    """Ajouter un avis sur un livre"""
    if 'user_id' not in session or session.get('user_type') != 'utilisateur':
        flash('Vous devez être connecté pour ajouter un avis', 'error')
        return redirect(url_for('connexion'))

    user = biblio.get_utilisateur(session['user_id'])
    livre = biblio.get_livre(livre_id)

    if user and livre:
        note = int(request.form.get('note', 5))
        commentaire = request.form.get('commentaire', '')

        user.ajouter_commentaire(livre, note, commentaire)
        flash('Votre avis a été ajouté avec succès!', 'success')

    return redirect(url_for('detail_livre', livre_id=livre_id))


@app.route('/panier')
def panier():
    """Afficher le panier de l'utilisateur"""
    if 'user_id' not in session or session.get('user_type') != 'utilisateur':
        flash('Vous devez être connecté', 'error')
        return redirect(url_for('connexion'))

    user = biblio.get_utilisateur(session['user_id'])
    return render_template('panier.html', panier=user.panier if user else [])


@app.route('/ajouter_panier/<int:livre_id>')
def ajouter_panier(livre_id):
    """Ajouter un livre au panier et décrémenter le stock"""
    if 'user_id' not in session or session.get('user_type') != 'utilisateur':
        flash('Vous devez être connecté', 'error')
        return redirect(url_for('connexion'))

    user = biblio.get_utilisateur(session['user_id'])
    livre = biblio.get_livre(livre_id)

    if user and livre:
        if livre.stock > 0:
            user.ajouter_au_panier(livre)
            livre.mettre_a_jour_stock(-1)  # Décrémenter le stock immédiatement
            flash(f'"{livre.titre}" ajouté au panier', 'success')
        else:
            flash(f'"{livre.titre}" n\'est pas disponible', 'error')

    return redirect(request.referrer or url_for('index'))


@app.route('/ajouter_panier_ajax', methods=['POST'])
def ajouter_panier_ajax():
    """Ajouter un livre au panier via AJAX sans recharger la page"""
    if 'user_id' not in session or session.get('user_type') != 'utilisateur':
        return jsonify({'success': False, 'message': 'Vous devez être connecté'})

    data = request.get_json()
    livre_id = data.get('livre_id')
    
    user = biblio.get_utilisateur(session['user_id'])
    livre = biblio.get_livre(livre_id)

    if user and livre:
        if livre.stock > 0:
            user.ajouter_au_panier(livre)
            livre.mettre_a_jour_stock(-1)  # Décrémenter le stock immédiatement
            return jsonify({
                'success': True, 
                'message': f'"{livre.titre}" ajouté au panier',
                'new_stock': livre.stock
            })
        else:
            return jsonify({
                'success': False, 
                'message': f'"{livre.titre}" n\'est pas disponible',
                'new_stock': 0
            })
    
    return jsonify({'success': False, 'message': 'Erreur lors de l\'ajout au panier'})


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    """Page de paiement avec informations de livraison"""
    if 'user_id' not in session or session.get('user_type') != 'utilisateur':
        flash('Vous devez être connecté', 'error')
        return redirect(url_for('connexion'))

    user = biblio.get_utilisateur(session['user_id'])

    if not user.panier:
        flash('Votre panier est vide', 'error')
        return redirect(url_for('panier'))

    if request.method == 'POST':
        info_livraison = {
            'nom_complet': request.form.get('nom_complet'),
            'adresse': request.form.get('adresse'),
            'ville': request.form.get('ville'),
            'code_postal': request.form.get('code_postal'),
            'telephone': request.form.get('telephone'),
            'notes': request.form.get('notes', '')
        }

        commande = user.passer_commande(info_livraison)
        if commande:
            flash(f'Commande #{commande.id} passée! Total: {commande.montant_total:.2f}€', 'success')
            return redirect(url_for('confirmation_commande', commande_id=commande.id))

    return render_template('checkout.html', panier=user.panier)


@app.route('/confirmation/<int:commande_id>')
def confirmation_commande(commande_id):
    """Page de confirmation de commande"""
    if 'user_id' not in session:
        return redirect(url_for('connexion'))

    user = biblio.get_utilisateur(session['user_id'])
    commande = None

    for cmd in user.commandes:
        if cmd.id == commande_id:
            commande = cmd
            break

    if not commande:
        flash('Commande non trouvée', 'error')
        return redirect(url_for('index'))

    return render_template('confirmation.html', commande=commande)


@app.route('/profil')
def profil():
    """Page de profil de l'utilisateur"""
    if 'user_id' not in session or session.get('user_type') != 'utilisateur':
        flash('Vous devez être connecté', 'error')
        return redirect(url_for('connexion'))

    user = biblio.get_utilisateur(session['user_id'])
    return render_template('profil.html', user=user)


# ==================== ROUTES ADMINISTRATEUR ====================

@app.route('/admin/dashboard')
def admin_dashboard():
    """Dashboard administrateur"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        flash('Accès réservé aux administrateurs', 'error')
        return redirect(url_for('index'))

    livres = list(biblio.livres.values())
    return render_template('admin_dashboard.html', livres=livres)


@app.route('/admin/ajouter_livre', methods=['GET', 'POST'])
def admin_ajouter_livre():
    """Ajouter un nouveau livre (admin)"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        flash('Accès réservé aux administrateurs', 'error')
        return redirect(url_for('index'))

    if request.method == 'POST':
        try:
            admin_user = biblio.get_admin(session['user_id'])

            titre = request.form.get('titre', '').strip()
            auteur = request.form.get('auteur', '').strip()
            genre = request.form.get('genre', '').strip()
            prix = float(request.form.get('prix', 0))
            stock = int(request.form.get('stock', 0))
            image = request.form.get('image', '12.png').strip()

            if not titre or not auteur or not genre:
                flash('Tous les champs sont obligatoires', 'error')
                return render_template('admin_ajouter_livre.html')

            if prix <= 0 or stock < 0:
                flash('Prix et stock doivent être valides', 'error')
                return render_template('admin_ajouter_livre.html')

            livre = admin_user.ajouter_livre(biblio, titre, auteur, genre, prix, stock, image)
            flash(f'Livre "{livre.titre}" ajouté avec succès!', 'success')
            return redirect(url_for('admin_dashboard'))
        except ValueError:
            flash('Erreur: Prix ou stock invalide', 'error')
        except Exception as e:
            flash(f'Erreur lors de l\'ajout: {str(e)}', 'error')

    return render_template('admin_ajouter_livre.html')


@app.route('/admin/supprimer_livre/<int:livre_id>')
def admin_supprimer_livre(livre_id):
    """Supprimer un livre (admin)"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        flash('Accès réservé aux administrateurs', 'error')
        return redirect(url_for('index'))

    admin_user = biblio.get_admin(session['user_id'])
    if admin_user.supprimer_livre(biblio, livre_id):
        flash('Livre supprimé avec succès', 'success')
    else:
        flash('Erreur lors de la suppression', 'error')

    return redirect(url_for('admin_dashboard'))


@app.route('/admin/modifier_livre/<int:livre_id>', methods=['GET', 'POST'])
def admin_modifier_livre(livre_id):
    """Modifier un livre (admin)"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        flash('Accès réservé aux administrateurs', 'error')
        return redirect(url_for('index'))

    livre = biblio.get_livre(livre_id)
    if not livre:
        flash('Livre non trouvé', 'error')
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        try:
            admin_user = biblio.get_admin(session['user_id'])

            titre = request.form.get('titre', '').strip()
            auteur = request.form.get('auteur', '').strip()
            genre = request.form.get('genre', '').strip()
            prix = float(request.form.get('prix', 0))
            stock = int(request.form.get('stock', 0))
            image = request.form.get('image', '').strip()

            if not titre or not auteur or not genre:
                flash('Tous les champs sont obligatoires', 'error')
                return render_template('admin_modifier_livre.html', livre=livre)

            if prix <= 0 or stock < 0:
                flash('Prix et stock doivent être valides', 'error')
                return render_template('admin_modifier_livre.html', livre=livre)

            if admin_user.modifier_livre(biblio, livre_id, titre, auteur, genre, prix, stock, image):
                flash(f'Livre "{titre}" modifié avec succès!', 'success')
                return redirect(url_for('admin_dashboard'))
            else:
                flash('Erreur lors de la modification', 'error')
        except ValueError:
            flash('Erreur: Prix ou stock invalide', 'error')
        except Exception as e:
            flash(f'Erreur lors de la modification: {str(e)}', 'error')

    return render_template('admin_modifier_livre.html', livre=livre)


@app.route('/admin/ajouter_remise/<int:livre_id>', methods=['GET', 'POST'])
def admin_ajouter_remise(livre_id):
    """Ajouter une remise à un livre (admin)"""
    if 'user_id' not in session or session.get('user_type') != 'admin':
        flash('Accès réservé aux administrateurs', 'error')
        return redirect(url_for('index'))

    livre = biblio.get_livre(livre_id)
    if not livre:
        flash('Livre non trouvé', 'error')
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        try:
            admin_user = biblio.get_admin(session['user_id'])
            discount_percentage = float(request.form.get('discount_percentage', 0))

            if discount_percentage < 0 or discount_percentage > 100:
                flash('La remise doit être entre 0 et 100%', 'error')
                return render_template('admin_ajouter_remise.html', livre=livre)

            if admin_user.ajouter_remise(biblio, livre_id, discount_percentage):
                flash(f'Remise de {discount_percentage}% ajoutée au livre "{livre.titre}"!', 'success')
                return redirect(url_for('admin_dashboard'))
            else:
                flash('Erreur lors de l\'ajout de la remise', 'error')
        except ValueError:
            flash('Erreur: Pourcentage invalide', 'error')
        except Exception as e:
            flash(f'Erreur lors de l\'ajout de la remise: {str(e)}', 'error')

    return render_template('admin_ajouter_remise.html', livre=livre)


if __name__ == '__main__':
    app.run(debug=True)