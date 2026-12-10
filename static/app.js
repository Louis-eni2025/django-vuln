// Confirmation avant les actions de suppression
document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
        if (!confirm(el.getAttribute('data-confirm'))) {
            e.preventDefault();
        }
    });
});

// Bandeau d'information : affiche un message passé dans l'URL (ex: /#msg=Bienvenue)
(function () {
    var hash = decodeURIComponent(window.location.hash);
    if (hash.indexOf('#msg=') === 0) {
        document.getElementById('flash').innerHTML = hash.substring(5);
    }
})();
