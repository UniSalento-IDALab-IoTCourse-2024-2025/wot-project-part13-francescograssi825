# FastGo AI Training Module

Questo modulo contiene gli script necessari per generare i dataset di addestramento (partendo da acquisizioni reali e aumentandole sinteticamente), addestrare il modello di Machine Learning e generare scenari di test per la verifica del sistema.

## Struttura del Repository

.
├── generate_training_dataset.py     # Genera il CSV di training dai dati grezzi
├── train_model.py                   # Addestra il Random Forest e salva il .pkl
├── generate_test_json.py            # Crea file JSON simulati per testare l'inferenza
├── dataset_addestramento_reale_aug.csv # (Output) Dataset generato
├── requirements.txt                 # Dipendenze Python
└── README.md                        # Documentazione

## Prerequisiti

Assicurarsi di aver installato le librerie necessarie:

pip install -r requirements.txt

Nota: Questo modulo richiede che nella cartella superiore esista la directory con i dati grezzi acquisiti dal sensore:
../Sensore/CAMPIONI_ACQUISITI/

## Flusso di Lavoro

Seguire questi passaggi in ordine per creare il modello.

### 1. Generazione del Dataset (Training Data)
Lo script `generate_training_dataset.py` legge i file JSON reali, converte le unità grezze in unità fisiche (g, dps, Gauss) e applica tecniche di Data Augmentation (rumore, rotazione, drift termico) per creare un dataset bilanciato.

Esecuzione:
python3 generate_training_dataset.py

Output:
Genera il file `dataset_addestramento_reale_aug.csv` contenente le feature statistiche (media, std, rms, min, max) per ogni asse e sensore.

### 2. Addestramento del Modello (Training)
Lo script `train_model.py` carica il CSV generato, divide i dati in Training Set (80%) e Test Set (20%), addestra un classificatore Random Forest e valuta le prestazioni.

Esecuzione:
python3 train_model.py

Output:
Salva il modello serializzato nel file `modello_consegna.pkl`. Questo file deve essere poi copiato nella cartella di inferenza per essere usato in produzione.

### 3. Generazione Scenari di Test (Testing)
Lo script `generate_test_json.py` è utile per creare file JSON fittizi che simulano diverse condizioni di trasporto (da "Molto Positivo" a "Molto Negativo") applicando rumore e shock a un campione base. Questi file servono per testare la pipeline di inferenza senza dover muovere fisicamente il sensore.

Esecuzione:
python3 generate_test_json.py

Output:
Crea una cartella `test_scenarios/` contenente sottocartelle per ogni classe (POSITIVE, NEGATIVE, ecc.) con i relativi file JSON.

## Dettagli Classi e Etichette

Il modello è addestrato per riconoscere 5 classi di qualità del trasporto:

0. VERY_POSITIVE: Trasporto ideale, vibrazioni minime.
1. POSITIVE: Trasporto normale.
2. MEDIUM: Qualche scossone o vibrazione sostenuta.
3. NEGATIVE: Urti forti o temperatura fuori range stabile.
4. VERY_NEGATIVE: Cadute, impatti violenti o shock termici gravi.

## Note Tecniche
* Le unità di misura nel dataset sono convertite: Accelerometro in 'g', Giroscopio in 'dps', Magnetometro in 'Gauss'.
* Il modello utilizza un Random Forest con 100 estimatori e profondità massima 15.
