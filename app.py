import os
import pandas as pd
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, redirect, flash, url_for, session
import io, base64

# === AI import ===
from dotenv import load_dotenv
from openai import OpenAI

# Load API Key
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = Flask(__name__)
app.secret_key = "secret123"
app.config["UPLOAD_FOLDER"] = "uploads"

if not os.path.exists(app.config["UPLOAD_FOLDER"]):
    os.makedirs(app.config["UPLOAD_FOLDER"])


@app.route("/", methods=["GET", "POST"])
def home():
    preview = None
    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == "":
            flash("Silakan pilih file untuk diupload")
            return redirect(request.url)

        filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(filepath)

        session["uploaded_file"] = filepath  # simpan path di session

        # Preview
        if file.filename.endswith(".csv"):
            try:
                df = pd.read_csv(filepath)
                preview = df.head(5).to_html(classes="table table-striped", index=False)
            except:
                flash("Gagal membaca CSV")
        elif file.filename.endswith(".txt"):
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
                preview = f"<pre>{content[:500]}...</pre>"

        return redirect(url_for("dashboard"))

    return render_template("home.html", preview=preview)


@app.route("/dashboard")
def dashboard():
    filepath = session.get("uploaded_file")
    if not filepath or not os.path.exists(filepath):
        flash("Belum ada file diupload")
        return redirect(url_for("home"))

    data, text_content = None, None
    line_chart, bar_chart = None, None
    analysis_summary, analysis_insight = None, None

    # === CSV ===
    if filepath.endswith(".csv"):
        data = pd.read_csv(filepath)
        required_cols = ["Tahun", "Inflasi", "Suku_Bunga", "Cadangan_Devisa", "Transaksi"]
        if all(col in data.columns for col in required_cols):
            # Line Chart
            plt.figure(figsize=(6,4))
            plt.plot(data["Tahun"], data["Inflasi"], marker="o", label="Inflasi")
            plt.plot(data["Tahun"], data["Suku_Bunga"], marker="s", label="Suku Bunga")
            plt.title("Tren Inflasi & Suku Bunga")
            plt.xlabel("Tahun")
            plt.ylabel("Persentase (%)")
            plt.legend()
            plt.tight_layout()
            buf = io.BytesIO()
            plt.savefig(buf, format="png")
            buf.seek(0)
            line_chart = base64.b64encode(buf.getvalue()).decode("utf-8")
            buf.close()
            plt.close()

            # Bar Chart
            plt.figure(figsize=(6,4))
            x = range(len(data["Tahun"]))
            plt.bar(x, data["Cadangan_Devisa"], width=0.4, label="Cadangan Devisa")
            plt.bar([i+0.4 for i in x], data["Transaksi"], width=0.4, label="Transaksi")
            plt.xticks([i+0.2 for i in x], data["Tahun"])
            plt.title("Cadangan Devisa & Transaksi")
            plt.xlabel("Tahun")
            plt.ylabel("Nilai")
            plt.legend()
            plt.tight_layout()
            buf = io.BytesIO()
            plt.savefig(buf, format="png")
            buf.seek(0)
            bar_chart = base64.b64encode(buf.getvalue()).decode("utf-8")
            buf.close()
            plt.close()

    # === TXT + GPT ===
    elif filepath.endswith(".txt"):
        with open(filepath, "r", encoding="utf-8") as f:
            text_content = f.read()

        try:
            prompt = f"""
            Ringkas dan jelaskan isi laporan ini secara singkat untuk manajemen Bank Indonesia.

            Laporan:
            {text_content}
            """

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Kamu adalah analis ekonomi."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=400
            )
            result = response.choices[0].message.content
            parts = result.split("\n")
            analysis_summary = " ".join(parts[:3])
            analysis_insight = "\n".join(parts[3:]) if len(parts) > 3 else "Tidak ada insight tambahan."
        except Exception as e:
            flash(f"Gagal analisis GPT: {e}")

    return render_template("dashboard.html",
                           data=data,
                           text_content=text_content,
                           line_chart=line_chart,
                           bar_chart=bar_chart,
                           analysis_summary=analysis_summary,
                           analysis_insight=analysis_insight)
