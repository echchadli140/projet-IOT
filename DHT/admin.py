from django.contrib import admin
from .models import Dht11, Incident, Operateur, Message
admin.site.register([Dht11, Incident, Operateur, Message])