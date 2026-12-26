
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from integrations.google_calendar import get_calendar_service


# ============================================================
# CONFIGURATION
# ============================================================

TIMEZONE = ZoneInfo("Africa/Dakar")

DUREE_VISITE = timedelta(minutes=45)

HEURE_OUVERTURE = time(9, 0)
HEURE_FERMETURE = time(18, 0)


# ============================================================
# OUTILS INTERNES
# ============================================================

def _convertir_intervalle(event: dict):
    """Convertit un événement Google en intervalle horaire local."""

    debut = event.get("start", {})
    fin = event.get("end", {})

    if "dateTime" in debut:
        debut_dt = datetime.fromisoformat(
            debut["dateTime"].replace("Z", "+00:00")
        ).astimezone(TIMEZONE)
    else:
        debut_dt = datetime.combine(
            date.fromisoformat(debut["date"]),
            time.min,
            tzinfo=TIMEZONE
        )

    if "dateTime" in fin:
        fin_dt = datetime.fromisoformat(
            fin["dateTime"].replace("Z", "+00:00")
        ).astimezone(TIMEZONE)
    else:
        fin_dt = datetime.combine(
            date.fromisoformat(fin["date"]),
            time.min,
            tzinfo=TIMEZONE
        )

    return debut_dt, fin_dt


def _valider_creneau(date_visite: str, heure_debut: str):
    """Valide la date et l'heure d'une visite."""

    try:
        debut = datetime.strptime(
            f"{date_visite} {heure_debut}",
            "%Y-%m-%d %H:%M"
        ).replace(tzinfo=TIMEZONE)

    except (ValueError, TypeError):
        return None, {
            "success": False,
            "error": "Date ou heure invalide. Formats attendus : AAAA-MM-JJ et HH:MM."
        }

    fin = debut + DUREE_VISITE

    if debut.weekday() == 6:
        return None, {
            "success": False,
            "error": "Les visites ne sont pas disponibles le dimanche."
        }

    if (
        debut.time() < HEURE_OUVERTURE
        or fin.time() > HEURE_FERMETURE
    ):
        return None, {
            "success": False,
            "error": "La visite doit être comprise entre 09h00 et 18h00."
        }

    if debut <= datetime.now(TIMEZONE):
        return None, {
            "success": False,
            "error": "Impossible de programmer une visite dans le passé."
        }

    return (debut, fin), None


def _recuperer_evenements(service, debut_journee, fin_journee):
    """Récupère tous les événements de la période, avec pagination."""

    evenements = []
    page_token = None

    while True:
        params = {
            "calendarId": "primary",
            "timeMin": debut_journee.isoformat(),
            "timeMax": fin_journee.isoformat(),
            "singleEvents": True,
            "orderBy": "startTime",
            "maxResults": 2500
        }

        if page_token:
            params["pageToken"] = page_token

        response = service.events().list(**params).execute()

        evenements.extend(response.get("items", []))

        page_token = response.get("nextPageToken")

        if not page_token:
            break

    return evenements


# ============================================================
# 1. RECHERCHE DES CRENEAUX DISPONIBLES
# ============================================================

def proposer_creneaux(
    date_visite: str,
    ignorer_event_id: str | None = None
) -> dict:
    """
    Recherche les créneaux libres pour une date donnée.

    Durée : 45 minutes.
    Horaires : 09h00 à 18h00.
    Jours : lundi au samedi.

    ignorer_event_id permet d'exclure un événement
    lors du déplacement d'une visite.
    """

    try:
        jour = date.fromisoformat(date_visite)

    except (ValueError, TypeError):
        return {
            "success": False,
            "error": "Date invalide. Format attendu : AAAA-MM-JJ."
        }

    if jour.weekday() == 6:
        return {
            "success": False,
            "error": "Les visites ne sont pas disponibles le dimanche."
        }

    debut_journee = datetime.combine(
        jour,
        HEURE_OUVERTURE,
        tzinfo=TIMEZONE
    )

    fin_journee = datetime.combine(
        jour,
        HEURE_FERMETURE,
        tzinfo=TIMEZONE
    )

    try:
        service = get_calendar_service()

        evenements = _recuperer_evenements(
            service,
            debut_journee,
            fin_journee
        )

    except Exception as exc:
        return {
            "success": False,
            "error": f"Impossible de consulter le calendrier : {exc}"
        }

    creneaux_libres = []

    maintenant = datetime.now(TIMEZONE)

    debut_creneau = debut_journee

    while debut_creneau + DUREE_VISITE <= fin_journee:

        fin_creneau = debut_creneau + DUREE_VISITE

        conflit = False

        for evenement in evenements:

            if evenement.get("status") == "cancelled":
                continue

            if evenement.get("transparency") == "transparent":
                continue

            # Exclure l'événement en cours de déplacement.
            if (
                ignorer_event_id
                and evenement.get("id") == ignorer_event_id
            ):
                continue

            debut_event, fin_event = _convertir_intervalle(evenement)

            if (
                debut_creneau < fin_event
                and fin_creneau > debut_event
            ):
                conflit = True
                break

        if not conflit and debut_creneau > maintenant:

            creneaux_libres.append({
                "start": debut_creneau.isoformat(),
                "end": fin_creneau.isoformat()
            })

        debut_creneau += DUREE_VISITE

    return {
        "success": True,
        "date": jour.isoformat(),
        "timezone": "Africa/Dakar",
        "duration_minutes": 45,
        "available_slots": creneaux_libres,
        "count": len(creneaux_libres)
    }


# ============================================================
# 2. CREATION D'UNE VISITE
# ============================================================

def creer_visite(
    date_visite: str,
    heure_debut: str,
    nom_client: str,
    bien_id: int,
    confirmation_humaine: bool = False
) -> dict:
    """Crée une visite après confirmation humaine."""

    if confirmation_humaine is not True:
        return {
            "success": False,
            "error": "Création refusée : confirmation humaine obligatoire."
        }

    if not isinstance(nom_client, str) or not nom_client.strip():
        return {
            "success": False,
            "error": "Le nom du client est obligatoire."
        }

    if not isinstance(bien_id, int) or isinstance(bien_id, bool) or bien_id < 1:
        return {
            "success": False,
            "error": "Identifiant du bien invalide."
        }

    intervalle, erreur = _valider_creneau(
        date_visite,
        heure_debut
    )

    if erreur:
        return erreur

    debut, fin = intervalle

    disponibilites = proposer_creneaux(date_visite)

    if not disponibilites["success"]:
        return disponibilites

    creneau_disponible = any(
        slot["start"] == debut.isoformat()
        for slot in disponibilites["available_slots"]
    )

    if not creneau_disponible:
        return {
            "success": False,
            "error": "Ce créneau n'est plus disponible."
        }

    evenement = {
        "summary": f"Visite immobilière - Bien #{bien_id}",
        "description": (
            f"Visite immobilière\n"
            f"Client : {nom_client.strip()}\n"
            f"Référence du bien : {bien_id}\n"
            f"Durée : 45 minutes"
        ),
        "start": {
            "dateTime": debut.isoformat(),
            "timeZone": "Africa/Dakar"
        },
        "end": {
            "dateTime": fin.isoformat(),
            "timeZone": "Africa/Dakar"
        }
    }

    try:
        service = get_calendar_service()

        resultat = service.events().insert(
            calendarId="primary",
            body=evenement
        ).execute()

        return {
            "success": True,
            "message": "Visite créée avec succès.",
            "event_id": resultat.get("id"),
            "event_link": resultat.get("htmlLink"),
            "start": debut.isoformat(),
            "end": fin.isoformat()
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Impossible de créer la visite : {exc}"
        }


# ============================================================
# 3. DEPLACEMENT D'UNE VISITE
# ============================================================

def deplacer_visite(
    event_id: str,
    nouvelle_date: str,
    nouvelle_heure: str,
    confirmation_humaine: bool = False
) -> dict:
    """Déplace une visite après confirmation humaine."""

    if confirmation_humaine is not True:
        return {
            "success": False,
            "error": "Déplacement refusé : confirmation humaine obligatoire."
        }

    if not isinstance(event_id, str) or not event_id.strip():
        return {
            "success": False,
            "error": "Identifiant de l'événement obligatoire."
        }

    intervalle, erreur = _valider_creneau(
        nouvelle_date,
        nouvelle_heure
    )

    if erreur:
        return erreur

    debut, fin = intervalle

    try:
        service = get_calendar_service()

        evenement = service.events().get(
            calendarId="primary",
            eventId=event_id
        ).execute()

        if evenement.get("status") == "cancelled":
            return {
                "success": False,
                "error": "Impossible de déplacer une visite annulée."
            }

        ancien_debut, ancien_fin = _convertir_intervalle(evenement)

        if ancien_debut == debut and ancien_fin == fin:
            return {
                "success": True,
                "message": "La visite est déjà programmée à ce créneau.",
                "event_id": event_id
            }

        # Exclure la visite actuelle de la recherche.
        disponibilites = proposer_creneaux(
            nouvelle_date,
            ignorer_event_id=event_id
        )

        if not disponibilites["success"]:
            return disponibilites

        creneau_disponible = any(
            slot["start"] == debut.isoformat()
            for slot in disponibilites["available_slots"]
        )

        if not creneau_disponible:
            return {
                "success": False,
                "error": "Le nouveau créneau n'est pas disponible."
            }

        evenement["start"] = {
            "dateTime": debut.isoformat(),
            "timeZone": "Africa/Dakar"
        }

        evenement["end"] = {
            "dateTime": fin.isoformat(),
            "timeZone": "Africa/Dakar"
        }

        resultat = service.events().update(
            calendarId="primary",
            eventId=event_id,
            body=evenement
        ).execute()

        return {
            "success": True,
            "message": "Visite déplacée avec succès.",
            "event_id": resultat.get("id"),
            "event_link": resultat.get("htmlLink"),
            "new_start": debut.isoformat(),
            "new_end": fin.isoformat()
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Impossible de déplacer la visite : {exc}"
        }


# ============================================================
# 4. ANNULATION D'UNE VISITE
# ============================================================

def annuler_visite(
    event_id: str,
    confirmation_humaine: bool = False
) -> dict:
    """Annule une visite après confirmation humaine."""

    if confirmation_humaine is not True:
        return {
            "success": False,
            "error": "Annulation refusée : confirmation humaine obligatoire."
        }

    if not isinstance(event_id, str) or not event_id.strip():
        return {
            "success": False,
            "error": "Identifiant de l'événement obligatoire."
        }

    try:
        service = get_calendar_service()

        evenement = service.events().get(
            calendarId="primary",
            eventId=event_id
        ).execute()

        if evenement.get("status") == "cancelled":
            return {
                "success": False,
                "error": "Cette visite est déjà annulée."
            }

        service.events().delete(
            calendarId="primary",
            eventId=event_id
        ).execute()

        return {
            "success": True,
            "message": "Visite annulée avec succès.",
            "event_id": event_id
        }

    except Exception as exc:
        return {
            "success": False,
            "error": f"Impossible d'annuler la visite : {exc}"
        }
