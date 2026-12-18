
import unicodedata


def normaliser_texte(message: str) -> str:
    """Met le message en minuscules et retire les accents."""

    message = message.lower()
    message = unicodedata.normalize("NFD", message)

    return "".join(
        caractere
        for caractere in message
        if unicodedata.category(caractere) != "Mn"
    )


def classifier_intention(message: str) -> str:
    """Identifie l'intention principale du client."""

    texte = normaliser_texte(message)

    mots_visite = [
        "visiter",
        "visite",
        "rendez-vous",
        "rendez vous",
        "prendre rdv",
    ]

    if any(mot in texte for mot in mots_visite):
        return "REQUEST_VISIT"

    mots_details = [
        "details du bien",
        "detail du bien",
        "bien numero",
        "adresse du bien",
    ]

    if any(mot in texte for mot in mots_details):
        return "GET_PROPERTY_DETAILS"

    mots_recherche = [
        "je cherche",
        "je recherche",
        "trouve-moi",
        "trouve moi",
        "biens disponibles",
        "appartements disponibles",
    ]

    if any(mot in texte for mot in mots_recherche):
        return "SEARCH_PROPERTY"

    return "OTHER"
