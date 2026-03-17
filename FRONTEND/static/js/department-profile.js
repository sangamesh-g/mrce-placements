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

    function fetchJson(path) {
        return apiFetch(path).then(function (response) {
            return response.json().then(function (data) {
                if (!response.ok) {
                    throw new Error(data.error || 'Request failed');
                }
                return data;
            });
        });
    }

    function normalizeDepartmentValue(value) {
        return String(value == null ? '' : value).trim().toLowerCase();
    }

    function matchesDepartment(departmentText, department) {
        var value = normalizeDepartmentValue(departmentText);
        return value && (value === normalizeDepartmentValue(department.name) || value === normalizeDepartmentValue(department.code));
    }

    function personCard(item, roleLabel) {
        var email = item.mrce_email || (item.user && item.user.mrce_email) || '—';
        var name = item.full_name || email || 'Unnamed';
        var isActive = typeof item.is_active === 'boolean' ? item.is_active : !!(item.user && item.user.is_active);
        return [
            '<article class="person-card">',
            '<strong>' + esc(name) + '</strong>',
            '<span>' + esc(email) + '</span>',
            roleLabel ? '<small>' + esc(roleLabel) + '</small>' : '',
            '<span class="status-pill ' + (isActive ? 'active' : 'inactive') + '">' + (isActive ? 'Active' : 'Inactive') + '</span>',
            '</article>'
        ].join('');
    }

    function renderList(targetId, items, emptyText, roleLabel) {
        var mount = document.getElementById(targetId);
        if (!mount) {
            return;
        }

        if (!items.length) {
            mount.className = 'panel-list empty';
            mount.textContent = emptyText;
            return;
        }

        mount.className = 'panel-list';
        mount.innerHTML = items.map(function (item) {
            return personCard(item, roleLabel);
        }).join('');
    }

    function setStat(id, value) {
        var node = document.getElementById(id);
        if (node) {
            node.textContent = String(value);
        }
    }

    function loadDepartmentProfile(user) {
        if (!(user.role === 'board_member' && (user.designation === 'tpo' || user.designation === 'principal'))) {
            document.getElementById('dept-title').textContent = 'Permission required';
            document.getElementById('dept-subtitle').textContent = 'Only TPO and Principal can open department profiles.';
            renderList('hod-panel', [], 'No access.', '');
            renderList('faculty-panel', [], 'No access.', '');
            renderList('student-panel', [], 'No access.', '');
            return;
        }

        var params = new URLSearchParams(window.location.search);
        var departmentId = Number(params.get('id'));
        if (!departmentId) {
            document.getElementById('dept-title').textContent = 'Department not selected';
            document.getElementById('dept-subtitle').textContent = 'Open this page from the Departments list using Open Profile.';
            renderList('hod-panel', [], 'No department selected.', '');
            renderList('faculty-panel', [], 'No department selected.', '');
            renderList('student-panel', [], 'No department selected.', '');
            return;
        }

        Promise.all([
            fetchJson('/api/board/departments/'),
            fetchJson('/api/board/manage-board-members/'),
            fetchJson('/api/board/manage-faculty/'),
            fetchJson('/api/board/manage-students/')
        ]).then(function (results) {
            var departments = Array.isArray(results[0]) ? results[0] : [];
            var boardMembers = Array.isArray(results[1]) ? results[1] : [];
            var faculty = Array.isArray(results[2]) ? results[2] : [];
            var students = Array.isArray(results[3]) ? results[3] : [];

            var department = departments.find(function (item) {
                return Number(item.id) === departmentId;
            });

            if (!department) {
                throw new Error('Department not found.');
            }

            var hods = boardMembers.filter(function (member) {
                return member.designation === 'hod' && Number(member.department) === Number(department.id);
            }).map(function (member) {
                return {
                    full_name: member.full_name,
                    mrce_email: member.user && member.user.mrce_email,
                    is_active: member.user && member.user.is_active
                };
            });

            var departmentFaculty = faculty.filter(function (item) {
                return matchesDepartment(item.department, department);
            });

            var departmentStudents = students.filter(function (item) {
                return matchesDepartment(item.department, department);
            });

            document.getElementById('dept-title').textContent = department.code + ' - ' + department.name;
            document.getElementById('dept-subtitle').textContent = 'Created by ' + (department.created_by_email || 'Unknown') + ' | Updated ' + (department.updated_at || '').slice(0, 10);

            setStat('stat-hod', hods.length);
            setStat('stat-faculty', departmentFaculty.length);
            setStat('stat-students', departmentStudents.length);

            renderList('hod-panel', hods, 'No HOD assigned.', 'HOD');
            renderList('faculty-panel', departmentFaculty, 'No faculty mapped to this department.', 'Faculty');
            renderList('student-panel', departmentStudents, 'No students mapped to this department.', 'Student');
        }).catch(function (error) {
            document.getElementById('dept-title').textContent = 'Unable to load department profile';
            document.getElementById('dept-subtitle').textContent = error.message || 'Request failed.';
            renderList('hod-panel', [], 'Failed to load HOD details.', '');
            renderList('faculty-panel', [], 'Failed to load faculty details.', '');
            renderList('student-panel', [], 'Failed to load student details.', '');
        });
    }

    document.addEventListener('mrce:shell-ready', function (event) {
        loadDepartmentProfile(event.detail.user);
    }, { once: true });

    if (window.MRCEAppShell && window.MRCEAppShell.getCurrentUser()) {
        loadDepartmentProfile(window.MRCEAppShell.getCurrentUser());
    }
})();
