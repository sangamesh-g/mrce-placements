(function () {
    'use strict';

    var LOCAL = 'http://127.0.0.1:8000';
    var REMOTE = 'https://mrce-placements.onrender.com';

    function getToken() {
        return localStorage.getItem('mrce_access') || '';
    }

    function clearSession() {
        localStorage.removeItem('mrce_access');
        localStorage.removeItem('mrce_refresh');
    }

    function apiFetch(path, options) {
        options = options || {};
        var token = getToken();
        var headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
        if (token) {
            headers.Authorization = 'Bearer ' + token;
        }
        var requestOptions = Object.assign({}, options, { headers: headers });
        return fetch(LOCAL + path, requestOptions).catch(function (error) {
            if (error instanceof TypeError) {
                return fetch(REMOTE + path, requestOptions);
            }
            throw error;
        });
    }

    function esc(value) {
        return String(value == null ? '' : value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;');
    }

    function roleLabel(user) {
        var label = (user.role || 'user').replace(/_/g, ' ');
        if (user.designation) {
            label += ' · ' + user.designation;
        }
        return label;
    }

    function pageLinksForUser(user) {
        var links = [
            { href: './dashboard.html', label: 'Dashboard', key: 'dashboard' },
            { href: './profile.html', label: 'Profile', key: 'profile' }
        ];

        if (user.role === 'board_member' && (user.designation === 'tpo' || user.designation === 'principal')) {
            links.push({ href: './departments.html', label: 'Departments', key: 'departments' });
            links.push({ href: './staff.html', label: 'Staff', key: 'staff' });
        }

        return links;
    }

    function renderShell(user) {
        var mount = document.getElementById('app-shell');
        if (!mount) {
            return;
        }

        var currentPage = document.body.dataset.appPage || '';
        var links = pageLinksForUser(user).map(function (link) {
            var isDepartmentsPage = link.key === 'departments' && (currentPage === 'departments' || currentPage === 'department-profile');
            var active = (currentPage === link.key || isDepartmentsPage) ? ' active' : '';
            return '<a class="shell-page-link' + active + '" href="' + link.href + '">' + esc(link.label) + '</a>';
        }).join('');

        mount.className = 'shell-header';
        mount.innerHTML = [
            '<a class="shell-brand" href="./dashboard.html">MRCE Placements</a>',
            '<nav class="shell-page-nav">' + links + '</nav>',
            '<div class="shell-user-area">',
            '<span class="shell-user-name">' + esc(user.mrce_email || 'User') + '</span>',
            '<span class="shell-role-badge">' + esc(roleLabel(user)) + '</span>',
            '<button id="shell-logout-btn" class="shell-logout-btn" type="button">Logout</button>',
            '</div>'
        ].join('');

        var logoutButton = document.getElementById('shell-logout-btn');
        if (logoutButton) {
            logoutButton.addEventListener('click', function () {
                clearSession();
                window.location.href = './login.html';
            });
        }

        document.dispatchEvent(new CustomEvent('mrce:shell-ready', { detail: { user: user } }));
    }

    function initShell() {
        var token = getToken();
        if (!token) {
            window.location.href = './login.html';
            return;
        }

        apiFetch('/api/auth/profile/')
            .then(function (response) {
                if (!response.ok) {
                    clearSession();
                    window.location.href = './login.html';
                    return null;
                }
                return response.json();
            })
            .then(function (user) {
                if (!user) {
                    return;
                }
                window.__MRCE_CURRENT_USER__ = user;
                renderShell(user);
            })
            .catch(function () {
                clearSession();
                window.location.href = './login.html';
            });
    }

    window.MRCEAppShell = {
        apiFetch: apiFetch,
        getToken: getToken,
        clearSession: clearSession,
        getCurrentUser: function () {
            return window.__MRCE_CURRENT_USER__ || null;
        }
    };

    initShell();
})();
