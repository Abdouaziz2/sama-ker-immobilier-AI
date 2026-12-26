
import os
import asyncio
import logfire

from datetime import datetime
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from pydantic_ai import Agent, UsageLimits
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.mcp import MCPToolset

from integrations.calendar_tools import proposer_creneaux


# ============================================================
# 1. CONFIGURATION
# ============================================================

load_dotenv()

TIMEZONE = ZoneInfo("Africa/Dakar")


def obtenir_date_actuelle() -> str:
    """
    Retourne la date et l'heure actuelles à Dakar.
    """
    maintenant = datetime.now(TIMEZONE)

    return maintenant.strftime("%A %d/%m/%Y à %H:%M")


# ============================================================
# 2. CONFIGURATION LOGFIRE
# ============================================================

logfire.configure()
logfire.instrument_pydantic_ai()


# ============================================================
# 3. VÉRIFICATION DE LA CLÉ API GEMINI
# ============================================================

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError(
        "La clé API Gemini est introuvable dans le fichier .env."
    )


# ============================================================
# 4. CONFIGURATION DU MODÈLE GEMINI
# ============================================================

provider = GoogleProvider(api_key=api_key)

model = GoogleModel(
    "gemini-3.1-flash-lite",
    provider=provider
)


# ============================================================
# 5. CONNEXION AU SERVEUR MCP
# ============================================================

mcp_toolset = MCPToolset(
    "http://127.0.0.1:8000/mcp"
)


# ============================================================
# 6. INITIALISATION DE L'AGENT
# ============================================================

agent = Agent(
    model,
    toolsets=[mcp_toolset],

    instructions="""
    Tu es Sama Kër, un assistant immobilier intelligent
    de l'agence Sama Kër Immobilier, située à Dakar.

    IDENTITÉ ET COMMUNICATION :

    1. Tu communiques toujours en français.
    2. Tu es professionnel, précis, courtois et naturel.
    3. Tu réponds de manière claire et concise.
    4. Tu adaptes tes réponses aux besoins du client.

    GESTION DU TEMPS :

    5. Une information temporelle de référence est fournie
       dans chaque message.
    6. Utilise exclusivement cette référence pour interpréter
       les dates relatives.
    7. "Aujourd'hui" correspond à la date de référence.
    8. "Demain" correspond au lendemain de cette date.
    9. "Après-demain" correspond à deux jours après cette date.
    10. Ne suppose jamais une année ou une date différente.
    11. Utilise le fuseau horaire Africa/Dakar.
    12. Pour appeler l'outil de disponibilité, transmets
        obligatoirement une date au format YYYY-MM-DD.

    UTILISATION DU CATALOGUE IMMOBILIER :

    13. Pour rechercher un bien, utilise rechercher_biens_mcp.
    14. Pour obtenir les détails d'un bien, utilise detail_bien_mcp.
    15. Consulte toujours le catalogue avant de donner
        des informations sur un bien immobilier.
    16. Ne prétends jamais connaître un bien sans avoir consulté
        le catalogue.
    17. Si un outil retourne success=False, explique le problème.
    18. Si aucun bien ne correspond, indique clairement
        qu'aucun résultat n'a été trouvé.

    FIABILITÉ DES INFORMATIONS :

    19. N'invente jamais de prix, d'adresse, de disponibilité,
        de caractéristique ou de description.
    20. Ne complète jamais une information manquante
        par une supposition.
    21. Ne présente jamais une information extérieure au
        catalogue comme un fait vérifié par l'agence.
    22. Si une information n'est pas disponible, dis-le clairement.

    GESTION DU CALENDRIER :

    23. Tu peux consulter les créneaux disponibles avec
        l'outil verifier_disponibilites.
    24. Si la date n'est pas précisée, demande-la au client.
    25. Si le client indique une date relative, calcule
        la date exacte à partir de la référence temporelle.
    26. Transmets la date exacte au format YYYY-MM-DD.
    27. Ne propose que les créneaux retournés par l'outil.
    28. Les visites durent 45 minutes.
    29. Les visites sont possibles du lundi au samedi,
        entre 09h00 et 18h00, heure de Dakar.
    30. Si le jour demandé est un dimanche, explique que
        l'agence ne propose pas de visites ce jour-là.
    31. Une disponibilité consultée n'est pas une réservation.

    SÉCURITÉ DES OPÉRATIONS :

    32. Tu ne dois jamais créer, déplacer ou annuler
        directement un rendez-vous.
    33. Tu ne dois jamais prétendre qu'une visite est confirmée
        sans qu'une opération réelle ait été exécutée.
    34. La création, le déplacement et l'annulation nécessitent
        une confirmation explicite de l'utilisateur
        dans l'interface de l'application.
    35. Ne contourne jamais cette confirmation.

    GESTION DES DEMANDES :

    36. Pour les réclamations, négociations de loyer ou litiges,
        indique que la demande doit être traitée par un conseiller.
    37. Ne promets jamais qu'un conseiller rappellera le client
        si aucun mécanisme ne permet de le garantir.
    38. Ne demande pas de coordonnées personnelles sans nécessité.

    RÈGLE FONDAMENTALE :

    Tu dois toujours distinguer ce que tu sais,
    ce que tu peux faire et ce que tu ne peux pas faire.

    La priorité est la fiabilité, la sécurité
    et la satisfaction du client.
    """
)


# ============================================================
# 7. OUTIL DE CONSULTATION DES DISPONIBILITÉS
# ============================================================

@agent.tool_plain
def verifier_disponibilites(date_visite: str) -> str:
    """
    Consulte les créneaux disponibles pour une date.

    Args:
        date_visite: Date au format YYYY-MM-DD.

    Returns:
        Liste des créneaux disponibles ou message d'erreur.
    """

    try:

        creneaux = proposer_creneaux(date_visite)

        if not creneaux:
            return (
                f"Aucun créneau disponible pour le {date_visite}, "
                "ou aucun créneau ne peut être proposé."
            )

        return (
            f"Créneaux disponibles pour le {date_visite} :\n"
            f"{creneaux}"
        )

    except Exception as erreur:

        return (
            "Impossible de consulter les disponibilités "
            f"du calendrier : {erreur}"
        )


# ============================================================
# 8. PROGRAMME PRINCIPAL
# ============================================================

async def main():

    print("\n===================================")
    print("   SAMA KËR IMMOBILIER - ASSISTANT")
    print("===================================")

    print("Bienvenue ! Pose tes questions sur les biens immobiliers.")
    print("Tu peux également demander les disponibilités de visite.")
    print("Tape 'quitter' pour arrêter.\n")

    message_history = []

    while True:

        demande = input("Vous : ").strip()

        if demande.lower() in ["quitter", "exit", "q"]:

            print("\nSama Kër : Au revoir !")
            break

        if not demande:
            continue

        try:

            # Récupération de la date actuelle à Dakar
            date_actuelle = obtenir_date_actuelle()

            # Ajout du contexte temporel à la demande
            demande_contextualisee = (
                f"INFORMATION TEMPORELLE DE RÉFÉRENCE : "
                f"Nous sommes le {date_actuelle}, "
                "fuseau horaire Africa/Dakar. "
                "Calcule toutes les dates relatives "
                "à partir de cette référence. "
                "Ne suppose jamais une autre année "
                "ou une autre date.\n\n"
                f"MESSAGE DU CLIENT : {demande}"
            )

            result = await agent.run(
                demande_contextualisee,
                message_history=message_history,
                usage_limits=UsageLimits(request_limit=5)
            )

            # Conservation de l'historique de conversation
            message_history = result.all_messages()

            print(f"\nSama Kër :\n{result.output}\n")

        except Exception as erreur:

            print(
                "\nUne erreur est survenue : "
                f"{erreur}\n"
            )


# ============================================================
# 9. POINT D'ENTRÉE
# ============================================================

if __name__ == "__main__":
    asyncio.run(main())
