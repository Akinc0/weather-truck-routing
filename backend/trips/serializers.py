from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .planner import same_place

MAX_DAYS_AHEAD = 5


class PointSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lon = serializers.FloatField(min_value=-180, max_value=180)

    def to_internal_value(self, data):
        point = super().to_internal_value(data)
        return point["lat"], point["lon"]


class DepartureSerializer(serializers.Serializer):
    departure = serializers.DateTimeField()
    load_lb = serializers.FloatField(min_value=0, max_value=80_000)

    def validate_departure(self, value):
        now = timezone.now()
        if value < now - timedelta(hours=1):
            raise serializers.ValidationError("Departure can't be in the past.")
        if value > now + timedelta(days=MAX_DAYS_AHEAD):
            raise serializers.ValidationError(
                f"Departure must be within the next {MAX_DAYS_AHEAD} days."
            )
        return value


class TripSerializer(DepartureSerializer):
    origin = PointSerializer()
    destination = PointSerializer()
    interval = serializers.ChoiceField(choices=[10, 25, 50])

    def validate(self, data):
        if same_place(data["origin"], data["destination"]):
            raise serializers.ValidationError("Origin and destination are the same place.")
        return data


class HeatmapSerializer(DepartureSerializer):
    paths = serializers.ListField(
        child=serializers.ListField(child=PointSerializer(), min_length=2, max_length=600),
        min_length=1,
        max_length=3,
    )
