import threading
from django.db import transaction
from .alertes import alerter
from .models import Incident
from django.conf import settings

def traiter_mesure(mesure):
    t = mesure.temp
    if t is None:
        return
    i = Incident.objects.filter(en_cours=True).first()
    if t < settings.TEMP_MIN or t > settings.TEMP_MAX:
        if i is None:
            Incident.objects.create(debut=mesure.dt,
                temperature_min=t, temperature_max=t)
            # Alertes envoyées une seule fois, après l'enregistrement en base,
            # dans un fil séparé pour ne pas faire attendre le capteur
            transaction.on_commit(lambda: threading.Thread(
                target=alerter, args=(t, mesure.dt), daemon=True).start())
        else:
            i.temperature_min = min(i.temperature_min, t)
            i.temperature_max = max(i.temperature_max, t)
            i.save()
    elif i is not None:
        i.cloturer(mesure.dt)