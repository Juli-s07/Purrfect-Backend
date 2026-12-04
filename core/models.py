from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django_countries.fields import CountryField

User = get_user_model()


class Breeder(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="breeder"
    )
    name = models.CharField(max_length=150)
    country_code = CountryField(
        blank_label="Choose the country", verbose_name="country"
    )
    city = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Breed(models.Model):
    name = models.CharField(max_length=150, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Cat(models.Model):
    class Sex(models.TextChoices):
        MALE = "male"
        FEMALE = "female"

    class Status(models.TextChoices):
        AVAILABLE = "available"
        RESERVED = "reserved"
        SOLD = "sold"
        NOT_FOR_SALE = "not_for_sale"

    name = models.CharField(max_length=100)
    sex = models.CharField(max_length=10, choices=Sex.choices)
    breed = models.ForeignKey(Breed, on_delete=models.PROTECT, related_name="cats")
    breeder = models.ForeignKey(Breeder, on_delete=models.PROTECT, related_name="cats")
    birth_date = models.DateField()
    price = models.PositiveIntegerField(blank=True, null=True)
    description = models.TextField(blank=True)
    photo_url = models.URLField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.AVAILABLE
    )
    mother = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="children_as_mother",
        limit_choices_to={"sex": "female"},
    )
    father = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="children_as_father",
        limit_choices_to={"sex": "male"},
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def clean(self):
        if self.pk and self.pk in (self.mother_id, self.father_id):
            raise ValidationError("Cat can't be its own parent.")

        if self.mother:
            if self.mother.sex != self.Sex.FEMALE:
                raise ValidationError({"mother": "Mother must be female."})
            if self.birth_date and self.mother.birth_date >= self.birth_date:
                raise ValidationError({"mother": "Mother must be born before the cat."})

        if self.father:
            if self.father.sex != self.Sex.MALE:
                raise ValidationError({"father": "Father must be male."})
            if self.birth_date and self.father.birth_date >= self.birth_date:
                raise ValidationError({"father": "Father must be born before the cat."})

        if self.status != self.Status.NOT_FOR_SALE and self.price is None:
            raise ValidationError(
                {"price": "Price is required for cats that are for sale."}
            )


class BreederApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        APPROVED = "approved"
        REJECTED = "rejected"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="breeder_applications",
    )
    name = models.CharField(max_length=150)
    country_code = CountryField(
        blank_label="Choose the country", verbose_name="country"
    )
    city = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    admin_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_breeder_applications",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=models.Q(status="pending"),
                name="unique_pending_application_per_user",
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.status})"


def reset_breeder_user(user_id):
    User.objects.filter(pk=user_id, role=User.Role.BREEDER).update(role=User.Role.USER)
    BreederApplication.objects.filter(
        user_id=user_id, status=BreederApplication.Status.APPROVED
    ).delete()


class Favourite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favourites"
    )
    cat = models.ForeignKey(Cat, on_delete=models.CASCADE, related_name="favourited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "cat"], name="unique_favourite_per_user"
            )
        ]

    def __str__(self):
        return f"{self.user} likes {self.cat}"
