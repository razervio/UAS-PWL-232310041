# train.py
import os
import pickle
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "dataset", "drug_reviews_sentiment_dataset.csv")
MODEL_DIR = os.path.join(BASE_DIR, "model")


def get_cleaned_dataframe():
    if not os.path.exists(CSV_PATH):
        print(f"[ERROR] File CSV tidak ditemukan di: {os.path.abspath(CSV_PATH)}")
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
            return pd.DataFrame()

        header = clean_rows[0]
        df = pd.DataFrame(clean_rows[1:], columns=header)
        df.columns = df.columns.str.strip()

        required_cols = {"drug_name", "review_text", "sentiment"}
        if not required_cols.issubset(set(df.columns)):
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


def main():
    print("=" * 60)
    print("TRAINING MODEL SENTIMEN ULASAN OBAT")
    print("=" * 60)

    df = get_cleaned_dataframe()
    if df.empty:
        print("[FATAL] Dataset kosong/gagal dimuat. Training dibatalkan.")
        return

    df["sentiment"] = df["sentiment"].str.strip().str.capitalize()
    df = df[df["sentiment"].isin(["Positive", "Negative", "Neutral"])]

    print(f"[INFO] Total data valid untuk training: {len(df)} baris")
    print(f"[INFO] Distribusi label:\n{df['sentiment'].value_counts()}")

    X = df["review_text"]
    y = df["sentiment"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    tfidf = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        stop_words="english",
        min_df=1,
    )
    X_train_vec = tfidf.fit_transform(X_train)
    X_test_vec = tfidf.transform(X_test)

    model = MultinomialNB()
    model.fit(X_train_vec, y_train)

    y_pred = model.predict(X_test_vec)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n[RESULT] Akurasi pada data uji: {acc:.2%}")
    print("\n[RESULT] Classification Report:")
    print(classification_report(y_test, y_pred, zero_division=0))

    os.makedirs(MODEL_DIR, exist_ok=True)
    with open(os.path.join(MODEL_DIR, "naive_bayes_model.pkl"), "wb") as f:
        pickle.dump(model, f)
    with open(os.path.join(MODEL_DIR, "tfidf_vectorizer.pkl"), "wb") as f:
        pickle.dump(tfidf, f)

    print(f"\n[OK] Model tersimpan di: {MODEL_DIR}/naive_bayes_model.pkl")
    print(f"[OK] Vectorizer tersimpan di: {MODEL_DIR}/tfidf_vectorizer.pkl")
    print("\nSelesai. Sekarang kamu bisa jalankan: python app.py")
    
if __name__ == "__main__":
    main()  