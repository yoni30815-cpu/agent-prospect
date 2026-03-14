# Agent Prospection 🤝

Un agent intelligent pour gérer vos prospects commerciaux.  
Interagissez avec lui via une **interface de chat web** ou directement en ligne de commande.

---

## 🚀 Démarrage rapide — Interface de chat

### 1. Pré-requis

- Python 3.11 ou supérieur

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Lancer le serveur

```bash
python app.py
```

Vous devriez voir :

```
 * Running on http://127.0.0.1:5000
```

### 4. Ouvrir l'interface dans votre navigateur

👉 **[http://localhost:5000](http://localhost:5000)**

L'agent vous accueillera automatiquement.  
Tapez votre message dans la zone de saisie en bas et appuyez sur **Entrée** (ou cliquez sur ▶).

---

## 💬 Comment discuter avec l'agent

Vous pouvez écrire en **français naturel** — l'agent comprend vos intentions.  
Utilisez aussi les **boutons rapides** en bas de l'écran pour les actions courantes.

### Exemples de messages

| Ce que vous tapez | Ce que fait l'agent |
|---|---|
| `bonjour` | Vous souhaite la bienvenue |
| `aide` | Liste toutes les commandes disponibles |
| `ajouter` | Lance un formulaire guidé (nom → entreprise → secteur → email) |
| `lister mes prospects` | Affiche tous vos prospects |
| `rechercher technologie` | Filtre les prospects du secteur technologie |
| `rechercher Paris` | Filtre par localisation |
| `résumé` | Statistiques par statut |
| `message alice@example.com` | Génère un e-mail de prise de contact personnalisé |
| `statut alice@example.com contacted` | Met le statut du prospect à "contacté" |
| `supprimer alice@example.com` | Supprime le prospect |
| `exporter` | Affiche tous les prospects en format CSV |

### Statuts disponibles

| Valeur | Signification |
|---|---|
| `new` | Nouveau prospect |
| `contacted` | Contacté |
| `interested` | Intéressé |
| `not_interested` | Pas intéressé |
| `converted` | Converti en client |

### Secteurs reconnus

`technologie` · `santé` · `finance` · `commerce` · `éducation`  
(et leurs variantes en français et en anglais)

---

## ⌨️ Interface en ligne de commande (alternative)

Si vous préférez la ligne de commande :

```bash
# Ajouter un prospect
python main.py add --name "Alice Martin" --company "TechCorp" --industry technology --email alice@techcorp.com

# Lister tous les prospects
python main.py list

# Rechercher
python main.py search --industry technology
python main.py search --keyword "Paris"

# Mettre à jour le statut
python main.py status alice@techcorp.com contacted

# Générer un message de contact
python main.py outreach alice@techcorp.com

# Exporter en CSV
python main.py export > prospects.csv

# Résumé
python main.py summary
```

---

## 📁 Structure du projet

```
agent-prospect/
├── app.py                  # Serveur web Flask (interface de chat)
├── main.py                 # Interface en ligne de commande
├── requirements.txt        # Dépendances Python
├── prospects.json          # Données des prospects (créé automatiquement)
├── src/
│   ├── chat_handler.py     # Moteur de compréhension du langage naturel
│   ├── prospect_agent.py   # Logique métier + persistance
│   ├── models.py           # Modèles de données
│   └── outreach.py         # Générateur de messages de contact
├── templates/
│   └── index.html          # Interface de chat web
└── tests/                  # Tests unitaires
```

---

## 🧪 Lancer les tests

```bash
pytest tests/ -v
```
