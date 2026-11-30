"""Resolve the learner for this device, including work saved by older versions."""

from django.contrib.auth.hashers import make_password

from .models import Learner


LOCAL_EMAIL = "workspace@stack-atlas.invalid"
SESSION_PROFILE = "local_learner_id"


def resolve_learner(request):
    selected = request.session.get(SESSION_PROFILE)
    if selected is not None:
        learner = Learner.objects.filter(pk=selected).first()
        if learner is not None:
            return learner
    if request.user.is_authenticated:
        return request.user
    learner = Learner.objects.order_by("-last_login", "pk").first()
    if learner is not None:
        return learner
    # The unique email also protects simultaneous first opens in different tabs.
    learner, _ = Learner.objects.get_or_create(
        email=LOCAL_EMAIL, defaults={"password": make_password(None)},
    )
    return learner


def available_profiles():
    return [
        {"id": pk, "label": "Local learner" if email == LOCAL_EMAIL else email}
        for pk, email in Learner.objects.order_by("pk").values_list("pk", "email")
    ]
