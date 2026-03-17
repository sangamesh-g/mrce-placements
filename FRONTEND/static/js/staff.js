(function () {
    'use strict';

    function apiFetch(path, options) {
        return window.MRCEAppShell.apiFetch(path, options);
    }

    function esc(value) {
        return String(value == null ? '—' : value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
    }

    function statusBadge(item) {
        if (item.is_active) {
            return '<span class="badge badge-active">Active</span>';
        }
        if (item.is_verified) {
            return '<span class="badge badge-verified">Verified</span>';
        }
        return '<span class="badge badge-pending">Pending</span>';
    }

    function entityConfig(type) {
        if (type === 'student') {
            return { endpoint: '/api/board/manage-students/', idKey: 'student_id' };
        }
        if (type === 'faculty') {
            return { endpoint: '/api/board/manage-faculty/', idKey: 'faculty_id' };
        }
        if (type === 'board_member') {
            return { endpoint: '/api/board/manage-board-members/', idKey: 'board_member_id' };
        }
        return { endpoint: '/api/board/manage-visitors/', idKey: 'visitor_id' };
    }

    var state = {
        rows: [],
        filtered: []
    };

    function updateMetrics(rows) {
        var total = rows.length;
        var verified = rows.filter(function (r) { return r.is_verified; }).length;
        var active = rows.filter(function (r) { return r.is_active; }).length;
        document.getElementById('metric-total').textContent = String(total);
        document.getElementById('metric-verified').textContent = String(verified);
        document.getElementById('metric-active').textContent = String(active);
    }

    function normalizeRows(students, faculty, boardMembers, visitors) {
        var studentRows = students.map(function (s) {
            return {
                id: s.user && s.user.id,
                name: s.full_name || 'Student',
                email: s.user && s.user.mrce_email,
                type: 'student',
                designation: s.course_name || 'Student',
                department: s.department || '—',
                is_verified: !!(s.user && s.user.is_verified),
                is_active: !!(s.user && s.user.is_active)
            };
        });

        var facultyRows = faculty.map(function (f) {
            return {
                id: f.user && f.user.id,
                name: f.full_name || 'Faculty',
                email: f.user && f.user.mrce_email,
                type: 'faculty',
                designation: f.designation || 'Faculty',
                department: f.department || '—',
                is_verified: !!(f.user && f.user.is_verified),
                is_active: !!(f.user && f.user.is_active)
            };
        });

        var boardRows = boardMembers.map(function (b) {
            return {
                id: b.user && b.user.id,
                name: b.full_name || 'Board Member',
                email: b.user && b.user.mrce_email,
                type: 'board_member',
                designation: b.designation || 'Board Member',
                department: b.department || '—',
                is_verified: !!(b.user && b.user.is_verified),
                is_active: !!(b.user && b.user.is_active)
            };
        });

        var visitorRows = visitors.map(function (v) {
            return {
                id: v.id,
                name: (v.mrce_email || 'Visitor').split('@')[0],
                email: v.mrce_email,
                type: 'visitor',
                designation: 'Visitor',
                department: '—',
                is_verified: !!v.is_verified,
                is_active: !!v.is_active
            };
        });

        return studentRows.concat(facultyRows, boardRows, visitorRows).filter(function (r) { return !!r.id; });
    }

    function applyFiltersAndSort() {
        var search = document.getElementById('filter-search').value.trim().toLowerCase();
        var type = document.getElementById('filter-type').value;
        var status = document.getElementById('filter-status').value;
        var sortBy = document.getElementById('sort-by').value;
        var sortOrder = document.getElementById('sort-order').value;

        var rows = state.rows.slice().filter(function (row) {
            var matchType = type === 'all' || row.type === type;
            var rowStatus = row.is_active ? 'active' : (row.is_verified ? 'verified' : 'pending');
            var matchStatus = status === 'all' || rowStatus === status;
            var target = (row.name + ' ' + row.email + ' ' + row.department + ' ' + row.designation).toLowerCase();
            var matchSearch = !search || target.indexOf(search) !== -1;
            return matchType && matchStatus && matchSearch;
        });

        rows.sort(function (a, b) {
            var av;
            var bv;
            if (sortBy === 'name') { av = a.name; bv = b.name; }
            else if (sortBy === 'type') { av = a.type; bv = b.type; }
            else if (sortBy === 'department') { av = a.department; bv = b.department; }
            else {
                av = a.is_active ? 2 : (a.is_verified ? 1 : 0);
                bv = b.is_active ? 2 : (b.is_verified ? 1 : 0);
            }
            if (av < bv) { return sortOrder === 'asc' ? -1 : 1; }
            if (av > bv) { return sortOrder === 'asc' ? 1 : -1; }
            return 0;
        });

        state.filtered = rows;
        renderTable();
        updateMetrics(rows);
    }

    function actionButtons(row) {
        var buttons = [];
        if (!row.is_verified) {
            buttons.push('<button class="btn-verify" data-action="verify" data-id="' + row.id + '" data-type="' + row.type + '">Verify</button>');
            buttons.push('<button class="btn-reject" data-action="reject" data-id="' + row.id + '" data-type="' + row.type + '">Reject</button>');
        }
        if (row.is_verified) {
            if (row.is_active) {
                buttons.push('<button class="btn-deactivate" data-action="deactivate" data-id="' + row.id + '" data-type="' + row.type + '">Deactivate</button>');
            } else {
                buttons.push('<button class="btn-activate" data-action="activate" data-id="' + row.id + '" data-type="' + row.type + '">Activate</button>');
            }
        }
        return '<div class="actions">' + (buttons.join('') || '—') + '</div>';
    }

    function renderTable() {
        var body = document.getElementById('staff-table-body');
        if (!state.filtered.length) {
            body.innerHTML = '<tr><td class="state" colspan="7">No staff records match the selected filters.</td></tr>';
            return;
        }

        body.innerHTML = state.filtered.map(function (row) {
            return [
                '<tr>',
                '<td>' + esc(row.name) + '</td>',
                '<td>' + esc(row.email) + '</td>',
                '<td>' + esc(row.type.replace('_', ' ')) + '</td>',
                '<td>' + esc(row.designation) + '</td>',
                '<td>' + esc(row.department) + '</td>',
                '<td>' + statusBadge(row) + '</td>',
                '<td>' + actionButtons(row) + '</td>',
                '</tr>'
            ].join('');
        }).join('');
    }

    function performAction(button) {
        var rowId = Number(button.dataset.id);
        var type = button.dataset.type;
        var action = button.dataset.action;
        var config = entityConfig(type);

        var body = {};
        body[config.idKey] = rowId;

        if (action === 'verify' || action === 'reject') {
            body.operation = 'verify';
            body.action = action;
        } else {
            body.operation = 'activate';
            body.active = action === 'activate';
        }

        button.disabled = true;
        apiFetch(config.endpoint, {
            method: 'POST',
            body: JSON.stringify(body)
        }).then(function (response) {
            return response.json().then(function (data) {
                if (!response.ok) {
                    alert(data.error || 'Action failed.');
                    button.disabled = false;
                    return;
                }
                loadStaff();
            });
        }).catch(function () {
            alert('Request failed.');
            button.disabled = false;
        });
    }

    function loadStaff() {
        var body = document.getElementById('staff-table-body');
        body.innerHTML = '<tr><td class="state" colspan="7">Loading staff...</td></tr>';

        Promise.all([
            apiFetch('/api/board/manage-students/').then(function (r) { return r.json(); }),
            apiFetch('/api/board/manage-faculty/').then(function (r) { return r.json(); }),
            apiFetch('/api/board/manage-board-members/').then(function (r) { return r.json(); }),
            apiFetch('/api/board/manage-visitors/').then(function (r) { return r.json(); })
        ]).then(function (data) {
            var students = Array.isArray(data[0]) ? data[0] : [];
            var faculty = Array.isArray(data[1]) ? data[1] : [];
            var boardMembers = Array.isArray(data[2]) ? data[2] : [];
            var visitors = Array.isArray(data[3]) ? data[3] : [];
            state.rows = normalizeRows(students, faculty, boardMembers, visitors);
            applyFiltersAndSort();
        }).catch(function () {
            body.innerHTML = '<tr><td class="state" colspan="7">Failed to load staff data.</td></tr>';
        });
    }

    function bindEvents() {
        ['filter-search', 'filter-type', 'filter-status', 'sort-by', 'sort-order'].forEach(function (id) {
            document.getElementById(id).addEventListener('input', applyFiltersAndSort);
            document.getElementById(id).addEventListener('change', applyFiltersAndSort);
        });

        document.getElementById('refresh-staff').addEventListener('click', loadStaff);

        document.getElementById('staff-table-body').addEventListener('click', function (event) {
            var button = event.target.closest('button[data-action]');
            if (!button) {
                return;
            }
            performAction(button);
        });
    }

    function init(user) {
        if (!(user.role === 'board_member' && (user.designation === 'tpo' || user.designation === 'principal'))) {
            document.querySelector('.staff-shell').innerHTML = '<section class="staff-hero"><div><p class="eyebrow">Staff Administration</p><h1>Access Restricted</h1><p class="hero-note">Only TPO and Principal can access full staff management.</p></div></section>';
            return;
        }
        bindEvents();
        loadStaff();
    }

    document.addEventListener('mrce:shell-ready', function (event) {
        init(event.detail.user);
    });

    if (window.MRCEAppShell && window.MRCEAppShell.getCurrentUser()) {
        init(window.MRCEAppShell.getCurrentUser());
    }
})();
