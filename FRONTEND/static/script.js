(function () {
	const navToggle = document.querySelector('.nav-toggle');
	const siteNav = document.querySelector('.site-nav');
	const navLinks = document.querySelectorAll('.site-nav a');
	const counters = document.querySelectorAll('[data-count]');
	const revealEls = document.querySelectorAll('.reveal');

	if (!navToggle || !siteNav) {
		return;
	}

	navToggle.addEventListener('click', function () {
		const isOpen = siteNav.classList.toggle('open');
		navToggle.setAttribute('aria-expanded', String(isOpen));
	});

	navLinks.forEach(function (link) {
		link.addEventListener('click', function () {
			siteNav.classList.remove('open');
			navToggle.setAttribute('aria-expanded', 'false');
		});
	});

	const animateCounter = function (el) {
		const endValue = Number(el.getAttribute('data-count') || '0');
		if (!Number.isFinite(endValue) || endValue <= 0) {
			return;
		}

		const duration = 1200;
		const start = performance.now();

		const step = function (time) {
			const progress = Math.min((time - start) / duration, 1);
			el.textContent = String(Math.floor(progress * endValue));
			if (progress < 1) {
				requestAnimationFrame(step);
			} else {
				el.textContent = String(endValue);
			}
		};

		requestAnimationFrame(step);
	};

	let countersAnimated = false;

	const observer = new IntersectionObserver(function (entries) {
		entries.forEach(function (entry) {
			if (entry.isIntersecting) {
				entry.target.classList.add('show');
			}
		});

		if (!countersAnimated) {
			const heroStats = document.querySelector('.hero-stats');
			if (heroStats) {
				const rect = heroStats.getBoundingClientRect();
				if (rect.top < window.innerHeight) {
					counters.forEach(animateCounter);
					countersAnimated = true;
				}
			}
		}
	}, { threshold: 0.15 });

	revealEls.forEach(function (el) { observer.observe(el); });
	const heroStats = document.querySelector('.hero-stats');
	if (heroStats) {
		observer.observe(heroStats);
	}
})();
