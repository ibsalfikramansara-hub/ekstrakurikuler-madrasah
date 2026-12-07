"""
Modul Export & Import Data ke/dari file initial_data.json.
Digunakan untuk backup database dan seeding otomatis di lingkungan serverless.
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime, time

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

JSON_FILE = ROOT_DIR / "instance" / "backup_data.json"  # di luar git: berisi data pribadi

from backend.app import create_app
from backend.extensions import db
from backend.models import (
    User, Student, Kelas, Extracurricular, Schedule,
    SystemSetting, Parent, Registration
)


def export_to_json(filepath=None):
    if filepath is None:
        filepath = JSON_FILE

    app = create_app()
    with app.app_context():
        data = {
            "metadata": {
                "exported_at": datetime.utcnow().isoformat(),
                "app": "Sistem Informasi Ekstrakurikuler Madrasah",
                "version": "1.0.0"
            },
            "users": [],
            "kelas": [],
            "students": [],
            "extracurriculars": [],
            "schedules": [],
            "parents": [],
            "system_settings": []
        }

        # 1. Users
        users = User.query.all()
        for u in users:
            data["users"].append({
                "id": u.id,
                "username": u.username,
                "password_hash": u.password_hash,
                "role": u.role,
                "is_active": u.is_active
            })

        # 2. Kelas
        for k in Kelas.query.all():
            data["kelas"].append({
                "id": k.id,
                "name": k.name,
                "wali_username": k.wali_kelas.username if k.wali_kelas else None
            })

        # 3. Students
        for s in Student.query.all():
            data["students"].append({
                "id": s.id,
                "nis": s.nis,
                "nisn": s.nisn,
                "name": s.name,
                "class_name": s.kelas.name if s.kelas else None,
                "username": s.user.username if s.user else None
            })

        # 4. Extracurriculars
        for e in Extracurricular.query.all():
            data["extracurriculars"].append({
                "id": e.id,
                "name": e.name,
                "description": e.description,
                "quota": e.quota,
                "category": e.category,
                "is_active": e.is_active,
                "supervisor_username": e.supervisor.username if e.supervisor else None
            })

        # 5. Schedules
        for sch in Schedule.query.all():
            data["schedules"].append({
                "id": sch.id,
                "ekskul_name": sch.extracurricular.name if sch.extracurricular else None,
                "day_of_week": sch.day_of_week,
                "start_time": sch.start_time.strftime("%H:%M") if sch.start_time else "14:00",
                "end_time": sch.end_time.strftime("%H:%M") if sch.end_time else "16:00",
                "location": sch.location
            })

        # 6. Parents
        for p in Parent.query.all():
            data["parents"].append({
                "id": p.id,
                "name": p.name,
                "phone": p.phone,
                "email": p.email,
                "relationship": p.relationship,
                "student_nis": p.student.nis if p.student else None,
                "username": p.user.username if p.user else None
            })

        # 7. SystemSettings
        for st in SystemSetting.query.all():
            data["system_settings"].append({
                "key": st.key,
                "value": st.value,
                "description": st.description
            })

        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"✅ Data berhasil diekspor ke: {filepath}")
        return True


def import_from_json(filepath=None, db_instance=None):
    if filepath is None:
        filepath = JSON_FILE

    if not os.path.exists(filepath):
        print(f"⚠️ File data {filepath} tidak ditemukan. Melewati import.")
        return False

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    if db_instance is None:
        from backend.extensions import db
        db_instance = db

    # 1. Users
    user_map = {}
    for item in data.get("users", []):
        u = User.query.filter_by(username=item["username"]).first()
        if not u:
            u = User(
                username=item["username"],
                password_hash=item["password_hash"],
                role=item["role"],
                is_active=item.get("is_active", True)
            )
            db_instance.session.add(u)
            db_instance.session.flush()
        user_map[item["username"]] = u
    db_instance.session.commit()

    # 2. Kelas
    kelas_map = {}
    for item in data.get("kelas", []):
        k = Kelas.query.filter_by(name=item["name"]).first()
        wali_u = user_map.get(item.get("wali_username"))
        if not k:
            k = Kelas(
                name=item["name"],
                wali_kelas_id=wali_u.id if wali_u else None
            )
            db_instance.session.add(k)
            db_instance.session.flush()
        kelas_map[item["name"]] = k
    db_instance.session.commit()

    # 3. Students
    student_map = {}
    for item in data.get("students", []):
        s = Student.query.filter_by(nis=item["nis"]).first()
        u = user_map.get(item.get("username"))
        k = kelas_map.get(item.get("class_name"))
        if not s:
            s = Student(
                nis=item["nis"],
                nisn=item.get("nisn"),
                name=item["name"],
                class_id=k.id if k else None,
                user_id=u.id if u else None
            )
            db_instance.session.add(s)
            db_instance.session.flush()
        student_map[item["nis"]] = s
    db_instance.session.commit()

    # 4. Extracurriculars
    ekskul_map = {}
    for item in data.get("extracurriculars", []):
        e = Extracurricular.query.filter_by(name=item["name"]).first()
        sp = user_map.get(item.get("supervisor_username"))
        if not e:
            e = Extracurricular(
                name=item["name"],
                description=item.get("description"),
                quota=item.get("quota", 30),
                category=item.get("category"),
                is_active=item.get("is_active", True),
                supervisor_id=sp.id if sp else None
            )
            db_instance.session.add(e)
            db_instance.session.flush()
        ekskul_map[item["name"]] = e
    db_instance.session.commit()

    # 5. Schedules
    for item in data.get("schedules", []):
        e = ekskul_map.get(item.get("ekskul_name"))
        if e:
            st = datetime.strptime(item.get("start_time", "14:00"), "%H:%M").time()
            et = datetime.strptime(item.get("end_time", "16:00"), "%H:%M").time()
            exist = Schedule.query.filter_by(extracurricular_id=e.id, day_of_week=item["day_of_week"]).first()
            if not exist:
                sch = Schedule(
                    extracurricular_id=e.id,
                    day_of_week=item["day_of_week"],
                    start_time=st,
                    end_time=et,
                    location=item.get("location")
                )
                db_instance.session.add(sch)
    db_instance.session.commit()

    # 6. Parents
    for item in data.get("parents", []):
        s = student_map.get(item.get("student_nis"))
        u = user_map.get(item.get("username"))
        if s:
            p = Parent.query.filter_by(student_id=s.id).first()
            if not p:
                p = Parent(
                    student_id=s.id,
                    name=item["name"],
                    phone=item.get("phone"),
                    email=item.get("email"),
                    relationship=item.get("relationship", "Orang Tua"),
                    user_id=u.id if u else None
                )
                db_instance.session.add(p)
    db_instance.session.commit()

    # 7. SystemSettings
    for item in data.get("system_settings", []):
        st = SystemSetting.query.filter_by(key=item["key"]).first()
        if not st:
            st = SystemSetting(
                key=item["key"],
                value=item["value"],
                description=item.get("description")
            )
            db_instance.session.add(st)
    db_instance.session.commit()

    print(f"✅ Data dari {filepath} berhasil diimpor ke database!")
    return True


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "export"
    if action == "import":
        app = create_app()
        with app.app_context():
            db.create_all()
            import_from_json()
    else:
        export_to_json()

