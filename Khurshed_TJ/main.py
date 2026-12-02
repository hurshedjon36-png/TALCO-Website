

from flask import Flask, render_template, request, redirect, url_for, session
from database import create_tables, connect_db
import os
import secrets
from datetime import datetime

app = Flask(__name__, static_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Shared")), static_url_path="/static")
app.secret_key = "spekan-local-secret-key"

create_tables()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/data")
def data():
    con = connect_db()
    cursor = con.cursor()

    cursor.execute("""
        SELECT id, nk, nv, si, fe, mk, sr, data
        FROM spekan
        ORDER BY nk, nv
    """)

    records = cursor.fetchall()
    con.close()

    return render_template("data.html", records=records)


def read_txt_file(text):
    # Хориҷ кардани фосилаҳо ва сатрҳои холӣ
    text = "".join(text.split())

    if not text:
        raise ValueError("Файл холӣ аст!")

    if len(text) % 16 != 0:
        raise ValueError(
            "Ҳаҷми файл нодуруст аст. Ҳар сабт бояд 16 аломат дошта бошад."
        )

    records = []

    for position in range(0, len(text), 16):
        part = text[position:position + 16]

        si_text = part[0:4]
        fe_text = part[4:8]
        mk = part[8:12]
        sr_text = part[12:16]

        si = float(si_text.replace(",", "."))
        fe = float(fe_text.replace(",", "."))
        sr = float(sr_text.replace(",", "."))

        # Агар SI ё FE сифр бошад, ҳар ду сифр мешаванд
        if si == 0 or fe == 0:
            si = 0
            fe = 0

        records.append((si, fe, mk, sr))

    return records


def save_records(records, date_value, replace=False):
    con = connect_db()
    cursor = con.cursor()

    if replace:
        cursor.execute(
            "DELETE FROM spekan WHERE data = ?",
            (date_value,)
        )

    for index, record in enumerate(records):
        nk = (index // 100) + 1
        nv = "{:03d}".format((index % 100) + 1)

        si, fe, mk, sr = record

        cursor.execute("""
            INSERT INTO spekan (nk, nv, si, fe, mk, sr, data)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (nk, nv, si, fe, mk, sr, date_value))

    con.commit()
    con.close()


@app.route("/import", methods=["GET", "POST"])
def import_data():
    if request.method == "GET":
        return render_template("import.html")

    uploaded_file = request.files.get("file")
    date_input = request.form.get("data")

    if not uploaded_file or uploaded_file.filename == "":
        return render_template(
            "import.html",
            message="Файли TXT интихоб нашудааст!"
        )

    if not date_input:
        return render_template(
            "import.html",
            message="Сана интихоб нашудааст!"
        )

    try:
        date_value = datetime.strptime(
            date_input, "%Y-%m-%d"
        ).strftime("%d.%m.%Y")

        raw_data = uploaded_file.read()

        try:
            text = raw_data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw_data.decode("cp1251")

        records = read_txt_file(text)

        con = connect_db()
        cursor = con.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM spekan WHERE data = ?",
            (date_value,)
        )
        existing = cursor.fetchone()[0]
        con.close()

        if existing > 0:
            token = secrets.token_hex(16)

            os.makedirs("uploads", exist_ok=True)

            with open(
                os.path.join("uploads", token + ".txt"),
                "w",
                encoding="utf-8"
            ) as file:
                file.write(text)

            session["pending_token"] = token
            session["pending_date"] = date_value

            return render_template(
                "import.html",
                duplicate=True,
                date_value=date_value,
                existing=existing
            )

        save_records(records, date_value)

        return render_template(
            "import.html",
            message="Маълумот бомуваффақият ворид шуд!",
            success=True,
            total=len(records)
        )

    except Exception as error:
        return render_template(
            "import.html",
            message="Хатогӣ: " + str(error)
        )


@app.route("/confirm_import", methods=["POST"])
def confirm_import():
    action = request.form.get("action")
    token = session.get("pending_token")
    date_value = session.get("pending_date")

    if not token or not date_value:
        return redirect(url_for("import_data"))

    file_path = os.path.join("uploads", token + ".txt")

    if action == "yes":
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                text = file.read()

            records = read_txt_file(text)
            save_records(records, date_value, replace=True)

            message = "Маълумоти пешина нест карда шуд ва маълумоти нав ворид гардид."

            return render_template(
                "import.html",
                message=message,
                success=True,
                total=len(records)
            )

        except Exception as error:
            return render_template(
                "import.html",
                message="Хатогӣ: " + str(error)
            )

        finally:
            if os.path.exists(file_path):
                os.remove(file_path)
            session.pop("pending_token", None)
            session.pop("pending_date", None)

    if os.path.exists(file_path):
        os.remove(file_path)

    session.pop("pending_token", None)
    session.pop("pending_date", None)

    return render_template(
        "import.html",
        message="Воридкунии маълумот бекор карда шуд."
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
