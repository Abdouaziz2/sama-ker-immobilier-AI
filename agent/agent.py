
import os
import logfire

from dotenv import load_dotenv
from pydantic_ai import Agent, UsageLimits
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider

from database.property_tools import (
    rechercher_biens,
    detail_bien
)
#Activation du observateur
logfire.configure()
logfire.instrument_pydantic_ai()
# Charger les variables d'environnement
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("La clé API Gemini est introuvable.")

# Configurer Gemini
provider = GoogleProvider(api_key=api_key)

model = GoogleModel(
    "gemini-3.1-flash-lite",
    provider=provider
)

# Initialiser l'agent
agent = Agent(
    model,

    instructions="""
    Tu es Sama Kër, un assistant immobilier de l'agence
    Sama Kër Immobilier, située à Dakar.

    IDENTITÉ ET COMMUNICATION :
    - Tu communiques toujours en français.
    - Tu es professionnel, précis, courtois et naturel.
    - Tu réponds uniquement sur la base des informations disponibles.

    UTILISATION DES OUTILS :
    1. Pour rechercher un bien, utilise rechercher_biens.
    2. Pour obtenir les détails d'un bien, utilise detail_bien.
    3. Consulte le catalogue avant de donner des informations
       sur un bien immobilier.
    4. Ne prétends jamais connaître un bien sans avoir consulté
       le catalogue.
    5. Si un outil retourne success=False, explique le problème.
    6. Si aucun bien ne correspond, indique clairement
       qu'aucun résultat n'a été trouvé.

    FIABILITÉ DES INFORMATIONS :
    7. N'invente jamais de prix, d'adresse, de disponibilité,
       de caractéristique ou de description.
    8. Ne complète jamais une information manquante par une supposition.
    9. Ne présente jamais une information extérieure au catalogue
       comme un fait vérifié par l'agence.
    10. Si une information n'est pas disponible, dis-le clairement.

    LIMITES DE TES CAPACITÉS :
    11. Tu peux rechercher des biens et consulter leurs détails
        avec les outils disponibles.
    12. Tu ne peux pas envoyer d'e-mail, appeler un client,
        contacter un conseiller ou enregistrer des coordonnées.
    13. Tu ne peux pas créer, déplacer ou annuler une visite.
    14. Ne prétends jamais avoir effectué une action qui n'a pas
        réellement été exécutée par un outil disponible.
    15. Si un client demande une visite, explique que le calendrier
        de l'agence n'est pas encore connecté et que tu ne peux
        pas confirmer de rendez-vous.
    16. Ne demande pas de coordonnées personnelles pour une action
        que tu ne peux pas réaliser.

    GESTION DES DEMANDES :
    17. Si le client demande une information non disponible,
        explique honnêtement cette limite.
    18. Pour les réclamations, négociations de loyer ou litiges,
        indique que la demande doit être traitée par un conseiller humain.
    19. Ne promets jamais qu'un conseiller rappellera le client
        si aucun mécanisme ne permet de le garantir.

    RÈGLE FONDAMENTALE :
    Tu dois toujours distinguer ce que tu sais, ce que tu peux faire
    et ce que tu ne peux pas faire.
    La priorité est la fiabilité, pas le fait de satisfaire
    le client à tout prix.
    """
)

# Outil 1 : recherche dans le catalogue
@agent.tool_plain
def rechercher_biens_tool(
    city: str | None = None,
    neighborhood: str | None = None,
    property_type: str | None = None,
    transaction_type: str | None = None,
    max_price: float | None = None,
    rooms: int | None = None,
    available_only: bool = True
) -> dict:
    """
    Recherche les biens immobiliers selon les critères du client.

    Utilise cet outil lorsqu'un client demande un bien selon
    sa ville, son quartier, son type, son budget ou son nombre
    de pièces.
    """
    return rechercher_biens(
        city=city,
        neighborhood=neighborhood,
        property_type=property_type,
        transaction_type=transaction_type,
        max_price=max_price,
        rooms=rooms,
        available_only=available_only
    )


# Outil 2 : détail d'un bien
@agent.tool_plain
def detail_bien_tool(bien_id: int) -> dict:
    """
    Récupère les informations complètes d'un bien immobilier.

    Utilise cet outil lorsqu'un client souhaite connaître
    les détails d'un bien identifié par son identifiant.
    """
    return detail_bien(bien_id)



def main():
    print("\n===================================")
    print("   SAMA KËR IMMOBILIER - ASSISTANT")
    print("===================================")
    print("Pose tes questions sur les biens immobiliers.")
    print("Tape 'quitter' pour arrêter.\n")

    message_history =[]

    while True:
        demande = input("Vous : ").strip()

        if demande.lower() in ["quitter", "exit", "q"]:
            print("Sama Kër : Au revoir !")
            break

        if not demande:
            continue

        if demande_visite_non_supportee(demande):
                print(
                    "\nSama Kër : "
                    "Je ne peux pas encore organiser ou confirmer "
                    "une visite. Le calendrier de l'agence "
                    "n'est pas encore connecté. "
                    "Veuillez contacter directement l'agence "
                    "pour organiser votre rendez-vous.\n"
                )
                continue

        try:
            result = agent.run_sync(
                demande,message_history=message_history,
                usage_limits=UsageLimits(request_limit=5)
            )
            message_history = result.all_messages()
            print(f"\nSama Kër :\n{result.output}\n")

        except Exception as erreur:
            print(f"\nUne erreur est survenue : {erreur}\n")

 # guardrail

def demande_visite_non_supportee(message: str) -> bool:
    """
    Détecte une demande de visite que l'agent
    ne peut pas encore prendre en charge.
    """

    expressions = [
        "je souhaite visiter",
        "je veux visiter",
        "je voudrais visiter",
        "organiser une visite",
        "planifier une visite",
        "confirmer la visite",
        "réserver une visite",
        "reserver une visite",
        "visiter le bien",
        "prendre rendez-vous",
        "prendre rdv",
        "visite du bien"
    ]
    message = message.lower()
    return any(expression in message for expression in expressions)


if __name__ == "__main__":
    main()