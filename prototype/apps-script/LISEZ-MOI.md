# Héberger la veille J-1 sur Google Apps Script

Ce dossier contient tout ce qu'il faut pour mettre les données et le dashboard dans votre compte Google.
- Les données sont dans un **Google Sheet**, avec deux onglets : `veille` et `prix`.
- Le dashboard est une **web app Apps Script** liée à ce Sheet.

| Fichier | Rôle |
|---|---|
| `veille_google_sheet.xlsx` | Données de départ (onglets `veille` et `prix`) à ouvrir dans Google Sheets |
| `Code.gs` | Code serveur : affiche le dashboard, lit le Sheet, reçoit les mises à jour |
| `Index.html` | Le dashboard : alerte J-1, cartes de la semaine, évolutions, prix par genre, historique |

## 1. Créer le Google Sheet (5 min)
1. Déposez `veille_google_sheet.xlsx` dans Google Drive.
2. Ouvrez-le avec Google Sheets, puis faites **Fichier > Enregistrer au format Google Sheets**.
3. Renommez-le « Veille concurrents ». Vérifiez qu'il a bien deux onglets, `veille` et `prix`.

## 2. Ajouter le code (5 min)
1. Dans le Sheet, ouvrez **Extensions > Apps Script**.
2. Remplacez le contenu de `Code.gs` par celui du fichier `Code.gs`.
3. Cliquez sur **+ > HTML** et nommez le fichier `Index`, sans extension. Collez-y le contenu de `Index.html`.
4. Enregistrez.

## 3. Publier le dashboard (2 min)
1. Cliquez sur **Déployer > Nouveau déploiement**, puis choisissez le type **Application Web**.
2. Pour « Exécuter en tant que », choisissez **Moi**.
3. Pour « Qui a accès », choisissez **Uniquement moi** ou **Toute personne de votre organisation**. Ne choisissez pas « Tout le monde » : les données ne seraient plus protégées.
4. Autorisez l'accès au Sheet quand Google le demande.
5. Copiez l'URL qui se termine par `/exec`. C'est le lien du dashboard.

Après chaque modification du code, faites **Déployer > Gérer les déploiements > Modifier > Nouvelle version**. L'URL ne change pas.

## 4. Mettre à jour les données chaque jour
Les relevés continuent de s'écrire dans les deux Excel du projet : `donnees_statiques.xlsx` et `releves_dynamiques.xlsx`. Ensuite, `maj.py` produit `export/veille.csv` et `export/prix.csv`. Il faut copier ces deux CSV dans le Sheet. Deux façons de le faire :

**A. Automatique (recommandé)** : Claude envoie les CSV à la web app après chaque relevé.
1. Dans Apps Script, ouvrez **Paramètres du projet > Propriétés du script**. Ajoutez la propriété `JETON_MAJ` et donnez-lui une longue valeur au hasard (par exemple 30 caractères).
2. Dans les paramètres du projet Claude, ouvrez l'environnement cloud et autorisez le domaine `script.google.com`. Ajoutez aussi deux variables d'environnement, `APPS_SCRIPT_URL` (l'URL `/exec`) et `APPS_SCRIPT_JETON` (le jeton). Ne collez jamais le jeton dans la conversation.
3. Claude envoie alors `{"jeton":…, "veille": <csv>, "prix": <csv>}` en POST sur l'URL.
   Remarque : si l'accès est limité à « Uniquement moi », Google refuse les envois qui viennent de l'extérieur. Il faut alors un second déploiement réservé aux envois, en accès « Tout le monde ». Il reste protégé par le jeton et ne renvoie aucune donnée.

**B. Manuelle** : déposez les deux CSV dans Drive et indiquez leurs ID dans la fonction `importerDepuisDrive()`. Exécutez-la, ou programmez-la avec un déclencheur horaire, tous les jours à 10h30.

## Ce qui ne change pas
- La méthode de remplissage, les marges et l'alerte « Captures à fournir » pour l'Accor Arena et le Dôme sont les mêmes que dans le dashboard Claude.
- Les captures se déposent toujours dans le fil du projet. Claude les lit, met à jour les Excel, puis le Sheet.
