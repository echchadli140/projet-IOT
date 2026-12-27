from django.db import transaction
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Dht11
from .serializers import DHT11serialize
from .services import traiter_mesure


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def Dlist(request):
    all_data = Dht11.objects.all()
    data = DHT11serialize(all_data, many=True).data
    return Response({"data": data})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def Dlatest(request):
    last = Dht11.objects.order_by("-id").first()
    if last is None:
        return Response({"data": None})
    return Response({"data": DHT11serialize(last).data})


class Dhtviews(generics.CreateAPIView):
    queryset = Dht11.objects.all()
    serializer_class = DHT11serialize

    @transaction.atomic
    def perform_create(self, serializer):
        mesure = serializer.save()
        traiter_mesure(mesure)