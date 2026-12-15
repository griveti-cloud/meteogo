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
  // Mêmes libellés que lib/securite.py (rendu statique) : Royaume-Uni (FCDO) et Canada.
  var LABELS = {
    fr:      {1:'Aucun avis défavorable', 2:'Certaines zones déconseillées', 3:'Voyages non essentiels déconseillés', 4:'Tout voyage déconseillé'},
    en:      {1:'No travel warning', 2:'Some areas advised against', 3:'Non-essential travel advised against', 4:'All travel advised against'},
    'en-us': {1:'No travel warning', 2:'Some areas advised against', 3:'Non-essential travel advised against', 4:'All travel advised against'},
    es:      {1:'Sin advertencias', 2:'Algunas zonas desaconsejadas', 3:'Viajes no esenciales desaconsejados', 4:'Todo viaje desaconsejado'},
    de:      {1:'Keine Reisewarnung', 2:'Teilreisewarnung', 3:'Von nicht notwendigen Reisen wird abgeraten', 4:'Von allen Reisen wird abgeraten'}
  };

  var SRC = {
    fr:      'Royaume-Uni et Canada, relevé du {d}',
    en:      'United Kingdom and Canada, retrieved {d}',
    'en-us': 'United Kingdom and Canada, retrieved {d}',
    es:      'Reino Unido y Canadá, consultado el {d}',
    de:      'Vereinigtes Königreich und Kanada, abgerufen am {d}'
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
