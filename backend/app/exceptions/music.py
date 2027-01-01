from app.exceptions.base import AppException


class TuneTooLong(AppException):
    status_code = 422
    default_detail = "That tune is too long. Use fewer cycles or a faster tempo."


class AudioBusy(AppException):
    status_code = 503
    default_detail = "The server is busy making other tunes. Try again in a few seconds."


class AudioUnavailable(AppException):
    status_code = 503
    default_detail = "Audio packages are not installed on this server."
