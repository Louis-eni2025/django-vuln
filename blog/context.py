from .views import get_current_user


def current_user(request):
    return {"current_user": get_current_user(request)}
