"""Constantes de l'intégration La Belle Énergie."""

DOMAIN = "labellenergie"

MANUFACTURER = "La Belle Énergie"

BASE_URL = "https://espace-client.labellenergie.fr"
API_LOGIN = "/portail/api/custom-token-auth"
API_LISTE_PDL = "/portail/api/v2/espace-client-liste-pdl"
API_INFOS_PDL = "/portail/api/v2/espace-client-pdl-infos"
API_FACTURES = "/portail/api/v2/espace-client/data-factures/{groupe_id}"
API_CONSO = "/portail/api/v2/espace-client/data-consommations/{pdc_contrat_id}"

VERSION = "0.3.0"
USER_AGENT = f"Mozilla/5.0 (compatible; HomeAssistant-labellenergie/{VERSION})"

# Le prix actuel (HC/HP) est recalculé localement, sans appel réseau.
# Enedis transmet la consommation de la veille dans la matinée : relectures à heures fixes
# (heure locale), à une minute tirée au hasard par installation.
HEURES_RELECTURE = (8, 11, 14, 20)
NOM_APPAREIL = "labelleenergie"
