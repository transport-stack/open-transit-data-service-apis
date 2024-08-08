from rest_framework import serializers


class NoneSerializer(serializers.Serializer):
    pass


class FileRequestSerializer(serializers.Serializer):
    agency = serializers.CharField(required=True)
    category = serializers.CharField(required=True)
    filename = serializers.CharField(required=False)
