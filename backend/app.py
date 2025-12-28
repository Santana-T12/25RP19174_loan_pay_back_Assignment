from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import jwt, datetime, csv, io
from functools import wraps
import os

app = Flask(__name__)
CORS(app)

# Secret key for JWT
app.config['SECRET_KEY'] = 'your_secret_key_here'

# In-memory "database"
users = {}
predictions_history = []
next_pred_id = 1

# -------------------------------
# JWT Decorator
# -------------------------------
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message':'Token is missing!'}), 401
        try:
            token = token.replace("Bearer ","")
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = data['username']
            if current_user not in users:
                raise Exception("User not found")
        except Exception as e:
            return jsonify({'message': 'Token is invalid!'}), 401
        return f(current_user, *args, **kwargs)
    return decorated

# -------------------------------
# Auth Routes
# -------------------------------
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data['username']
    email = data.get('email')
    password = data['password']

    if username in users:
        return jsonify({'message':'Username already exists'}), 400

    users[username] = {
        'email': email,
        'password': generate_password_hash(password)
    }
    token = jwt.encode({'username': username, 'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)}, app.config['SECRET_KEY'], algorithm="HS256")
    return jsonify({'access_token': token})

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data['username']
    password = data['password']

    if username not in users or not check_password_hash(users[username]['password'], password):
        return jsonify({'message':'Invalid credentials'}), 401

    token = jwt.encode({'username': username, 'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)}, app.config['SECRET_KEY'], algorithm="HS256")
    return jsonify({'access_token': token})

# -------------------------------
# Prediction Function (Dummy)
# -------------------------------
def predict_loan(data):
    prob = min(1.0, data['credit_score'] / 850 + (data['annual_income'] / 100000))
    prediction = prob > 0.5
    return prediction, prob

# -------------------------------
# Single Prediction
# -------------------------------
@app.route('/predict_single', methods=['POST'])
@token_required
def predict_single(current_user):
    global next_pred_id
    data = request.get_json()
    prediction, prob = predict_loan(data)

    predictions_history.append({
        'id': next_pred_id,
        'name': data.get('name'),
        'date': datetime.datetime.utcnow().isoformat(),
        'type': 'single',
        'annual_income': data.get('annual_income'),
        'credit_score': data.get('credit_score'),
        'loan_amount': data.get('loan_amount'),
        'prediction': prediction,
        'probability': prob
    })
    next_pred_id += 1

    return jsonify({'prediction': prediction, 'probability': prob})

# -------------------------------
# Batch Prediction
# -------------------------------
@app.route('/predict_batch', methods=['POST'])
@token_required
def predict_batch(current_user):
    global next_pred_id
    if 'file' not in request.files:
        return jsonify({'message':'No file uploaded'}), 400
    file = request.files['file']
    stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
    reader = csv.DictReader(stream)
    count = 0
    for row in reader:
        try:
            data = {
                'annual_income': float(row['annual_income']),
                'credit_score': float(row['credit_score']),
                'loan_amount': float(row['loan_amount'])
            }
        except:
            continue
        prediction, prob = predict_loan(data)
        predictions_history.append({
            'id': next_pred_id,
            'name': row.get('name'),
            'date': datetime.datetime.utcnow().isoformat(),
            'type': 'batch',
            'annual_income': data['annual_income'],
            'credit_score': data['credit_score'],
            'loan_amount': data['loan_amount'],
            'prediction': prediction,
            'probability': prob
        })
        next_pred_id += 1
        count += 1
    return jsonify({'count': count})

# -------------------------------
# Prediction History
# -------------------------------
@app.route('/predictions/history', methods=['GET'])
@token_required
def history(current_user):
    return jsonify(predictions_history)

# -------------------------------
# Serve Frontend
# -------------------------------
FRONTEND_DIR = os.path.join(os.getcwd(), "../frontend")

@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "hey.html")

@app.route("/<path:path>")
def serve_static(path):
    # Serve CSS/JS/static files from frontend
    return send_from_directory(FRONTEND_DIR, path)

# -------------------------------
# Run App
# -------------------------------
if __name__ == "__main__":
    app.run(debug=True, port=8080)
