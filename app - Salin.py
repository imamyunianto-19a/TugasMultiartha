import os
import pandas as pd
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "secret123"
app.config["UPLOAD_FOLDER"] = "uploads"

# pastikan folder uploads ada
if not os.path.exists(app.config["UPLOAD_FOLDER"]):
    os.makedirs(app.config["UPLOAD_FOLDER"])


@app.route("/", methods=["GET", "POST"])
def index():
    data = None
    text_content = None

    if request.method == "POST":
        if "file" not in request.files:
            flash("Tidak ada file yang diupload")
            return redirect(request.url)

        file = request.files["file"]
        if file.filename == "":
            flash("Nama file kosong!")
            return redirect(request.url)

        filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(filepath)

        # cek tipe file
        if file.filename.endswith(".csv"):
            try:
                data = pd.read_csv(filepath)
            except Exception as e:
                flash(f"Error membaca CSV: {e}")
        elif file.filename.endswith(".txt"):
            with open(filepath, "r", encoding="utf-8") as f:
                text_content = f.read()
        else:
            flash("Format file tidak didukung. Upload .csv atau .txt")

    return render_template("index.html", data=data, text_content=text_content)


if __name__ == "__main__":
    app.run(debug=True)
