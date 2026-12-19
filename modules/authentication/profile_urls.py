from django.urls import path

from modules.authentication.views.profile_views import ProfileDetailView, ProfileListView

urlpatterns = [
    path("", ProfileListView.as_view(), name="profile-list"),
    path("<int:pk>/", ProfileDetailView.as_view(), name="profile-detail"),
]
