from django import forms
from django.utils import timezone
from .models import LeaveBalance, LeaveRequest


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ["leave_type", "start_date", "end_date", "reason"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "leave_type": forms.Select(attrs={"class": "form-control"}),
            "reason": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")
        leave_type = cleaned_data.get("leave_type")

        if not (start_date and end_date and leave_type):
            return cleaned_data

        # 1. Prevent end date before start date
        if end_date < start_date:
            raise forms.ValidationError("End date cannot be earlier than start date.")

        # 2. Prevent past dates
        if start_date < timezone.localdate():
            raise forms.ValidationError("Start date cannot be in the past.")

        days_requested = (end_date - start_date).days + 1

        # 3. Prevent overlapping Pending or Approved requests
        overlapping = LeaveRequest.objects.filter(
            employee=self.user,
            status__in=[LeaveRequest.STATUS_PENDING, LeaveRequest.STATUS_APPROVED],
            start_date__lte=end_date,
            end_date__gte=start_date,
        )
        if overlapping.exists():
            raise forms.ValidationError(
                "You already have a Pending or Approved leave request overlapping these dates."
            )

        # 4. Check leave balance for the request year
        balance = LeaveBalance.objects.filter(
            employee=self.user,
            leave_type=leave_type,
            year=start_date.year,
        ).first()
        if not balance:
            raise forms.ValidationError(
                f"No leave balance found for {leave_type.name} in {start_date.year}. Ask Admin to allocate it."
            )
        if days_requested > balance.remaining_days:
            raise forms.ValidationError(
                f"Insufficient balance. You requested {days_requested} day(s), "
                f"but only have {balance.remaining_days} remaining for {leave_type.name}."
            )

        return cleaned_data


class LeaveReviewForm(forms.Form):
    DECISION_CHOICES = [
        ("approve", "Approve"),
        ("reject", "Reject"),
    ]
    decision = forms.ChoiceField(choices=DECISION_CHOICES, widget=forms.RadioSelect)
    manager_comment = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Optional comment"}),
    )