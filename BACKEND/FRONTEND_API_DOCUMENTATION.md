# Frontend API Documentation

This document summarizes the backend APIs that the frontend can use to build authentication, role-based dashboards, profile screens, department management, and placement event workflows.

## Base URLs

- Main API prefix: `/api/`
- Activities API prefix: `/api/activities/`
- JWT endpoints: `/api/token/`
- OpenAPI schema: `/api/schema/`
- Swagger UI: `/api/docs/`
- ReDoc: `/api/redoc/`

## Common Frontend Rules

- Most endpoints require JWT authentication.
- Send the access token in the `Authorization` header as `Bearer <access_token>`.
- Public endpoints do not require authentication.
- Role checks are enforced by the backend, so frontend should hide or disable actions the current user cannot perform.
- Registration and login endpoints accept JSON, and some also accept form data.

## Authentication APIs

### 1. Get Departments for Registration

- Method: `GET`
- URL: `/api/auth/departments/`
- Access: Public
- Purpose: Populate the department dropdown during student and board workflows.

Response example:

```json
[
  {
    "id": 1,
    "name": "Computer Science",
    "code": "CSE",
    "created_by": 12,
    "created_by_email": "tpo@mrce.in",
    "created_at": "2026-04-04T10:00:00Z",
    "updated_at": "2026-04-04T10:00:00Z"
  }
]
```

### 2. Student Registration

- Method: `POST`
- URL: `/api/auth/register-student/`
- Access: Public
- Purpose: Create a student account and student profile in one request.

Important fields:

- `mrce_email`, `password`, `password2`
- Personal details such as `full_name`, `gender`, `date_of_birth`, `phone_number`, `personal_email`
- Academic details such as `department`, `course_name`, `qualification_type`, `course_percentage`, `cgpa`, `sgpa`
- Required files: `resume_file`, `certificates_files`, `marksheets_files`, `other_documents`

Example request body:

```json
{
  "mrce_email": "student123@mrce.in",
  "password": "SecurePass123!",
  "password2": "SecurePass123!",
  "full_name": "John Doe",
  "gender": "male",
  "date_of_birth": "2003-05-15",
  "phone_number": "9876543210",
  "personal_email": "john@gmail.com",
  "current_address": "Hostel Block A",
  "permanent_address": "123 Main St, City",
  "department": "Computer Science",
  "course_name": "B.Tech CSE",
  "qualification_type": "intermediate",
  "course_percentage": "86.50",
  "cgpa": "8.50",
  "sgpa": "8.70",
  "intermediate_percentage": "92.50",
  "intermediate_board": "State Board",
  "intermediate_year": 2020,
  "tenth_percentage": "95.00",
  "tenth_board": "CBSE",
  "tenth_year": 2018,
  "attendance_percentage": "85.00",
  "backlogs_count": 0,
  "has_active_backlogs": false,
  "student_batch_start_year": 2021,
  "student_batch_end_year": 2025,
  "technical_skills": "Python, Django, React"
}
```

Notes:

- If `qualification_type` is `intermediate`, intermediate fields are mandatory.
- If `qualification_type` is `diploma`, diploma fields are mandatory.

### 3. Faculty Registration

- Method: `POST`
- URL: `/api/auth/register-faculty/`
- Access: Public
- Purpose: Create a faculty account and faculty profile.

Required fields:

- `mrce_email`, `password`, `password2`
- `full_name`, `faculty_id`, `department`, `designation`, `phone_number`, `personal_email`

### 4. Board Member Registration

- Method: `POST`
- URL: `/api/auth/register-board-member/`
- Access: Public
- Purpose: Create a board member account.

Required fields:

- `mrce_email`, `password`, `password2`
- `full_name`, `designation`, `phone_number`, `personal_email`
- Optional: `department` when designation is `hod`

Allowed designations:

- `tpo`
- `principal`
- `coordinator`
- `cell_member`
- `hod`
- `dean`

### 5. Visitor Registration

- Method: `POST`
- URL: `/api/auth/register-visitor/`
- Access: Public
- Purpose: Create a visitor account and profile.

Required fields:

- `mrce_email`, `password`, `password2`
- `full_name`, `company_name`, `designation`, `phone_number`, `personal_email`

### 6. Login

- Method: `POST`
- URL: `/api/auth/login/`
- Access: Public
- Purpose: Authenticate a user and receive JWT tokens.

Accepted login fields:

- `mrce_email` or `email`
- `password`

Successful response contains:

- `user`
- `message`
- `tokens.refresh`
- `tokens.access`

### 7. Current User Profile

- Method: `GET`
- URL: `/api/auth/profile/`
- Access: Authenticated user
- Purpose: Fetch the current authenticated user record.

Use this to initialize the app session after login.

## Shared User Shape

The user object returned by many endpoints includes:

- `id`
- `mrce_email`
- `role`
- `designation`
- `is_verified`
- `is_active`
- `is_superuser`
- `placement_student_member`
- `placement_faculty_member`
- `created_at`
- `updated_at`

## Student APIs

### 1. Student Profile

- Method: `GET`, `PATCH`, `PUT`
- URL: `/api/student/profile/`
- Access: Student only
- Purpose: Read or update the student profile.

Frontend notes:

- The profile is created during registration.
- Students can only update evolving fields such as resume, technical skills, backlogs, CGPA, SGPA, and professional links.
- If the student is marked as passed out, updates are blocked.

### 2. Mark Student Passout Status

- Method: `POST`
- URL: `/api/student/mark-passout/`
- Access: Faculty or HOD-equivalent board member for the same department
- Purpose: Mark a student as passed out or not passed out.

Request body:

```json
{
  "student_id": 101,
  "is_passed_out": true,
  "remarks": "Completed all requirements"
}
```

## Faculty APIs

### 1. Faculty Profile

- Method: `GET`, `PATCH`, `PUT`
- URL: `/api/faculty/profile/`
- Access: Faculty only
- Purpose: Read or update the faculty profile.

### 2. Faculty Manage Students

- Method: `GET`, `POST`
- URL: `/api/faculty/manage-students/`
- Access: Faculty only
- Purpose: View and manage students from the faculty member’s own department.

GET behavior:

- Returns students in the faculty department only.

POST behavior:

- Request body must include `student_id` and `action`.
- Allowed actions: `verify`, `unverify`, `reject`

Example:

```json
{
  "student_id": 101,
  "action": "verify"
}
```

### 3. Faculty Student Action

- Method: `POST`
- URL: `/api/faculty/manage-students/{student_id}/{action}/`
- Access: Faculty only
- Purpose: Same verification workflow as above, but action is passed in the URL.

Allowed actions:

- `verify`
- `unverify`
- `reject`

## Board Member APIs

### 1. Board Member Profile

- Method: `GET`, `PATCH`, `PUT`
- URL: `/api/board/profile/`
- Access: Board member only
- Purpose: Read or update the board member profile.

### 2. Manage Students

- Method: `GET`, `POST`
- URL: `/api/board/manage-students/`
- Access: Board member only
- Purpose: View students based on designation scope and change verification or activation state.

GET behavior:

- `tpo` and `principal` can see all students.
- `hod` can see only students in the assigned department.

POST behavior:

- For verification: send `student_id`, `operation: verify`, and `action`.
- For activation: send `student_id`, `operation: activate`, and `active`.

Example verification request:

```json
{
  "student_id": 101,
  "operation": "verify",
  "action": "verify"
}
```

Example activation request:

```json
{
  "student_id": 101,
  "operation": "activate",
  "active": true
}
```

### 3. Board Student Action

- Method: `POST`
- URL: `/api/board/manage-students/{student_id}/{action}/`
- Access: Board member only
- Purpose: URL-based version of student management.

Allowed actions:

- `verify`
- `unverify`
- `reject`
- `activate`
- `deactivate`

### 4. Manage Faculty

- Method: `GET`, `POST`
- URL: `/api/board/manage-faculty/`
- Access: Board member only
- Purpose: View and manage faculty accounts.

POST fields:

- `faculty_id`
- `operation`: `verify` or `activate`
- `action` when verifying
- `active` when activating

### 5. Manage Board Members

- Method: `GET`, `POST`
- URL: `/api/board/manage-board-members/`
- Access: TPO or Principal only
- Purpose: View and manage other board member accounts.

POST fields:

- `board_member_id`
- `operation`: `verify` or `activate`
- `action` when verifying
- `active` when activating

### 6. Manage Visitors

- Method: `GET`, `POST`
- URL: `/api/board/manage-visitors/`
- Access: TPO or Principal only
- Purpose: View and manage visitor accounts.

POST fields:

- `visitor_id`
- `operation`: `verify` or `activate`
- `action` when verifying
- `active` when activating

### 7. Department List and Create

- Method: `GET`, `POST`
- URL: `/api/board/departments/`
- Access: TPO or Principal only
- Purpose: List departments or create a new department.

GET response includes all departments sorted by code.

POST body:

```json
{
  "name": "Computer Science",
  "code": "CSE"
}
```

### 8. Assign or Change HOD

- Method: `POST`
- URL: `/api/board/assign-hod/`
- Access: TPO or Principal only
- Purpose: Assign a board member as HOD for a department.

Request body:

```json
{
  "board_member_id": 55,
  "department_id": 1
}
```

## Visitor APIs

### 1. Visitor Profile

- Method: `GET`, `PATCH`, `PUT`
- URL: `/api/visitor/profile/`
- Access: Visitor only
- Purpose: Read or update the visitor profile.

### 2. Visitor Student List

- Method: `GET`
- URL: `/api/visitor/students/`
- Access: Visitor only
- Purpose: List verified and active students who have registered for events.

## Activity APIs

### 1. Event CRUD

- Base URL: `/api/activities/events/`
- Access: Authenticated users can read; event creation is restricted to TPO or Principal; updates are restricted to the event creator.

Common actions:

- `GET /api/activities/events/` list events
- `POST /api/activities/events/` create event
- `GET /api/activities/events/{id}/` retrieve event
- `PUT /api/activities/events/{id}/` update event
- `PATCH /api/activities/events/{id}/` partial update event
- `DELETE /api/activities/events/{id}/` delete event (event creator only)

Event fields returned by the detailed serializer include:

- `id`
- `title`
- `event_type`
- `description`
- `detailed_description`
- `start_datetime`
- `end_datetime`
- `registration_deadline`
- `minimum_cgpa`
- `allowed_departments`
- `allowed_batches`
- `max_backlogs`
- `required_skills`
- `rules_and_regulations`
- `max_participants`
- `current_participants_count`
- `is_active`
- `inactive_message`
- `messages`
- `created_by`
- `created_by_email`
- `created_at`
- `updated_at`
- `is_registration_open`
- `is_ongoing`
- `is_full`
- `available_spots`

### 2. Toggle Event Active State

- Method: `PATCH`
- URL: `/api/activities/events/{id}/toggle_active/`
- Access: Event creator only
- Purpose: Activate or deactivate an event.

Request body:

```json
{
  "is_active": false,
  "inactive_message": "Registration closed"
}
```

Frontend note:

- When `is_active` is `false`, `inactive_message` is required.

### 3. Add Event Message

- Method: `POST`
- URL: `/api/activities/events/{id}/add_message/`
- Access: Event creator only
- Purpose: Add a timeline message or announcement to the event.

Request body:

```json
{
  "message": "Shortlisted candidates will be announced tomorrow."
}
```

### 4. Apply for Event

- Method: `POST`
- URL: `/api/activities/events/{event_id}/apply/`
- Access: Student only
- Purpose: Register the logged-in student for an event.

Rules enforced by backend:

- Event must be active.
- Registration deadline must not have passed.
- Event must not be full.
- Student must meet eligibility rules.
- Duplicate registration is blocked.

### 5. Event Registrations

- Method: `GET`
- URL: `/api/activities/events/{event_id}/registrations/`
- Access: Faculty or board member only
- Purpose: View students registered for a specific event.

Frontend note:

- Department filtering is applied on the backend for faculty and HOD access.

### 6. My Applications

- Method: `GET`
- URL: `/api/activities/my-applications/`
- Access: Student only
- Purpose: List the current student’s event applications.

### 7. Event Detail for Students

- Method: `GET`
- URL: `/api/activities/events/{id}/details/`
- Access: Student only
- Purpose: Show event details plus eligibility result for the current student.

Response includes:

- All detailed event fields
- `student_eligibility.is_eligible`
- `student_eligibility.message`

### 8. Grant Visitor Access

- Method: `POST`
- URL: `/api/activities/visitor-access/grant/`
- Access: TPO or Principal only
- Purpose: Give a visitor access to view registrations for an event.

Request body:

```json
{
  "visitor_id": 77,
  "event_id": 12
}
```

### 9. Revoke Visitor Access

- Method: `DELETE`
- URL: `/api/activities/visitor-access/{id}/revoke/`
- Access: TPO or Principal only
- Purpose: Remove a visitor’s access to an event.

### 10. Visitor Accessible Events

- Method: `GET`
- URL: `/api/activities/visitor/accessible-events/`
- Access: Visitor only
- Purpose: List all active events that a visitor can view.

### 11. Visitor Event Registrations

- Method: `GET`
- URL: `/api/activities/visitor/events/{event_id}/registrations/`
- Access: Visitor only
- Purpose: View registrations for an event the visitor has access to.

## JWT Token APIs

### 1. Obtain Token Pair

- Method: `POST`
- URL: `/api/token/`
- Access: Public
- Purpose: Standard SimpleJWT login endpoint.

### 2. Refresh Token

- Method: `POST`
- URL: `/api/token/refresh/`
- Access: Public
- Purpose: Exchange a refresh token for a new access token.

### 3. Verify Token

- Method: `POST`
- URL: `/api/token/verify/`
- Access: Public
- Purpose: Check whether a token is valid.

## Admin APIs

### 1. List All Users

- Method: `GET`
- URL: `/api/admin/users/`
- Access: Superuser only
- Purpose: Fetch all users in the system for global administration.

## Recommended Frontend Flow

1. Load `/api/auth/departments/` before rendering registration forms.
2. Register the user with the appropriate registration endpoint.
3. Log in with `/api/auth/login/`.
4. Store the access token and refresh token securely.
5. Call `/api/auth/profile/` after login to determine the user role.
6. Route the user to the correct dashboard based on `role` and `designation`.
7. Use role-specific endpoints only after checking the current user permissions.

## Notes For UI State

- `is_verified = false` usually means the account is pending faculty or board review.
- `is_active = false` means the account is not yet allowed to use protected actions.
- For board members, `designation` determines whether they can access TPO-only features.
- Event cards should use `is_active`, `is_registration_open`, `is_full`, and `available_spots` to display availability.
