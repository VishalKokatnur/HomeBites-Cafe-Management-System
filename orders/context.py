from .models import CafeSetting


def cafe(request):
    return {"cafe": CafeSetting.load()}