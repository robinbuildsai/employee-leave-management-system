# Employee Leave Management System

A beginner-friendly, role-based web application built with **Python**, **Django**, **Django Templates**, **built-in authentication**, and **SQLite**. It streamlines how employees apply for time off, managers review team requests, and admins manage users and leave balances.

## Features

- **Role-Based Access:** Separate workflows for **Employees**, **Managers**, and **Admins**.
- **Leave Balance Tracking:** Shows remaining days per leave type for the current year.
- **Validation Rules:** Automatically blocks:
  - End date earlier than start date
  - Past start dates
  - Overlapping Pending or Approved requests
  - Requests exceeding the employee's remaining leave balance
- **Status & History:** Color-coded badges (`Pending`, `Approved`, `Rejected`) with manager comments.
- **Manager Approval Queue:** Managers only see requests from their assigned team members and can approve/reject with an optional comment. Approving automatically deducts days from the employee's balance.
- **Admin Panel:** Built on Django Admin to manage users, roles, team assignments, leave types, and leave balances.

## Tech Stack

- Python 3
- Django
- SQLite
- Bootstrap 5 (via CDN)

## Project Structure

- `accounts/` — `EmployeeProfile` model (role, department, manager assignment)
- `leaves/` — `LeaveType`, `LeaveBalance`, `LeaveRequest` models, forms, views, URLs, and unit tests
- `leave_system/` — Project settings, root URLs, and WSGI configuration
- `templates/` — HTML templates for login, dashboard, leave application, history, and manager review

## How to Run Locally

1. Clone the repository and enter the folder:
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/employee-leave-management-system.git
   cd employee-leave-management-system
