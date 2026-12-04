from django.contrib import admin, messages
from django.db import IntegrityError

from .application_review import approve_application, reject_application
from .exceptions import ConflictError
from .models import Breed, Breeder, BreederApplication, Cat, reset_breeder_user


@admin.register(Cat)
class CatAdmin(admin.ModelAdmin):
    list_display = ("name", "breed", "breeder", "mother", "father", "price", "status")
    list_filter = ("status", "breed")
    search_fields = ("name",)
    list_editable = ("status",)
    autocomplete_fields = ("mother", "father")
    fieldsets = (
        (None, {"fields": ("name", "sex", "breed", "breeder", "birth_date")}),
        ("Pedigree", {"fields": ("mother", "father")}),
        ("Sale", {"fields": ("price", "status", "photo_url", "description")}),
    )


@admin.register(Breeder)
class BreederAdmin(admin.ModelAdmin):
    def delete_model(self, request, obj):  # видалення одного запису
        user_id = obj.user_id
        super().delete_model(request, obj)
        reset_breeder_user(user_id)

    def delete_queryset(self, request, queryset):  # масове видалення
        user_ids = list(queryset.values_list("user_id", flat=True))
        super().delete_queryset(request, queryset)
        for uid in user_ids:
            reset_breeder_user(uid)


admin.site.register(Breed)


@admin.register(BreederApplication)
class BreederApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "user",
        "country_code",
        "city",
        "status",
        "created_at",
        "reviewed_by",
    )
    list_filter = ("status", "country_code")
    search_fields = ("name", "city", "phone", "user__username", "user__email")
    ordering = ("-created_at",)
    actions = ["approve_selected", "reject_selected"]

    readonly_fields = (
        "user",
        "name",
        "country_code",
        "city",
        "phone",
        "description",
        "status",
        "created_at",
        "reviewed_at",
        "reviewed_by",
    )
    fields = readonly_fields + ("admin_comment",)

    def has_add_permission(self, request):
        return False

    @admin.action(description="Approve selected applications")
    def approve_selected(self, request, queryset):
        approved = 0
        for application in queryset.filter(status=BreederApplication.Status.PENDING):
            try:
                approve_application(application, request.user)
                approved += 1
            except (ConflictError, IntegrityError) as exc:
                self.message_user(
                    request,
                    f"{application.name}: could not approve ({exc})",
                    messages.ERROR,
                )
        if approved:
            self.message_user(request, f"Approved: {approved}", messages.SUCCESS)

    @admin.action(description="Reject selected applications")
    def reject_selected(self, request, queryset):
        rejected = 0
        for application in queryset.filter(status=BreederApplication.Status.PENDING):
            try:
                reject_application(application, request.user, application.admin_comment)
                rejected += 1
            except ConflictError as exc:
                self.message_user(request, f"{application.name}: {exc}", messages.ERROR)
        if rejected:
            self.message_user(request, f"Rejected: {rejected}", messages.SUCCESS)
