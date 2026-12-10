from .services import get_setting


def site(request):
    return {"company_name": get_setting("company_name"), "currency": get_setting("currency")}
