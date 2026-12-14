/**
 * advisory.js — Actualisation live du niveau de sécurité.
 *
 * Source : /api/advisories (Worker Cloudflare) qui interroge l'opendata
 * officielle de l'Auswärtiges Amt, cache 6h côté serveur.
 *
 * Cible : l'item "Sécurité" de la box V6 "Pays", porteur de
 * data-advisory-cc="XX" (ISO2). Le HTML statique contient déjà la valeur
 * issue de la MÊME source au build ; ce script la rafraîchit à l'affichage
 * pour que l'info reste à jour entre deux régénérations du site.
 *
 * Les libellés sont identiques à ceux du rendu statique (tier_safe_N) :
 * aucun changement visuel si la valeur n'a pas bougé.
 */
(function () {
  // Mêmes libellés que lib/securite.py (rendu statique) : conseils du gouvernement du Canada.
  var LABELS = {
    fr:      {1:'Mesures de sécurité normales', 2:'Grande prudence', 3:'Éviter tout voyage non essentiel', 4:'Éviter tout voyage'},
    en:      {1:'Normal security precautions', 2:'High degree of caution', 3:'Avoid non-essential travel', 4:'Avoid all travel'},
    'en-us': {1:'Normal security precautions', 2:'High degree of caution', 3:'Avoid non-essential travel', 4:'Avoid all travel'},
    es:      {1:'Precauciones normales', 2:'Mucha precaución', 3:'Evitar viajes no esenciales', 4:'Evitar todo viaje'},
    de:      {1:'Normale Vorsicht', 2:'Erhöhte Vorsicht', 3:'Nicht notwendige Reisen vermeiden', 4:'Alle Reisen vermeiden'}
  };

  var SRC = {
    fr:      'Gouvernement du Canada, relevé du {d}',
    en:      'Government of Canada, retrieved {d}',
    'en-us': 'Government of Canada, retrieved {d}',
    es:      'Gobierno de Canadá, consultado el {d}',
    de:      'Regierung von Kanada, abgerufen am {d}'
  };

  var items = document.querySelectorAll('[data-advisory-cc]');
  if (!items.length || !window.fetch) return;

  fetch('/api/advisories')
    .then(function (r) { return r.ok ? r.json() : null; })
    .catch(function () { return null; })
    .then(function (adv) {
      if (!adv || adv.error) return;               // échec silencieux : la valeur statique reste
      var lang = (document.documentElement.lang || 'fr').toLowerCase();
      var labels = LABELS[lang] || LABELS.en;
      var srcTpl = SRC[lang] || SRC.en;
      var updated = adv._updated || '';

      items.forEach(function (item) {
        var cc = (item.getAttribute('data-advisory-cc') || '').toUpperCase();
        var lvl = cc ? adv[cc] : null;
        if (!lvl || !labels[lvl]) return;
        var val = item.querySelector('strong');
        if (!val) return;
        // Même source que la valeur statique : la plus récente l'emporte, dans les deux sens.
        if (val.textContent.trim() === labels[lvl]) return;
        val.textContent = labels[lvl];
        var hint = item.querySelector('.signal-hint');
        if (hint) hint.setAttribute('title', srcTpl.replace('{d}', updated));
      });
    });
})();
