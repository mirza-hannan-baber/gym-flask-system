from app import create_app
from models import User, Workout, Exercise, PainReport
from datetime import datetime, date, timedelta
from sqlalchemy import and_

app = create_app()

with app.app_context():
    today = date.today()
    week_dates = [today + timedelta(days=i) for i in range(7)]
    users = User.query.all()
    
    for user in users:
        user_goal = user.goal.replace('_', ' ').title() if user.goal else 'General Fitness'
        # Fetch pain reports
        painful_body_parts = []
        pain_reports = PainReport.query.filter_by(user_id=user.id).filter(
            PainReport.report_date >= datetime.utcnow() - timedelta(days=30)
        ).all()
        for report in pain_reports:
            part = report.body_part.lower().strip()
            if part not in painful_body_parts:
                painful_body_parts.append(part)
        
        # Check each day
        for current_date in week_dates:
            workout = Workout.query.filter_by(user_id=user.id, date=current_date).first()
            if not workout:
                exercises = Exercise.query.filter(
                    and_(
                        Exercise.category == user_goal,
                        *[~Exercise.body_part.ilike(f'%{part}%') for part in painful_body_parts]
                    ) if painful_body_parts else Exercise.category == user_goal
                ).limit(3).all()
                if exercises:
                    workout = Workout(user_id=user.id, date=current_date)
                    workout.exercises = exercises
                    db.session.add(workout)
            elif not workout.exercises:
                # Update empty workouts
                exercises = Exercise.query.filter(
                    and_(
                        Exercise.category == user_goal,
                        *[~Exercise.body_part.ilike(f'%{part}%') for part in painful_body_parts]
                    ) if painful_body_parts else Exercise.category == user_goal
                ).limit(3).all()
                workout.exercises = exercises
        db.session.commit()