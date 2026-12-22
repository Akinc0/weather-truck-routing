from rest_framework.decorators import api_view
from rest_framework.response import Response

from .corridor import build_heatmap
from .geocoding import search_places
from .planner import plan_trip
from .serializers import HeatmapSerializer, TripSerializer


@api_view(["GET"])
def places(request):
    query = request.query_params.get("q", "").strip()
    if len(query) < 3:
        return Response([])
    return Response(search_places(query[:200]))


@api_view(["POST"])
def plan(request):
    serializer = TripSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(plan_trip(**serializer.validated_data))


@api_view(["POST"])
def heatmap(request):
    serializer = HeatmapSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(build_heatmap(**serializer.validated_data))
