from django.urls import path
from django.contrib.auth import views as auth_views
from . import api, views

urlpatterns = [
    path("", views.dashboard, name="home"),
    path("api/get/", api.Dlist, name="json"),
    path("api/post/", api.Dhtviews.as_view(), name="create"),
    path("api/latest/", api.Dlatest, name="dht-latest"),
    path("list/", api.Dlist, name="dht-list"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("export/csv/", views.export_csv, name="export-csv"),
    path("led/", views.led, name="led"),
    path("login/", auth_views.LoginView.as_view(
        template_name="DHT/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("incidents/", views.incidents, name="incidents"),
    path("incidents/<int:pk>/acquitter/", views.acquitter, name="acquitter"),
    path("chat/messages/", views.chat_messages, name="chat-messages"),
    path("chat/envoyer/", views.chat_envoyer, name="chat-envoyer"),

]