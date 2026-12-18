# Sama Kër Immobilier — Construire un agent IA connecté à ses données avec MCP

> Guide pratique issu du développement de l'assistant Sama Kër Immobilier dans le cadre de la formation ODC. Il présente les choix réalisés, leur raison d'être, leur mise en œuvre et les bonnes pratiques réutilisables pour construire un agent IA dans un autre domaine.

## 1. Présentation

Sama Kër Immobilier est un assistant conversationnel développé en Python. Il permet à un utilisateur de rechercher des biens immobiliers, de consulter la fiche détaillée d'un bien et de poursuivre une conversation en conservant le contexte des échanges.

Le catalogue contient **30 biens fictifs** utilisés pour les exercices et les tests. Les données ne représentent pas des annonces immobilières réelles.

### Ce que l'application réalise

- Comprendre une demande formulée en français.
- Rechercher des biens selon plusieurs critères.
- Consulter un bien à partir de son identifiant.
- Répondre aux questions de suivi en tenant compte de l'historique.
- Refuser de prétendre avoir réalisé une action qui n'est pas disponible.
- Utiliser un serveur MCP indépendant pour accéder au catalogue.
- Tracer les exécutions et les appels d'outils avec Logfire.

## 2. Technologies utilisées et rôle de chacune

| Technologie | Rôle dans le projet |
|---|---|
| Python 3.12 | Langage de développement |
| Pydantic AI | Orchestration de l'agent et des appels d'outils |
| Google Gemini (`gemini-3.1-flash-lite`) | Compréhension des demandes et formulation des réponses |
| SQLite | Stockage local du catalogue immobilier |
| FastMCP | Exposition des fonctionnalités métier via MCP |
| MCP Inspector | Inspection et test du serveur MCP |
| Logfire | Observabilité des exécutions de l'agent |
| `python-dotenv` | Chargement de la configuration depuis `.env` |
| Git | Gestion de versions du code |

**Principe important :** le modèle de langage ne remplace ni la base de données ni le code métier. Le modèle interprète la demande et choisit un outil ; le code exécute la recherche et retourne les données.

## 3. Architecture

L'architecture sépare progressivement les responsabilités :

```text
                         Utilisateur
                              |
                              v
                    Interface terminal
                              |
                              v
                     Agent Pydantic AI
                              |
                     Google Gemini
                              |
                   Sélection d'un outil
                              |
                              v
                    Client MCP intégré
                              |
                   HTTP /mcp ou STDIO
                              |
                              v
                     Serveur FastMCP
                              |
                     Fonctions métier
                              |
                              v
                       Base SQLite

                 Logfire : traces d'exécution
```

### Pourquoi cette séparation ?

- **L'agent** comprend l'intention, gère le dialogue et présente les résultats.
- **Le serveur MCP** expose les capacités du système sous forme d'outils et de ressources.
- **La couche métier** applique les règles de recherche et d'accès aux données.
- **SQLite** conserve les informations du catalogue.

Cette séparation évite de mélanger les instructions du modèle, les requêtes SQL et l'interface utilisateur. Elle facilite aussi la réutilisation des outils par un autre client MCP.

## 4. Organisation du projet

Les principaux fichiers utilisés sont organisés ainsi :

```text
sama-ker-immobilier/
│
├── agent/
│   ├── __init__.py
│   ├── agent.py
│   └── intent_classifier.py
│
├── database/
│   ├── properties.db
│   ├── init_db.py
│   ├── seed_properties.py
│   ├── migrate_properties.py
│   └── property_tools.py
│
├── mcp_server/
│   ├── __init__.py
│   └── server.py
│
├── test_intent_classifier.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

| Élément | Responsabilité |
|---|---|
| `agent/agent.py` | Configuration de Gemini, instructions, connexion MCP et boucle de conversation |
| `agent/intent_classifier.py` | Logique de classification d'intention présente dans le projet |
| `database/init_db.py` | Création de la base et de sa structure |
| `database/seed_properties.py` | Insertion des données de démonstration |
| `database/migrate_properties.py` | Évolution de la structure de la table |
| `database/property_tools.py` | Fonctions métier de recherche et de consultation |
| `mcp_server/server.py` | Déclaration des outils et de la ressource MCP |
| `test_intent_classifier.py` | Tests du classificateur d'intentions |

## 5. Préparer l'environnement Python

### 5.1 Créer et activer un environnement virtuel

Depuis le dossier racine du projet, sous Windows :

```cmd
python -m venv .venv
.venv\Scripts\activate
```

L'environnement virtuel isole les dépendances du projet de celles des autres applications Python.

### 5.2 Installer les dépendances

Si le dépôt contient le fichier `requirements.txt` :

```cmd
python -m pip install -r requirements.txt
```

Les bibliothèques principales utilisées sont Pydantic AI avec le support Google, FastMCP, `python-dotenv` et Logfire. Il est préférable de conserver leurs versions dans le fichier de dépendances afin de rendre l'environnement reproductible.

### 5.3 Configurer la clé Gemini

Créer un fichier `.env` à la racine du projet :

```env
GEMINI_API_KEY=votre_cle_api
```

Le code charge la configuration avec `python-dotenv`, puis lit la variable :

```python
import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("La clé API Gemini est introuvable.")
```

Ne jamais écrire la vraie clé directement dans le code, dans le README ou dans un dépôt Git.

## 6. Construire le catalogue SQLite

### 6.1 Pourquoi SQLite ?

SQLite stocke les données dans un fichier et ne nécessite pas de serveur de base de données séparé. C'est un choix simple pour un catalogue local de démonstration et des exercices.

Le fichier utilisé est :

```text
database/properties.db
```

### 6.2 Structure des données

La table `properties` contient les champs suivants :

| Champ | Utilité |
|---|---|
| `id` | Identifiant unique du bien |
| `title` | Titre du bien |
| `property_type` | Type de bien : appartement, villa, terrain, etc. |
| `transaction_type` | Type de transaction : location ou vente |
| `city` | Ville |
| `neighborhood` | Quartier |
| `price` | Prix |
| `bedrooms` | Nombre de chambres |
| `bathrooms` | Nombre de salles de bain |
| `area` | Surface en mètres carrés |
| `description` | Description |
| `available` | Indicateur de disponibilité |
| `rooms` | Nombre total de pièces |
| `address` | Adresse |

Les champs `rooms` et `address` ont été ajoutés par migration. Un terrain peut ne pas avoir de nombre de pièces : dans ce cas, `rooms` peut être `NULL`. Une valeur inconnue ou non applicable ne doit pas être remplacée arbitrairement par zéro.

### 6.3 Initialiser et remplir la base

Les scripts sont exécutés depuis la racine du projet :

```cmd
python -m database.init_db
python -m database.seed_properties
```

Le script de migration utilisé pour ajouter les champs à la structure existante est :

```cmd
python -m database.migrate_properties
```

Une migration fait évoluer une base déjà créée sans devoir supprimer systématiquement les données existantes. Avant une migration sur des données importantes, effectuer une sauvegarde.

## 7. Développer les fonctions métier

Les fonctions d'accès au catalogue sont regroupées dans :

```text
database/property_tools.py
```

Elles sont indépendantes du modèle de langage. Elles peuvent donc être testées et réutilisées sans appeler Gemini.

### 7.1 Recherche de biens

La fonction `rechercher_biens()` accepte les critères suivants :

- Ville (`city`).
- Quartier (`neighborhood`).
- Type de bien (`property_type`).
- Type de transaction (`transaction_type`).
- Prix maximum (`max_price`).
- Nombre de pièces (`rooms`).
- Disponibilité (`available_only`).

Exemple d'appel Python :

```python
from database.property_tools import rechercher_biens

resultat = rechercher_biens(
    city="Dakar",
    neighborhood="Mermoz",
    property_type="appartement",
    transaction_type="location",
    max_price=400000,
    rooms=3,
    available_only=True,
)

print(resultat)
```

### 7.2 Consulter un bien

La fonction `detail_bien()` récupère la fiche d'un bien à partir de son identifiant :

```python
from database.property_tools import detail_bien

resultat = detail_bien(bien_id=1)
print(resultat)
```

### 7.3 Bonnes pratiques appliquées à la couche métier

- Utiliser des requêtes SQL paramétrées plutôt que de concaténer les valeurs fournies par l'utilisateur.
- Valider les critères numériques, par exemple un prix maximum négatif ou un nombre de pièces inférieur à un.
- Retourner une structure prévisible.
- Distinguer une recherche valide sans résultat d'une erreur technique.
- Ne pas laisser le modèle inventer les données manquantes.

Les résultats structurés utilisés par les fonctions comprennent notamment `success`, `count`, `results` pour une recherche et `property` pour une consultation détaillée.

## 8. Créer l'agent avec Pydantic AI et Gemini

### 8.1 Configurer le modèle

Le projet utilise `GoogleProvider` et `GoogleModel` :

```python
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

provider = GoogleProvider(api_key=api_key)

model = GoogleModel(
    "gemini-3.1-flash-lite",
    provider=provider,
)
```

Le modèle sert à comprendre le langage naturel, interpréter les critères et formuler une réponse à partir des résultats fournis par les outils.

### 8.2 Définir les instructions de l'agent

L'agent est initialisé avec un rôle et des règles explicites :

```python
from pydantic_ai import Agent

agent = Agent(
    model,
    instructions="""
    Tu es un assistant immobilier.
    Tu réponds en français.
    Tu utilises les outils disponibles pour rechercher
    et consulter les biens.
    Tu ne dois jamais inventer un prix, une adresse,
    une disponibilité ou une caractéristique.
    Si aucune donnée ne permet de répondre, tu le dis clairement.
    """,
)
```

Dans l'application, les instructions sont plus détaillées. Elles définissent notamment le ton, l'utilisation des outils, les limites de capacité et les cas à transmettre à un conseiller humain.

**Pourquoi des instructions précises ?** Un agent doit savoir non seulement ce qu'il doit faire, mais aussi ce qu'il ne peut pas faire. Les règles réduisent les réponses non fondées et les promesses d'actions inexistantes.

## 9. Conserver le contexte d'une conversation

Une conversation peut contenir des demandes de suivi telles que « Et dans un autre quartier ? ». Pour interpréter cette question, l'agent doit recevoir les messages précédents.

Le projet conserve l'historique dans une liste pendant la session :

```python
message_history = []

result = await agent.run(
    demande,
    message_history=message_history,
)

message_history = result.all_messages()
```

La liste est initialisée **avant** la boucle de dialogue, et non à l'intérieur. Elle n'est ainsi pas réinitialisée à chaque question.

Cette mémoire est temporaire : elle vit dans le processus Python et disparaît lorsque la session se termine. Elle ne constitue pas une mémoire persistante en base de données.

## 10. Séparer les outils du modèle avec MCP

### 10.1 Pourquoi MCP ?

Au départ, les fonctions Python étaient directement enregistrées auprès de l'agent. Cette approche fonctionne, mais elle lie davantage l'agent à l'implémentation des outils.

Le projet a ensuite extrait l'accès au catalogue dans un serveur MCP indépendant.

MCP (*Model Context Protocol*) définit un protocole commun permettant à un client compatible de découvrir et d'appeler des outils exposés par un serveur.

Dans cette architecture :

- Le serveur MCP expose les capacités du catalogue.
- L'agent agit comme client MCP.
- Le serveur appelle les fonctions métier existantes.
- Les fonctions métier interrogent SQLite.

Le serveur MCP ne remplace donc pas la logique métier : il fournit une interface standard pour y accéder.

### 10.2 Les deux outils exposés

Le fichier concerné est :

```text
mcp_server/server.py
```

Il expose les outils suivants :

| Outil MCP | Fonction métier appelée | Rôle |
|---|---|---|
| `rechercher_biens_mcp` | `rechercher_biens()` | Rechercher selon les critères |
| `detail_bien_mcp` | `detail_bien()` | Consulter la fiche d'un bien |

Exemple de structure FastMCP :

```python
from fastmcp import FastMCP
from database.property_tools import rechercher_biens, detail_bien

mcp = FastMCP("Sama Ker Immobilier")

@mcp.tool()
def rechercher_biens_mcp(
    city: str | None = None,
    neighborhood: str | None = None,
    property_type: str | None = None,
    transaction_type: str | None = None,
    max_price: float | None = None,
    rooms: int | None = None,
    available_only: bool = True,
) -> dict:
    return rechercher_biens(
        city=city,
        neighborhood=neighborhood,
        property_type=property_type,
        transaction_type=transaction_type,
        max_price=max_price,
        rooms=rooms,
        available_only=available_only,
    )

@mcp.tool()
def detail_bien_mcp(bien_id: int) -> dict:
    return detail_bien(bien_id=bien_id)
```

Le serveur expose également une ressource :

```text
agency://sama-ker-immobilier
```

Cette ressource fournit des informations générales sur l'agence et son catalogue. Une ressource MCP fournit du contexte lisible ; un outil MCP exécute une opération.

### 10.3 Les transports testés

Le serveur a été lancé et vérifié avec deux modes de transport :

- **STDIO** : le client démarre le processus serveur et communique avec lui via les flux standard. Ce mode est adapté à un serveur local lancé par un client.
- **Streamable HTTP** : le serveur est lancé comme service HTTP et reçoit les requêtes MCP sur une URL. Ce mode permet de séparer le processus serveur de celui de l'agent.

Pour le lancement HTTP utilisé dans le projet, le point d'accès est :

```text
http://127.0.0.1:8000/mcp
```

Le bloc de lancement du serveur est :

```python
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000,
    )
```

### 10.4 Vérifier le serveur avec MCP Inspector

MCP Inspector a été utilisé pour :

1. Se connecter au serveur en STDIO.
2. Vérifier que les deux outils sont découverts.
3. Lire la ressource de l'agence.
4. Se connecter au serveur en Streamable HTTP.
5. Exécuter les outils et vérifier leurs réponses.

Cette vérification est utile car elle permet de tester le serveur indépendamment de l'agent. En cas d'échec, on peut ainsi déterminer si le problème vient du serveur MCP ou du client.

### 10.5 Connecter Pydantic AI au serveur HTTP

Dans la version de Pydantic AI utilisée pour ce projet, le client MCP est créé avec `MCPToolset` :

```python
from pydantic_ai.mcp import MCPToolset

mcp_toolset = MCPToolset(
    "http://127.0.0.1:8000/mcp"
)

agent = Agent(
    model,
    toolsets=[mcp_toolset],
    instructions="...",
)
```

L'utilisation du toolset MCP remplace l'enregistrement direct des fonctions locales avec `@agent.tool_plain`. Les fonctions métier restent dans `database/property_tools.py`, mais l'agent les atteint désormais à travers le serveur MCP.

Le programme utilise l'API asynchrone :

```python
result = await agent.run(
    demande,
    message_history=message_history,
    usage_limits=UsageLimits(request_limit=5),
)
```

Le point d'entrée lance la fonction principale asynchrone :

```python
import asyncio

if __name__ == "__main__":
    asyncio.run(main())
```

### 10.6 Ordre de démarrage en HTTP

Ouvrir deux terminaux dans le dossier du projet.

**Terminal 1 — serveur MCP :**

```cmd
python -m mcp_server.server
```

Le serveur doit indiquer qu'il écoute sur `http://127.0.0.1:8000`.

**Terminal 2 — agent :**

```cmd
python -m agent.agent
```

L'agent peut alors découvrir les outils et les appeler via MCP. Le serveur HTTP doit rester actif pendant l'utilisation de l'agent.

## 11. Garde-fous et fiabilité des réponses

Un agent ne doit pas annoncer qu'il a effectué une action si aucun outil ne permet réellement de l'exécuter.

Dans ce projet, les instructions système précisent les limites de l'assistant : il peut rechercher et consulter les biens, mais ne peut pas organiser une visite ni contacter un client.

Un garde-fou Python déterministe détecte certaines formulations de demandes de visite avant l'appel au modèle. Cette vérification ne dépend donc pas de la décision de Gemini.

Exemple de principe :

```python
def demande_visite_non_supportee(message: str) -> bool:
    expressions = [
        "je souhaite visiter",
        "je veux visiter",
        "organiser une visite",
        "planifier une visite",
        "prendre rendez-vous",
        "prendre rdv",
    ]

    message = message.lower()
    return any(expression in message for expression in expressions)
```

Si une demande est détectée, le programme explique que le calendrier n'est pas connecté et ne prétend pas avoir réservé de rendez-vous.

**Bonne pratique :** les instructions du modèle sont utiles, mais une règle de sécurité déterministe doit être appliquée dans le code lorsque le comportement doit être bloqué de manière prévisible. Une liste de mots-clés ne couvre toutefois pas toutes les formulations possibles ; elle doit être testée et entretenue.

## 12. Observabilité avec Logfire

### Pourquoi instrumenter un agent ?

Une réponse finale ne suffit pas toujours à comprendre le comportement d'un agent. Il faut pouvoir observer les appels au modèle, les outils sélectionnés, les erreurs et l'enchaînement des opérations.

Le projet configure Logfire avec :

```python
import logfire

logfire.configure()
logfire.instrument_pydantic_ai()
```

Les traces observées pendant les tests MCP montrent notamment des opérations telles que :

```text
agent run
MCP send server/discover
tools/list
chat gemini-3.1-flash-lite
running tool: rechercher_biens_mcp
tools/call rechercher_biens_mcp
chat gemini-3.1-flash-lite
```

Cela permet de suivre le déroulement : l'agent découvre les outils, Gemini choisit un outil, le client MCP transmet l'appel au serveur, puis Gemini formule la réponse à partir du résultat.

Les traces peuvent contenir des entrées et sorties sensibles. Il faut éviter d'y envoyer des secrets ou des données personnelles non nécessaires.

## 13. Tests réalisés

Les tests manuels et les vérifications effectuées pendant le développement ont couvert les cas suivants :

| Scénario | Résultat observé |
|---|---|
| Recherche d'un appartement F3 à Mermoz avec un budget maximum de 400 000 FCFA | Réussi |
| Recherche sans résultat | Aucun résultat signalé |
| Consultation du bien ID 1 | Réussi |
| Consultation d'un identifiant inexistant | Bien absent signalé |
| Recherche avec un budget égal au prix du bien | Réussi |
| Questions de suivi avec conservation du contexte | Réussi |
| Détection d'une demande de visite non prise en charge | Réussi |
| Connexion du serveur MCP en STDIO | Vérifiée dans MCP Inspector |
| Connexion du serveur MCP en Streamable HTTP | Vérifiée dans MCP Inspector |
| Découverte des deux outils et de la ressource MCP | Vérifiée |
| Recherche via l'agent connecté au serveur MCP | Réussi |
| Détail d'un bien via l'agent connecté au serveur MCP | Réussi |
| Observation des appels MCP dans Logfire | Vérifiée |

Les tests doivent être relancés après toute modification des fonctions métier, du serveur MCP ou de l'agent.

## 14. Exécuter l'application : récapitulatif

### Préparer la base

Depuis la racine du dépôt, après installation des dépendances et configuration de `.env` :

```cmd
python -m database.init_db
python -m database.seed_properties
```

Les scripts de migration ne sont à exécuter que lorsque la structure existante doit être mise à jour.

### Démarrer le serveur MCP

Dans un premier terminal :

```cmd
python -m mcp_server.server
```

### Démarrer l'agent

Dans un deuxième terminal :

```cmd
python -m agent.agent
```

### Exemple de dialogue

```text
Vous : Je cherche un appartement F3 à Mermoz
       pour un budget maximum de 400000 FCFA.

Sama Kër : J'ai trouvé un appartement correspondant
           à votre recherche...

Vous : Donne-moi les détails complets du bien numéro 1.

Sama Kër : Voici les informations détaillées...

Vous : quitter

Sama Kër : Au revoir !
```

## 15. Sécurité et bonnes pratiques à retenir

1. **Séparer les responsabilités.** Garder la logique métier, l'accès aux données, le serveur MCP et l'agent dans des composants distincts.
2. **Ne pas faire confiance au modèle pour les données.** Les prix, disponibilités et caractéristiques doivent venir des outils et de la base, pas de l'imagination du modèle.
3. **Paramétrer les requêtes SQL.** Ne jamais insérer directement une valeur utilisateur dans une chaîne SQL.
4. **Valider les entrées.** Contrôler les types, les valeurs numériques et les critères incohérents.
5. **Structurer les retours d'outils.** Une réponse prévisible aide l'agent à distinguer succès, absence de résultat et erreur.
6. **Définir les limites de capacité.** Ne jamais promettre une action sans outil correspondant.
7. **Ajouter des garde-fous dans le code.** Les opérations qui doivent être bloquées ne doivent pas dépendre uniquement du prompt.
8. **Protéger les secrets.** Garder les clés API dans `.env`, exclure ce fichier de Git et fournir un exemple sans valeur réelle si nécessaire.
9. **Tracer sans exposer de données sensibles.** Vérifier ce qui est envoyé à Logfire et limiter les informations personnelles dans les journaux.
10. **Tester séparément les composants.** Tester les fonctions métier, le serveur MCP avec Inspector, puis l'agent comme client MCP.
11. **Documenter les commandes reproductibles.** Indiquer le dossier depuis lequel exécuter les commandes et les terminaux nécessaires.
12. **Versionner les dépendances.** Conserver les versions installées dans le fichier de dépendances pour faciliter la reproduction de l'environnement.

Vérifier notamment que `.gitignore` exclut les éléments sensibles et temporaires :

```gitignore
.env
.venv/
__pycache__/
*.pyc
.logfire/
```

Le fichier SQLite contenant les données fictives peut être versionné lorsqu'il fait partie du jeu de données de démonstration.

## 16. Réutiliser cette architecture dans un autre domaine

La méthode suivie pour Sama Kër peut être reprise pour construire un agent dans un autre secteur : gestion de stock, support client, réservation, ressources humaines ou gestion documentaire.

Le domaine change, mais la démarche reste similaire :

1. **Définir le besoin métier.** Lister les demandes que l'agent doit comprendre et les actions qu'il est autorisé à réaliser.
2. **Identifier les données.** Déterminer où se trouvent les informations fiables : base SQL, API ou fichiers.
3. **Créer une couche métier indépendante.** Écrire et tester des fonctions Python qui réalisent les opérations nécessaires sans dépendre du modèle.
4. **Définir des retours structurés.** Renvoyer des résultats explicites que l'agent peut interpréter.
5. **Exposer les capacités avec MCP.** Déclarer des outils pour les opérations et des ressources pour le contexte utile.
6. **Tester le serveur indépendamment.** Vérifier la découverte, les entrées, les sorties et les erreurs avec MCP Inspector.
7. **Connecter l'agent comme client MCP.** Laisser le modèle choisir parmi les outils disponibles, sans lui donner un accès direct et non contrôlé aux données.
8. **Écrire les instructions et les garde-fous.** Préciser les sources autorisées, les limites et les cas qui nécessitent une intervention humaine.
9. **Ajouter l'historique et l'observabilité.** Conserver le contexte utile et tracer les opérations.
10. **Tester des scénarios réels représentatifs.** Vérifier les cas normaux, les absences de résultat, les erreurs, les demandes ambiguës et les actions interdites.

### Exemple de transposition

Pour un assistant de gestion de stock, les fonctions métier pourraient être `rechercher_produit`, `consulter_stock` et `enregistrer_mouvement`. Le serveur MCP exposerait ces fonctions comme outils. L'agent interpréterait les demandes, mais les règles de stock et les écritures resteraient exécutées par le code métier, avec les contrôles nécessaires.

Cette approche permet de réutiliser le modèle d'architecture sans recopier le domaine immobilier : on conserve la séparation entre agent, outils, serveur MCP et données, puis on remplace les fonctions métier par celles du nouveau projet.

---

## Conclusion

Sama Kër Immobilier illustre la construction progressive d'un agent IA connecté à des données structurées. Le projet combine un modèle de langage pour comprendre les demandes, des fonctions Python pour appliquer les règles métier, SQLite pour stocker le catalogue et MCP pour exposer ces capacités de manière indépendante.

Le point essentiel à retenir est le suivant : **le modèle décide quel outil appeler et comment présenter le résultat ; le code métier reste responsable de l'accès aux données et de l'exécution des opérations.**

Cette séparation rend l'agent plus vérifiable, plus facile à tester et plus simple à adapter à un autre domaine.
