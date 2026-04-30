from flask import Flask, jsonify, request, session, render_template
from database import Database
import os

# Initialize Flask app
app = Flask(__name__)

# Set secret key for session management
app.secret_key = os.urandom(24)  # Use a fixed secret key in production

# Initialize database
db = Database()

@app.route('/api/check_session')
def api_check_session():
    if 'user_id' in session:
        return jsonify({
            'logged_in': True,
            'user': {
                'username': session['username'],
                'email': session['email'],
                'user_id': session['user_id']
            }
        })
    return jsonify({'logged_in': False})

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    username_or_email = data.get('username_or_email')
    password = data.get('password')
    
    user = db.authenticate_user(username_or_email, password)
    if user:
        session['user_id'] = user[0]
        session['username'] = user[1]
        session['email'] = user[2]
        return jsonify({
            'success': True,
            'user': {'username': user[1], 'email': user[2], 'user_id': user[0]}
        })
    return jsonify({'success': False, 'error': 'Invalid credentials!'})

@app.route('/api/signup', methods=['POST'])
def api_signup():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    user_id = db.create_user(username, email, password)
    if user_id:
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Username or email already exists!'})

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/dashboard_data')
def api_dashboard_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user_id']
    total_income = db.get_total_income(user_id)
    total_expenses, total_entries = db.get_total_expenses(user_id)
    wallet_balance = total_income - total_expenses
    expenses_by_category = db.get_expenses_by_category(user_id)
    savings_goals = db.get_savings_goals(user_id)
    
    return jsonify({
        'total_income': total_income,
        'total_expenses': total_expenses,
        'total_entries': total_entries,
        'wallet_balance': wallet_balance,
        'net_savings': wallet_balance,
        'expenses_by_category': dict(expenses_by_category) if expenses_by_category else {},
        'savings_goals': savings_goals
    })

@app.route('/api/expenses_data')
def api_expenses_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user_id']
    filter_by = request.args.get('filter', 'all')
    filter_param = None if filter_by == 'all' else filter_by
    
    expenses = db.get_expenses(user_id, filter_param)
    total_expenses, total_entries = db.get_total_expenses(user_id)
    avg_expense = total_expenses / total_entries if total_entries > 0 else 0
    
    return jsonify({
        'expenses': expenses,
        'total_expenses': total_expenses,
        'total_entries': total_entries,
        'avg_expense': avg_expense
    })

@app.route('/api/add_expense', methods=['POST'])
def api_add_expense():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.json
    db.add_expense(
        session['user_id'],
        data['title'],
        data['amount'],
        data['category'],
        data['date'],
        data.get('notes', '')
    )
    return jsonify({'success': True})

@app.route('/api/income_data')
def api_income_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user_id']
    income = db.get_income(user_id)
    total_income = db.get_total_income(user_id)
    
    return jsonify({
        'income': income,
        'total_income': total_income
    })

@app.route('/api/add_income', methods=['POST'])
def api_add_income():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.json
    db.add_income(
        session['user_id'],
        data['source'],
        data['amount'],
        data['date'],
        data['time'],
        data.get('notes', '')
    )
    return jsonify({'success': True})

@app.route('/api/savings_data')
def api_savings_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user_id']
    savings_goals = db.get_savings_goals(user_id)
    total_income = db.get_total_income(user_id)
    total_expenses, _ = db.get_total_expenses(user_id)
    net_savings = total_income - total_expenses
    total_saved = sum(goal[3] for goal in savings_goals)
    total_target = sum(goal[2] for goal in savings_goals)
    
    return jsonify({
        'savings_goals': savings_goals,
        'total_income': total_income,
        'total_expenses': total_expenses,
        'net_savings': net_savings,
        'total_saved': total_saved,
        'total_target': total_target
    })

@app.route('/api/add_savings_goal', methods=['POST'])
def api_add_savings_goal():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.json
    db.add_savings_goal(session['user_id'], data['goal_name'], data['target_amount'])
    return jsonify({'success': True})

@app.route('/api/update_savings', methods=['POST'])
def api_update_savings():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.json
    db.update_savings(session['user_id'], data['goal_id'], data['amount'])
    return jsonify({'success': True})

@app.route('/api/settings_data')
def api_settings_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user_id']
    user_info = db.get_user_info(user_id)
    login_history = db.get_login_history(user_id)
    
    return jsonify({
        'user_info': user_info,
        'login_history': login_history
    })

@app.route('/api/delete_all_data', methods=['POST'])
def api_delete_all_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    db.delete_all_user_data(session['user_id'])
    return jsonify({'success': True})

# Main route for the single page app
@app.route('/')
def index():
    return render_template('main.html')

# Run the app
if __name__ == '__main__':
    app.run(debug=True)


    