from flask import Flask, render_template, request, jsonify
import pandas as pd
import os

from percentage_calculator import calculate_percentage
from report_generator import generate_report
from attendance_manager import (
    increase_total_classes,
    mark_attendance,
    setup_subject_file
)

app = Flask(__name__)

EXCEL_FOLDER = "excel"
STUDENTS_FILE = "students.xlsx"


@app.route("/")
def home():
    subjects = []

    try:
        with open("Subjects.txt", "r") as file:
            subjects = [line.strip() for line in file if line.strip()]
    except:
        pass

    return render_template("index.html", subjects=subjects)


@app.route("/start_scanner", methods=["POST"])
def start_scanner():
    subject = request.form.get("subject") or request.json.get("subject")

    if not subject:
        return jsonify({
            "success": False,
            "message": "Please select subject"
        })

    subject = subject.strip()

    try:
        setup_subject_file(subject)
        increase_total_classes(subject)

        return jsonify({
            "success": True,
            "message": f"Scanner started for {subject}"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/mark_attendance", methods=["POST"])
def mark_student_attendance():
    data = request.get_json()

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request"
        })

    srn = data.get("srn")
    subject = data.get("subject")

    if not srn or not subject:
        return jsonify({
            "success": False,
            "message": "SRN and subject required"
        })

    srn = str(srn).strip()
    subject = str(subject).strip()

    if not os.path.exists(STUDENTS_FILE):
        return jsonify({
            "success": False,
            "message": "students.xlsx not found"
        })

    students_df = pd.read_excel(STUDENTS_FILE)
    students_df.columns = students_df.columns.astype(str).str.strip()

    if "SRN" not in students_df.columns or "Name" not in students_df.columns:
        return jsonify({
            "success": False,
            "message": "students.xlsx must contain SRN and Name columns"
        })

    student = students_df[
        students_df["SRN"].astype(str).str.strip() == srn
    ]

    if student.empty:
        return jsonify({
            "success": False,
            "message": f"Student not found: {srn}"
        })

    name = student.iloc[0]["Name"]

    try:
        marked = mark_attendance(srn, name, subject)

        if marked:
            return jsonify({
                "success": True,
                "message": f"Attendance marked: {name}"
            })

        return jsonify({
            "success": False,
            "message": "Student not found in subject file"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/calculate_percentage")
def percentage():
    calculate_percentage()

    return jsonify({
        "success": True,
        "message": "Percentage Calculated"
    })


@app.route("/generate_report")
def report():
    generate_report()

    return jsonify({
        "success": True,
        "message": "Report Generated"
    })


@app.route("/view_attendance")
def view_attendance():
    subjects = []

    try:
        with open("Subjects.txt", "r") as file:
            subjects = [line.strip() for line in file if line.strip()]
    except:
        pass

    return render_template("select_subject.html", subjects=subjects)


@app.route("/subject_attendance/<subject>")
def subject_attendance(subject):
    file_path = os.path.join(EXCEL_FOLDER, f"{subject}.xlsx")

    if not os.path.exists(file_path):
        return "Subject File Not Found"

    df = pd.read_excel(file_path)

    data = df.to_dict(orient="records")

    total_students = len(df)

    present_students = (df["Attended"] > 0).sum()
    absent_students = (df["Attended"] == 0).sum()

    attendance_rate = 0

    if total_students > 0:
        attendance_rate = round((present_students / total_students) * 100, 2)

    return render_template(
        "attendance.html",
        data=data,
        subject=subject,
        total_students=total_students,
        present_students=present_students,
        absent_students=absent_students,
        attendance_rate=attendance_rate
    )


if __name__ == "__main__":
    app.run(debug=True)