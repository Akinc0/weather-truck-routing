from rest_framework.exceptions import APIException


class UpstreamError(APIException):
    status_code = 502
    default_detail = "An external service is not responding. Please try again."


class RouteNotFound(APIException):
    status_code = 422
    default_detail = "No drivable route was found between these places."
