"""Coordinateur de mise à jour des tarifs."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ApiError, AuthError, LabellenergieClient
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

type LabellenergieConfigEntry = ConfigEntry[LabellenergieCoordinator]


class LabellenergieCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Récupère les PDL et leur offre courante (données indexées par numéro de PDL)."""

    config_entry: LabellenergieConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: LabellenergieConfigEntry,
        client: LabellenergieClient,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            # Pas d'intervalle fixe : relectures à heures fixes (voir __init__.py)
            update_interval=None,
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            pdls = await self.client.async_get_pdls()
        except AuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ApiError as err:
            raise UpdateFailed(str(err)) from err

        self._notifier_nouveaux_pdl(pdls)
        return self._garder_les_valeurs_connues(pdls)

    def _garder_les_valeurs_connues(self, pdls: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """Une lecture qui a échoué (factures ou consommations à None) garde les valeurs
        précédentes au lieu de rendre les capteurs indisponibles jusqu'à la relecture suivante."""
        precedent = self.data or {}
        for numero, pdl in pdls.items():
            avant = precedent.get(numero) or {}
            if pdl.get("factures") is None:
                pdl["factures"] = avant.get("factures") or []
            conso = pdl.get("consommations")
            if isinstance(conso, dict):
                conso_avant = avant.get("consommations") or {}
                for cle, valeur in conso.items():
                    if valeur is None and conso_avant.get(cle) is not None:
                        conso[cle] = conso_avant[cle]
        return pdls

    def _notifier_nouveaux_pdl(self, pdls: dict[str, dict[str, Any]]) -> None:
        """Notification pour chaque PDL qui n'a pas encore d'appareil.

        Rien n'est envoyé à la configuration initiale (aucun appareil enregistré
        pour cette entrée), ni pour un PDL déjà connu après un redémarrage.
        """
        registre = dr.async_get(self.hass)
        connus = {
            identifiant[1]
            for appareil in dr.async_entries_for_config_entry(
                registre, self.config_entry.entry_id
            )
            for identifiant in appareil.identifiers
            if identifiant[0] == DOMAIN
        }
        if not connus:
            return
        for numero, pdl in pdls.items():
            if numero in connus:
                continue
            persistent_notification.async_create(
                self.hass,
                f"Nouveau point de livraison détecté : {pdl['nom']}. "
                "Ses entités ont été ajoutées automatiquement.",
                title="La Belle Énergie : nouveau point de livraison",
                notification_id=f"{DOMAIN}_nouveau_pdl_{numero}",
            )
