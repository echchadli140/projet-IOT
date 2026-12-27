import requests
from django.conf import settings
from django.core.mail import send_mail


def _email(message):
    if not settings.ALERT_EMAIL:
        raise RuntimeError("ALERT_EMAIL non configuré")
    send_mail("Alerte Cold Chain", message,
              settings.DEFAULT_FROM_EMAIL, [settings.ALERT_EMAIL])


def _telegram(message):
    if not (settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID):
        raise RuntimeError("Telegram non configuré")
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": settings.TELEGRAM_CHAT_ID,
                                 "text": message}, timeout=10)
    if not r.ok:
        raise RuntimeError(f"Telegram a répondu {r.status_code} : {r.text}")


def _ntfy(message):
    if not settings.NTFY_TOPIC:
        raise RuntimeError("NTFY_TOPIC non configuré")
    headers = {"Title": "Alerte Cold Chain", "Priority": "urgent", "Tags": "warning"}
    if settings.NTFY_CALL:
        headers["Call"] = settings.NTFY_CALL
    if settings.NTFY_TOKEN:
        headers["Authorization"] = "Bearer " + settings.NTFY_TOKEN
    r = requests.post(f"{settings.NTFY_SERVER}/{settings.NTFY_TOPIC}",
                      data=message.encode("utf-8"), headers=headers, timeout=10)
    if not r.ok:
        raise RuntimeError(f"ntfy a répondu {r.status_code} : {r.text}")


def alerter(temperature, debut):
    message = (f"Incident Cold Chain : {temperature} °C "
               f"(plage normale {settings.TEMP_MIN} à {settings.TEMP_MAX} °C), ")
               # Chaque canal a son propre essai : l'échec de l'un ne bloque pas les autres
    for nom, envoyer in (("Email", _email), ("Telegram", _telegram), ("ntfy", _ntfy)):
        try:
            envoyer(message)
            print(f"{nom} envoyé")
        except Exception as e:
            print(f"ERREUR {nom} : {type(e).__name__} {e if isinstance(e, RuntimeError) else ''}")