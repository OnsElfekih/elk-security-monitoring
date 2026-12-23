// Jeton CSRF : ajoute l'en-tete X-CSRF-Token a chaque requete fetch POST/PUT/DELETE/PATCH.
(function () {
  var meta = document.querySelector('meta[name="csrf-token"]');
  if (!meta || !meta.getAttribute('content')) {
    return;
  }
  var token = meta.getAttribute('content');

  var originalFetch = window.fetch;
  window.fetch = function (input, init) {
    init = init || {};
    init.headers = init.headers || {};
    var method = (init.method || 'GET').toString().toUpperCase();
    if (/^(POST|PUT|DELETE|PATCH)$/.test(method)) {
      init.headers['X-CSRF-Token'] = token;
    }
    return originalFetch(input, init);
  };

  var proto = window.XMLHttpRequest.prototype;
  var originalOpen = proto.open;
  var originalSend = proto.send;
  proto.open = function (method, url) {
    this._csrfMethod = method;
    return originalOpen.apply(this, arguments);
  };
  proto.send = function (data) {
    if (this._csrfMethod && /^(POST|PUT|DELETE|PATCH)$/.test(this._csrfMethod.toString().toUpperCase())) {
      this.setRequestHeader('X-CSRF-Token', token);
    }
    return originalSend.apply(this, arguments);
  };
})();
