import csv
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
import paho.mqtt.publish as publish
from .models import Dht11, Incident, Operateur
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from .models import Dht11, Incident, Operateur, Message
from django.utils import timezone

# Pour chaque rôle : le champ ACK et le champ message de l'incident
CHAMPS = {
    "TECH": ("ack1", "message1"),
    "MANAGER": ("ack2", "message2"),
    "CEO": ("ack3", "message3"),
}


@login_required
def dashboard(request):
    try:
        operateur = request.user.operateur
    except Operateur.DoesNotExist:
        operateur = None
    incident = Incident.objects.filter(en_cours=True).first()
    equipe, journal = [], []
    for op in Operateur.objects.select_related("user").order_by("role"):
        champ_ack, champ_msg = CHAMPS[op.role]
        fait = bool(incident and getattr(incident, champ_ack))
        nom = op.user.first_name or op.user.username
        equipe.append({"nom": nom, "role": op.get_role_display(), "acquitte": fait})
        if fait and getattr(incident, champ_msg):
            journal.append({"nom": nom, "role": op.get_role_display(),
                            "message": getattr(incident, champ_msg)})
    deja = bool(incident and operateur and getattr(incident, CHAMPS[operateur.role][0]))
    return render(request, "DHT/dashboard.html", {
        "operateur": operateur, "incident": incident, "equipe": equipe,
        "journal": journal, "deja_acquitte": deja,
        "temp_min": settings.TEMP_MIN, "temp_max": settings.TEMP_MAX,
    })


@login_required
def export_csv(request):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="incidents-coldchain.csv"'
    response.write("\ufeff")   # permet à Excel d'afficher les accents
    w = csv.writer(response, delimiter=";")
    w.writerow(["N°", "Début", "Fin", "Durée (min)", "Statut",
                "Température min (°C)", "Température max (°C)",
                "Technicien a acquitté", "Message technicien",
                "Manager a acquitté", "Message manager",
                "CEO a acquitté", "Message CEO"])

    def date(d):
        return timezone.localtime(d).strftime("%d/%m/%Y %H:%M:%S") if d else ""

    def nombre(x):
        return str(x).replace(".", ",")   # virgule décimale pour Excel en français

    for i in Incident.objects.order_by("debut"):
        duree = i.duree or (timezone.now() - i.debut)   # incident en cours : durée jusqu'à maintenant
        w.writerow([
            i.pk, date(i.debut), date(i.fin),
            nombre(round(duree.total_seconds() / 60, 1)),
            "En cours" if i.en_cours else "Clôturé",
            nombre(i.temperature_min), nombre(i.temperature_max),
            "Oui" if i.ack1 else "Non", i.message1,
            "Oui" if i.ack2 else "Non", i.message2,
            "Oui" if i.ack3 else "Non", i.message3,
        ])
    return response


@login_required
@require_POST
def led(request):
    etat = request.POST.get("etat")
    if etat in ("ON", "OFF"):   # on refuse toute autre valeur
        publish.single("devices/esp8266-001/cmd/led", etat, hostname=settings.MQTT_HOST)
    return redirect("dashboard")


@login_required
def incidents(request):
    try:
        operateur = request.user.operateur
    except Operateur.DoesNotExist:
        raise PermissionDenied
    champ_ack = CHAMPS[operateur.role][0]
    liste = list(Incident.objects.order_by("-debut"))
    for i in liste:
        i.deja_acquitte = getattr(i, champ_ack)
    nb_ouverts = Incident.objects.filter(en_cours=True).count()
    nb_clotures = Incident.objects.filter(en_cours=False).count()
    return render(request, "DHT/incidents.html", {
        "incidents": liste,
        "operateur": operateur,
        "nb_ouverts": nb_ouverts,
        "nb_clotures": nb_clotures,
    })

@login_required
@require_POST
def acquitter(request, pk):
    try:
        operateur = request.user.operateur
    except Operateur.DoesNotExist:
        raise PermissionDenied
    incident = get_object_or_404(Incident, pk=pk)
    champ_ack, champ_message = CHAMPS[operateur.role]

    if getattr(incident, champ_ack):
        return HttpResponseForbidden("Vous avez déjà acquitté cet incident.")

    setattr(incident, champ_ack, True)
    setattr(incident, champ_message, request.POST.get("message", ""))
    incident.save()
    return redirect("incidents")

@login_required
def chat_messages(request):
    derniers = Message.objects.select_related("auteur").order_by("-date")[:50]
    data = [{"auteur": m.auteur.first_name or m.auteur.username,
             "texte": m.texte, "date": m.date.isoformat(),
             "moi": m.auteur_id == request.user.id}
            for m in reversed(list(derniers))]
    return JsonResponse({"data": data})


@login_required
@require_POST
def chat_envoyer(request):
    texte = request.POST.get("texte", "").strip()[:500]
    if texte:
        Message.objects.create(auteur=request.user, texte=texte)
    return JsonResponse({"ok": True})