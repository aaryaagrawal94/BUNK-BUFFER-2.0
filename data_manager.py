import json
import os
import uuid
from datetime import datetime, date
import math

DATA_FILE = os.path.join(os.path.dirname(__file__), 'data', 'bunkbuffer_data.json')

DEFAULT_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

DEFAULT_DAY_TIMINGS = {
    "Monday": "08:30 AM - 02:30 PM",
    "Tuesday": "08:30 AM - 03:30 PM",
    "Wednesday": "08:30 AM - 03:30 PM",
    "Thursday": "08:30 AM - 03:30 PM",
    "Friday": "08:30 AM - 12:45 PM"
}

DEFAULT_PERIODS = [
    "Period 1\n08:30-09:30",
    "Period 2\n09:30-10:30",
    "Recess\n10:30-10:45",
    "Period 3\n10:45-11:45",
    "Period 4\n11:45-12:45",
    "Lunch Recess\n12:45-01:30",
    "Period 5\n01:30-02:30",
    "Period 6\n02:30-03:30"
]

# Official Division - 5 (CSE) Timetable (ignoring building code AB)
DEFAULT_TIMETABLE = [
    ["Python PROGRAMMING", "Python PROGRAMMING", "Recess", "LADC", "EC", "Lunch Recess", "UC (Online)", "Class Dismissed"],
    ["YOGA", "YOGA", "Recess", "EC PRACTICAL", "EC PRACTICAL", "Lunch Recess", "UC (Online)", "UC (Online)"],
    ["IIM", "IIM", "Recess", "LADC", "EM", "Lunch Recess", "Python PROGRAMMING", "Python PROGRAMMING"],
    ["EM PRACTICAL", "EM PRACTICAL", "Recess", "LADC", "EM", "Lunch Recess", "Self-Learning", "Self-Learning"],
    ["EM", "EC", "Recess", "AEC", "LADC", "Lunch Recess", "Class Dismissed", "Class Dismissed"]
]

DEFAULT_SUBJECTS = {
    "LADC": {"attended": 24, "total": 28, "is_lab": False, "target": 80, "color": "#E07A5F"},
    "EM": {"attended": 20, "total": 26, "is_lab": False, "target": 80, "color": "#DDA15E"},
    "Python PROGRAMMING": {"attended": 29, "total": 30, "is_lab": True, "target": 80, "color": "#BC6C25"},
    "EC PRACTICAL": {"attended": 18, "total": 20, "is_lab": True, "target": 80, "color": "#606C38"},
    "EM PRACTICAL": {"attended": 22, "total": 28, "is_lab": True, "target": 80, "color": "#8C5E58"},
    "EC": {"attended": 17, "total": 25, "is_lab": False, "target": 80, "color": "#A98467"},
    "IIM": {"attended": 15, "total": 16, "is_lab": True, "target": 80, "color": "#6B705C"},
    "AEC": {"attended": 15, "total": 16, "is_lab": False, "target": 80, "color": "#C25E3E"},
    "YOGA": {"attended": 15, "total": 16, "is_lab": True, "target": 80, "color": "#D97706"},
    "UC (Online)": {"attended": 12, "total": 12, "is_lab": False, "target": 80, "color": "#9B5DE5"}
}

PROFILES_DIR = os.path.join(os.path.dirname(__file__), 'data', 'profiles')

def get_user_file(user_id=None):
    os.makedirs(PROFILES_DIR, exist_ok=True)
    if not user_id or str(user_id).lower() in ['aarya', 'default', 'none']:
        user_file = os.path.join(PROFILES_DIR, 'aarya.json')
        if not os.path.exists(user_file) and os.path.exists(DATA_FILE):
            try:
                import shutil
                shutil.copyfile(DATA_FILE, user_file)
            except Exception:
                pass
        return user_file
    clean_id = "".join(c for c in str(user_id) if c.isalnum() or c in ['-', '_'])
    return os.path.join(PROFILES_DIR, f"{clean_id}.json")

def ensure_data_dir(user_id=None):
    os.makedirs(PROFILES_DIR, exist_ok=True)
    user_file = get_user_file(user_id)
    if not os.path.exists(user_file):
        is_aarya = (not user_id or str(user_id).lower() in ['aarya', 'default'])
        initial_data = {
            "is_onboarded": True if is_aarya else False,
            "student_name": "Aadi" if is_aarya else "",
            "college_name": "MIT-WPU (B.Tech CSE Core - Div 5)" if is_aarya else "",
            "minimum_criteria": 80,
            "day_timings": DEFAULT_DAY_TIMINGS,
            "timetable": DEFAULT_TIMETABLE,
            "days": DEFAULT_DAYS,
            "periods": DEFAULT_PERIODS,
            "subjects": DEFAULT_SUBJECTS if is_aarya else {},
            "daily_logs": [],
            "holidays": []
        }
        with open(user_file, 'w', encoding='utf-8') as f:
            json.dump(initial_data, f, indent=4)

def load_data(user_id=None):
    ensure_data_dir(user_id)
    user_file = get_user_file(user_id)
    try:
        with open(user_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if "minimum_criteria" not in data:
                data["minimum_criteria"] = 80
            if "day_timings" not in data:
                data["day_timings"] = DEFAULT_DAY_TIMINGS
            if "timetable" not in data or not data["timetable"]:
                data["timetable"] = DEFAULT_TIMETABLE
            if "days" not in data:
                data["days"] = DEFAULT_DAYS
            if "periods" not in data:
                data["periods"] = DEFAULT_PERIODS
            if "subjects" not in data:
                data["subjects"] = {}
            for sub, info in data.get("subjects", {}).items():
                if "is_lab" not in info:
                    info["is_lab"] = ("lab" in sub.lower() or "practical" in sub.lower())
                if "target" not in info:
                    info["target"] = data.get("minimum_criteria", 80)
            return data
    except Exception:
        return {}

def save_data(data, user_id=None):
    os.makedirs(PROFILES_DIR, exist_ok=True)
    user_file = get_user_file(user_id)
    with open(user_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)

def get_mitwpu_preset():
    """Returns the official MIT-WPU Division 5 schedule and subject list ready for filling attendance."""
    return {
        "college_name": "MIT-WPU (B.Tech CSE Core - Div 5)",
        "minimum_criteria": 80,
        "day_timings": DEFAULT_DAY_TIMINGS,
        "timetable": DEFAULT_TIMETABLE,
        "days": DEFAULT_DAYS,
        "periods": DEFAULT_PERIODS,
        "subjects": {
            "LADC": {"attended": 0, "total": 0, "is_lab": False, "target": 80, "color": "#E07A5F"},
            "EM": {"attended": 0, "total": 0, "is_lab": False, "target": 80, "color": "#DDA15E"},
            "Python PROGRAMMING": {"attended": 0, "total": 0, "is_lab": True, "target": 80, "color": "#BC6C25"},
            "EC PRACTICAL": {"attended": 0, "total": 0, "is_lab": True, "target": 80, "color": "#606C38"},
            "EM PRACTICAL": {"attended": 0, "total": 0, "is_lab": True, "target": 80, "color": "#8C5E58"},
            "EC": {"attended": 0, "total": 0, "is_lab": False, "target": 80, "color": "#A98467"},
            "IIM": {"attended": 0, "total": 0, "is_lab": True, "target": 80, "color": "#6B705C"},
            "AEC": {"attended": 0, "total": 0, "is_lab": False, "target": 80, "color": "#C25E3E"},
            "YOGA": {"attended": 0, "total": 0, "is_lab": True, "target": 80, "color": "#D97706"},
            "UC (Online)": {"attended": 0, "total": 0, "is_lab": False, "target": 80, "color": "#9B5DE5"}
        }
    }

def list_all_profiles(active_user_id=None):
    ensure_data_dir("aarya")
    profiles = []
    if not os.path.exists(PROFILES_DIR):
        return [{"id": "aarya", "name": "Aadi", "college": "MIT-WPU Div 5", "percentage": 85.0, "is_active": True}]
    
    files = sorted(os.listdir(PROFILES_DIR))
    if "aarya.json" in files:
        files.remove("aarya.json")
        files.insert(0, "aarya.json")

    for filename in files:
        if filename.endswith(".json"):
            pid = filename[:-5]
            filepath = os.path.join(PROFILES_DIR, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    pdata = json.load(f)
                    pname = pdata.get("student_name") or pid.capitalize()
                    pcollege = pdata.get("college_name") or "B.Tech CSE Core"
                    summary = get_overall_summary(pdata)
                    overall_pct = summary["overall"]["percentage"]
                    profiles.append({
                        "id": pid,
                        "name": pname,
                        "college": pcollege,
                        "percentage": overall_pct,
                        "target": pdata.get("minimum_criteria", 80),
                        "is_active": (pid == active_user_id),
                        "is_onboarded": pdata.get("is_onboarded", False)
                    })
            except Exception:
                continue
    return profiles

def create_new_profile(name, college=None, criteria=80, timetable_source="aarya", initial_subjects=None):
    ensure_data_dir("aarya")
    clean_name = name.strip()
    slug = "".join(c for c in clean_name.lower().replace(" ", "_") if c.isalnum() or c in ['_', '-'])
    if not slug:
        slug = f"student_{uuid.uuid4().hex[:6]}"
    
    # Ensure unique file name
    user_file = os.path.join(PROFILES_DIR, f"{slug}.json")
    counter = 1
    original_slug = slug
    while os.path.exists(user_file):
        slug = f"{original_slug}_{counter}"
        user_file = os.path.join(PROFILES_DIR, f"{slug}.json")
        counter += 1

    # Base schedule
    if timetable_source == "aarya" or timetable_source == "preset":
        aarya_data = load_data("aarya")
        base_timetable = [list(row) for row in aarya_data.get("timetable", DEFAULT_TIMETABLE)]
        base_day_timings = dict(aarya_data.get("day_timings", DEFAULT_DAY_TIMINGS))
        base_periods = list(aarya_data.get("periods", DEFAULT_PERIODS))
        base_days = list(aarya_data.get("days", DEFAULT_DAYS))
        
        # Prepare subjects: if initial_subjects provided use them, else copy Aarya's subject keys with 0 attended
        if initial_subjects:
            subjects = initial_subjects
        else:
            subjects = {}
            for sub, info in aarya_data.get("subjects", {}).items():
                subjects[sub] = {
                    "attended": 0,
                    "total": 0,
                    "is_lab": info.get("is_lab", False),
                    "target": int(criteria),
                    "color": info.get("color", "#E07A5F")
                }
    else: # "blank"
        base_timetable = DEFAULT_TIMETABLE
        base_day_timings = DEFAULT_DAY_TIMINGS
        base_periods = DEFAULT_PERIODS
        base_days = DEFAULT_DAYS
        subjects = initial_subjects or {}

    new_profile_data = {
        "is_onboarded": True if subjects else False,
        "student_name": clean_name,
        "college_name": college.strip() if college else "MIT-WPU (B.Tech CSE Core)",
        "minimum_criteria": int(criteria),
        "day_timings": base_day_timings,
        "timetable": base_timetable,
        "days": base_days,
        "periods": base_periods,
        "subjects": subjects,
        "daily_logs": [],
        "holidays": []
    }

    with open(user_file, 'w', encoding='utf-8') as f:
        json.dump(new_profile_data, f, indent=4)

    return slug

def delete_profile(profile_id):
    clean_id = "".join(c for c in str(profile_id) if c.isalnum() or c in ['-', '_'])
    if not clean_id:
        return False, "Invalid profile ID."
    if clean_id.lower() == 'aarya':
        return False, "Primary profile cannot be removed."
    
    target_file = os.path.join(PROFILES_DIR, f"{clean_id}.json")
    if os.path.exists(target_file):
        try:
            os.remove(target_file)
            return True, f"Profile '{clean_id}' removed successfully."
        except Exception as e:
            return False, f"Could not remove file: {str(e)}"
    return False, "Profile not found."



def calculate_bunk_metrics(attended, total, target=80):
    if total <= 0:
        return {
            "percentage": 0.0,
            "status": "Neutral",
            "safe_bunks": 0,
            "classes_needed": 0,
            "target": target,
            "message": "No classes conducted yet"
        }
    
    pct = round((attended / total) * 100, 2)
    target_frac = target / 100.0

    if pct >= target:
        safe_bunks = int((attended - target_frac * total) / target_frac)
        return {
            "percentage": pct,
            "status": "Safe",
            "safe_bunks": max(0, safe_bunks),
            "classes_needed": 0,
            "target": target,
            "message": f"You can safely bunk {safe_bunks} more class{'es' if safe_bunks != 1 else ''}."
        }
    else:
        needed = math.ceil((target_frac * total - attended) / (1 - target_frac))
        return {
            "percentage": pct,
            "status": "Critical",
            "safe_bunks": 0,
            "classes_needed": max(1, needed),
            "target": target,
            "message": f"Must attend next {needed} class{'es' if needed != 1 else ''} without missing!"
        }

def get_overall_summary(data):
    subjects = data.get("subjects", {})
    target = data.get("minimum_criteria", 80)
    day_timings = data.get("day_timings", DEFAULT_DAY_TIMINGS)
    
    total_attended = sum(s.get("attended", 0) for s in subjects.values())
    total_conducted = sum(s.get("total", 0) for s in subjects.values())
    
    overall_metrics = calculate_bunk_metrics(total_attended, total_conducted, target)
    overall_metrics["total_attended"] = total_attended
    overall_metrics["total_conducted"] = total_conducted
    overall_metrics["target"] = target
    
    subject_details = {}
    for sub, info in subjects.items():
        sub_target = info.get("target", target)
        m = calculate_bunk_metrics(info.get("attended", 0), info.get("total", 0), sub_target)
        m["attended"] = info.get("attended", 0)
        m["total"] = info.get("total", 0)
        m["is_lab"] = info.get("is_lab", False)
        m["target"] = sub_target
        m["color"] = info.get("color", "#D97706")
        subject_details[sub] = m

    return {
        "overall": overall_metrics,
        "subjects": subject_details,
        "day_timings": day_timings,
        "is_onboarded": data.get("is_onboarded", False),
        "student_name": data.get("student_name", "Aadi"),
        "college_name": data.get("college_name", "B.Tech CSE Core")
    }

def find_subject_match(slot_name, subjects_dict):
    if not slot_name:
        return None
    s_clean = slot_name.strip().lower()
    ignored = [
        "break", "tea break", "lunch break", "lunch", "recess", "lunch recess", "free slot", 
        "sports", "library", "mentor hour", "self study", "club activity", "self-learning", "self learning",
        "class dismissed", "day ended", "no class", "off", "dismissed"
    ]
    if s_clean in ignored:
        return None

    for sub in subjects_dict:
        if sub.strip().lower() == s_clean:
            return sub

    for sub in subjects_dict:
        sub_l = sub.strip().lower()
        if s_clean in sub_l or sub_l in s_clean:
            return sub
    return None

def get_today_classes(data):
    now = datetime.now()
    weekday = now.weekday() # 0 to 6
    days = data.get("days", DEFAULT_DAYS)
    timetable = data.get("timetable", DEFAULT_TIMETABLE)
    periods = data.get("periods", DEFAULT_PERIODS)
    day_timings = data.get("day_timings", DEFAULT_DAY_TIMINGS)
    subjects_dict = data.get("subjects", {})
    
    if weekday < len(days):
        day_name = days[weekday]
        scheduled_row = timetable[weekday]
        today_timing = day_timings.get(day_name, "08:30 AM - 12:45 PM")
    else:
        day_name = "Weekend (Saturday / Sunday)"
        scheduled_row = []
        today_timing = "Weekend (No Classes)"

    ignored = [
        "break", "tea break", "lunch break", "lunch", "recess", "lunch recess", "free slot", 
        "sports", "library", "mentor hour", "self study", "club activity", "self-learning", "self learning",
        "class dismissed", "day ended", "no class", "off", "dismissed"
    ]

    valid_classes = []
    for idx, slot in enumerate(scheduled_row):
        clean_slot = slot.strip()
        matched_sub = find_subject_match(clean_slot, subjects_dict)
        is_tracked = matched_sub is not None
        actual_sub = matched_sub if matched_sub else clean_slot
        sub_info = subjects_dict.get(actual_sub, {})
        is_lab = sub_info.get("is_lab", False)
        
        # Don't ask check-in for dismissed slots or breaks
        if not is_tracked and clean_slot.lower() in ignored:
            continue

        p_label = periods[idx] if idx < len(periods) else f"Period {idx + 1}"
        p_time = p_label.replace('\n', ' - ')

        valid_classes.append({
            "period_index": idx,
            "subject": actual_sub,
            "raw_slot": clean_slot,
            "period_label": p_label.split('\n')[0],
            "period_time": p_time,
            "is_tracked": is_tracked,
            "is_lab": is_lab,
            "duration": "2 hours (2 periods)" if is_lab else "1 hour (1 period)"
        })

    return {
        "day_name": day_name,
        "day_timing": today_timing,
        "date_str": now.strftime("%A, %B %d, %Y"),
        "time_str": now.strftime("%I:%M %p"),
        "raw_date": now.strftime("%Y-%m-%d"),
        "classes": valid_classes
    }

def simulate_leave(data, mode="subject", subject_name=None, miss_count=1, day_name=None):
    subjects = data.get("subjects", {})
    target = data.get("minimum_criteria", 80)
    days = data.get("days", DEFAULT_DAYS)
    timetable = data.get("timetable", DEFAULT_TIMETABLE)
    day_timings = data.get("day_timings", DEFAULT_DAY_TIMINGS)
    
    curr_overall_att = sum(s.get("attended", 0) for s in subjects.values())
    curr_overall_tot = sum(s.get("total", 0) for s in subjects.values())
    curr_overall_metrics = calculate_bunk_metrics(curr_overall_att, curr_overall_tot, target)

    if mode == "full_day":
        if not day_name or day_name not in days:
            day_name = days[0]
        day_idx = days.index(day_name)
        scheduled_row = timetable[day_idx]
        timing_str = day_timings.get(day_name, "08:30 AM - 12:45 PM")
        
        from collections import Counter
        class_counts = Counter()
        for slot in scheduled_row:
            matched = find_subject_match(slot, subjects)
            if matched:
                class_counts[matched] += 1
        
        sim_subjects_impact = []
        sim_overall_tot = curr_overall_tot
        
        for sub, count in class_counts.items():
            info = subjects[sub]
            sub_old_att = info.get("attended", 0)
            sub_old_tot = info.get("total", 0)
            sub_new_tot = sub_old_tot + count
            
            old_m = calculate_bunk_metrics(sub_old_att, sub_old_tot, target)
            new_m = calculate_bunk_metrics(sub_old_att, sub_new_tot, target)
            
            sim_overall_tot += count
            sim_subjects_impact.append({
                "subject": sub,
                "periods_missed": count,
                "old_pct": old_m["percentage"],
                "new_pct": new_m["percentage"],
                "drop": round(new_m["percentage"] - old_m["percentage"], 2),
                "status": new_m["status"]
            })
            
        sim_overall_metrics = calculate_bunk_metrics(curr_overall_att, sim_overall_tot, target)
        overall_drop = round(sim_overall_metrics["percentage"] - curr_overall_metrics["percentage"], 2)
        
        return {
            "mode": "full_day",
            "day_name": day_name,
            "day_timing": timing_str,
            "total_periods_missed": sum(class_counts.values()),
            "current_overall": curr_overall_metrics,
            "simulated_overall": sim_overall_metrics,
            "overall_drop": overall_drop,
            "subjects_impact": sim_subjects_impact,
            "will_breach_overall": sim_overall_metrics["percentage"] < target
        }
    else:
        if not subject_name or subject_name not in subjects:
            subject_name = list(subjects.keys())[0]
            
        info = subjects[subject_name]
        is_lab = info.get("is_lab", False)
        effective_miss = miss_count * (2 if is_lab else 1)
        
        old_sub_att = info.get("attended", 0)
        old_sub_tot = info.get("total", 0)
        new_sub_tot = old_sub_tot + effective_miss
        
        old_sub_m = calculate_bunk_metrics(old_sub_att, old_sub_tot, target)
        new_sub_m = calculate_bunk_metrics(old_sub_att, new_sub_tot, target)
        sub_drop = round(new_sub_m["percentage"] - old_sub_m["percentage"], 2)
        
        sim_overall_tot = curr_overall_tot + effective_miss
        sim_overall_m = calculate_bunk_metrics(curr_overall_att, sim_overall_tot, target)
        overall_drop = round(sim_overall_m["percentage"] - curr_overall_metrics["percentage"], 2)
        
        return {
            "mode": "subject",
            "subject": subject_name,
            "is_lab": is_lab,
            "periods_missed": effective_miss,
            "current_subject": old_sub_m,
            "simulated_subject": new_sub_m,
            "subject_drop": sub_drop,
            "current_overall": curr_overall_metrics,
            "simulated_overall": sim_overall_m,
            "overall_drop": overall_drop,
            "will_breach_subject": new_sub_m["percentage"] < target,
            "will_breach_overall": sim_overall_m["percentage"] < target
        }
