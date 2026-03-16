(function () {
	const navToggle = document.querySelector('.nav-toggle');
	const siteNav = document.querySelector('.site-nav');

	if (!navToggle || !siteNav) {
		return;
	}

	navToggle.addEventListener('click', function () {
		const isOpen = siteNav.classList.toggle('open');
		navToggle.setAttribute('aria-expanded', String(isOpen));
	});
})();
