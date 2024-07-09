from rest_framework import serializers


class NoneSerializer(serializers.Serializer):
    pass


class FileRequestSerializer(serializers.Serializer):
    name = serializers.CharField(required=True)
    version = serializers.CharField(required=False)
