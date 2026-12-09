from django.urls import path
from budgets.views import (
    ExpenseDetailView,
    ExpenseListCreateView,
    FxRateSnapshotView,
    TripBudgetDetailView,
)

urlpatterns = [
    path(
        "trips/<uuid:trip_id>/budget/",
        TripBudgetDetailView.as_view(),
        name="trip-budget-detail",
    ),
    path(
        "trips/<uuid:trip_id>/expenses/",
        ExpenseListCreateView.as_view(),
        name="trip-expense-list-create",
    ),
    path(
        "trips/<uuid:trip_id>/expenses/<uuid:expense_id>/",
        ExpenseDetailView.as_view(),
        name="trip-expense-detail",
    ),
    path(
        "fx/rates/",
        FxRateSnapshotView.as_view(),
        name="fx-rate-snapshot",
    ),
]