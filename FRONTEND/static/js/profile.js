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

    function titleCase(value) {
        return String(value || '').replace(/_/g, ' ').replace(/\b\w/g, function (ch) {
            return ch.toUpperCase();
        });
    }

    function makeLink(value) {
        if (!value) {
            return '—';
        }
        return '<a href="' + esc(value) + '" target="_blank" rel="noopener">' + esc(value) + '</a>';
    }

    function detailItem(label, value) {
        return '<div class="detail-item"><span class="detail-label">' + esc(label) + '</span><div class="detail-value">' + value + '</div></div>';
    }

    function buildPanel(title, subtitle, items, wide) {
        return [
            '<article class="profile-panel' + (wide ? ' wide' : '') + '">',
            '<div class="panel-header"><h2>' + esc(title) + '</h2><p>' + esc(subtitle) + '</p></div>',
            '<div class="detail-list">' + items.join('') + '</div>',
            '</article>'
        ].join('');
    }

    function renderStudentProfile(data) {
        var panels = [];
        panels.push(buildPanel('Personal Details', 'Core identity and contact information.', [
            detailItem('Full Name', esc(data.full_name)),
            detailItem('Gender', esc(titleCase(data.gender))),
            detailItem('Date of Birth', esc(data.date_of_birth)),
            detailItem('Phone Number', esc(data.phone_number)),
            detailItem('Personal Email', esc(data.personal_email)),
            detailItem('MRCE Email', esc(data.user && data.user.mrce_email)),
        ]));
        panels.push(buildPanel('Academic Details', 'Program and performance summary.', [
            detailItem('Department', esc(data.department)),
            detailItem('Course', esc(data.course_name)),
            detailItem('Qualification Type', esc(titleCase(data.qualification_type))),
            detailItem('CGPA', esc(data.cgpa)),
            detailItem('SGPA', esc(data.sgpa)),
            detailItem('Attendance', esc(data.attendance_percentage)),
            detailItem('Batch', esc(data.student_batch_start_year) + ' - ' + esc(data.student_batch_end_year)),
        ]));
        panels.push(buildPanel('Schooling Details', 'Mandatory 10th and Intermediate or Diploma details.', [
            detailItem('10th Percentage', esc(data.tenth_percentage)),
            detailItem('10th Board', esc(data.tenth_board)),
            detailItem('10th Year', esc(data.tenth_year)),
            detailItem('Intermediate Percentage', esc(data.intermediate_percentage)),
            detailItem('Intermediate Board', esc(data.intermediate_board)),
            detailItem('Intermediate Year', esc(data.intermediate_year)),
            detailItem('Diploma Percentage', esc(data.diploma_percentage)),
            detailItem('Diploma Board / University', esc(data.diploma_board)),
            detailItem('Diploma Year', esc(data.diploma_year)),
        ]));
        panels.push(buildPanel('Addresses', 'Current and permanent address records.', [
            detailItem('Current Address', esc(data.current_address)),
            detailItem('Permanent Address', esc(data.permanent_address)),
        ], true));
        panels.push(buildPanel('Professional Details', 'Skills, links, experience and documents.', [
            detailItem('Technical Skills', esc(data.technical_skills)),
            detailItem('LinkedIn', makeLink(data.linkedin_url)),
            detailItem('GitHub', makeLink(data.github_url)),
            detailItem('Project Links', Array.isArray(data.project_links) && data.project_links.length ? data.project_links.map(makeLink).join('<br>') : '—'),
            detailItem('Certifications', esc(data.certifications)),
            detailItem('Internship Company', esc(data.internship_company)),
            detailItem('Internship Duration', esc(data.internship_duration)),
            detailItem('Work Experience Company', esc(data.work_experience_company)),
            detailItem('Work Experience Role', esc(data.work_experience_role)),
            detailItem('Work Experience Duration', esc(data.work_experience_duration)),
        ], true));
        return panels.join('');
    }

    function renderSimpleProfile(data, title) {
        var items = Object.keys(data).filter(function (key) {
            return data[key] != null && typeof data[key] !== 'object' && key !== 'id' && key !== 'created_at' && key !== 'updated_at';
        }).map(function (key) {
            return detailItem(titleCase(key), esc(data[key]));
        });
        return buildPanel(title, 'Professional account details.', items, true);
    }

    function setHero(user, profile) {
        document.getElementById('hero-name').textContent = profile.full_name || user.mrce_email || 'User Profile';
        document.getElementById('hero-subtitle').textContent = 'Role-specific profile view for MRCE Placements.';
        document.getElementById('hero-role').textContent = titleCase(user.role) + (user.designation ? ' · ' + titleCase(user.designation) : '');
        document.getElementById('hero-status').textContent = user.is_active ? 'Active' : (user.is_verified ? 'Verified' : 'Pending');
    }

    function loadProfile(user) {
        var endpointMap = {
            student: '/api/student/profile/',
            faculty: '/api/faculty/profile/',
            board_member: '/api/board/profile/',
            visitor: '/api/visitor/profile/'
        };
        var endpoint = endpointMap[user.role];
        var grid = document.getElementById('profile-grid');
        if (!endpoint) {
            grid.innerHTML = '<article class="profile-panel error wide">Profile page is not available for this account.</article>';
            return;
        }

        apiFetch(endpoint).then(function (response) {
            return response.json().then(function (data) {
                if (!response.ok) {
                    grid.innerHTML = '<article class="profile-panel error wide">Failed to load profile details.</article>';
                    return;
                }
                setHero(user, data);
                if (user.role === 'student') {
                    grid.innerHTML = renderStudentProfile(data);
                } else if (user.role === 'faculty') {
                    grid.innerHTML = renderSimpleProfile(data, 'Faculty Profile');
                } else if (user.role === 'board_member') {
                    grid.innerHTML = renderSimpleProfile(data, 'Board Member Profile');
                } else if (user.role === 'visitor') {
                    grid.innerHTML = renderSimpleProfile(data, 'Visitor Profile');
                }
            });
        }).catch(function () {
            grid.innerHTML = '<article class="profile-panel error wide">Unable to load profile right now.</article>';
        });
    }

    document.addEventListener('mrce:shell-ready', function (event) {
        loadProfile(event.detail.user);
    });

    if (window.MRCEAppShell && window.MRCEAppShell.getCurrentUser()) {
        loadProfile(window.MRCEAppShell.getCurrentUser());
    }
})();
