import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder


INPUT_FILE = "dataset_addestramento_reale_aug.csv"
MODEL_FILE = "modello_consegna.pkl"

def train():
    print(f"[INFO] Caricamento dataset da {INPUT_FILE}...")
    try:
        df = pd.read_csv(INPUT_FILE)
    except FileNotFoundError:
        print("[ERRORE] File dataset non trovato. Esegui prima lo script di generazione!")
        return

    X = df.drop('label', axis=1)
    y = df['label']

    label_mapping = {
        'VERY_POSITIVE': 0,
        'POSITIVE': 1,
        'MEDIUM': 2,
        'NEGATIVE': 3,
        'VERY_NEGATIVE': 4
    }
    
    # mappatura
    y_encoded = y.map(label_mapping)
    
    # Verifica che non ci siano valori NaN
    if y_encoded.isnull().any():
        print("[ERRORE] Trovate etichette non riconosciute nel dataset!")
        return

    print(f"[INFO] Dataset caricato: {X.shape[0]} campioni, {X.shape[1]} features.")

    # Split Train/Test (80% training, 20% test)
    X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42)

    # --- ADDESTRAMENTO MODELLO ---
    print("[INFO] Avvio addestramento Random Forest...")
    clf = RandomForestClassifier(
        n_estimators=100,  # Numero di alberi
        max_depth=15,      # Profondità massima 
        random_state=42,
        n_jobs=-1          # Usa tutti i core della CPU
    )
    
    clf.fit(X_train, y_train)

    # --- VALUTAZIONE ---
    print("\n[INFO] Valutazione Modello:")
    y_pred = clf.predict(X_test)
    
    # mapping numeri -> etichette
    target_names = ['VERY_POSITIVE', 'POSITIVE', 'MEDIUM', 'NEGATIVE', 'VERY_NEGATIVE']
    print(classification_report(y_test, y_pred, target_names=target_names))

    # --- SALVATAGGIO ---
    print(f"[INFO] Salvataggio modello in {MODEL_FILE}...")
    joblib.dump(clf, MODEL_FILE)
    print("[SUCCESS] Modello pronto per l'uso.")

if __name__ == "__main__":
    train()