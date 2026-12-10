# VulnBlog (Django) — application web volontairement vulnérable


Blog en Python / Django contenant des failles de sécurité. Vous devez trouver, puis si possible et proposer un correctif pour les failles rencontrées.
L'application environ une douzaine de vulnérabilités. 

## Installation

### Option 1 — Docker

"""bash
docker compose up --build
# Application : http://localhost:8000
"""

### Option 2 — Python local

"""bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed              # (ré)initialise les données de démonstration
python manage.py runserver         # http://127.0.0.1:8000
"""

Pour réinitialiser l'application à tout moment : "python manage.py seed"
(et vider le répertoire "media/" si besoin).

La base est du SQLite (aucun serveur à installer). Les requêtes SQL brutes fonctionnent aussi sur
MySQL/PostgreSQL si vous modifiez "DATABASES" dans "vulnblog/settings.py".

## Analyse de sécurité Burp

Le workflow GitHub Actions `.github/workflows/burp-dastardly.yml` démarre l'application avec
Docker Compose et lance [Burp Dastardly](https://portswigger.net/burp/dastardly), le scanner
gratuit de PortSwigger, à chaque push. Le rapport XML est converti en HTML et publié comme
artefact de l'exécution. Sur la branche par défaut, le rapport est aussi déployé sur GitHub Pages
à l'adresse du site Pages du dépôt. Dans **Settings > Pages**, choisissez **GitHub Actions**
comme source de déploiement. La publication s'exécute même si Dastardly échoue après avoir
détecté des problèmes. Le rapport Pages est public si le dépôt l'est : il peut révéler des détails
sur les vulnérabilités trouvées. Dastardly est une version allégée du scanner Burp, limitée à sept
contrôles.

## Comptes de test

| Utilisateur | Mot de passe | Rôle  |
|-------------|--------------|-------|
| admin       | admin123     | admin |
| alice       | password     | user  |
| bob         | azerty       | user  |
