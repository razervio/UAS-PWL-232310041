# app.py
from flask import Flask, render_template, request, jsonify
import pickle
import os
import pandas as pd

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "dataset", "drug_reviews_sentiment_dataset.csv")
MODEL_PATH = os.path.join(BASE_DIR, "model", "naive_bayes_model.pkl")
VECTORIZER_PATH = os.path.join(BASE_DIR, "model", "tfidf_vectorizer.pkl")

model = None
tfidf = None
MODEL_LOAD_ERROR = None

# Memuat model Naive Bayes dan TF-IDF Vectorizer ("Otak" AI)
try:
    with open(MODEL_PATH, "rb") as f:
        model = pickle.load(f)
    with open(VECTORIZER_PATH, "rb") as f:
        tfidf = pickle.load(f)
    print("[OK] Model dan vectorizer berhasil dimuat.")
except FileNotFoundError:
    MODEL_LOAD_ERROR = (
        "File model tidak ditemukan di folder model/. "
        "Jalankan 'python train.py' terlebih dahulu untuk membuat model."
    )
    print(f"[ERROR] {MODEL_LOAD_ERROR}")
except Exception as e:
    MODEL_LOAD_ERROR = f"Gagal memuat model: {e}"
    print(f"[ERROR] {MODEL_LOAD_ERROR}")

def get_cleaned_dataframe():
    """Membaca dataset dan membuang baris duplikat header serta kolom kosong gaib akibat Excel."""
    if not os.path.exists(CSV_PATH):
        print(f"[ERROR] File CSV tidak ditemukan di: {os.path.abspath(CSV_PATH)}")
        print(f"[INFO]  Working directory saat ini : {os.getcwd()}")
        return pd.DataFrame()

    try:
        clean_rows = []
        with open(CSV_PATH, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if not line.strip() or line.strip().startswith(";;;;"):
                    continue
                parts = line.split(";")
                if len(parts) >= 6:
                    clean_rows.append([p.strip() for p in parts[:6]])

        if not clean_rows:
            print("[ERROR] File CSV kosong atau tidak memiliki format yang sesuai.")
            return pd.DataFrame()

        header = clean_rows[0]
        df = pd.DataFrame(clean_rows[1:], columns=header)
        df.columns = df.columns.str.strip()

        required_cols = {"drug_name", "review_text", "sentiment"}
        if not required_cols.issubset(set(df.columns)):
            missing = required_cols - set(df.columns)
            print(f"[ERROR] Kolom wajib tidak ditemukan di CSV: {missing}")
            return pd.DataFrame()

        df = df[df["drug_name"].str.lower() != "drug_name"]
        df = df[df["drug_name"].str.lower() != "nan"]
        df = df[df["drug_name"].str.strip() != ""]
        df = df[df["review_text"].str.strip() != ""]
        df = df[df["sentiment"].str.strip() != ""]

        for col in df.columns:
            df[col] = df[col].astype(str).str.strip()

        df = df.drop_duplicates(subset=["review_id"], keep="first")
        return df.reset_index(drop=True)

    except Exception as e:
        print(f"[ERROR] Gagal memproses pembersihan CSV: {e}")
        return pd.DataFrame()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/get_drugs", methods=["GET"])
def get_drugs():
    """Endpoint API untuk menyuplai daftar nama obat unik ke dropdown Page 1."""
    df = get_cleaned_dataframe()
    if df.empty:
        return jsonify({
            "error": "Dataset tidak ditemukan atau kosong. "
                     "Pastikan file ada di dataset/drug_reviews_sentiment_dataset.csv"
        }), 500

    drugs = df["drug_name"].unique()
    clean_drugs = sorted(
        str(d) for d in drugs if d and str(d).lower() != "nan" and str(d).strip() != ""
    )
    return jsonify(clean_drugs)


@app.route("/api/get_drug_details", methods=["POST"])
def get_drug_details():
    """Endpoint API untuk mengambil semua record data ulasan pasien berdasarkan pilihan obat."""
    data = request.get_json() or {}
    selected_drug = data.get("drug", "").strip()

    if not selected_drug:
        return jsonify({"error": "Nama obat tidak boleh kosong"}), 400

    df = get_cleaned_dataframe()
    if df.empty:
        return jsonify({"error": "Dataset kosong atau gagal dimuat"}), 404

    try:
        df_filtered = df[df["drug_name"].str.lower() == selected_drug.lower()].copy()
        if df_filtered.empty:
            return jsonify({
                "reviews": [],
                "stats": {"avg_rating": 0, "positive_count": 0, "negative_count": 0, "neutral_count": 0},
            })

        df_filtered["rating"] = pd.to_numeric(df_filtered["rating"], errors="coerce")
        avg_rating = df_filtered["rating"].dropna().mean()
        avg_rating = round(float(avg_rating), 2) if pd.notna(avg_rating) else 0.0

        sentiments = df_filtered["sentiment"].astype(str).str.strip().str.capitalize()
        stats = {
            "avg_rating": avg_rating,
            "positive_count": int((sentiments == "Positive").sum()),
            "negative_count": int((sentiments == "Negative").sum()),
            "neutral_count": int((sentiments == "Neutral").sum()),
        }

        reviews_list = []
        for _, row in df_filtered.iterrows():
            rating_val = row.get("rating", "-")
            reviews_list.append({
                "review_id": str(row.get("review_id", "-")),
                "manufacturer": str(row.get("manufacturer", "-")),
                "review_text": str(row.get("review_text", "-")),
                "rating": "-" if pd.isna(rating_val) else str(rating_val),
                "sentiment": str(row.get("sentiment", "-")).strip().upper(),
            })

        return jsonify({"reviews": reviews_list, "stats": stats})

    except Exception as e:
        print(f"[ERROR] /api/get_drug_details: {e}")
        return jsonify({"error": "Terjadi kesalahan internal saat mengambil detail obat"}), 500


@app.route("/predict", methods=["POST"])
def predict():
    """Endpoint API untuk melakukan klasifikasi sentimen otomatis menggunakan Naive Bayes."""
    if model is None or tfidf is None:
        return jsonify({"error": MODEL_LOAD_ERROR or "Model belum siap"}), 503

    data = request.get_json() or {}
    ulasan = data.get("review", "").strip()
    obat = data.get("drug", "")

    if not ulasan:
        return jsonify({"error": "Teks ulasan kosong, sistem tidak bisa memprediksi!"}), 400

    try:
        transformed_text = tfidf.transform([ulasan])
        prediction = model.predict(transformed_text)[0]

        confidence = None
        if hasattr(model, "predict_proba"):
            proba = model.predict_proba(transformed_text)[0]
            confidence = round(float(max(proba)) * 100, 1)

        return jsonify({
            "drug_selected": obat,
            "original_review": ulasan,
            "sentiment_prediction": prediction,
            "confidence": confidence,
        })
    except Exception as e:
        print(f"[ERROR] /predict: {e}")
        return jsonify({"error": "Gagal melakukan prediksi"}), 500


@app.route("/api/health", methods=["GET"])
def health():
    """Endpoint kecil untuk cek cepat apakah dataset & model sudah siap."""
    df = get_cleaned_dataframe()
    return jsonify({
        "dataset_loaded": not df.empty,
        "dataset_rows": int(len(df)),
        "model_loaded": model is not None,
        "model_error": MODEL_LOAD_ERROR,
    })


if __name__ == "__main__":
    app.run(debug=True)