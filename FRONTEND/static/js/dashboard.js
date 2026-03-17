(function () {
    'use strict';

    function apiFetch(path, options) {
        return window.MRCEAppShell.apiFetch(path, options);
    }

    /* ─── Toast ─────────────────────────────────────────── */
    function toast(msg, kind) {
        var el = document.createElement('div');
        el.className = 'dash-toast ' + (kind || 'success');
        el.textContent = msg;
        document.body.appendChild(el);
        setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 3500);
    }

    /* ─── Escape HTML ───────────────────────────────────── */
    function esc(str) {
        return String(str == null ? '—' : str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    /* ─── Status badge ──────────────────────────────────── */
    function statusBadge(user) {
        if (!user) return '<span class="badge badge-pending">Unknown</span>';
        if (user.is_active)   return '<span class="badge badge-active">Active</span>';
        if (user.is_verified) return '<span class="badge badge-verified">Verified</span>';
        return '<span class="badge badge-pending">Pending</span>';
    }

    /* ─── Table builder ─────────────────────────────────── */
    function buildTable(columns, rows, emptyMsg) {
        if (!rows || !rows.length) {
            return '<div class="state-empty">' + esc(emptyMsg || 'No records found.') + '</div>';
        }
        var thead = columns.map(function (c) { return '<th>' + c.label + '</th>'; }).join('');
        var tbody = rows.map(function (row) {
            var cells = columns.map(function (c) {
                if (c.render) return '<td>' + c.render(row) + '</td>';
                return '<td>' + esc(row[c.key]) + '</td>';
            }).join('');
            return '<tr>' + cells + '</tr>';
        }).join('');
        return '<div class="dash-table-wrap"><table class="dash-table">' +
               '<thead><tr>' + thead + '</tr></thead>' +
               '<tbody>' + tbody + '</tbody>' +
               '</table></div>';
    }

    /* ─── Section management ────────────────────────────── */
    var activeSectionId = '';
    var loaderRegistry  = {};

    function registerLoader(id, fn) { loaderRegistry[id] = fn; }

    function loadSection(id) {
        var sec = document.getElementById('section-' + id);
        if (!sec) return;
        var fn = loaderRegistry[id];
        if (!fn) return;
        sec.innerHTML = '<h2 class="dash-section-title">' + sec.dataset.title + '</h2>' +
                        '<div class="dash-card"><div class="state-loading">Loading…</div></div>';
        fn(sec.querySelector('.dash-card'));
    }

    function showSection(id) {
        document.querySelectorAll('.dash-section').forEach(function (s) { s.classList.remove('active'); });
        document.querySelectorAll('.dash-nav-tab').forEach(function (t) { t.classList.remove('active'); });
        var sec = document.getElementById('section-' + id);
        if (sec) sec.classList.add('active');
        var tab = document.querySelector('.dash-nav-tab[data-section="' + id + '"]');
        if (tab) tab.classList.add('active');
        if (activeSectionId !== id) { activeSectionId = id; loadSection(id); }
    }

    /* ─── Create section element ────────────────────────── */
    function createSection(id, title) {
        var sec = document.createElement('section');
        sec.className = 'dash-section';
        sec.id = 'section-' + id;
        sec.dataset.title = title;
        sec.innerHTML = '<h2 class="dash-section-title">' + title + '</h2>' +
                        '<div class="dash-card"><div class="state-loading">Loading…</div></div>';
        return sec;
    }

    /* ─── Build nav tabs ────────────────────────────────── */
    function buildNav(tabs) {
        var container = document.getElementById('dash-nav-tabs');
        container.innerHTML = '';
        tabs.forEach(function (tab) {
            var btn = document.createElement('button');
            btn.className = 'dash-nav-tab';
            btn.dataset.section = tab.id;
            btn.textContent = tab.label;
            btn.addEventListener('click', function () { showSection(tab.id); });
            container.appendChild(btn);
        });
    }

    /* ─── Action map ────────────────────────────────────── */
    /*
     * entityType  → endpoints and payload key names
     *   'board-faculty'   : HOD/TPO/Principal verifies faculty
     *   'board-member'    : TPO/Principal verifies board member
     */
    var ACTION_CFG = {
        'board-faculty': {
            endpoint: '/api/board/manage-faculty/',
            idKey: 'faculty_id',
        },
        'board-member': {
            endpoint: '/api/board/manage-board-members/',
            idKey: 'board_member_id',
        },
        'board-visitor': {
            endpoint: '/api/board/manage-visitors/',
            idKey: 'visitor_id',
        },
    };

    /* ─── Global action handler (called from inline onclick) */
    window.dashAction = function (entityType, action, userId, btn) {
        btn.disabled = true;
        var cfg = ACTION_CFG[entityType];
        if (!cfg) { toast('Unknown entity type.', 'error'); btn.disabled = false; return; }

        var isActivation = (action === 'activate' || action === 'deactivate');
        var body = {};
        body[cfg.idKey] = userId;
        if (isActivation) {
            body.operation = 'activate';
            body.active = (action === 'activate');
        } else {
            body.operation = 'verify';
            body.action = action;
        }

        apiFetch(cfg.endpoint, { method: 'POST', body: JSON.stringify(body) })
            .then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { toast(data.error || 'Action failed.', 'error'); btn.disabled = false; return; }
                    toast(data.message || 'Done.');
                    loadSection(activeSectionId);
                });
            })
            .catch(function (err) { toast('Request error: ' + err.message, 'error'); btn.disabled = false; });
    };

    /* ─── Action buttons HTML helpers ───────────────────── */
    function verifyButtons(entityType, userId) {
        return '<button class="btn-action btn-verify"' +
               ' onclick="dashAction(\'' + entityType + '\',\'verify\',' + userId + ',this)">Verify</button>' +
               '<button class="btn-action btn-reject"' +
               ' onclick="dashAction(\'' + entityType + '\',\'reject\',' + userId + ',this)">Reject</button>';
    }

    function activateButtons(entityType, userId, isActive) {
        if (isActive) {
            return '<button class="btn-action btn-deactivate"' +
                   ' onclick="dashAction(\'' + entityType + '\',\'deactivate\',' + userId + ',this)">Deactivate</button>';
        }
        return '<button class="btn-action btn-activate"' +
               ' onclick="dashAction(\'' + entityType + '\',\'activate\',' + userId + ',this)">Activate</button>';
    }

    function buildFacultyDashboard(main) {
        var sec = createSection('overview', 'Overview');
        main.appendChild(sec);
        registerLoader('overview', function (card) {
            card.innerHTML = '<div class="state-empty">Student management moved to the Staff page.</div>';
        });
        return ['overview'];
    }

    /* ─── HOD: verify faculty ───────────────────────────── */
    function buildHODDashboard(main) {
        var secF = createSection('dept-faculty',  'Department Faculty');
        main.appendChild(secF);

        registerLoader('dept-faculty', function (card) {
            apiFetch('/api/board/manage-faculty/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load faculty.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',        key: 'full_name' },
                        { label: 'Email',       render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Designation', key: 'designation' },
                        { label: 'Department',  key: 'department' },
                        { label: 'Status',      render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',     render: function (r) {
                            if (!r.user) return '—';
                            return verifyButtons('board-faculty', r.user.id);
                        }},
                    ], rows, 'No faculty found in your department.');
                });
            });
        });

        return ['dept-faculty'];
    }

    /* ─── TPO / Principal ───────────────────────────────── */
    function buildTPODashboard(main) {
        var secF  = createSection('all-faculty',    'All Faculty');
        var secBM = createSection('board-members',  'Board Members');
        var secV  = createSection('visitors',       'Visitors');
        var secD  = createSection('departments',    'Departments');
        [secF, secBM, secV, secD].forEach(function (s) { main.appendChild(s); });

        /* faculty */
        registerLoader('all-faculty', function (card) {
            apiFetch('/api/board/manage-faculty/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',        key: 'full_name' },
                        { label: 'Email',       render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Designation', key: 'designation' },
                        { label: 'Department',  key: 'department' },
                        { label: 'Status',      render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',     render: function (r) {
                            if (!r.user) return '—';
                            var u = r.user; var id = u.id; var btns = '';
                            if (!u.is_verified) { btns += verifyButtons('board-faculty', id); }
                            if (u.is_verified)  { btns += activateButtons('board-faculty', id, u.is_active); }
                            return btns || '—';
                        }},
                    ], rows, 'No faculty registered.');
                });
            });
        });

        /* board members */
        registerLoader('board-members', function (card) {
            apiFetch('/api/board/manage-board-members/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',        key: 'full_name' },
                        { label: 'Email',       render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Designation', key: 'designation' },
                        { label: 'Status',      render: function (r) { return statusBadge(r.user); } },
                        { label: 'Actions',     render: function (r) {
                            if (!r.user) return '—';
                            var u = r.user; var id = u.id; var btns = '';
                            if (!u.is_verified) { btns += verifyButtons('board-member', id); }
                            if (u.is_verified)  { btns += activateButtons('board-member', id, u.is_active); }
                            return btns || '—';
                        }},
                    ], rows, 'No board members registered.');
                });
            });
        });

        /* visitors */
        registerLoader('visitors', function (card) {
            apiFetch('/api/board/manage-visitors/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Email', render: function (r) { return esc(r.mrce_email); } },
                        { label: 'Role', render: function (r) { return esc(r.role); } },
                        { label: 'Status', render: function (r) { return statusBadge(r); } },
                        { label: 'Actions', render: function (r) {
                            var id = r.id; var btns = '';
                            if (!r.is_verified) { btns += verifyButtons('board-visitor', id); }
                            if (r.is_verified) { btns += activateButtons('board-visitor', id, r.is_active); }
                            return btns || '—';
                        }},
                    ], rows, 'No visitors registered.');
                });
            });
        });

        /* departments */
        registerLoader('departments', function (card) {
            apiFetch('/api/board/departments/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Code', key: 'code' },
                        { label: 'Name', key: 'name' },
                        { label: 'Created By', render: function (r) { return esc(r.created_by && r.created_by.mrce_email); } },
                    ], rows, 'No departments created yet.');
                });
            });
        });

        return ['all-faculty', 'board-members', 'visitors', 'departments'];
    }

    /* ─── Student ───────────────────────────────────────── */
    function buildStudentDashboard(main) {
        var sec = createSection('overview', 'Overview');
        main.appendChild(sec);
        registerLoader('overview', function (card) {
            card.innerHTML = '<div class="state-empty">Dashboard is intentionally empty for student accounts.</div>';
        });
        return ['overview'];
    }

    /* ─── Visitor ───────────────────────────────────────── */
    function buildVisitorDashboard(main) {
        var sec = createSection('browse-students', 'Placed Students');
        main.appendChild(sec);
        registerLoader('browse-students', function (card) {
            apiFetch('/api/visitor/students/').then(function (res) {
                return res.json().then(function (data) {
                    if (!res.ok) { card.innerHTML = '<div class="state-error">Failed to load.</div>'; return; }
                    var rows = Array.isArray(data) ? data : (data.results || []);
                    card.innerHTML = buildTable([
                        { label: 'Name',       key: 'full_name' },
                        { label: 'Email',      render: function (r) { return esc(r.user && r.user.mrce_email); } },
                        { label: 'Department', key: 'department' },
                        { label: 'CGPA',       key: 'cgpa' },
                    ], rows, 'No placement records available.');
                });
            });
        });
        return ['browse-students'];
    }

    /* ─── Assemble dashboard by role ────────────────────── */
    function buildDashboard(user) {
        var role        = user.role || '';
        var designation = user.designation || '';
        var main        = document.getElementById('dash-main');
        main.innerHTML  = '';

        var tabs;
        var sections;

        if (role === 'faculty') {
            tabs = [{ id: 'overview', label: 'Overview' }];
            sections = buildFacultyDashboard(main);

        } else if (role === 'board_member' && designation === 'hod') {
            tabs = [
                { id: 'dept-faculty',  label: 'Faculty' },
            ];
            sections = buildHODDashboard(main);

        } else if (role === 'board_member' && (designation === 'tpo' || designation === 'principal')) {
            tabs = [
                { id: 'all-faculty',   label: 'Faculty' },
                { id: 'board-members', label: 'Board Members' },
                { id: 'visitors',      label: 'Visitors' },
                { id: 'departments',   label: 'Departments' },
            ];
            sections = buildTPODashboard(main);

        } else if (role === 'student') {
            tabs = [{ id: 'overview', label: 'Overview' }];
            sections = buildStudentDashboard(main);

        } else if (role === 'visitor') {
            tabs = [{ id: 'browse-students', label: 'Browse Students' }];
            sections = buildVisitorDashboard(main);

        } else {
            /* Fallback for any other board_member without specific designation */
            main.innerHTML = '<div style="padding:3rem;text-align:center;color:#5b6474">' +
                             'Your account is pending setup. Please contact the administrator.</div>';
            return;
        }

        buildNav(tabs);
        if (sections && sections.length) {
            showSection(sections[0]);
        }
    }

    document.addEventListener('mrce:shell-ready', function (event) {
        buildDashboard(event.detail.user);
    });

    if (window.MRCEAppShell && window.MRCEAppShell.getCurrentUser()) {
        buildDashboard(window.MRCEAppShell.getCurrentUser());
    }

})();
