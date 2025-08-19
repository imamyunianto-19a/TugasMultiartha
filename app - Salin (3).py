import os
import pandas as pd
import matplotlib.pyplot as plt
from flask import Flask, render_template, request, redirect, flash
import io, base64

# ====== NEW: Import AI ======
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
def index():
    data = None
    text_content = None
    line_chart = None
    bar_chart = None
    analysis_summary = None
    analysis_insight = None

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

        # ==== CSV Handling ====
        if file.filename.endswith(".csv"):
            try:
                data = pd.read_csv(filepath)
                required_cols = ["Tahun", "Inflasi", "Suku_Bunga", "Cadangan_Devisa", "Transaksi"]
                if all(col in data.columns for col in required_cols):

                    # Grafik Garis (Inflasi & Suku_Bunga)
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

                    # Grafik Batang (Cadangan Devisa & Transaksi)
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

                else:
                    flash(f"CSV harus mengandung kolom: {required_cols}")
            except Exception as e:
                flash(f"Error membaca CSV: {e}")

        # ==== TXT Handling + GPT Analysis ====
        elif file.filename.endswith(".txt"):
            with open(filepath, "r", encoding="utf-8") as f:
                text_content = f.read()

            try:
                # Prompt ke GPT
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

                analysis_result = response.choices[0].message.content

                # Pisahkan jadi ringkasan + insight (heuristik sederhana)
                parts = analysis_result.split("\n")
                analysis_summary = " ".join(parts[:3])  # ambil 3 baris pertama
                analysis_insight = "\n".join(parts[3:]) if len(parts) > 3 else "Tidak ada insight tambahan."

            except Exception as e:
                flash(f"Gagal analisis dengan GPT: {e}")

        else:
            flash("Format file tidak didukung. Upload .csv atau .txt")

    return render_template("index.html",
                           data=data,
                           text_content=text_content,
                           line_chart=line_chart,
                           bar_chart=bar_chart,
                           analysis_summary=analysis_summary,
                           analysis_insight=analysis_insight)


if __name__ == "__main__":
    app.run(debug=True)
