from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.models import Registration, RegistrationStatus
from app.services.registration_service import cancel_registration

student_bp = Blueprint("student", __name__)


@student_bp.route("/profile")
@login_required
def profile():
    registrations = current_user.registrations.order_by(Registration.created_at.desc()).all()
    return render_template("student/profile.html", registrations=registrations, active_status=RegistrationStatus.ACTIVE)


@student_bp.route("/my-registrations/<int:registration_id>/cancel", methods=["POST"])
@login_required
def cancel_my_registration(registration_id):
    reg = Registration.query.get_or_404(registration_id)
    try:
        cancel_registration(reg, user_id=current_user.id)
        flash("Запись отменена.", "success")
    except ValueError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("student.profile"))
