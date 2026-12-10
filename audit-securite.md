# Audit de sécurité — VulnBlog

Date: 2026-12-10
Périmètre: application Django, modèles, vues, templates, configuration, conteneurisation et fichiers statiques.
Méthode: revue statique du code et des configurations, sans modification du projet ni exploitation active.

## Synthèse

| # | Gravité | Fichier | Lignes | Vulnérabilité | Confiance |
|---|----------|---------|--------|---------------|-----------|
| 1 | CRITIQUE | `static/settings_prod.py.bak` | 1-4 | Identifiants de production et secrets en clair dans un fichier public | 10/10 |
| 2 | CRITIQUE | `static/backup.sql` | 1-4 | Sauvegarde SQL publique contenant les comptes et empreintes MD5 | 10/10 |
| 3 | CRITIQUE | `blog/views.py` | 20-37 | Usurpation de compte via cookie `remember` encodé en Base64 | 10/10 |
| 4 | CRITIQUE | `blog/views.py` | 57-68, 117-129 | Injection SQL dans l'article et l'authentification | 10/10 |
| 5 | CRITIQUE | `blog/views.py` | 236-245 ; `templates/admin.html` | Administration basée sur un cookie falsifiable avec suppression par GET | 10/10 |
| 6 | ÉLEVÉE | `blog/views.py` | 170-177 ; `static/app.js` ; `templates/article.html` | XSS réfléchie, persistante et DOM | 10/10 |
| 7 | ÉLEVÉE | `blog/views.py` | 223-232 | Traversée de répertoire et lecture arbitraire | 9/10 |
| 8 | ÉLEVÉE | `Dockerfile` ; `blog/management/commands/seed.py` ; `README.md` | Seed Docker avec compte administrateur prévisible | 10/10 |
| 9 | ÉLEVÉE | `blog/views.py` | 194-201 ; `vulnblog/urls.py` ; `templates/profile.html` | Téléversement de fichiers actifs depuis un domaine applicatif | 9/10 |
| 10 | ÉLEVÉE | `vulnblog/settings.py` | 11-16 ; `Dockerfile` ; `docker-compose.yml` | Debug, hôtes ouverts et serveur de développement en production | 9/10 |
| 11 | MOYENNE | `blog/views.py` | 215-220 | IDOR permettant de lire les messages privés d'autres utilisateurs | 10/10 |
| 12 | MOYENNE | `blog/views.py` | 91-97, 181-191 | CSRF désactivé sur suppression et modification de profil | 8/10 |
| 13 | MOYENNE | `blog/views.py` ; `blog/management/commands/seed.py` | Mots de passe hachés avec MD5 non salé | 10/10 |
| 14 | MOYENNE | `blog/views.py` | 249-253 ; `templates/debug_info.html` | Route publique divulguant environnement et configuration | 9/10 |
| 15 | MOYENNE | `vulnblog/settings.py` ; `docker-compose.yml` | Cookies lisibles par JavaScript et absence de HTTPS/Secure | 8/10 |

## Failles détaillées

### 1. Identifiants de production exposés publiquement

**Gravité : CRITIQUE**

Le fichier `static/settings_prod.py.bak` contient une clé Django, les paramètres MySQL, un utilisateur, un mot de passe de base de données et une autre clé secrète. Comme `static/` est déclaré dans `STATICFILES_DIRS`, Django peut servir ce fichier via `/static/settings_prod.py.bak`.

**Impact :** compromission de la base de données de production, usurpation de signatures Django et accès aux systèmes associés.

**Remédiation :**

1. Retirer immédiatement ce fichier des sources, de l'image Docker et des systèmes déployés.
2. Révoquer et remplacer tous les secrets et mots de passe contenus dans le fichier.
3. Purger l'historique Git si le fichier y a été engagé.
4. Injecter les secrets au déploiement via des variables d'environnement protégées ou un gestionnaire de secrets.

### 2. Sauvegarde SQL publique

**Gravité : CRITIQUE**

Le fichier `static/backup.sql` est directement accessible sous `/static/backup.sql` et expose les noms d'utilisateurs, adresses électroniques et empreintes MD5 des comptes.

**Impact :** reconnaissance de comptes, cassage hors ligne des mots de passe faibles et compromission directe des mots de passe déjà connus.

**Remédiation :** supprimer la sauvegarde du dossier public, exclure les sauvegardes des versions distribuées et les conserver chiffrées hors du serveur applicatif.

### 3. Usurpation de compte via le cookie « remember »

**Gravité : CRITIQUE**

Dans `blog/views.py:24-37`, `get_current_user()` décode le cookie `remember` en Base64 et transforme sa valeur en ID utilisateur. Le cookie est posé à `blog/views.py:137-140` avec seulement l'ID de l'utilisateur, sans signature ni secret côté serveur.

**Impact :** un attaquant peut remplacer `remember` par l'identifiant encodé d'un autre compte, notamment l'administrateur ID 1.

**Remédiation :** supprimer ce mécanisme. Utiliser un jeton aléatoire, élevé en entropie, enregistré côté serveur ou signé, révocable, expirant et associé à une date de session.

### 4. Injection SQL

**Gravité : CRITIQUE**

Dans `blog/views.py:57-65`, `article_id` est interpolé directement dans une requête SQL. Dans `blog/views.py:117-126`, `username` et `password` suivent la même pratique. Les exceptions SQL sont renvoyées dans une réponse HTTP à `blog/views.py:68` et `blog/views.py:129`.

**Impact :** contournement d'authentification, lecture ou modification de données, erreurs SQL détaillées et possible compromission de la base selon les droits du pilote.

**Remédiation :** remplacer toutes les requêtes SQL par l'ORM Django ou des paramètres liés. Capturer les erreurs sans divulguer la requête ni les détails techniques.

### 5. Contrôle d'accès administrateur falsifiable

**Gravité : CRITIQUE**

La vue `admin_panel` vérifie uniquement `request.COOKIES.get("role") == "admin"` à `blog/views.py:238`. Le cookie est posé côté navigateur à `blog/views.py:136` et peut être fabriqué ou modifié. De plus, `delete_user` effectue une suppression à partir d'une requête GET.

**Impact :** affichage des membres et des empreintes de mot de passe, puis suppression arbitraire de comptes sans authentification serveur.

**Remédiation :** vérifier `request.user.is_authenticated` et les permissions Django côté serveur, réserver les mutations aux POST ou à une API authentifiée, appliquer CSRF et ne pas exposer les empreintes.

### 6. Cross-Site Scripting

**Gravité : ÉLEVÉE**

Plusieurs chemins permettent l'exécution de JavaScript :

- `static/app.js:14` insère sans échappement le fragment `#msg=` dans `innerHTML`.
- `blog/views.py:177` marque la recherche sans échappement avec `mark_safe`.
- `templates/article.html:5-7,16` désactive l'échappement des articles et commentaires avec `|safe`.
- `blog/views.py:232` rend le contenu de page lu sur disque avec `mark_safe`.

**Impact :** vol de session, actions au nom de la victime, redirection ou modification de l'interface.

**Remédiation :** conserver l'échappement automatique, utiliser `textContent` pour les fragments DOM, nettoyer tout HTML réellement nécessaire avec une bibliothèque allowlist et désactiver `|safe` sauf cas d'administration strictement contrôlé.

### 7. Traversée de répertoire

**Gravité : ÉLEVÉE**

À `blog/views.py:223-224`, le paramètre `page` est concaténé avec le dossier `pages` sans contrôle ni confinement canonique. Avec des chemins tels que `../../...`, un fichier accessible au processus peut être lu.

**Impact :** lecture de fichiers applicatifs ou système accessibles par le compte Django.

**Remédiation :** utiliser un identifiant de page limité à une liste prévisible, résoudre le chemin avec `resolve()` et vérifier que son parent réel reste dans le dossier autorisé.

### 8. Compte administrateur prévisible

**Gravité : ÉLEVÉE**

Le `Dockerfile` lance `manage.py seed` à chaque démarrage. La commande crée un compte `admin` avec un mot de passe fixe documenté. Le démarrage effectif est annoncé dans `README.md`.

**Impact :** accès administrateur immédiat si l'application est déployée sans changement des identifiants.

**Remédiation :** ne pas exécuter de seed en production, supprimer les mots de passe fixes du dépôt et créer les comptes d'administration à partir d'un secret unique ou d'une procédure interactive sécurisée.

### 9. Téléversement de fichier actif

**Gravité : ÉLEVÉE**

À `blog/views.py:194-201`, toute donnée uploadée est enregistrée sous son nom d'origine dans `MEDIA_ROOT`, sans vérifier l'extension, le type MIME ou le contenu. `vulnblog/urls.py:5-7` sert ce dossier avec `static()` en mode Django.

**Impact :** téléversement de HTML ou autre contenu actif servi depuis l'origine applicative, avec risque d'attaque XSS ou de téléchargement malveillant.

**Remédiation :** valider le contenu avec une bibliothèque d'analyse d'image, imposer une liste d'extensions, renommer les fichiers et servir les téléversements depuis un domaine distinct ou avec des en-têtes de type de contenu restrictifs.

### 10. Déploiement non sécurisé

**Gravité : ÉLEVÉE**

`vulnblog/settings.py:15-16` active `DEBUG=True` et `ALLOWED_HOSTS=["*"]`. Le `Dockerfile` lance `runserver` sur toutes les interfaces sur le port 8000, exposé par `docker-compose.yml`.

**Impact :** fuite de tracebacks et de configuration en cas d'erreur, host poisoning, surface de diagnostic accrue et mauvais comportement de production.

**Remédiation :** désactiver `DEBUG`, restreindre `ALLOWED_HOSTS`, ne pas utiliser `runserver` en production et déployer un serveur WSGI/ASGI derrière HTTPS.

### 11. IDOR sur les messages privés

**Gravité : MOYENNE**

`message_detail` exige une connexion mais récupère `Message.objects.filter(id=request.GET.get("id")).first()` sans vérifier que le destinataire correspond à l'utilisateur courant.

**Impact :** tout utilisateur connecté peut lire un message privé en modifiant l'identifiant.

**Remédiation :** filtrer avec `recipient=user` et retourner 404 si le message n'appartient pas à l'utilisateur connecté.

### 12. Protection CSRF désactivée

**Gravité : MOYENNE**

Les décorateurs `@csrf_exempt` sont présents sur `delete_comment` à `blog/views.py:91` et `profile` à `blog/views.py:181`. Les deux endpoints réalisent des changements métier, tandis que la suppression est effectuée avec GET.

**Impact :** modification du profil, changement de mot de passe ou suppression de commentaire par une page tierce.

**Remédiation :** retirer les exemptions CSRF, utiliser des POST pour les mutations, vérifier le jeton CSRF et contrôler l'autorité sur l'objet modifié.

### 13. Hachage MD5 non salé

**Gravité : MOYENNE**

Les mots de passe sont transformés par la fonction `md5()` dans `blog/views.py:16-17`. Ils sont stockés ainsi lors de l'inscription, de la connexion, du changement de profil et du seed.

**Impact :** cassage rapide hors ligne après fuite de la base ou des sauvegardes.

**Remédiation :** utiliser `django.contrib.auth.hashers.make_password/check_password`, migrer les anciens mots de passe à la prochaine authentification, renforcer les validateurs et forcer la réinitialisation après une fuite connue.

### 14. Diagnostic public révélant secrets et configuration

**Gravité : MOYENNE**

La route `/debug-info/` appelle `debug_info` sans authentification à `blog/views.py:249-253`. Le template affiche toutes les variables d'environnement et tous les réglages Django en majuscules, dont les clés secrètes.

**Impact :** divulgation de secrets injectés dans l'environnement ou de détails internes permettant des attaques ciblées.

**Remédiation :** supprimer la route, la restreindre strictement aux développeurs authentifiés ou désactiver le rendu hors environnement local.

### 15. Confidentialité insuffisante des cookies

**Gravité : MOYENNE**

`SESSION_COOKIE_HTTPONLY=False`, `CSRF_COOKIE_HTTPONLY=False` et `SESSION_COOKIE_SAMESITE=None` sont définis dans `vulnblog/settings.py:68-71`. Aucun cookie de session n'est marqué `Secure`, et le conteneur n'annonce pas de TLS.

**Impact :** JavaScript peut lire les cookies de session, les requêtes peuvent être exposées sur HTTP et les protections SameSite sont affaiblies.

**Remédiation :** activer `HttpOnly`, définir `Secure=True` derrière HTTPS, choisir `SameSite=Lax` ou `Strict` selon les besoins, et terminer TLS devant l'application.

## Priorités de traitement

1. Révoquer les secrets exposés et supprimer `settings_prod.py.bak` et `backup.sql`.
2. Corriger l'injection SQL, le cookie `remember`, le cookie de rôle administrateur et les contrôles d'accès.
3. Désactiver le debug, restreindre les hôtes et remplacer `runserver` en production.
4. Corriger XSS, traversée de chemin, téléversements et CSRF.
5. Migrer les mots de passe vers les hacheurs Django et exiger la réinitialisation des comptes existants.
