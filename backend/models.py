from datetime import datetime, date
from backend.extensions import db, login_manager
from werkzeug.security import generate_password_hash, check_password_hash


# =============================================================================
# Tabel asosiasi (many-to-many)
# =============================================================================

user_roles = db.Table(
    "user_roles",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True),
    db.Column("role", db.String(50), primary_key=True),
)


# =============================================================================
# Model: Users
# =============================================================================
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, index=True)  # siswa, pembina, koordinator, wali, admin, kepala, orangtua
    reference_id = db.Column(db.Integer, nullable=True)  # FK ke students.id, pembina.id, dll.
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relasi
    student = db.relationship("Student", backref="user", uselist=False, foreign_keys="Student.user_id")
    audit_logs = db.relationship("AuditLog", backref="user", lazy="dynamic")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_authenticated(self):
        return True

    def is_active_user(self):
        return self.is_active

    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)

    def can_access(self, allowed_roles):
        return self.role in allowed_roles

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


# =============================================================================
# Model: Kelas
# =============================================================================
class Kelas(db.Model):
    __tablename__ = "kelas"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)  # contoh: X-A, XI-IPA-1
    wali_kelas_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    wali_kelas = db.relationship("User", backref="kelas_wali", foreign_keys=[wali_kelas_id])
    students = db.relationship("Student", backref="kelas", lazy="dynamic")

    def __repr__(self):
        return f"<Kelas {self.name}>"


# =============================================================================
# Model: Students
# =============================================================================
class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    nis = db.Column(db.String(50), unique=True, nullable=False, index=True)
    nisn = db.Column(db.String(50), unique=True, nullable=True, index=True)
    name = db.Column(db.String(150), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("kelas.id"), nullable=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, unique=True)
    profile_photo = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    registrations = db.relationship("Registration", backref="student", lazy="dynamic")
    attendances = db.relationship("Attendance", backref="student", lazy="dynamic")
    achievements = db.relationship("Achievement", backref="student", lazy="dynamic")
    parent = db.relationship("Parent", backref="student", uselist=False)

    def __repr__(self):
        return f"<Student {self.nis} - {self.name}>"


# =============================================================================
# Model: Parents (Orang Tua / Wali Santri)
# =============================================================================
class Parent(db.Model):
    __tablename__ = "parents"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(150), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, unique=True)
    relationship = db.Column(db.String(50), default="Ayah/Ibu")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    user = db.relationship("User", backref="parent_profile", foreign_keys=[user_id])

    def __repr__(self):
        return f"<Parent {self.name} for {self.student.name}>"


# =============================================================================
# Model: Extracurriculars
# =============================================================================
class Extracurricular(db.Model):
    __tablename__ = "extracurriculars"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    quota = db.Column(db.Integer, nullable=False, default=30)
    supervisor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)  # pembina
    category = db.Column(db.String(100), nullable=True)  # olahraga, seni, agama, etc.
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    supervisor = db.relationship("User", backref="supervised_ekskul", foreign_keys=[supervisor_id])
    schedules = db.relationship("Schedule", backref="extracurricular", lazy="dynamic", cascade="all, delete-orphan")
    registrations = db.relationship("Registration", backref="extracurricular", lazy="dynamic", cascade="all, delete-orphan")
    sessions = db.relationship("Session", backref="extracurricular", lazy="dynamic", cascade="all, delete-orphan")

    def current_count(self, status="approved"):
        return self.registrations.filter_by(status=status).count()

    def quota_remaining(self, status="approved"):
        return max(0, self.quota - self.current_count(status))

    def __repr__(self):
        return f"<Extracurricular {self.name}>"


# =============================================================================
# Model: Schedules
# =============================================================================
class Schedule(db.Model):
    __tablename__ = "schedules"

    id = db.Column(db.Integer, primary_key=True)
    extracurricular_id = db.Column(db.Integer, db.ForeignKey("extracurriculars.id"), nullable=False)
    day_of_week = db.Column(db.String(20), nullable=False)  # Senin, Selasa, ...
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    location = db.Column(db.String(150), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    sessions = db.relationship("Session", backref="schedule", lazy="dynamic")

    def __repr__(self):
        return f"<Schedule {self.extracurricular.name} {self.day_of_week} {self.start_time}-{self.end_time}>"


# =============================================================================
# Model: Sessions
# =============================================================================
class Session(db.Model):
    __tablename__ = "sessions"

    id = db.Column(db.Integer, primary_key=True)
    extracurricular_id = db.Column(db.Integer, db.ForeignKey("extracurriculars.id"), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey("schedules.id"), nullable=True)
    date = db.Column(db.Date, nullable=False, index=True)
    status = db.Column(db.String(20), default="terjadwal", nullable=False)  # terjadwal, dibuka, selesai, ditutup
    opened_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    opened_at = db.Column(db.DateTime, nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    opener = db.relationship("User", backref="opened_sessions", foreign_keys=[opened_by])
    attendances = db.relationship("Attendance", backref="session", lazy="dynamic", cascade="all, delete-orphan")
    materials = db.relationship("Material", backref="session", lazy="dynamic", cascade="all, delete-orphan")
    achievements = db.relationship("Achievement", backref="session", lazy="dynamic", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Session {self.date} - {self.extracurricular.name} ({self.status})>"


# =============================================================================
# Model: Registrations
# =============================================================================
class Registration(db.Model):
    __tablename__ = "registrations"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    extracurricular_id = db.Column(db.Integer, db.ForeignKey("extracurriculars.id"), nullable=False)
    status = db.Column(db.String(30), default="pending", nullable=False)  # pending, approved, rejected, waiting_list
    registered_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    approver = db.relationship("User", backref="approved_registrations", foreign_keys=[approved_by])

    __table_args__ = (
        db.UniqueConstraint("student_id", "extracurricular_id", name="uq_student_ekskul"),
    )

    def __repr__(self):
        return f"<Registration {self.student.nis} -> {self.extracurricular.name} ({self.status})>"


# =============================================================================
# Model: Attendances
# =============================================================================
class Attendance(db.Model):
    __tablename__ = "attendances"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False)  # hadir, izin, sakit, alpa
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    notes = db.Column(db.Text, nullable=True)

    recorder = db.relationship("User", backref="recorded_attendances", foreign_keys=[recorded_by])

    __table_args__ = (
        db.UniqueConstraint("session_id", "student_id", name="uq_session_student_attendance"),
    )

    def __repr__(self):
        return f"<Attendance {self.student.nis} {self.status} @ session {self.session_id}>"


# =============================================================================
# Model: Materials
# =============================================================================
class Material(db.Model):
    __tablename__ = "materials"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.String(500), nullable=True)
    file_name = db.Column(db.String(255), nullable=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    uploader = db.relationship("User", backref="uploaded_materials", foreign_keys=[uploaded_by])
    file = db.relationship("MaterialFile", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Material {self.title} @ session {self.session_id}>"


# =============================================================================
# Model: MaterialFile (isi berkas disimpan di database agar tidak hilang di serverless)
# =============================================================================
class MaterialFile(db.Model):
    __tablename__ = "material_files"

    material_id = db.Column(db.Integer, db.ForeignKey("materials.id"), primary_key=True)
    data = db.Column(db.LargeBinary, nullable=False)


class LoginAttempt(db.Model):
    """Percobaan login gagal, untuk membatasi tebakan sandi."""
    __tablename__ = "login_attempts"

    id = db.Column(db.Integer, primary_key=True)
    kunci = db.Column(db.String(160), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


# =============================================================================
# Model: Achievements
# =============================================================================
class Achievement(db.Model):
    __tablename__ = "achievements"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id"), nullable=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    score = db.Column(db.Float, nullable=True)
    level = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    recorded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    recorder = db.relationship("User", backref="recorded_achievements", foreign_keys=[recorded_by])

    def __repr__(self):
        return f"<Achievement {self.student.nis} score={self.score} level={self.level}>"


# =============================================================================
# Model: AuditLog
# =============================================================================
class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(100), nullable=False)  # create, update, delete, login, approve, etc.
    table_name = db.Column(db.String(100), nullable=False)
    record_id = db.Column(db.Integer, nullable=True)
    old_values = db.Column(db.Text, nullable=True)
    new_values = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<AuditLog {self.action} on {self.table_name} by {self.user_id}>"


# =============================================================================
# Model: SystemSettings
# =============================================================================
class SystemSetting(db.Model):
    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=True)
    description = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<SystemSetting {self.key}={self.value}>"


# =============================================================================
# Flask-Login user loader
# =============================================================================
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))