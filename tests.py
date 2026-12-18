from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import EmployeeProfile
from leaves.forms import LeaveRequestForm
from leaves.models import LeaveBalance, LeaveRequest, LeaveType


class LeaveManagementTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.current_year = self.today.year

        # Users & Roles
        self.manager = User.objects.create_user(username="manager1", password="password123")
        EmployeeProfile.objects.create(user=self.manager, role="manager", department="IT")

        self.employee = User.objects.create_user(username="emp1", password="password123")
        EmployeeProfile.objects.create(
            user=self.employee,
            role="employee",
            department="IT",
            manager=self.manager,
        )

        # Leave Type & Balance
        self.casual = LeaveType.objects.create(name="Casual Leave", default_days_per_year=12)
        self.balance = LeaveBalance.objects.create(
            employee=self.employee,
            leave_type=self.casual,
            year=self.current_year,
            allocated_days=5,
            used_days=0,
        )

    def test_invalid_date_range_blocked(self):
        form = LeaveRequestForm(
            data={
                "leave_type": self.casual.id,
                "start_date": self.today + timedelta(days=5),
                "end_date": self.today + timedelta(days=2),  # Earlier than start date
                "reason": "Trip",
            },
            user=self.employee,
        )
        self.assertFalse(form.is_valid())

    def test_past_date_blocked(self):
        form = LeaveRequestForm(
            data={
                "leave_type": self.casual.id,
                "start_date": self.today - timedelta(days=2),
                "end_date": self.today - timedelta(days=1),
                "reason": "Past leave",
            },
            user=self.employee,
        )
        self.assertFalse(form.is_valid())

    def test_insufficient_balance_blocked(self):
        form = LeaveRequestForm(
            data={
                "leave_type": self.casual.id,
                "start_date": self.today + timedelta(days=1),
                "end_date": self.today + timedelta(days=10),  # 10 days > 5 allocated
                "reason": "Long vacation",
            },
            user=self.employee,
        )
        self.assertFalse(form.is_valid())

    def test_overlapping_leave_blocked(self):
        LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.casual,
            start_date=self.today + timedelta(days=2),
            end_date=self.today + timedelta(days=4),
            reason="Already booked",
            status=LeaveRequest.STATUS_PENDING,
        )
        form = LeaveRequestForm(
            data={
                "leave_type": self.casual.id,
                "start_date": self.today + timedelta(days=3),
                "end_date": self.today + timedelta(days=5),
                "reason": "Overlapping request",
            },
            user=self.employee,
        )
        self.assertFalse(form.is_valid())

    def test_manager_approval_deducts_balance(self):
        leave_req = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.casual,
            start_date=self.today + timedelta(days=1),
            end_date=self.today + timedelta(days=3),  # 3 days
            reason="Family function",
            status=LeaveRequest.STATUS_PENDING,
        )
        self.client.login(username="manager1", password="password123")
        response = self.client.post(
            reverse("review_leave", args=[leave_req.pk]),
            {"decision": "approve", "manager_comment": "Approved, enjoy!"},
        )
        self.assertRedirects(response, reverse("team_requests"))

        leave_req.refresh_from_db()
        self.balance.refresh_from_db()
        self.assertEqual(leave_req.status, LeaveRequest.STATUS_APPROVED)
        self.assertEqual(leave_req.manager_comment, "Approved, enjoy!")
        self.assertEqual(self.balance.used_days, 3)
        self.assertEqual(self.balance.remaining_days, 2)