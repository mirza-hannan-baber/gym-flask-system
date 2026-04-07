from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_required, current_user
from models import User, ActivityLog, db, Exercise, DietPlan
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta

import os

admin_bp = Blueprint('admin', __name__, template_folder='templates/admin')

@admin_bp.before_request
@login_required
def check_admin():
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('user.dashboard'))

@admin_bp.route('/dashboard')
def dashboard():
    # Calculate all stats in the route
    stats = {
        'total_users': User.query.count(),
        'new_users_week': User.query.filter(User.join_date >= datetime.utcnow() - timedelta(days=7)).count(),
        'exercise_count': Exercise.query.count(),
        'diet_count': DietPlan.query.count(),
        'recent_activities': ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(5).all()
    }
    return render_template('admin/dashboard.html', **stats)
# @admin_bp.route('/')
# def dashboard():
#     total_users = User.query.count()
#     recent_activities = []
#     return render_template('admin/dashboard.html',
#                          total_users=total_users,
#                          recent_activities=recent_activities)


@admin_bp.route('/activities')
def all_activities():
    activities = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).all()
    return render_template('admin/all_activities.html', activities=activities)

# New one
@admin_bp.route('/users')
def manage_users():
    search = request.args.get('search', '')
    role_filter = request.args.get('role', 'all')
    sort_by = request.args.get('sort', 'newest')
    
    # Base query
    query = User.query
    
    # Search filter
    if search:
        query = query.filter(
            (User.username.ilike(f'%{search}%')) | 
            (User.email.ilike(f'%{search}%'))
        )
    
    # Role filter
    if role_filter == 'admin':
        query = query.filter(User.is_admin == True)
    elif role_filter == 'user':
        query = query.filter(User.is_admin == False)
    
    # Sorting
    if sort_by == 'newest':
        query = query.order_by(User.join_date.desc())
    elif sort_by == 'oldest':
        query = query.order_by(User.join_date.asc())
    elif sort_by == 'name':
        query = query.order_by(User.username.asc())
    
    # Pagination (10 users per page)
    page = request.args.get('page', 1, type=int)
    users = query.paginate(page=page, per_page=10)
    
    non_admin_users = User.query.filter_by(is_admin=False).all()
    return render_template('admin/manage_users.html', users=users, non_admin_users=non_admin_users)

@admin_bp.route('/user/toggle-status/<int:user_id>', methods=['POST'])
@login_required
def toggle_status(user_id):
    if not current_user.is_admin:
        return jsonify({'success': False, 'message': 'Admin access required'})
    
    user = User.query.get_or_404(user_id)
    
    if user == current_user:
        return jsonify({'success': False, 'message': 'You cannot change your own status'})
    
    try:
        user.is_admin = not user.is_admin
        db.session.commit()
        
        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action=f"{'Promoted' if user.is_admin else 'Demoted'} {user.username}"
        )
        db.session.add(activity)
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})
    
@admin_bp.route('/demote/<int:user_id>')
def demote_user(user_id):
    user = User.query.get_or_404(user_id)
    if user == current_user:
        flash("You cannot demote yourself", "error")
    else:
        user.remove_admin()
        
        # ✅ ACTIVITY LOG CREATE KARO
        activity = ActivityLog(
            user_id=current_user.id,
            action=f"Demoted {user.username} to Regular User"
        )
        db.session.add(activity)
        db.session.commit()
        
        flash(f"{user.username} is no longer an admin", "success")
    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/exercises')
def manage_exercises():
    exercises = Exercise.query.order_by(Exercise.name).all()
    return render_template('admin/manage_exercises.html', exercises=exercises)

@admin_bp.route('/exercises/add', methods=['POST'])
@login_required
def add_exercise():
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_exercises'))

    try:
        name = request.form.get('name')
        category = request.form.get('category')
        difficulty = request.form.get('difficulty')
        calories = int(request.form.get('calories'))
        body_part = request.form.get('body_part')
        safe_for = request.form.get('safe_for')

        exercise = Exercise(
            name=name,
            category=category,
            difficulty=difficulty,
            calories=calories,
            body_part=body_part,
            safe_for=safe_for,
            created_by=current_user.id
        )
        db.session.add(exercise)
        db.session.commit()

        activity = ActivityLog(
            user_id=current_user.id,
            action=f"Added exercise: {name}"
        )
        db.session.add(activity)
        db.session.commit()

        flash("Exercise added successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding exercise: {str(e)}", "error")

    return redirect(url_for('admin.manage_exercises'))

@admin_bp.route('/exercises/edit/<int:exercise_id>', methods=['GET', 'POST'])
@login_required
def edit_exercise(exercise_id):
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_exercises'))

    exercise = Exercise.query.get_or_404(exercise_id)
    
    if request.method == 'POST':
        try:
            exercise.name = request.form.get('name')
            exercise.category = request.form.get('category')
            exercise.difficulty = request.form.get('difficulty')
            exercise.calories = int(request.form.get('calories'))
            exercise.body_part = request.form.get('body_part')
            exercise.safe_for = request.form.get('safe_for')

            db.session.commit()

            activity = ActivityLog(
                user_id=current_user.id,
                action=f"Edited exercise: {exercise.name}"
            )
            db.session.add(activity)
            db.session.commit()

            flash("Exercise updated successfully!", "success")
            return redirect(url_for('admin.manage_exercises'))
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating exercise: {str(e)}", "error")

    # For GET request, render an edit form (you can create a separate template or use the same one with pre-filled data)
    return render_template('admin/edit_exercise.html', exercise=exercise)

@admin_bp.route('/exercises/delete/<int:exercise_id>')
@login_required
def delete_exercise(exercise_id):
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_exercises'))

    exercise = Exercise.query.get_or_404(exercise_id)
    try:
        db.session.delete(exercise)
        
        activity = ActivityLog(
            user_id=current_user.id,
            action=f"Deleted exercise: {exercise.name}"
        )
        db.session.add(activity)
        db.session.commit()

        flash("Exercise deleted successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting exercise: {str(e)}", "error")

    return redirect(url_for('admin.manage_exercises'))

@admin_bp.route('/diets')
def manage_diets():
    diets = DietPlan.query.order_by(DietPlan.name).all()
    return render_template('admin/manage_diets.html', diets=diets)

@admin_bp.route('/diets/add', methods=['POST'])
@login_required
def add_diet():
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_diets'))

    try:
        name = request.form.get('name')
        calories = int(request.form.get('calories'))
        category = request.form.get('category')

        diet = DietPlan(
            name=name,
            calories=calories,
            category=category,
            created_by=current_user.id
        )
        db.session.add(diet)
        db.session.commit()

        activity = ActivityLog(
            user_id=current_user.id,
            action=f"Added diet plan: {name}"
        )
        db.session.add(activity)
        db.session.commit()

        flash("Diet plan added successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding diet plan: {str(e)}", "error")

    return redirect(url_for('admin.manage_diets'))

@admin_bp.route('/diets/edit/<int:diet_id>', methods=['GET', 'POST'])
@login_required
def edit_diet(diet_id):
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_diets'))

    diet = DietPlan.query.get_or_404(diet_id)

    if request.method == 'POST':
        try:
            diet.name = request.form.get('name')
            diet.calories = int(request.form.get('calories'))
            diet.category = request.form.get('category')

            db.session.commit()

            activity = ActivityLog(
                user_id=current_user.id,
                action=f"Edited diet plan: {diet.name}"
            )
            db.session.add(activity)
            db.session.commit()

            flash("Diet plan updated successfully!", "success")
            return redirect(url_for('admin.manage_diets'))
        except Exception as e:
            db.session.rollback()
            flash(f"Error updating diet plan: {str(e)}", "error")

    return render_template('admin/edit_diet.html', diet=diet)

@admin_bp.route('/diets/delete/<int:diet_id>')
@login_required
def delete_diet(diet_id):
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_diets'))

    diet = DietPlan.query.get_or_404(diet_id)
    try:
        db.session.delete(diet)

        activity = ActivityLog(
            user_id=current_user.id,
            action=f"Deleted diet plan: {diet.name}"
        )
        db.session.add(activity)
        db.session.commit()

        flash("Diet plan deleted successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting diet plan: {str(e)}", "error")

    return redirect(url_for('admin.manage_diets'))

@admin_bp.route('/update-profile-pic', methods=['POST'])
@login_required
def update_profile_pic():
    if 'profile_pic' in request.files:
        file = request.files['profile_pic']
        if file.filename != '':
            # Delete old picture if it exists and isn't default
            if current_user.profile_pic and current_user.profile_pic != 'default.jpg':
                old_path = os.path.join(
                    current_app.config['UPLOAD_FOLDER'], 
                    current_user.profile_pic
                )
                if os.path.exists(old_path):
                    os.remove(old_path)
            
            # Save new picture with admin username in filename
            filename = secure_filename(
                f"admin_{current_user.username}_{file.filename}"
            )
            file.save(os.path.join(
                current_app.config['UPLOAD_FOLDER'], 
                filename
            ))
            
            # Update user record
            current_user.profile_pic = filename
            db.session.commit()
            flash('Profile picture updated!', 'success')
    
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/create-admin', methods=['POST'])
@login_required
def create_admin():
    admin_password = request.form.get('admin_password')

    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_users'))

    user_id = request.form.get('user_id')
    user = User.query.get_or_404(user_id)

    # Prevent self-promotion
    if user == current_user:
        flash("You cannot promote yourself", "error")
        return redirect(url_for('admin.manage_users'))

    try:
        # Promote the user
        user.is_admin = True
        db.session.commit()

        # Log activity
        activity = ActivityLog(
            user_id=current_user.id,
            action=f"Promoted {user.username} to Admin"
        )
        db.session.add(activity)
        db.session.commit()

        flash(f"{user.username} is now an admin", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error promoting user: {str(e)}", "error")

    return redirect(url_for('admin.manage_users'))

@admin_bp.route('/user/delete/<int:user_id>')
@login_required
def delete_user(user_id):
    if not current_user.is_admin:
        flash("Admin access required", "error")
        return redirect(url_for('admin.manage_users'))
    
    user = User.query.get_or_404(user_id)
    
    if user == current_user:
        flash("You cannot delete yourself", "error")
    else:
        try:
            # Delete user's profile picture if not default
            if (user.profile_pic and 
                user.profile_pic != current_app.config['DEFAULT_PROFILE_PIC']):
                pic_path = os.path.join(current_app.config['UPLOAD_FOLDER'], user.profile_pic)
                if os.path.exists(pic_path):
                    os.remove(pic_path)
            
            # Log activity
            activity = ActivityLog(
                user_id=current_user.id,
                action=f"Deleted user {user.username}"
            )
            db.session.add(activity)
            
            # Delete user
            db.session.delete(user)
            db.session.commit()
            
            flash(f"User {user.username} deleted successfully", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Error deleting user: {str(e)}", "error")
    
    return redirect(url_for('admin.manage_users'))