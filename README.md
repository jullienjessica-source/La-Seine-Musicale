# La Seine Musicale : veille concurrentielle

Workshop M2 Data & Customer Experience. Outil de veille automatique sur la programmation, les prix, la jauge, le remplissage et le genre des spectacles de quatre salles concurrentes de La Seine Musicale : Accor Arena, Dôme de Paris, Philharmonie de Paris et Théâtre des Champs-Élysées. Les genres sont ramenés aux 23 catégories du référentiel La Seine Musicale.

Seules des données publiques sont collectées, dans le respect des CGU des sites, avec une collecte espacée et une marge d'erreur indiquée.

## Arborescence

| Dossier | Contenu |
|---|---|
| `dashboard/` | Dashboard de veille aux couleurs de La Seine Musicale (`index.html`, fichier autonome, données intégrées). `index_original.html` est la version avant application de la charte. |
| `prototype/` | Prototype de relevé J-1 : `donnees_statiques.xlsx` (salles, spectacles, représentations), `releves_dynamiques.xlsx` (observations datées, prix, remplissage estimé). |
| `prototype/releves/` | Relevés au format JSON et captures de billetterie (catégories et plan) utilisées pour estimer le remplissage. |
| `prototype/scripts/maj.py` | Ajoute un relevé JSON aux deux Excel et régénère les CSV : `python3 maj.py releves/AAAA-MM-JJ.json`. |
| `prototype/export/` | `veille.csv` et `prix.csv`, les données qui alimentent le dashboard. |
| `prototype/apps-script/` | Kit pour héberger données et dashboard sur Google Apps Script (voir `LISEZ-MOI.md`). Aucun jeton n'est stocké dans le dépôt : il se règle dans les propriétés du script. |
| `prototype/module-remplissage/` | Prompt du module de taux de remplissage estimé (alerte J-1 et dépôt des captures). |
| `lot-L3/` | Table de correspondance des genres (v1 à v3) et jeu de données historique v1 (spectacles, représentations, observations, prix par catégorie). |
| `audit-philharmonie/` | Audit des sources de la Philharmonie de Paris et premier relevé de la Grande Salle. |

## Méthode de remplissage

Le remplissage n'est jamais présenté comme un nombre de places vendues. Il est estimé à partir des catégories épuisées, pondérées par leur part de jauge, et affiché sous forme de fourchette avec une marge (± 5 à ± 15 points selon la salle). Pour Accor Arena et le Dôme de Paris, l'estimation repose sur les captures de billetterie déposées à J-1.

## Déployer le dashboard

Sur Vercel ou GitHub Pages, choisir `dashboard/` comme dossier racine : `index.html` s'ouvre sans serveur ni dépendance.

## Usage de l'IA

Claude (Anthropic) a été utilisé pour l'audit des sources, la table des genres, la lecture des captures de billetterie, le script de mise à jour et la mise aux couleurs du dashboard.
