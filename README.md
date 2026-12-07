# MeteoGo

Moteur de choix de destinations selon la météo : où et quand partir, avec une note sur 10 (le MeteoScore) calculée sur 10 ans de données climatiques.

## Origine

Code source repris de bestdateweather (voir `ORIGINE.md`), sans son historique Git et sans les pages générées. Le site bestdateweather.com reste en ligne, à partir de son propre dépôt.

## Règle d'architecture

Le domaine de publication n'est jamais une dépendance du contenu ni de la logique métier. Toutes les adresses viennent d'une table centrale (`lib/sites.py`, à créer) : langue, marché par défaut, domaine, état de publication.

Lancement prévu : meteogo.fr, en français uniquement.

## État du déploiement

Désactivé tant que meteogo.fr n'est pas configuré dans Cloudflare : les flux GitHub Actions de déploiement et les tâches planifiées ne se lancent qu'à la main. Le Worker s'appelle `meteogo-prod` et n'a encore aucun domaine.

## Ne jamais committer

Clés d'accès, jetons, fichiers `.env`. Les secrets vont dans les secrets GitHub ou les variables Cloudflare.
