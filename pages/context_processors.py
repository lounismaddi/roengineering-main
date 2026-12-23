from config.company import COMPANY_CONTACT


def company_contact(request):
    return {"company_contact": COMPANY_CONTACT}
