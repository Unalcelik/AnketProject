from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PollCreateForm
from .models import Poll

POLLS_PER_PAGE = 10


def home(request):
    polls_qs = (
        Poll.objects.select_related("author")
        .prefetch_related("options")
        .order_by("-created_at", "-id")
    )
    paginator = Paginator(polls_qs, POLLS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("sayfa"))
    return render(request, "polls/home.html", {"page_obj": page_obj})


def poll_detail(request, poll_id: int):
    poll = get_object_or_404(
        Poll.objects.select_related("author").prefetch_related("options"),
        pk=poll_id,
    )
    return render(request, "polls/poll_detail.html", {"poll": poll})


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
    polls_qs = (
        Poll.objects.filter(author=request.user)
        .select_related("author")
        .prefetch_related("options")
        .order_by("-created_at", "-id")
    )
    paginator = Paginator(polls_qs, POLLS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("sayfa"))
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
