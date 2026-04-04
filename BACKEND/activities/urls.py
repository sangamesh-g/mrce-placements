from django.urls import path, include
from rest_framework.routers import SimpleRouter
from .views import (
    EventViewSet,
    ApplyForEventView,
    EventRegistrationsView,
    MyApplicationsView,
    EventDetailForStudentView,
    TPOVisitorAccessManagementView,
    TPOVisitorAccessRevokeView,
    VisitorAccessibleEventsView,
    VisitorEventRegistrationsView
)

app_name = 'activities'

# Router for EventViewSet
router = SimpleRouter()
router.register(r'events', EventViewSet, basename='event')

urlpatterns = [
    # Events CRUD
    path('', include(router.urls)),
    
    # Event Registration endpoints
    path('events/<int:event_id>/apply/', ApplyForEventView.as_view(), name='apply-event'),
    path('events/<int:event_id>/registrations/', EventRegistrationsView.as_view(), name='event-registrations'),
    
    # Student applications
    path('my-applications/', MyApplicationsView.as_view(), name='my-applications'),
    
    # Event details with eligibility check
    path('events/<int:pk>/details/', EventDetailForStudentView.as_view(), name='event-detail-student'),
    
    # Visitor Event Access Management (TPO/Principal)
    path('visitor-access/grant/', TPOVisitorAccessManagementView.as_view(), name='grant-visitor-access'),
    path('visitor-access/<int:pk>/revoke/', TPOVisitorAccessRevokeView.as_view(), name='revoke-visitor-access'),
    
    # Visitor accessible events
    path('visitor/accessible-events/', VisitorAccessibleEventsView.as_view(), name='visitor-accessible-events'),
    path('visitor/events/<int:event_id>/registrations/', VisitorEventRegistrationsView.as_view(), name='visitor-event-registrations'),
]
