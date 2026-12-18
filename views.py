from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import LeaveRequestForm, LeaveReviewForm
from .models import LeaveBalance, LeaveRequest


def is_manager_or_admin(user):
    if user.is_superuser:
        return True
    profile = getattr(user, "profile", None)
    return profile is not None and profile.role in ("manager", "admin")


@login_required
def dashboard(request):
    current_year = timezone.now().year
    balances = LeaveBalance.objects.filter(employee=request.user, year=current_year).select_related("leave_type")
    recent_requests = LeaveRequest.objects.filter(employee=request.user)[:5]

    pending_team_count = 0
    if is_manager_or_admin(request.user):
        pending_team_count = LeaveRequest.objects.filter(
            employee__profile__manager=request.user,
            status=LeaveRequest.STATUS_PENDING,
        ).count()

    return render(
        request,
        "leaves/dashboard.html",
        {
            "balances": balances,
            "recent_requests": recent_requests,
            "is_manager": is_manager_or_admin(request.user),
            "pending_team_count": pending_team_count,
        },
    )


@login_required
def apply_leave(request):
    if request.method == "POST":
        form = LeaveRequestForm(request.POST, user=request.user)
        if form.is_valid():
            leave_req = form.save(commit=False)
            leave_req.employee = request.user
            leave_req.status = LeaveRequest.STATUS_PENDING
            leave_req.save()
            messages.success(request, "Leave request submitted successfully.")
            return redirect("leave_history")
    else:
        form = LeaveRequestForm(user=request.user)

    return render(request, "leaves/apply_leave.html", {"form": form})


@login_required
def leave_history(request):
    requests_qs = LeaveRequest.objects.filter(employee=request.user).select_related("leave_type", "reviewed_by")
    return render(request, "leaves/leave_history.html", {"requests": requests_qs})


@login_required
def team_requests(request):
    if not is_manager_or_admin(request.user):
        messages.error(request, "You do not have permission to view team requests.")
        return redirect("dashboard")

    if request.user.is_superuser:
        team_qs = LeaveRequest.objects.all().select_related("employee", "leave_type")
    else:
        team_qs = LeaveRequest.objects.filter(
            employee__profile__manager=request.user
        ).select_related("employee", "leave_type")

    return render(request, "leaves/team_requests.html", {"requests": team_qs})


@login_required
def review_leave(request, pk):
    if not is_manager_or_admin(request.user):
        messages.error(request, "You do not have permission to review requests.")
        return redirect("dashboard")

    leave_req = get_object_or_404(LeaveRequest, pk=pk)

    # Ensure managers can only review their own team members
    if not request.user.is_superuser:
        emp_profile = getattr(leave_req.employee, "profile", None)
        if not emp_profile or emp_profile.manager != request.user:
            messages.error(request, "You can only review requests from your own team.")
            return redirect("team_requests")

    if request.method == "POST":
        form = LeaveReviewForm(request.POST)
        if form.is_valid():
            decision = form.cleaned_data["decision"]
            comment = form.cleaned_data["manager_comment"]

            if leave_req.status != LeaveRequest.STATUS_PENDING:
                messages.warning(request, "This request has already been reviewed.")
                return redirect("team_requests")

            if decision == "approve":
                balance = LeaveBalance.objects.filter(
                    employee=leave_req.employee,
                    leave_type=leave_req.leave_type,
                    year=leave_req.start_date.year,
                ).first()
                if not balance or balance.remaining_days < leave_req.total_days:
                    messages.error(request, "Employee no longer has enough leave balance to approve this request.")
                    return redirect("team_requests")

                balance.used_days += leave_req.total_days
                balance.save()
                leave_req.status = LeaveRequest.STATUS_APPROVED
                messages.success(request, f"Approved leave request for {leave_req.employee.username}.")
            else:
                leave_req.status = LeaveRequest.STATUS_REJECTED
                messages.info(request, f"Rejected leave request for {leave_req.employee.username}.")

            leave_req.manager_comment = comment
            leave_req.reviewed_by = request.user
            leave_req.save()
            return redirect("team_requests")
    else:
        form = LeaveReviewForm()

    return render(request, "leaves/review_leave.html", {"leave_req": leave_req, "form": form})