import sqlite3

DB = "center.db"
TOTAL_LESSONS = 20


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        grade_level TEXT,
        group_name TEXT,
        fees_paid INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        lesson_no INTEGER,
        status TEXT CHECK(status IN ('present','absent')),
        FOREIGN KEY (student_id) REFERENCES students(id)
    );
    CREATE TABLE IF NOT EXISTS grades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        score REAL,
        max_score REAL DEFAULT 100,
        FOREIGN KEY (student_id) REFERENCES students(id)
    );
    CREATE TABLE IF NOT EXISTS homeworks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_name TEXT,
        title TEXT,
        deadline TEXT
    );
    CREATE TABLE IF NOT EXISTS homework_done (
        student_id INTEGER NOT NULL,
        homework_id INTEGER NOT NULL,
        PRIMARY KEY (student_id, homework_id),
        FOREIGN KEY (student_id) REFERENCES students(id),
        FOREIGN KEY (homework_id) REFERENCES homeworks(id)
    );
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        lesson_date TEXT,
        topic TEXT,
        FOREIGN KEY (student_id) REFERENCES students(id)
    );
    """)
    if con.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        level = "الصف الثالث الثانوي"
        # (code, name, group, fees_paid, score, absent_lessons)
        students = [
            ("23456", "سلمى ماجد", "أ", 1, 95, [5, 12]),
            ("23457", "أحمد علي", "أ", 0, 70, [3, 5, 12, 18]),
            ("23458", "منة الله حسن", "أ", 1, 88, [7]),
            ("23459", "يوسف محمود", "أ", 1, 79, [2, 9, 15]),
            ("23460", "ندى إبراهيم", "أ", 0, 92, []),
            ("23461", "عمر خالد", "ب", 1, 65, [1, 4, 8, 11, 16]),
            ("23462", "هبة السيد", "ب", 1, 84, [6, 13]),
            ("23463", "مصطفى عادل", "ب", 0, 73, [10]),
            ("23464", "رحمة أشرف", "ب", 1, 98, []),
            ("23465", "كريم طارق", "ب", 1, 58, [2, 3, 7, 14, 19, 20]),
        ]
        for code, name, group, fees, score, absent_lessons in students:
            cur = con.execute("INSERT INTO students (code,name,grade_level,group_name,fees_paid) "
                                "VALUES (?,?,?,?,?)", (code, name, level, group, fees))
            sid = cur.lastrowid
            for n in range(1, 21):
                status = "absent" if n in absent_lessons else "present"
                con.execute("INSERT INTO attendance (student_id,lesson_no,status) VALUES (?,?,?)",
                            (sid, n, status))
            con.execute("INSERT INTO grades (student_id,score) VALUES (?,?)", (sid, score))
        con.executemany("INSERT INTO homeworks (group_name,title,deadline) VALUES (?,?,?)", [
            ("أ", "واجب منزلي (حل تمارين الوحدة الثالثة)", "اخر موعد : غدا"),
            ("أ", "اختبار شهري (الوحدة الثانية)", "موعد الاختبار : السبت القادم"),
            ("أ", "مراجعة الوحدة الاولى", "الجمعة القادمة - 7م"),
            ("ب", "واجب منزلي (حل تمارين الوحدة الثانية)", "اخر موعد : بعد غد"),
            ("ب", "اختبار شهري (الوحدة الاولى)", "موعد الاختبار : الأحد القادم"),
        ])
    con.commit()
    con.close()


def get_student(code, name):
    """يرجع الطالب لو الاسم والكود صح، وإلا None"""
    con = db()
    s = con.execute("SELECT * FROM students WHERE code=? AND name=?", (code, name)).fetchone()
    con.close()
    return s


def get_dashboard_data(s, q=""):
    """يرجع كل بيانات الداشبورد للطالب"""
    con = db()
    present = con.execute("SELECT COUNT(*) FROM attendance WHERE student_id=? AND status='present'",
                            (s["id"],)).fetchone()[0]
    absent = con.execute("SELECT COUNT(*) FROM attendance WHERE student_id=? AND status='absent'",
                            (s["id"],)).fetchone()[0]
    g = con.execute("SELECT score, max_score FROM grades WHERE student_id=?", (s["id"],)).fetchone()
    homeworks = con.execute("""
        SELECT h.id, h.title, h.deadline,
                (SELECT COUNT(*) FROM homework_done d
                WHERE d.homework_id = h.id AND d.student_id = ?) AS done
        FROM homeworks h
        WHERE h.group_name = ? AND h.title LIKE ?
    """, (s["id"], s["group_name"], f"%{q}%")).fetchall()
    con.close()
    score, max_score = (g["score"], g["max_score"]) if g else (0, 100)
    return {
        "present": present,
        "absent": absent,
        "total": TOTAL_LESSONS,
        "remaining": TOTAL_LESSONS - present - absent,
        "score": int(score),
        "max_score": int(max_score),
        "homeworks": homeworks,
    }


# ---------------- ميزات الطالب ----------------

def get_student_by_id(student_id):
    con = db()
    s = con.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
    con.close()
    return s


def toggle_homework_done(student_id, homework_id):
    """تعديل: يعلّم الواجب إنه اتسلّم، ولو متعلّم قبل كده يشيل العلامة"""
    con = db()
    old = con.execute("SELECT 1 FROM homework_done WHERE student_id=? AND homework_id=?",
                        (student_id, homework_id)).fetchone()
    if old:
        con.execute("DELETE FROM homework_done WHERE student_id=? AND homework_id=?",
                    (student_id, homework_id))
    else:
        con.execute("INSERT INTO homework_done (student_id, homework_id) VALUES (?,?)",
                    (student_id, homework_id))
    con.commit()
    con.close()


def get_bookings(student_id):
    con = db()
    rows = con.execute("SELECT * FROM bookings WHERE student_id=? ORDER BY lesson_date",
                       (student_id,)).fetchall()
    con.close()
    return rows


def add_booking(student_id, lesson_date, topic):
    """إنشاء: حجز حصة تعويضية"""
    con = db()
    con.execute("INSERT INTO bookings (student_id, lesson_date, topic) VALUES (?,?,?)",
                (student_id, lesson_date, topic))
    con.commit()
    con.close()


def delete_booking(student_id, booking_id):
    """حذف: إلغاء الحجز (بس لو بتاع نفس الطالب)"""
    con = db()
    con.execute("DELETE FROM bookings WHERE id=? AND student_id=?", (booking_id, student_id))
    con.commit()
    con.close()