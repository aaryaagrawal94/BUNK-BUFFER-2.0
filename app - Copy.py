import os
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from data_manager import (
    load_data, save_data, get_overall_summary, get_today_classes,
    calculate_bunk_metrics, simulate_leave, get_mitwpu_preset, get_user_file,
    ensure_data_dir, list_all_profiles, create_new_profile, delete_profile,
    DEFAULT_DAYS, DEFAULT_PERIODS, DEFAULT_DAY_TIMINGS
)
from ai_tutor import ask_study_mentor

app = Flask(__name__)
app.secret_key = "bunkbuffer-warm-secret-key-2026"

def get_current_user_id():
    # If user selected an active profile or has a session
    user_id = session.get("user_id")
    if user_id:
        return user_id
    
    # Check if requesting explicitly via query param (e.g. ?user=aarya or ?user=new)
    param_user = request.args.get("user")
    if param_user:
        if param_user == "new":
            user_id = f"student_{uuid.uuid4().hex[:6]}"
        else:
            user_id = "".join(c for c in param_user if c.isalnum() or c in ['-', '_'])
        session["user_id"] = user_id
        return user_id

    # For local machine access without session, default to aarya
    client_ip = request.remote_addr
    host = request.host
    if client_ip in ["127.0.0.1", "localhost", "::1"] and "trycloudflare" not in host:
        session["user_id"] = "aarya"
        return "aarya"
    
    # New random visitor via WhatsApp / internet link
    new_id = f"student_{uuid.uuid4().hex[:6]}"
    session["user_id"] = new_id
    return new_id

@app.context_processor
def inject_common():
    user_id = get_current_user_id()
    data = load_data(user_id)
    profiles = list_all_profiles(active_user_id=user_id)
    return {
        "current_user_id": user_id,
        "is_aarya": (user_id == "aarya"),
        "is_onboarded": data.get("is_onboarded", False),
        "college_name": data.get("college_name", "B.Tech CSE Core"),
        "student_name": data.get("student_name", "Student"),
        "all_profiles": profiles
    }

@app.after_request
def add_cache_control(response):
    # Ensure fresh content and scripts are always loaded
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route('/switch-profile/<target_id>')
def switch_profile(target_id):
    if target_id == 'aarya':
        session["user_id"] = "aarya"
    elif target_id == 'new':
        session["user_id"] = f"student_{uuid.uuid4().hex[:6]}"
    else:
        clean_id = "".join(c for c in str(target_id) if c.isalnum() or c in ['-', '_'])
        session["user_id"] = clean_id
    return redirect(request.referrer or url_for('index'))

@app.route('/api/preset-mitwpu', methods=['GET'])
def api_preset_mitwpu():
    return jsonify(get_mitwpu_preset())

@app.route('/api/add-profile', methods=['POST'])
def handle_add_profile():
    payload = request.get_json() or {}
    name = payload.get("name", "").strip()
    if not name:
        return jsonify({"status": "error", "message": "Student name is required"}), 400
    college = payload.get("college", "MIT-WPU (B.Tech CSE Core - Div 5)").strip()
    criteria = int(payload.get("criteria", 80))
    timetable_source = payload.get("timetable_source", "aarya")
    initial_subjects = payload.get("subjects")

    new_id = create_new_profile(
        name=name,
        college=college,
        criteria=criteria,
        timetable_source=timetable_source,
        initial_subjects=initial_subjects
    )
    session["user_id"] = new_id
    return jsonify({
        "status": "success",
        "profile_id": new_id,
        "message": f"Profile for '{name}' created and activated!"
    })

@app.route('/api/delete-profile/<profile_id>', methods=['POST', 'DELETE'])
def handle_delete_profile(profile_id):
    success, msg = delete_profile(profile_id)
    if success:
        # If the active user was deleted, switch back to aarya
        if session.get("user_id") == profile_id:
            session["user_id"] = "aarya"
        return jsonify({"status": "success", "message": msg, "redirect": "/"})
    return jsonify({"status": "error", "message": msg}), 400

@app.route('/')
def index():
    user_id = get_current_user_id()
    data = load_data(user_id)
    summary = get_overall_summary(data)
    today_info = get_today_classes(data)
    
    # Check if user already completed check-in today
    today_date = today_info["raw_date"]
    daily_logs = data.get("daily_logs", [])
    already_checked_in = any(log.get("date") == today_date for log in daily_logs)
    today_holidays = [holiday for holiday in data.get("holidays", []) if holiday.get("date") == today_date]
    today_is_holiday = bool(today_holidays)
    
    return render_template(
        'index.html',
        summary=summary,
        today=today_info,
        timetable=data.get("timetable", []),
        days=data.get("days", DEFAULT_DAYS),
        periods=data.get("periods", DEFAULT_PERIODS),
        subjects=data.get("subjects", {}),
        already_checked_in=already_checked_in,
        today_is_holiday=today_is_holiday,
        today_holiday=today_holidays[0] if today_holidays else None,
        is_onboarded=data.get("is_onboarded", False),
        current_user_id=user_id,
        is_aarya=(user_id == "aarya")
    )

@app.route('/holidays')
def holidays():
    user_id = get_current_user_id()
    data = load_data(user_id)
    summary = get_overall_summary(data)
    holidays_list = data.get("holidays", [])
    
    # Sort holidays newest first
    sorted_holidays = sorted(holidays_list, key=lambda x: x.get("date", ""), reverse=True)
    
    from collections import defaultdict
    by_month = defaultdict(list)
    for h in sorted_holidays:
        try:
            d_obj = datetime.strptime(h.get("date", ""), "%Y-%m-%d")
            month_key = d_obj.strftime("%B %Y")
        except Exception:
            month_key = "General"
        by_month[month_key].append(h)
        
    return render_template(
        'holidays.html',
        summary=summary,
        holidays=sorted_holidays,
        by_month=dict(by_month)
    )

@app.route('/mentor')
def mentor():
    user_id = get_current_user_id()
    data = load_data(user_id)
    summary = get_overall_summary(data)
    return render_template('mentor.html', summary=summary)

# --- API ENDPOINTS ---

@app.route('/api/onboarding', methods=['POST'])
def save_onboarding():
    user_id = get_current_user_id()
    data = load_data(user_id)
    payload = request.get_json() or {}
    
    student_name = payload.get("student_name", "Student").strip()
    college_name = payload.get("college_name", "B.Tech CSE Core").strip()
    min_criteria = int(payload.get("minimum_criteria", 80))
    subjects_input = payload.get("subjects", {})
    day_timings_input = payload.get("day_timings")
    timetable_input = payload.get("timetable")
    
    if student_name:
        data["student_name"] = student_name
    if college_name:
        data["college_name"] = college_name
    data["minimum_criteria"] = min_criteria
    if day_timings_input and isinstance(day_timings_input, dict):
        data["day_timings"] = day_timings_input
    if timetable_input and isinstance(timetable_input, list):
        data["timetable"] = timetable_input
    
    if subjects_input:
        new_subjects = {}
        colors = ["#E07A5F", "#DDA15E", "#BC6C25", "#606C38", "#8C5E58", "#A98467", "#6B705C", "#C25E3E", "#D97706", "#9B5DE5"]
        for idx, (sub_name, info) in enumerate(subjects_input.items()):
            sub_name = sub_name.strip()
            if not sub_name:
                continue
            att = int(info.get("attended", 0))
            tot = int(info.get("total", 0))
            is_lab = bool(info.get("is_lab", False))
            color = colors[idx % len(colors)]
            new_subjects[sub_name] = {
                "attended": att,
                "total": max(att, tot),
                "is_lab": is_lab,
                "target": min_criteria,
                "color": color
            }
        data["subjects"] = new_subjects
    else:
        for sub, info in data.get("subjects", {}).items():
            info["target"] = min_criteria

    data["is_onboarded"] = True
    save_data(data, user_id)
    return jsonify({"status": "success", "message": "Onboarding completed successfully!"})

@app.route('/api/daily-checkin', methods=['POST'])
def submit_daily_checkin():
    user_id = get_current_user_id()
    data = load_data(user_id)
    payload = request.get_json() or {}
    
    today_date = datetime.now().strftime("%Y-%m-%d")
    date_str = payload.get("date", today_date)
    day_name = payload.get("day", datetime.now().strftime("%A"))
    classes_logged = payload.get("classes", []) # list of {"subject": "Maths", "status": "attended"|"missed"|"cancelled"}
    notes = payload.get("notes", "")

    # If this date is a holiday, do not update attendance totals.
    if any(holiday.get("date") == date_str for holiday in data.get("holidays", [])):
        # Record a daily log entry indicating holiday, without changing attendance.
        data.setdefault("daily_logs", []).append({
            "date": date_str,
            "day": day_name,
            "classes": [],
            "notes": notes,
            "holiday": True,
            "message": "Holiday - attendance not recorded."
        })
        save_data(data, user_id)
        return jsonify({
            "status": "holiday",
            "message": "Today is a holiday; attendance not recorded."
        }), 200
    
    subjects = data.get("subjects", {})
    
    for item in classes_logged:
        sub = item.get("subject")
        status = item.get("status")
        
        if sub in subjects:
            is_lab = subjects[sub].get("is_lab", False)
            # Practical lab = 2 hours/periods weight; Theory = 1 period weight
            weight = 2 if is_lab else 1
            
            if status == "attended":
                subjects[sub]["attended"] += weight
                subjects[sub]["total"] += weight
            elif status == "missed":
                subjects[sub]["total"] += weight
            # If "cancelled", neither count changes
            
    # Store in daily logs history
    data.setdefault("daily_logs", []).append({
        "date": date_str,
        "day": day_name,
        "classes": classes_logged,
        "notes": notes,
        "timestamp": datetime.now().isoformat()
    })
    
    # If all classes today were missed, optionally log as leave
    missed_count = sum(1 for c in classes_logged if c.get("status") == "missed")
    if missed_count > 0 and missed_count == len(classes_logged):
        data.setdefault("holidays", []).append({
            "date": date_str,
            "day": day_name,
            "type": "Full Day Absent",
            "reason": notes or "All scheduled classes missed",
            "classes_missed": [c.get("subject") for c in classes_logged]
        })
        
    save_data(data, user_id)
    summary = get_overall_summary(data)
    return jsonify({"status": "success", "summary": summary, "message": "Attendance updated!"})

@app.route('/api/simulate-bunk', methods=['POST'])
def handle_simulate_bunk():
    user_id = get_current_user_id()
    data = load_data(user_id)
    payload = request.get_json() or {}
    mode = payload.get("mode", "subject") # "subject" or "full_day"
    subject_name = payload.get("subject")
    miss_count = int(payload.get("miss_count", 1))
    day_name = payload.get("day_name", "Monday")
    
    result = simulate_leave(
        data=data,
        mode=mode,
        subject_name=subject_name,
        miss_count=miss_count,
        day_name=day_name
    )
    return jsonify(result)

@app.route('/api/update-timetable', methods=['POST'])
def update_timetable():
    user_id = get_current_user_id()
    data = load_data(user_id)
    payload = request.get_json() or {}
    new_timetable = payload.get("timetable")
    new_periods = payload.get("periods")
    new_day_timings = payload.get("day_timings")
    
    if new_timetable and isinstance(new_timetable, list):
        data["timetable"] = new_timetable
        if new_periods and isinstance(new_periods, list):
            data["periods"] = new_periods
        if new_day_timings and isinstance(new_day_timings, dict):
            data["day_timings"] = new_day_timings
        save_data(data, user_id)
        return jsonify({"status": "success", "message": "Timetable, periods, and day timings updated successfully!"})
    
    return jsonify({"status": "error", "message": "Invalid timetable data format"}), 400

@app.route('/api/log-holiday', methods=['POST'])
def log_holiday():
    user_id = get_current_user_id()
    data = load_data(user_id)
    payload = request.get_json() or {}
    
    date_val = payload.get("date")
    holiday_type = payload.get("type", "Personal Leave")
    reason = payload.get("reason", "Personal day off")
    
    if not date_val:
        return jsonify({"status": "error", "message": "Date is required"}), 400
        
    try:
        day_name = datetime.strptime(date_val, "%Y-%m-%d").strftime("%A")
    except Exception:
        day_name = "Unknown"
        
    new_entry = {
        "date": date_val,
        "day": day_name,
        "type": holiday_type,
        "reason": reason,
        "classes_missed": payload.get("classes_missed", [])
    }
    
    data.setdefault("holidays", []).append(new_entry)
    save_data(data, user_id)
    return jsonify({"status": "success", "entry": new_entry})

@app.route('/api/ask-ai', methods=['POST'])
def ask_ai():
    payload = request.get_json() or {}
    question = payload.get("question", "")
    answer = ask_study_mentor(question)
    return jsonify({"status": "success", "answer": answer})

@app.route('/api/reset-data', methods=['POST'])
def reset_data():
    user_id = get_current_user_id()
    user_file = get_user_file(user_id)
    if os.path.exists(user_file):
        os.remove(user_file)
    ensure_data_dir(user_id)
    return jsonify({"status": "success", "message": "Data reset to default successfully!"})

if __name__ == '__main__':
    from data_manager import ensure_data_dir
    ensure_data_dir()
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting BunkBuffer server at http://0.0.0.0:{port} (Local: http://127.0.0.1:{port}) ...")
    app.run(host='0.0.0.0', port=port, debug=False)

