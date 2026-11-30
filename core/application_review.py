from django.db import transaction
from django.utils import timezone
from core.exceptions import ConflictError

from users.models import User
from .models import Breeder, BreederApplication

@transaction.atomic
def approve_application(application, admin_user):
    if application.status != BreederApplication.Status.PENDING:
        raise ConflictError("Application already processed")

    breeder = Breeder.objects.create(
        user = application.user,
        name = application.name,
        country_code = application.country_code,
        city = application.city,
        phone = application.phone,
        description = application.description,
    )
    application.user.role = User.Role.BREEDER
    application.user.save(update_fields=["role"])

    application.status = BreederApplication.Status.APPROVED
    application.reviewed_at = timezone.now()
    application.reviewed_by = admin_user
    application.save()
    return breeder

@transaction.atomic
def reject_application(application, admin_user, comment = ""):
    if application.status != BreederApplication.Status.PENDING:
        raise ConflictError("Application already processed")

    application.status = BreederApplication.Status.REJECTED
    application.reviewed_at = timezone.now()
    application.reviewed_by = admin_user
    application.admin_comment = comment
    application.save()
