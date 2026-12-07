"""Table centrale des sites : seule source des domaines, des adresses et du nom de marque.

Règle d'architecture (docs du projet, 7/12/2026) : le domaine de publication n'est
jamais une dépendance du contenu ni de la logique métier. Aucun générateur ne doit
écrire un domaine en dur ; il passe par les fonctions ci-dessous.

Bascule vers MeteoGo et meteogo.fr le 7/12/2026 (avant : BestDateWeather sur
bestdateweather.com), faite en ne modifiant que ce fichier.
"""

import re
from urllib.parse import urlparse

BRAND_NAME = "MeteoGo"

# Nom court (écran d'accueil du téléphone) et nom de l'application installable
BRAND_SHORT_NAME = "MeteoGo"
BRAND_APP_NAME = "MeteoGo"

# Logo texte : (début, partie mise en valeur, fin), rendu « Début<em>Partie</em>Fin »
BRAND_LOGO = ("Meteo", "Go", "")

# Adresse de contact publique (pages légales, courriel mensuel, données ouvertes)
CONTACT_EMAIL = "contact@meteogo.fr"

# Anciens domaines du site : ne doivent plus apparaître dans le code
# (contrôle scripts/check_hardcoded_domains.py). À compléter à chaque bascule.
FORMER_HOSTS = ["bestdateweather.com"]

# Une entrée par langue générée.
# Provisoire : l'anglais, l'anglais américain, l'espagnol et l'allemand restent
# dans la table tant que les générateurs ne savent pas limiter leurs langues à
# celles de la table (ils appellent encore url('en', …) etc.). Décision du
# 7/12/2026 : meteogo.fr ne publiera que le français ; ces langues seront
# retirées dès que les générateurs liront leur liste de langues ici.
#   html_lang : valeur de l'attribut lang et des liens entre versions linguistiques
#   market    : marché par défaut (vacances scolaires, conseils aux voyageurs, devise)
#   origin    : schéma + domaine, sans barre finale
#   base_path : chemin de la page d'accueil de la langue, avec barres de début et de fin
#   published : False = page générée mais non indexée
SITES = {
    "fr":    {"html_lang": "fr",    "market": "FR", "origin": "https://meteogo.fr", "base_path": "/",    "published": True},
    "en":    {"html_lang": "en",    "market": "GB", "origin": "https://meteogo.fr", "base_path": "/en/", "published": True, "x_default": True},
    "en-us": {"html_lang": "en-US", "market": "US", "origin": "https://meteogo.fr", "base_path": "/us/", "published": True},
    "es":    {"html_lang": "es",    "market": "ES", "origin": "https://meteogo.fr", "base_path": "/es/", "published": True},
    "de":    {"html_lang": "de",    "market": "DE", "origin": "https://meteogo.fr", "base_path": "/de/", "published": True},
}

# Langue du site principal : sert pour l'organisation (données structurées),
# les ressources communes et les adresses sans langue.
PRIMARY_LANG = "fr"


def active_langs() -> list:
    """Langues générées et publiées : celles de la table, dans son ordre."""
    return list(SITES)


def is_active(lang: str) -> bool:
    """Vrai si la langue figure dans la table (pages à générer, liens à afficher)."""
    return lang in SITES


def origin(lang: str = PRIMARY_LANG) -> str:
    """'https://domaine' sans barre finale."""
    return SITES[lang]["origin"]


def base_url(lang: str = PRIMARY_LANG) -> str:
    """Adresse de la page d'accueil de la langue, avec barre finale."""
    return SITES[lang]["origin"] + SITES[lang]["base_path"]


def url(lang: str, path: str = "") -> str:
    """Adresse complète d'une page de la langue ; path relatif à base_path."""
    return base_url(lang) + path.lstrip("/")


def site_url() -> str:
    """Origine du site principal (organisation, ressources communes)."""
    return origin(PRIMARY_LANG)


def asset_url(path: str) -> str:
    """Adresse complète d'une ressource commune (image de partage, icônes)."""
    return site_url() + "/" + path.lstrip("/")


def brand_logo_html(em_attrs: str = "") -> str:
    """Logo texte de la marque, partie centrale en <em> (em_attrs : attributs, ex. ' style="…"')."""
    start, accent, end = BRAND_LOGO
    return f"{start}<em{em_attrs}>{accent}</em>{end}"


def home_url(lang: str = PRIMARY_LANG) -> str:
    """Page d'accueil servie en 200 pour la langue.

    Langue principale : la racine du site. Autres langues : la page « app » de
    leur dossier (les racines /xx/ redirigent vers /xx/app).
    """
    return base_url(lang) if lang == PRIMARY_LANG else url(lang, "app")


def site_host(lang: str = PRIMARY_LANG) -> str:
    """Domaine seul, tel qu'affiché aux visiteurs (ex. 'meteogo.fr')."""
    return urlparse(origin(lang)).netloc


def all_hosts() -> list:
    """Domaines distincts de la table, dans l'ordre des langues."""
    hosts = []
    for lang in SITES:
        h = site_host(lang)
        if h not in hosts:
            hosts.append(h)
    return hosts


def origin_regex() -> "re.Pattern":
    """Motif d'une adresse absolue d'un des domaines de la table, www et http admis.

    Sert à ramener une adresse absolue à son chemin : origin_regex().sub('', u).
    """
    hosts = "|".join(re.escape(h) for h in all_hosts())
    return re.compile(r"^https?://(?:www\.)?(?:" + hosts + r")/?")


BRAND_MARKER = "{{BRAND_NAME}}"


def _fill_markers(obj):
    """Remplace le marqueur de marque dans toutes les chaînes d'un fichier de langue."""
    if isinstance(obj, str):
        return obj.replace(BRAND_MARKER, BRAND_NAME) if BRAND_MARKER in obj else obj
    if isinstance(obj, dict):
        for key in obj:
            obj[key] = _fill_markers(obj[key])
        return obj
    if isinstance(obj, list):
        return [_fill_markers(x) for x in obj]
    return obj


def apply_to_locale(lang: str, loc: dict) -> dict:
    """Injecte dans un fichier de langue chargé les adresses de la table.

    Les fichiers locales/*.json ne contiennent ni domaine ni nom de marque
    (marqueur {{BRAND_NAME}}) : tout chargeur de fichier de langue doit
    appeler cette fonction.
    """
    _fill_markers(loc)
    meta = loc.setdefault("meta", {})
    # Liens vers les autres versions linguistiques : langues de la table seulement
    if isinstance(meta.get("cross_links"), list):
        meta["cross_links"] = [c for c in meta["cross_links"] if is_active(c.get("lang"))]
    if lang in SITES:
        meta["base_url"] = base_url(lang)
        meta["canonical_prefix"] = base_url(lang)
        # Accueil de la langue dans les fils d'Ariane structurés. Repris tel
        # quel de l'ancien fichier de langue : '/xx/app.html' avec extension
        # hors langue principale (à harmoniser avec home_url, sans .html).
        meta["schema_home_url"] = (base_url(lang) if lang == PRIMARY_LANG
                                   else url(lang, "app.html"))
    return loc
