from django.urls import path

from . import views

urlpatterns = [
    path("", views.HomeView.as_view()),
    path("cats/", views.CatListView.as_view()),
    path("cats/<int:pk>/pedigree/", views.CatPedigreeView.as_view()),
    path("cats/<int:pk>/", views.CatDetailView.as_view()),
    path("breeders/", views.BreederListView.as_view()),
    path("breeders/<int:pk>/alumni/", views.BreederAlumniView.as_view()),
    path("breeders/<int:pk>/pedigrees/", views.BreederPedigreeView.as_view()),
    path("breeders/<int:pk>/", views.BreederDetailView.as_view()),
    path("breeds/", views.BreedListView.as_view()),
    path("breeds/<int:pk>/", views.BreedDetailView.as_view()),
    path("for-buyers/", views.Buyers.as_view()),
    path("ai/match/", views.AiMatchView.as_view()),
    path("cat-fact/", views.CatFactView.as_view()),
    path("for-breeders/", views.Breeders.as_view()),
    path("contacts/", views.Contacts.as_view()),
    path("breeders/me/", views.MyBreederInfoView.as_view()),
    path("breeder-applications/", views.BreederApplicationCreateView.as_view()),
    path("breeder-applications/me/", views.MyApplicationListView.as_view()),
    path("breeder-applications/pending/", views.AdminPendingApplicationsView.as_view()),
    path(
        "breeder-applications/<int:pk>/approve/",
        views.AdminApplicationApproveView.as_view(),
    ),
    path(
        "breeder-applications/<int:pk>/reject/",
        views.AdminApplicationRejectView.as_view(),
    ),
    path("favorites/", views.FavouriteListView.as_view()),
    path("cats/<int:pk>/favorite/", views.CatFavouriteView.as_view()),
]
