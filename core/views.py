from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .ai_match import find_matches
from .application_review import approve_application, reject_application
from .cat_facts import get_random_cat_fact
from .content import CONTACTS, FOR_BREEDERS, FOR_BUYERS, HOME
from .exceptions import ConflictError
from .models import (
    Breed,
    Breeder,
    BreederApplication,
    Cat,
    Favourite,
    reset_breeder_user,
)
from .pedigree import build_family_tree
from .permissions import (
    IsAdminOrReadOnly,
    IsBreeder,
    IsBreederOrAdminOrReadOnly,
    IsOwnerBreederOrAdminOrReadOnly,
)
from .serializers import (
    AiMatchQuerySerializer,
    BreederApplicationSerializer,
    BreederSerializer,
    BreederShortSerializer,
    BreedSerializer,
    CatQuerySerializer,
    CatSerializer,
    CatShortSerializer,
    get_favourite_ids,
)

User = get_user_model()


def is_duplicate(errors, field):
    return any(error.code == "unique" for error in errors.get(field, []))


def pedigree_node(cat, depth, ancestors=frozenset()):
    if cat is None or depth <= 0 or cat.pk in ancestors:
        return None
    ancestors = ancestors | {cat.pk}
    return {
        "id": cat.pk,
        "name": cat.name,
        "sex": cat.sex,
        "breed": cat.breed.name,
        "photo_url": cat.photo_url,
        "status": cat.status,
        "mother": pedigree_node(cat.mother, depth - 1, ancestors),
        "father": pedigree_node(cat.father, depth - 1, ancestors),
    }


class HomeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(HOME)


class Buyers(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(FOR_BUYERS)


class Breeders(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(FOR_BREEDERS)


class Contacts(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(CONTACTS)


class CatFactView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"fact": get_random_cat_fact()})


class CatListView(APIView):
    permission_classes = [IsBreederOrAdminOrReadOnly]

    def get(self, request):
        query = CatQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        p = query.validated_data

        cats = Cat.objects.all()

        if "search" in p:
            cats = cats.filter(name__icontains=p["search"])
        if "breed_id" in p:
            cats = cats.filter(breed_id=p["breed_id"])
        if "breeder_id" in p:
            cats = cats.filter(breeder_id=p["breeder_id"])
        if "country_code" in p:
            cats = cats.filter(breeder__country_code=p["country_code"].upper())
        if "min_price" in p:
            cats = cats.filter(price__gte=p["min_price"])
        if "max_price" in p:
            cats = cats.filter(price__lte=p["max_price"])
        if "status" in p:
            cats = cats.filter(status=p["status"])
        else:
            cats = cats.exclude(status__in=[Cat.Status.SOLD, Cat.Status.NOT_FOR_SALE])

        sort_fields = {"price": "price", "created_at": "created_at"}
        field = sort_fields[p["sort_by"]]
        descending = p["order"] == "desc"
        cats = cats.order_by(f"-{field}" if descending else field, "id")

        total = cats.count()
        offset = (p["page"] - 1) * p["limit"]
        page_items = cats[offset : offset + p["limit"]]

        return Response(
            {
                "items": CatShortSerializer(
                    page_items,
                    many=True,
                    context={"favourite_ids": get_favourite_ids(request)},
                ).data,
                "page": p["page"],
                "limit": p["limit"],
                "total": total,
            }
        )

    def post(self, request):
        data = request.data.copy()
        if not request.user.is_staff:
            data["breeder_id"] = request.user.breeder.id
        serializer = CatSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CatDetailView(APIView):
    permission_classes = [IsBreederOrAdminOrReadOnly]

    def get(self, request, pk):
        cat = get_object_or_404(Cat, pk=pk)
        serializer = CatSerializer(
            cat, context={"favourite_ids": get_favourite_ids(request)}
        )
        return Response(serializer.data)

    def patch(self, request, pk):
        cat = get_object_or_404(Cat, pk=pk)
        self.check_object_permissions(request, cat)
        data = request.data.copy()
        if not request.user.is_staff:
            data.pop("breeder_id", None)
            data.pop("breeder", None)
        serializer = CatSerializer(cat, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        cat = serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        cat = get_object_or_404(Cat, pk=pk)
        self.check_object_permissions(request, cat)
        cat.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CatPedigreeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        cat = get_object_or_404(Cat, pk=pk)
        return Response(pedigree_node(cat, depth=3))


class BreederAlumniView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        get_object_or_404(Breeder, pk=pk)
        cats = Cat.objects.filter(breeder_id=pk, status=Cat.Status.SOLD)
        return Response(CatShortSerializer(cats, many=True).data)


class BreederPedigreeView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        breeder = get_object_or_404(Breeder, pk=pk)

        raw_max_depth = request.query_params.get("max_depth")
        max_depth = None
        if raw_max_depth is not None:
            try:
                max_depth = int(raw_max_depth)
            except ValueError:
                raise ValidationError({"max_depth": ["Must be an integer."]})
            if max_depth < 1 or max_depth > 50:
                raise ValidationError({"max_depth": ["Must be between 1 and 50."]})

        breeder_cats = Cat.objects.filter(breeder_id=pk).select_related(
            "breed", "mother__breed", "father__breed"
        )

        return Response(
            {
                "breeder": BreederShortSerializer(breeder).data,
                "families": build_family_tree(breeder_cats, max_depth=max_depth),
            }
        )


class BreederListView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        breeders = Breeder.objects.all()
        serializer = BreederShortSerializer(breeders, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = BreederSerializer(data=request.data)
        if not serializer.is_valid():
            if is_duplicate(serializer.errors, "email"):
                raise ConflictError("Breeder with this email already exists")
            raise ValidationError(serializer.errors)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class BreederDetailView(APIView):
    permission_classes = [IsOwnerBreederOrAdminOrReadOnly]

    def get(self, request, pk):
        breeder = get_object_or_404(Breeder, pk=pk)
        serializer = BreederSerializer(breeder)
        return Response(serializer.data)

    def patch(self, request, pk):
        breeder = get_object_or_404(Breeder, pk=pk)
        self.check_object_permissions(request, breeder)
        serializer = BreederSerializer(breeder, data=request.data, partial=True)
        if not serializer.is_valid():
            if is_duplicate(serializer.errors, "email"):
                raise ConflictError("Breeder with this email already exists")
            raise ValidationError(serializer.errors)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        breeder = get_object_or_404(Breeder, pk=pk)
        self.check_object_permissions(request, breeder)
        try:
            breeder.delete()
            reset_breeder_user(breeder.user_id)
        except ProtectedError:
            return Response(
                {
                    "detail": "Cannot delete breeder: there are cats attached to this breeder",
                },
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class BreedListView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        breeds = Breed.objects.all()
        serializer = BreedSerializer(breeds, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = BreedSerializer(data=request.data)
        if not serializer.is_valid():
            if is_duplicate(serializer.errors, "name"):
                raise ConflictError("Breed with this name already exists")
            raise ValidationError(serializer.errors)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class BreedDetailView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def patch(self, request, pk):
        breed = get_object_or_404(Breed, pk=pk)
        serializer = BreedSerializer(breed, data=request.data, partial=True)
        if not serializer.is_valid():
            if is_duplicate(serializer.errors, "name"):
                raise ConflictError("Breed with this name already exists")
            raise ValidationError(serializer.errors)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        breed = get_object_or_404(Breed, pk=pk)
        try:
            breed.delete()
        except ProtectedError:
            raise ConflictError(
                "Cannot delete breed: there are cats attached to this breed"
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class BreederApplicationCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role == User.Role.BREEDER:
            raise ConflictError("You are already a breeder")
        if request.user.breeder_applications.filter(status="pending").exists():
            raise ConflictError("You already have a pending application")

        serializer = BreederApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MyApplicationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        applications = request.user.breeder_applications.order_by("-created_at")
        serializer = BreederApplicationSerializer(applications, many=True)
        return Response(serializer.data)


class AdminPendingApplicationsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        applications = BreederApplication.objects.filter(status="pending")
        serializer = BreederApplicationSerializer(applications, many=True)
        return Response(serializer.data)


class AdminApplicationApproveView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        application = get_object_or_404(BreederApplication, pk=pk)
        breeder = approve_application(application, request.user)
        serializer = BreederSerializer(breeder)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class AdminApplicationRejectView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        application = get_object_or_404(BreederApplication, pk=pk)
        reject_application(
            application, request.user, request.data.get("admin_comment", "")
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyBreederInfoView(APIView):
    permission_classes = [IsBreeder]

    def get(self, request):
        serializer = BreederSerializer(request.user.breeder)
        return Response(serializer.data)

    def patch(self, request):
        serializer = BreederSerializer(
            request.user.breeder, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data)


class AiMatchView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "ai_match"

    def post(self, request):
        serializer = AiMatchQuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        matches = find_matches(**serializer.validated_data)

        return Response(
            {
                "count": len(matches),
                "matches": [
                    {
                        "cat": CatShortSerializer(match["cat"]).data,
                        "reasons": match["reasons"],
                    }
                    for match in matches
                ],
            }
        )


class CatFavouriteView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        cat = get_object_or_404(Cat, pk=pk)
        _, created = Favourite.objects.get_or_create(user=request.user, cat=cat)
        return Response(
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    def delete(self, request, pk):
        get_object_or_404(Cat, pk=pk)
        Favourite.objects.filter(user=request.user, cat_id=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class FavouriteListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        favourites = Favourite.objects.filter(user=request.user).select_related(
            "cat__breed"
        )
        cats = [f.cat for f in favourites]
        ids = {c.pk for c in cats}
        return Response(
            CatShortSerializer(cats, many=True, context={"favourite_ids": ids}).data
        )
