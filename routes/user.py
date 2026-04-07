from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from werkzeug.utils import secure_filename
from flask_login import login_required, current_user
from models import PainReport, Exercise, DietPlan, Workout, WorkoutCompletion
from datetime import datetime, timedelta
from extensions import db
import os
from sqlalchemy import and_

user_bp = Blueprint('user', __name__, template_folder='templates/user')


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


def get_today_workout(user):
    today = datetime.utcnow().date()
    workout = Workout.query.filter_by(user_id=user.id, date=today).first()
    return workout


@user_bp.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    today = datetime.today().date()
    yesterday = today - timedelta(days=1)
    week_dates = [today + timedelta(days=i) for i in range(7)]

    painful_body_parts = []
    pain_reports = PainReport.query.filter_by(user_id=current_user.id).filter(
        PainReport.report_date >= datetime.utcnow() - timedelta(days=30)
    ).order_by(PainReport.report_date.desc()).all()
    for report in pain_reports:
        normalized_part = report.body_part.lower().strip()
        if normalized_part not in painful_body_parts:
            painful_body_parts.append(normalized_part)

    user_goal = current_user.goal.replace('_', ' ').title()
    weekly_workouts = Workout.query.filter_by(user_id=current_user.id).filter(Workout.date.in_(week_dates)).all()
    today_workout = None

    for current_date in week_dates:
        workout = next((w for w in weekly_workouts if w.date == current_date), None)
        if not workout:
            exercises = Exercise.query.filter(
                and_(
                    Exercise.category == user_goal,
                    *[~Exercise.body_part.ilike(f'%{part}%') for part in painful_body_parts]
                ) if painful_body_parts else Exercise.category == user_goal
            ).limit(3).all()
            if exercises:
                workout = Workout(user_id=current_user.id, date=current_date)
                workout.exercises = list(set(exercises))
                db.session.add(workout)
                weekly_workouts.append(workout)
        if current_date == today:
            today_workout = workout

    for workout in weekly_workouts:
        if workout.exercises:
            valid_exercises = [
                ex for ex in workout.exercises
                if not any(part in ex.body_part.lower() for part in painful_body_parts)
            ]
            if len(valid_exercises) != len(workout.exercises):
                needed = 3 - len(valid_exercises)
                if needed > 0:
                    existing_exercise_ids = [ex.id for ex in workout.exercises]
                    if painful_body_parts:
                        new_exercises = Exercise.query.filter(
                            and_(
                                Exercise.category == user_goal,
                                *[~Exercise.body_part.ilike(f'%{part}%') for part in painful_body_parts],
                                ~Exercise.id.in_(existing_exercise_ids)
                            )
                        ).limit(needed).all()
                    else:
                        new_exercises = Exercise.query.filter(
                            Exercise.category == user_goal,
                            ~Exercise.id.in_(existing_exercise_ids)
                        ).limit(needed).all()
                    workout.exercises = list(set(valid_exercises + new_exercises))
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating workouts: {str(e)}", "error")
            current_app.logger.error(f"Database error: {str(e)}")

    if today_workout and len(today_workout.exercises) > 2:
        extra_exercises = today_workout.exercises[2:]
        today_workout.exercises = today_workout.exercises[:2]
        for i, exercise in enumerate(extra_exercises, 1):
            future_date = today + timedelta(days=i)
            if future_date in week_dates:
                existing_workout = next((w for w in weekly_workouts if w.date == future_date), None)
                if not existing_workout:
                    new_workout = Workout(user_id=current_user.id, date=future_date)
                    db.session.add(new_workout)
                    weekly_workouts.append(new_workout)
                else:
                    new_workout = existing_workout
                if exercise.id not in [ex.id for ex in new_workout.exercises]:
                    new_workout.exercises.append(exercise)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f"Error distributing workouts: {str(e)}", "error")
            current_app.logger.error(f"Database error: {str(e)}")

    show_completion_prompt = False
    yesterday_workout = Workout.query.filter_by(user_id=current_user.id, date=yesterday).first()
    if yesterday_workout:
        existing_completion = WorkoutCompletion.query.filter_by(
            user_id=current_user.id, workout_id=yesterday_workout.id, completion_date=yesterday
        ).first()
        if not existing_completion:
            time_diff = datetime.now() - datetime.combine(yesterday, datetime.min.time())
            if time_diff > timedelta(hours=24):
                show_completion_prompt = True

    if request.method == 'POST':
        completion_percentage = int(request.form.get('completion_percentage', 0))
        if yesterday_workout and 0 <= completion_percentage <= 100:
            completion = WorkoutCompletion(
                user_id=current_user.id,
                workout_id=yesterday_workout.id,
                completion_percentage=completion_percentage,
                completion_date=yesterday
            )
            db.session.add(completion)
            try:
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                flash(f"Error saving completion: {str(e)}", "error")
        return redirect(url_for('user.dashboard'))

    week_range = f"{week_dates[0].strftime('%b %d')} - {week_dates[-1].strftime('%b %d')}"
    return render_template(
        'user/dashboard.html',
        today_workout=today_workout,
        weekly_workouts=weekly_workouts,
        today_date=today.strftime('%b %d, %Y'),
        week_dates=week_dates,
        week_range=week_range,
        today_date_obj=today,
        show_completion_prompt=show_completion_prompt,
        painful_body_parts=painful_body_parts
    )


@user_bp.route('/add_test_workout', methods=['GET'])
@login_required
def add_test_workout():
    today = datetime.utcnow().date()
    workout = Workout.query.filter_by(user_id=current_user.id, date=today).first()
    if not workout:
        workout = Workout(user_id=current_user.id, date=today)
        exercises = Exercise.query.limit(3).all()
        workout.exercises = exercises
        db.session.add(workout)
        db.session.commit()
        flash("Test workout added for today!", "success")
    else:
        flash("Workout already exists for today!", "info")
    return redirect(url_for('user.dashboard'))


@user_bp.route('/pain_reports', methods=['GET', 'POST'])
@login_required
def pain_reports():
    if request.method == 'POST':
        try:
            pain_level = int(request.form.get('pain_level', 0))
            new_pain = PainReport(
                user_id=current_user.id,
                body_part=request.form.get('pain_area'),
                pain_level=pain_level,
                report_date=datetime.utcnow()
            )
            db.session.add(new_pain)
            db.session.commit()
            flash(f"Pain reported: {new_pain.body_part} (Level: {new_pain.pain_level}/10)", 'success')
        except Exception as e:
            db.session.rollback()
            flash(f"Error reporting pain: {str(e)}", 'error')
        return redirect(url_for('user.dashboard'))

    pains = PainReport.query.filter_by(user_id=current_user.id).order_by(PainReport.report_date.desc()).all()
    return render_template('user/pain_reports.html', pains=pains, current_user=current_user)


@user_bp.route('/exercises')
@login_required
def exercises():
    user_goal = current_user.goal.replace('_', ' ').title()
    painful_body_parts = []
    pain_reports = PainReport.query.filter_by(user_id=current_user.id).filter(
        PainReport.report_date >= datetime.utcnow() - timedelta(days=30)
    ).order_by(PainReport.report_date.desc()).all()
    for report in pain_reports:
        normalized_part = report.body_part.lower().strip()
        if normalized_part not in painful_body_parts:
            painful_body_parts.append(normalized_part)

    if painful_body_parts:
        exercises_list = Exercise.query.filter(
            and_(
                Exercise.category == user_goal,
                *[~Exercise.body_part.ilike(f'%{part}%') for part in painful_body_parts]
            )
        ).limit(3).all()
    else:
        exercises_list = Exercise.query.filter(
            Exercise.category == user_goal
        ).limit(3).all()
    return render_template(
        'user/exercises.html',
        exercises=exercises_list,
        current_user=current_user,
        painful_body_parts=painful_body_parts
    )


@user_bp.route('/diet')
@login_required
def diet():
    user_goal = current_user.goal.replace('_', ' ').title()
    diets = DietPlan.query.filter_by(category=user_goal).all()
    return render_template('user/diet.html', diets=diets, current_user=current_user)


@user_bp.route('/progress')
@login_required
def progress():
    return render_template('user/progress.html', current_user=current_user)


@user_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_user.height = request.form.get('height')
        current_user.weight = request.form.get('weight')
        current_user.goal = request.form.get('goal')
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('user.profile'))
    return render_template('user/profile.html', current_user=current_user)


@user_bp.route('/upload_pic', methods=['POST'])
@login_required
def upload_pic():
    if 'profile_pic' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('user.profile'))

    file = request.files['profile_pic']
    if file.filename == '':
        flash('Please select a valid image file', 'error')
        return redirect(url_for('user.profile'))

    if file.content_length and file.content_length > current_app.config['MAX_CONTENT_LENGTH']:
        flash('File size exceeds 8MB limit', 'error')
        return redirect(url_for('user.profile'))

    if file and allowed_file(file.filename):
        try:
            ext = file.filename.rsplit('.', 1)[1].lower()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = secure_filename(f"user_{current_user.id}_{timestamp}.{ext}")
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
            file.save(filepath)

            if current_user.profile_pic and current_user.profile_pic != current_app.config['DEFAULT_PROFILE_PIC']:
                old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], current_user.profile_pic)
                if os.path.exists(old_path):
                    os.remove(old_path)

            current_user.profile_pic = filename
            db.session.commit()
            flash('Profile picture updated successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error updating profile picture: {str(e)}")
            flash('Error updating profile picture. Please try again.', 'error')
    else:
        flash('Allowed file types: PNG, JPG, JPEG, GIF', 'error')

    return redirect(url_for('user.profile'))


@user_bp.route('/delete_pain/<int:pain_id>', methods=['POST'])
@login_required
def delete_pain(pain_id):
    try:
        pain = PainReport.query.filter_by(id=pain_id, user_id=current_user.id).first()
        if pain:
            db.session.delete(pain)
            db.session.commit()
            flash("Pain record deleted successfully!", "success")
        else:
            flash("Record not found or access denied", "error")
    except Exception:
        db.session.rollback()
        flash("Error deleting record", "error")
    return redirect(url_for('user.pain_reports'))
