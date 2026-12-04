"""Diagnostics (Paramètres → Appareils et services → ⋮ → Télécharger les diagnostics)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.core import HomeAssistant

from .const import VERSION
from .coordinator import LabellenergieConfigEntry

# Données personnelles masquées : le fichier peut être joint sans risque à un ticket GitHub
A_MASQUER = {CONF_EMAIL, CONF_PASSWORD, "numero", "adresse", "nom", "pdc_contrat_id"}


def _resume_conso(periodes: Any) -> dict[str, Any] | None:
    if periodes is None:
        return None  # lecture en échec
    if not periodes:
        return {"periodes": 0}
    return {
        "periodes": len(periodes),
        "premiere": periodes[0].debut.isoformat(),
        "derniere": periodes[-1].fin.isoformat(),
        "codes": sorted({code for p in periodes for code in p.codes}),
    }


def _resume_pdl(pdl: dict[str, Any]) -> dict[str, Any]:
    factures = pdl.get("factures") or []
    return async_redact_data(
        {
            "numero": pdl.get("numero"),
            "nom": pdl.get("nom"),
            "adresse": pdl.get("adresse"),
            "pdc_contrat_id": pdl.get("pdc_contrat_id"),
            "type_compteur": pdl.get("type_compteur"),
            "nom_offre": pdl.get("nom_offre"),
            "offre": pdl.get("offre"),
            "offre_future": pdl.get("offre_future"),
            "repricing": pdl.get("repricing"),
            "factures": {
                "nombre": len(factures),
                "premier_mois": factures[0].mois.isoformat() if factures else None,
                "dernier_mois": factures[-1].mois.isoformat() if factures else None,
            },
            "consommations": {
                cle: _resume_conso(valeur) for cle, valeur in (pdl.get("consommations") or {}).items()
            },
            "temperatures_annees": sorted((pdl.get("temperatures") or {}).keys()),
        },
        A_MASQUER,
    )


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: LabellenergieConfigEntry
) -> dict[str, Any]:
    """État de l'intégration, sans identifiants ni données personnelles."""
    coordinator = entry.runtime_data
    return {
        "version": VERSION,
        "entry": async_redact_data(dict(entry.data), A_MASQUER),
        "derniere_mise_a_jour_reussie": coordinator.last_update_success,
        "points_de_livraison": [_resume_pdl(pdl) for pdl in (coordinator.data or {}).values()],
    }
