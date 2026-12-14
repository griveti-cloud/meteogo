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
  // Mêmes libellés que lib/securite.py (rendu statique).
  var LABELS = {
    fr:      {1:'Aucun avertissement', 2:'Avertissement sur certaines zones', 4:'Voyages déconseillés'},
    en:      {1:'No travel warning', 2:'Warning for some areas', 4:'Travel advised against'},
    'en-us': {1:'No travel warning', 2:'Warning for some areas', 4:'Travel advised against'},
    es:      {1:'Sin advertencia', 2:'Advertencia en algunas zonas', 4:'Viajes desaconsejados'},
    de:      {1:'Keine Reisewarnung', 2:'Teilreisewarnung', 4:'Reisewarnung'}
  };
  var SRC = {
    fr:      'Ministère allemand des Affaires étrangères, relevé du {d}',
    en:      'German Federal Foreign Office, retrieved {d}',
    'en-us': 'German Federal Foreign Office, retrieved {d}',
    es:      'Ministerio alemán de Asuntos Exteriores, consultado el {d}',
    de:      'Auswärtiges Amt, abgerufen am {d}'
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
        if (lvl === 3) lvl = 4;
        if (val.textContent.trim() === labels[lvl]) return;
        val.textContent = labels[lvl];
        var hint = item.querySelector('.signal-hint');
        if (hint) hint.setAttribute('title', srcTpl.replace('{d}', updated));
      });
    });
})();
