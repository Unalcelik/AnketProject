import uuid

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Prefetch, Q
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import PollCreateForm
from .models import Option, Poll, Vote

POLLS_PER_PAGE = 10
VOTER_TOKEN_COOKIE = "voter_token"
VOTER_TOKEN_SALT = "polls.voter_token"
VOTER_TOKEN_MAX_AGE = 365 * 24 * 60 * 60


def _calculate_percent(votes: int, total: int) -> int:
    if total == 0:
        return 0
    return round(votes * 100 / total)


def _get_voter_token(request) -> uuid.UUID | None:
    try:
        raw = request.get_signed_cookie(
            VOTER_TOKEN_COOKIE,
            default=None,
            salt=VOTER_TOKEN_SALT,
        )
    except signing.BadSignature:
        return None
    if not raw:
        return None
    try:
        return uuid.UUID(raw)
    except (ValueError, TypeError):
        return None


def _set_voter_token_cookie(response, token: uuid.UUID) -> None:
    response.set_signed_cookie(
        VOTER_TOKEN_COOKIE,
        str(token),
        salt=VOTER_TOKEN_SALT,
        max_age=VOTER_TOKEN_MAX_AGE,
        httponly=True,
        samesite="Lax",
        secure=not settings.DEBUG,
    )


def _wants_json(request) -> bool:
    accept = request.headers.get("Accept", "")
    return "application/json" in accept


def _annotated_polls_queryset():
    options_prefetch = Prefetch(
        "options",
        queryset=Option.objects.annotate(vote_count=Count("votes")).order_by("position"),
    )
    return (
        Poll.objects.select_related("author")
        .prefetch_related(options_prefetch)
        .order_by("-created_at", "-id")
    )


def _attach_vote_state(request, polls) -> None:
    poll_list = list(polls)
    if not poll_list:
        return

    voter_token = _get_voter_token(request)
    vote_filter = Q()
    if request.user.is_authenticated:
        vote_filter |= Q(user=request.user)
    if voter_token is not None:
        vote_filter |= Q(voter_token=voter_token)

    voted_map: dict[int, int] = {}
    if vote_filter:
        poll_ids = [poll.pk for poll in poll_list]
        voted_map = dict(
            Vote.objects.filter(poll_id__in=poll_ids)
            .filter(vote_filter)
            .values_list("poll_id", "option_id")
        )

    for poll in poll_list:
        options = list(poll.options.all())
        total = sum(opt.vote_count for opt in options)
        selected_id = voted_map.get(poll.pk)

        poll.total_votes = total
        poll.selected_option_id = selected_id
        poll.has_voted = selected_id is not None

        for opt in options:
            opt.percent = _calculate_percent(opt.vote_count, total)
            opt.is_selected = opt.pk == selected_id


def _build_poll_results(
    poll: Poll,
    selected_option_id: int | None,
    already_voted: bool,
) -> dict:
    options = list(
        Option.objects.filter(poll=poll)
        .annotate(vote_count=Count("votes"))
        .order_by("position")
    )
    total = sum(opt.vote_count for opt in options)
    return {
        "total": total,
        "selected": selected_option_id,
        "already_voted": already_voted,
        "options": [
            {
                "id": opt.pk,
                "votes": opt.vote_count,
                "percent": _calculate_percent(opt.vote_count, total),
            }
            for opt in options
        ],
    }


def home(request):
    polls_qs = _annotated_polls_queryset()
    paginator = Paginator(polls_qs, POLLS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("sayfa"))
    _attach_vote_state(request, page_obj.object_list)
    return render(request, "polls/home.html", {"page_obj": page_obj})


def poll_detail(request, poll_id: int):
    poll = get_object_or_404(_annotated_polls_queryset(), pk=poll_id)
    _attach_vote_state(request, [poll])
    return render(request, "polls/poll_detail.html", {"poll": poll})


@require_POST
def poll_vote(request, poll_id: int):
    poll = get_object_or_404(Poll, pk=poll_id)
    wants_json = _wants_json(request)

    raw_option_id = request.POST.get("option_id")
    try:
        option_id = int(raw_option_id)
    except (TypeError, ValueError):
        if wants_json:
            return JsonResponse({"error": "Geçersiz seçenek."}, status=400)
        return HttpResponseBadRequest("Geçersiz seçenek.")

    option = Option.objects.filter(pk=option_id, poll=poll).first()
    if option is None:
        if wants_json:
            return JsonResponse({"error": "Geçersiz seçenek."}, status=400)
        return HttpResponseBadRequest("Geçersiz seçenek.")

    voter_token = _get_voter_token(request)
    should_set_cookie = voter_token is None
    if voter_token is None:
        voter_token = uuid.uuid4()

    existing_filter = Q(voter_token=voter_token)
    if request.user.is_authenticated:
        existing_filter |= Q(user=request.user)

    with transaction.atomic():
        existing_vote = Vote.objects.filter(poll=poll).filter(existing_filter).first()
        if existing_vote is not None:
            already_voted = True
            selected_option_id = existing_vote.option_id
        else:
            try:
                with transaction.atomic():
                    Vote.objects.create(
                        poll=poll,
                        option=option,
                        user=request.user if request.user.is_authenticated else None,
                        voter_token=voter_token,
                    )
                already_voted = False
                selected_option_id = option.pk
            except IntegrityError:
                existing_vote = (
                    Vote.objects.filter(poll=poll).filter(existing_filter).first()
                )
                already_voted = True
                selected_option_id = (
                    existing_vote.option_id if existing_vote is not None else option.pk
                )

    if wants_json:
        payload = _build_poll_results(
            poll=poll,
            selected_option_id=selected_option_id,
            already_voted=already_voted,
        )
        response = JsonResponse(payload, status=200)
    else:
        next_url = request.POST.get("next", "")
        if next_url and url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            response = redirect(next_url)
        else:
            response = redirect("polls:detail", poll_id=poll.pk)

    if should_set_cookie:
        _set_voter_token_cookie(response, voter_token)

    return response


@login_required
def poll_create(request):
    if request.method == "POST":
        form = PollCreateForm(request.POST)
        if form.is_valid():
            poll = form.save(author=request.user)
            return redirect("polls:detail", poll_id=poll.pk)
    else:
        form = PollCreateForm()

    return render(request, "polls/poll_form.html", {"form": form})


@login_required
def my_polls(request):
    polls_qs = _annotated_polls_queryset().filter(author=request.user)
    paginator = Paginator(polls_qs, POLLS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("sayfa"))
    _attach_vote_state(request, page_obj.object_list)
    return render(request, "polls/my_polls.html", {"page_obj": page_obj})


@login_required
def poll_delete(request, poll_id: int):
    poll = get_object_or_404(
        Poll.objects.select_related("author").prefetch_related("options"),
        pk=poll_id,
    )
    if poll.author_id != request.user.id:
        return HttpResponseForbidden("Bu anketi silme yetkiniz yok.")

    if request.method == "POST":
        poll.delete()
        return redirect("polls:my_polls")

    return render(request, "polls/poll_confirm_delete.html", {"poll": poll})
