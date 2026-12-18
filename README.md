<div align="center">

# 🌦️ Infoclimat Integration for Home Assistant

**Intégration personnalisée Home Assistant pour récupérer en temps réel les observations météorologiques des stations du réseau Infoclimat (StatIC & SYNOP).**

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge)](https://github.com/hacs/integration)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)
[![Security Policy](https://img.shields.io/badge/Security-Policy-blue.svg?style=for-the-badge)](SECURITY.md)
[![GitHub stars](https://img.shields.io/github/stars/nickdesi/home-assistant-infoclimat?style=social)](https://github.com/nickdesi/home-assistant-infoclimat/stargazers)
[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-GitHub%20Sponsors-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white)](https://github.com/sponsors/nickdesi)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Soutenir-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/nickdesi)

<br />

<p align="center">
  ⭐ <b>Si vous utilisez cette intégration pour vos stations météo sur Home Assistant, pensez à laisser une étoile sur GitHub !</b> ⭐
</p>

</div>

---

## ✨ Caractéristiques

- 🚀 **Configuration Simplifiée (Config Flow)** : Installation et authentification directes via l'interface utilisateur de Home Assistant.
- ⚡ **Mises à jour intelligentes (DataUpdateCoordinator)** : Toutes les entités d'une même station sont mises à jour en un seul appel API toutes les 10 minutes (respect strict de la charte *fair-use* d'Infoclimat).
- 🌡️ **Unités natives** : les valeurs sont reprises telles que fournies par l'API Infoclimat (°C, hPa, %, km/h, °, mm). Seules les données réellement mesurées par la station créent une entité.
- 🏠 **Appareil Unifié** : Regroupement de toutes les entités sous un seul appareil représentant la station de mesure dans l'interface de Home Assistant.

---

## 📊 Données Supportées (selon capteurs de la station)

| Donnée Météo | Unité | Description |
| :--- | :--- | :--- |
| **Température** | °C | Température sous abri normalisé |
| **Humidité Relative** | % | Taux d'humidité de l'air |
| **Point de Rosée** | °C | Température de condensation |
| **Pression atmosphérique** | hPa | Pression au niveau de la mer |
| **Vent Moyen** | km/h & ° | Vitesse et direction du vent |
| **Rafales de Vent** | km/h | Vitesse maximale sur 10 min |
| **Pluie du jour** | mm | Précipitations cumulées depuis minuit |
| **Pluie (1h)** | mm | Précipitations sur la dernière heure |
| **Intensité de pluie** | mm/h | Intensité instantanée des précipitations |
| **Rayonnement Solaire** | W/m² | Irradiance globale |

---

## 📦 Installation via HACS

1. Assurez-vous que [HACS](https://hacs.xyz/) est installé sur votre instance Home Assistant.
2. Allez dans **HACS** > **Intégrations** > Menu `⋮` (en haut à droite) > **Dépôts personnalisés**.
3. Ajoutez l'URL de ce dépôt : `https://github.com/nickdesi/home-assistant-infoclimat` et sélectionnez la catégorie **Intégration**.
4. Cliquez sur **Ajouter**, puis recherchez **Infoclimat** et téléchargez-le.
5. Redémarrez Home Assistant.

---

## ⚙️ Configuration dans Home Assistant

1. Allez dans **Paramètres** > **Appareils et services** > **Ajouter une intégration**.
2. Recherchez et sélectionnez **Infoclimat**.
3. Renseignez :
   - **Jeton d'API (Token)** : Votre clé d'API personnelle obtenue sur [Infoclimat Open Data](https://www.infoclimat.fr/opendata/).
   - **Identifiant de la station (ID)** : L'identifiant de votre station StatIC (ex: `000YF` pour Malintrat ou `07460` pour Clermont-Ferrand Aulnat).
4. Soumettez le formulaire. Vos capteurs et appareils apparaissent instantanément !

---

## 🌟 Stargazers & Communauté

<div align="center">

[![Star History Chart](https://api.star-history.com/svg?repos=nickdesi/home-assistant-infoclimat&type=Date)](https://star-history.com/#nickdesi/home-assistant-infoclimat&Date)

</div>

---

## 🤝 Contribuer

Les contributions, signalements de bugs et suggestions sont les bienvenus ! Consultez [CONTRIBUTING.md](CONTRIBUTING.md) et [SECURITY.md](SECURITY.md).

---

## 📄 Attribution & Licence

Les données météorologiques proviennent de l'association bénévole **[Infoclimat](https://www.infoclimat.fr/)**. Il est recommandé de les citer sur vos tableaux de bord et de soutenir leur travail.

Projet open-source distribué sous licence [MIT](LICENSE).
