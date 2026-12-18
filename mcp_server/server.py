from fastmcp import FastMCP
from database.property_tools import rechercher_biens,detail_bien


# Création du serveur MCP
mcp = FastMCP("Sama Ker Immobilier")


@mcp.tool()
def rechercher_biens_mcp(
    city: str | None = None,
    neighborhood: str | None = None,
    property_type: str | None = None,
    transaction_type: str | None = None,
    max_price: float | None = None,
    rooms: int | None = None,
    available_only: bool = True
) -> dict:
    """
    Recherche des biens immobiliers dans le catalogue de Sama Kër.

    Permet de filtrer les biens par ville, quartier, type,
    transaction, prix maximum et nombre de pièces.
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
@mcp.tool()
def detail_bien_mcp(bien_id:int)->dict:
    """Récupère les informations détaillées d'un bien immobilier
    à partir de son identifiant."""
    return detail_bien(bien_id)

# Ressources
@mcp.resource("agency://sama-ker-immobilier")
def informations_agence() -> str:
    """
    Fournit les informations générales de l'agence Sama Kër Immobilier.
    """
    return """
    Nom : Sama Kër Immobilier

    Activité : Agence immobilière au Sénégal.

    Services :
    - Location de logements
    - Vente de biens immobiliers
    - Recherche de biens selon les critères des clients
    - Présentation des caractéristiques des biens disponibles

    Zone principale : Dakar et ses environs.

    Catalogue : 30 biens immobiliers fictifs utilisés
    dans le cadre du projet de formation ODC.
    """
if __name__ == "__main__":
    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000
    )