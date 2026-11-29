# Météo Solaire pour Home Assistant

<img src="custom_components/meteo_solaire/brand/icon.png" alt="Logo Météo Solaire" width="104" align="right">

Météo Solaire fournit les conditions actuelles, 168 créneaux horaires et sept journées locales de prévisions. Elle affiche la température, le vent, les rafales, les précipitations, l’ensoleillement et l’énergie photovoltaïque estimée pour un champ de panneaux fixe. Le total sur sept jours comprend aujourd’hui et les six jours suivants.

L’intégration lit la latitude, la longitude et le fuseau horaire du domicile dans Home Assistant. Pour activer le solaire, saisis la puissance des panneaux en Wc, leur inclinaison et leur azimut mesuré depuis le nord.

## Installation via HACS

1. Dans **HACS → ⋮ → Dépôts personnalisés**, ajoute `https://github.com/LoBidouille/meteo-solaire` avec la catégorie **Intégration**.
2. Recherche **Météo Solaire** dans HACS et télécharge l’intégration.
3. Redémarre Home Assistant, puis ajoute **Météo Solaire** dans **Paramètres → Appareils et services → Ajouter une intégration**.
4. Renseigne les paramètres de tes panneaux. Tu peux les modifier ensuite via **Configurer** sur l’intégration.

Pour une installation manuelle, télécharge le code du dépôt et copie le dossier `custom_components/meteo_solaire` vers `/config/custom_components/meteo_solaire`, puis reprends à l’étape 3. [Dépôts personnalisés HACS](https://www.hacs.xyz/docs/faq/custom_repositories/)

L’intégration utilise l’API publique d’Open-Meteo pour un usage personnel non commercial. Elle envoie les coordonnées du domicile et les angles des panneaux à cette API. Home Assistant lance une actualisation toutes les 15 minutes. [Prévisions Open-Meteo](https://open-meteo.com/en/docs) · [Conditions de l’API](https://open-meteo.com/en/pricing)

## Tableau de bord

### Carte Lovelace interactive

La carte affiche la production prévue en kWh et la météo sur sept jours, avec les conditions, les températures max. et min., le cumul de précipitations et le vent maximal suivi des rafales en km/h. Sélectionne un jour dans l’une des deux vues pour le détail, dont le risque horaire de pluie et l’ensoleillement. La vue météo est aussi disponible sans panneaux configurés. Le logo s’affiche dans la liste des intégrations avec Home Assistant 2026.3 ou plus récent. [Images d’intégration](https://contributors.home-assistant.io/core/integrations/brands/)

1. Une fois l’intégration ajoutée, ouvre **Paramètres → Tableaux de bord → Ressources** et ajoute `/meteo_solaire/meteo-solaire-card.js` comme **Module JavaScript**. Active le mode avancé de ton profil si le menu Ressources est masqué.
2. Dans ton tableau de bord, choisis **Ajouter une carte → Manuel** puis colle cette configuration. Pour une vue dédiée pleine largeur, utilise [dashboard-lovelace.yaml](dashboard-lovelace.yaml) dans l’éditeur de configuration brute de ton tableau de bord.

```yaml
type: custom:meteo-solaire-card
theme: dark
```

Les options `theme: light` et `theme: auto` sont aussi disponibles. Si tu as renommé tes entités, indique leurs nouveaux identifiants dans `weather_entity`, `forecast_entity`, `rain_entity` ou `updated_entity`. Pour afficher la prochaine averse estimée par Météo-France quand le radar fournit un horaire, renseigne `radar_entity` avec ton capteur `next_rain`. [Ressources Lovelace](https://contributors.home-assistant.io/frontend/custom-ui/resources/)

### Cartes Home Assistant

Crée un tableau de bord dans **Paramètres → Tableaux de bord**, ouvre-le et passe en mode édition. Dans son **Éditeur de configuration brute**, colle le contenu de [dashboard.yaml](dashboard.yaml). Pour ajouter cette vue à un tableau de bord existant, reprends seulement l’entrée `Météo Solaire` de la liste `views`. Les identifiants utilisés dans le fichier sont ceux proposés lors de l’ajout de l’intégration. Ajuste-les si tu les as renommés ou si Home Assistant a ajouté un suffixe.

| Entité | Donnée |
| --- | --- |
| `weather.meteo_solaire` | Conditions actuelles et prévisions horaires ou journalières, utilisables avec `weather.get_forecasts` |
| `sensor.meteo_solaire_production_aujourdhui` | Estimation du total photovoltaïque de la journée en kWh |
| `sensor.meteo_solaire_production_demain` | Estimation en kWh pour demain |
| `sensor.meteo_solaire_semaine` | Total photovoltaïque en kWh et détail des sept jours dans l’attribut `jours` |
| `sensor.meteo_solaire_ensoleillement_aujourdhui` | Durée d’ensoleillement prévue en heures |
| `sensor.meteo_solaire_prochaines_precipitations` | Début du premier créneau de 15 minutes prévu à au moins 0,1 mm, sur environ six heures |
| `sensor.meteo_solaire_mise_a_jour` | Heure à laquelle Home Assistant a reçu et traité les dernières prévisions |

L’action `meteo_solaire.previsions_solaires` retourne deux listes, `hourly` et `daily`, avec une valeur `kwh` par période. Chaque heure est identifiée par son début en UTC. Les cumuls journaliers suivent le fuseau de Home Assistant et tiennent compte des passages à l’heure d’été et d’hiver. Une valeur `null` signale des données manquantes.

```yaml
action: meteo_solaire.previsions_solaires
response_variable: solaire
```

## Sources et précision

- **Météo**. Open-Meteo sélectionne automatiquement les modèles selon le lieu et l’échéance. Pour la France, la documentation décrit notamment la contribution d’AROME à haute résolution. La prévision à 15 minutes suit les sorties des modèles. Pour une source radar complémentaire dans l’heure, ajoute l’intégration officielle **Météo-France** dans Home Assistant et affiche son capteur `next_rain` sur la même vue. La probabilité journalière disponible dans `jours` est le maximum des probabilités horaires. [Modèles Open-Meteo](https://open-meteo.com/en/docs) · [Intégration Météo-France](https://www.home-assistant.io/integrations/meteo_france)
- **Solaire**. Le calcul utilise le rayonnement prévu dans le plan des panneaux, ajuste le rendement selon la température estimée des modules, puis applique des pertes globales et, si renseignée, la limite AC de l’onduleur. Les pertes sont réglées initialement à 14 % et la puissance AC maximale est laissée à 0 W, ce qui laisse l’écrêtage désactivé. L’ombre propre au toit et la production réelle de l’onduleur demandent des mesures sur place pour ajuster le modèle. L’estimation d’aujourd’hui couvre la journée entière. [Rayonnement incliné](https://open-meteo.com/en/docs) · [Modèle thermique de Faiman](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.temperature.faiman.html) · [Modèle PVWatts](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/point-value-models/pvwatts/)
- **Vérification locale**. Pour évaluer la précision par échéance, compare les prévisions archivées aux relevés d’une station proche ou à tes capteurs. Pour les kWh et l’ombre de ton toit, la référence est l’énergie mesurée par ton onduleur. [Archives horaires de Météo-France](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-horaires) · [Historique des prévisions Open-Meteo](https://open-meteo.com/en/docs/previous-runs-api)

## Tests

Depuis ce dossier, exécute `python3 -m unittest discover -s tests -v`. Le test de fonctionnement de l’intégration utilise Home Assistant Core 2025.12.5.

Fournisseurs repérés dans le [catalogue public-apis](https://github.com/public-apis/public-apis#weather).
