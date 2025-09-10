from flask import Flask, request, jsonify, render_template, redirect, url_for
import mysql.connector
from datetime import datetime, timedelta
import os
from werkzeug.utils import secure_filename
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
app = Flask(__name__)

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'root',
    'database': 'gymdata'
}

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(dictionary=True, buffered=True)

        cursor.execute("SELECT * FROM GymManagement WHERE status = 'active'")
        members = cursor.fetchall()

        for member in members:
            join_date = member.get("join_date")
            membership_type = member.get("membership_type", "").lower()

            if isinstance(join_date, datetime):
                if membership_type == "gold":
                    expiry = join_date + timedelta(days=30)
                elif membership_type == "premium":
                    expiry = join_date + timedelta(days=90)
                else:
                    expiry = join_date + timedelta(days=30)  # default

                member["expiry_date"] = expiry.strftime('%Y-%m-%d')
            else:
                try:
                    parsed_date = datetime.strptime(str(join_date), '%Y-%m-%d')
                    if membership_type == "gold":
                        expiry = parsed_date + timedelta(days=30)
                    elif membership_type == "premium":
                        expiry = parsed_date + timedelta(days=90)
                    else:
                        expiry = parsed_date + timedelta(days=30)
                    member["expiry_date"] = expiry.strftime('%Y-%m-%d')
                except Exception as e:
                    member["expiry_date"] = "Invalid Date"

        cursor.close()
        conn.close()
        for m in members:
            print(m["member_name"], "| Join:", m["join_date"], "| Expiry:", m["expiry_date"])
        return render_template('index.html', members=members)

    except mysql.connector.Error as e:
        print("Error in index:", e)
        return jsonify({'error': str(e)}), 500

@app.route('/members', methods=['GET'])
def get_members():
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM GymManagement")
        members = cursor.fetchall()

        for member in members:
            for key, value in member.items():
                if isinstance(value, datetime):
                    member[key] = str(value)

        cursor.close()
        conn.close()
        return jsonify(members)
    except mysql.connector.Error as e:
        print("Error in get_members:", e)
        return jsonify({'error': str(e)}), 500


from datetime import datetime, timedelta

from datetime import datetime, timedelta  # ✅ Make sure timedelta is imported

SENDER_EMAIL = "kartikbagde446gmail.com"
SENDER_PASSWORD = "jdmw yaur wipg srmu"  # Use App Password if Gmail has 2FA

def send_welcome_email(receiver_email, member_name, expiry_date):
    subject = "🏋️ Welcome to Choudhary Fitness Club"
    body = f"""
    Hi {member_name},

    Welcome to Choudhary Fitness Club! 🎉

    Your membership has been successfully activated.

    Expiry Date: {expiry_date}

    Stay strong and stay fit!

    Regards,
    Choudhary Fitness Club 🏋️
    """

    message = MIMEMultipart()
    message["From"] = SENDER_EMAIL
    message["To"] = receiver_email
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(message)
        print("✅ Email sent to", receiver_email)
    except Exception as e:
        print("❌ Failed to send email:", e)


@app.route('/add_member', methods=['GET', 'POST'])
def add_member():
    if request.method == 'GET':
        return render_template('add_member.html')

    if request.method == 'POST':
        try:
            member_name = request.form.get('member_name')
            age = request.form.get('age', type=int)
            gender = request.form.get('gender')
            phone_number = request.form.get('phone_number')
            email = request.form.get('email')
            membership_type = request.form.get('membership_type')

            join_date_obj = datetime.now()
            join_date = join_date_obj.strftime('%Y-%m-%d')

            # Calculate expiry date
            if membership_type.lower() == 'gold':
                expiry_date_obj = join_date_obj + timedelta(days=30)
            elif membership_type.lower() == 'premium':
                expiry_date_obj = join_date_obj + timedelta(days=90)
            else:
                expiry_date_obj = join_date_obj + timedelta(days=30)

            expiry_date = expiry_date_obj.strftime('%Y-%m-%d')

            image_file = request.files.get('profile_image')
            profile_image_filename = None

            if image_file and allowed_file(image_file.filename):
                filename = secure_filename(image_file.filename)
                image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                image_file.save(image_path)
                profile_image_filename = filename
            elif image_file:
                return jsonify({'error': 'Invalid image file type'}), 400

            if not all([member_name, age, gender, phone_number, email, membership_type]):
                return jsonify({'error': 'Missing required fields'}), 400

            conn = mysql.connector.connect(**db_config, autocommit=True)
            cursor = conn.cursor(buffered=True)

            cursor.execute("""
                INSERT INTO GymManagement 
                (member_name, age, gender, phone_number, email, membership_type, join_date, expiry_date, status, profile_image) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'active', %s)
            """, (
                member_name, age, gender, phone_number, email,
                membership_type, join_date, expiry_date, profile_image_filename
            ))

            member_id = cursor.lastrowid

            cursor.execute("SELECT id FROM ActiveMembers WHERE id = %s", (member_id,))
            if cursor.fetchone() is None:
                cursor.execute("""
                    INSERT INTO ActiveMembers (id, member_name, active, deactive) 
                    VALUES (%s, %s, 1, 0)
                """, (member_id, member_name))

            conn.commit()
            cursor.close()
            conn.close()

            # Send welcome email
            send_welcome_email(email, member_name, expiry_date)

            return redirect(url_for('index'))

        except mysql.connector.Error as e:
            print("Error in add_member POST:", e)
            return jsonify({'error': str(e)}), 500

@app.route('/active_members')
def show_active_members():
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM ActiveMembers WHERE active = 1")
        members = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template("active.html", active_members=members)
    except Exception as e:
        print("Error in show_active_members:", e)
        return jsonify({'error': str(e)}), 500


@app.route('/deactivate_member/<int:id>', methods=['POST'])
def deactivate_member(id):
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(buffered=True)
        cursor.execute("UPDATE GymManagement SET status = 'deactive' WHERE id = %s", (id,))
        cursor.execute("UPDATE ActiveMembers SET active = 0, deactive = 1 WHERE id = %s", (id,))
        conn.commit()
        cursor.close()
        conn.close()
        return '', 204
    except Exception as e:
        print("Error in deactivate_member:", e)
        return jsonify({'error': str(e)}), 500


@app.route('/show_deactive_members')
def show_deactive_members():
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM GymManagement WHERE status = 'deactive'")
        members = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('deactivate.html', members=members)
    except Exception as e:
        print("Error in show_deactive_members:", e)
        return jsonify({'error': str(e)}), 500


@app.route('/delete_member/<int:id>', methods=['DELETE'])
def delete_member(id):
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(buffered=True)
        cursor.execute("DELETE FROM GymManagement WHERE id = %s", (id,))
        cursor.execute("DELETE FROM ActiveMembers WHERE id = %s", (id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        print("Error in delete_member:", e)
        return jsonify({'error': str(e)}), 500


@app.route('/update_member/<int:id>', methods=['PUT'])
def update_member(id):
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Missing or invalid JSON'}), 400

        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(buffered=True)
        cursor.execute("""
            UPDATE GymManagement
            SET member_name = %s, age = %s, gender = %s,
                phone_number = %s, email = %s, membership_type = %s
            WHERE id = %s
        """, (
            data['member_name'], data['age'], data['gender'],
            data['phone_number'], data['email'], data['membership_type'], id
        ))

        cursor.execute("UPDATE ActiveMembers SET member_name = %s WHERE id = %s", (data['member_name'], id))

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        print("Error in update_member:", e)
        return jsonify({'error': str(e)}), 500


@app.route('/reports')
def reports():
    return render_template('reports.html')

@app.route('/settings')
def settings():
    return render_template('settings.html')

@app.route('/Details')
def Details():
    return render_template('Details.html')


@app.route('/test_member_34')
def test_member_34():
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM GymManagement WHERE status = 'active' AND id = 34")
        member = cursor.fetchone()
        cursor.close()
        conn.close()
        return jsonify(member if member else {'message': 'No active member with ID 34 found'})
    except mysql.connector.Error as e:
        print("Error in test_member_34:", e)
        return jsonify({'error': str(e)}), 500


@app.route('/attendance')
def attendance():
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT id, member_name FROM GymManagement WHERE status = 'active'")
        members = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('attendance.html', members=members)
    except mysql.connector.Error as e:
        print("Error in attendance:", e)
        return jsonify({'error': str(e)}), 500

@app.route('/test_cursor')
def test_cursor():
    try:
        conn = mysql.connector.connect(**db_config, autocommit=True)
        cursor = conn.cursor(dictionary=True, buffered=True)
        cursor.execute("SELECT * FROM GymManagement LIMIT 1")
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)})
    
@app.route('/chat', methods=['POST'])
def chat():
    user_msg = request.json.get("message", "").lower()
    responses = {
        "hi": "Hello! Welcome to the gym. How can I help you today?",
        "hours": "Our gym is open from 6 AM to 10 AM in Morning and 5PM to 10PM evening every day.",
        "membership": "We have monthly and yearly membership plans. Would you like details?",
        "thanks": "You're welcome! Feel free to ask anything else.",
    }

    for key in responses:
        if key in user_msg:
            return jsonify({"reply": responses[key]})

    return jsonify({"reply": "Sorry, I didn't understand that. Can you please rephrase?"})


if __name__ == '__main__':
    app.run(debug=True)
