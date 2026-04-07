# Gym Flask System

A Flask-based Gym Management Web Application with separate user and admin panels.

`Python` `Flask` `SQLite` `Bootstrap`

## Overview

This project is designed to make gym management easier for both members and admins.  
Users can manage their fitness journey with workouts, pain reports, diet plans, and profile updates.  
Admins can control platform data through dashboards, user management tools, and activity tracking.

## How It Works

- **Authentication:** Users sign up/login to access their personal dashboard.
- **Workout Logic:** The app suggests workouts based on goal and avoids exercises linked to reported pain areas.
- **Diet Support:** Users view diet plans mapped to their selected goal.
- **Admin Control:** Admin panel manages users, exercises, and diets with activity logs.

## Features

### User Module

- Signup, login, logout
- Goal-based workout suggestions
- Pain reporting with safer exercise filtering
- Diet plans by fitness goal
- Profile update and image upload

### Admin Module

- Dashboard with stats
- User management
- Exercise and diet CRUD
- Activity logs

## Project Structure

```text
fitness_app/
|-- app.py
|-- config.py
|-- extensions.py
|-- models.py
|-- requirements.txt
|-- routes/
|-- templates/
|-- static/
`-- instance/
```

## Installation

1. Clone repository and open project folder.

```bash
git clone https://github.com/mirza-hannan-baber/gym-flask-system.git
cd gym-flask-system/fitness_app
```

2. Create virtual environment and activate it.

```bash
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies.

```bash
pip install -r requirements.txt
```

4. Run the app.

```bash
python app.py
```

5. Open in browser: `http://127.0.0.1:5000`

## Notes

- Database file: `instance/fitness.db`
- Uploads folder: `static/uploads/`
- For production, keep secrets in `.env`

## Repository

[https://github.com/mirza-hannan-baber/gym-flask-system.git](https://github.com/mirza-hannan-baber/gym-flask-system.git)

## Author

**Mirza Hannan Baber**

Built with Flask.
