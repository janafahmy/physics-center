from flask import Flask, render_template, request, redirect, session
from database import (init_db, get_student, get_student_by_id, get_dashboard_data,
                        toggle_homework_done, get_bookings, add_booking, delete_booking)

app = Flask(__name__)
app.secret_key = "physics-center-secret"


def grade_label(score, max_score):
    p = score / max_score * 100
    if p >= 85:
        return "ممتاز"
    if p >= 75:
        return "جيد جدا"
    if p >= 65:
        return "جيد"
    return "مقبول"


@app.route("/")
def login():
    return render_template("login.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    # تسجيل الدخول
    if request.method == "POST":
        name = request.form.get("اسم الطالب", "").strip()
        code = request.form.get("كود الطالب", "").strip()
        s = get_student(code, name)
        if s is None:
            return 'الاسم أو الكود غير صحيح. <a href="/">رجوع</a>', 401
        session["student_id"] = s["id"]
        return redirect("/dashboard")

    # عرض الداشبورد
    if "student_id" not in session:
        return redirect("/")
    s = get_student_by_id(session["student_id"])
    q = request.args.get("q", "").strip()          # بحث في الواجبات
    data = get_dashboard_data(s, q)
    label = grade_label(data["score"], data["max_score"])
    return render_template("dashboard.html", s=s, label=label, q=q,
                           bookings=get_bookings(s["id"]), **data)


@app.route("/homework/toggle", methods=["POST"])
def homework_toggle():
    if "student_id" in session:
        toggle_homework_done(session["student_id"], int(request.form["homework_id"]))
    return redirect("/dashboard")


@app.route("/booking/add", methods=["POST"])
def booking_add():
    if "student_id" in session:
        add_booking(session["student_id"], request.form["lesson_date"],
                    request.form["topic"].strip())
    return redirect("/dashboard")


@app.route("/booking/delete", methods=["POST"])
def booking_delete():
    if "student_id" in session:
        delete_booking(session["student_id"], int(request.form["booking_id"]))
    return redirect("/dashboard")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)